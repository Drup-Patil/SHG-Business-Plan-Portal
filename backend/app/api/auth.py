"""M1 Authentication: mobile OTP (mock in demo mode) + JWT access/refresh."""

import hmac
from datetime import timedelta

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.crypto import hash_mobile
from app.core.db import get_db
from app.core.deps import client_ip, get_current_user
from app.core.errors import AppError, not_found
from app.core.passwords import verify_password
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_otp,
    hash_otp,
    utcnow,
)
from app.models import OtpRequest, User
from app.schemas.auth import (
    MobileIn,
    OtpRequestOut,
    OtpVerifyIn,
    PasswordLoginIn,
    RefreshIn,
    TokenOut,
)
from app.services.audit import write_audit
from app.services.users import me_out

router = APIRouter(prefix="/auth", tags=["auth"])


def _locked_error() -> AppError:
    m = get_settings().otp_lock_minutes
    return AppError("LOGIN_LOCKED", f"Too many wrong tries. Try again after {m} minutes.",
                    f"खूप वेळा चुकीची माहिती. {m} मिनिटांनी पुन्हा प्रयत्न करा.", 429)


def _is_locked(db: Session, mh: str) -> bool:
    return db.scalar(select(func.count()).select_from(OtpRequest).where(
        OtpRequest.mobile_hash == mh, OtpRequest.locked_until > utcnow())) > 0


def _active_user(db: Session, mh: str) -> User:
    user = db.scalar(select(User).where(User.mobile_hash == mh, User.deleted_at.is_(None)))
    if not user or not user.is_active:
        raise AppError("USER_NOT_FOUND", "This mobile number is not registered.",
                       "हा मोबाईल नंबर नोंदणीकृत नाही.", 404)
    return user


def _use_password_error() -> AppError:
    return AppError("USE_PASSWORD", "Staff log in with mobile number and password.",
                    "अधिकारी / कर्मचारी मोबाईल नंबर व पासवर्डने लॉगिन करतात.", 400)


def _tokens(db: Session, user: User) -> TokenOut:
    return TokenOut(access_token=create_access_token(user),
                    refresh_token=create_refresh_token(user), user=me_out(db, user))


# One sample login per role for the exhibition (seed data; fake numbers).
DEMO_ACCOUNTS = [
    ("shg_member", "9000000501"), ("shg_leader", "9000000401"), ("crp", "9000000201"),
    ("bank_officer", "9000000301"), ("gp_officer", "9000000101"),
    ("block_officer", "9000000002"), ("admin", "9000000001"),
]


@router.get("/demo-info")
def demo_info() -> dict:
    """Demo mode only: sample accounts, OTP and password for one-tap login at the exhibition."""
    s = get_settings()
    if not s.demo_mode:
        raise not_found()
    return {"otp": s.demo_otp, "password": s.seed_demo_password,
            "accounts": [{"role": r, "mobile": m} for r, m in DEMO_ACCOUNTS]}


@router.post("/otp/request", response_model=OtpRequestOut)
def request_otp(body: MobileIn, db: Session = Depends(get_db)):
    s = get_settings()
    mh = hash_mobile(body.mobile)
    if _is_locked(db, mh):
        raise _locked_error()
    sent_last_hour = db.scalar(select(func.count()).select_from(OtpRequest).where(
        OtpRequest.mobile_hash == mh, OtpRequest.created_at > utcnow() - timedelta(hours=1)))
    if sent_last_hour >= s.otp_rate_per_hour:
        raise AppError("OTP_RATE_LIMIT", "Too many OTP requests. Try again after an hour.",
                       "खूप वेळा OTP मागितला. एका तासाने पुन्हा प्रयत्न करा.", 429)
    if not _active_user(db, mh).uses_otp:
        raise _use_password_error()
    otp = generate_otp()
    db.add(OtpRequest(mobile_hash=mh, otp_hash=hash_otp(mh, otp),
                      expires_at=utcnow() + timedelta(minutes=s.otp_ttl_minutes)))
    db.commit()
    # Real SMS gateway comes later (FR-1.6); in demo mode the OTP is shown on screen.
    return OtpRequestOut(sent=True, expires_in=s.otp_ttl_minutes * 60,
                         demo_otp=otp if s.demo_mode else None)


@router.post("/otp/verify", response_model=TokenOut)
def verify_otp(body: OtpVerifyIn, request: Request, db: Session = Depends(get_db)):
    s = get_settings()
    mh = hash_mobile(body.mobile)
    if _is_locked(db, mh):
        raise _locked_error()
    req = db.scalar(select(OtpRequest).where(OtpRequest.mobile_hash == mh,
                                             OtpRequest.used_at.is_(None))
                    .order_by(OtpRequest.created_at.desc()).limit(1))
    if not req or req.expires_at < utcnow():
        raise AppError("OTP_EXPIRED", "OTP has expired. Please ask for a new OTP.",
                       "OTP ची वेळ संपली. कृपया नवीन OTP मागा.", 400)
    if not hmac.compare_digest(req.otp_hash, hash_otp(mh, body.otp)):
        req.attempts += 1
        db.flush()
        window = utcnow() - timedelta(minutes=s.otp_lock_minutes)
        wrong = db.scalar(select(func.coalesce(func.sum(OtpRequest.attempts), 0)).where(
            OtpRequest.mobile_hash == mh, OtpRequest.created_at > window))
        if wrong >= s.otp_max_attempts:
            req.locked_until = utcnow() + timedelta(minutes=s.otp_lock_minutes)
            db.commit()
            raise _locked_error()
        db.commit()
        raise AppError("OTP_WRONG", "Wrong OTP. Please check and try again.",
                       "OTP चुकीचा आहे. तपासून पुन्हा टाका.", 400)
    user = _active_user(db, mh)
    if not user.uses_otp:
        raise _use_password_error()
    req.used_at = utcnow()
    user.last_login_at = utcnow()
    write_audit(db, actor_id=user.id, action="login", entity="user", entity_id=user.id,
                ip=client_ip(request))
    db.commit()
    return _tokens(db, user)


@router.post("/password/login", response_model=TokenOut)
def password_login(body: PasswordLoginIn, request: Request, db: Session = Depends(get_db)):
    """Staff login (CRP, bank, GP, block officers, admin). Locks after 5 wrong tries."""
    s = get_settings()
    wrong = AppError("LOGIN_FAILED", "Wrong mobile number or password.",
                     "मोबाईल नंबर किंवा पासवर्ड चुकीचा आहे.", 401)
    user = db.scalar(select(User).where(User.mobile_hash == hash_mobile(body.mobile),
                                        User.deleted_at.is_(None)))
    if not user or not user.is_active or user.uses_otp:
        raise wrong
    if user.locked_until and user.locked_until > utcnow():
        raise _locked_error()
    if not verify_password(body.password, user.password_hash):
        user.failed_logins += 1
        if user.failed_logins >= s.otp_max_attempts:
            user.failed_logins = 0
            user.locked_until = utcnow() + timedelta(minutes=s.otp_lock_minutes)
        write_audit(db, actor_id=user.id, action="login_failed", entity="user",
                    entity_id=user.id, ip=client_ip(request))
        db.commit()
        raise _locked_error() if user.locked_until and user.locked_until > utcnow() else wrong
    user.failed_logins, user.locked_until = 0, None
    user.last_login_at = utcnow()
    write_audit(db, actor_id=user.id, action="login", entity="user", entity_id=user.id,
                ip=client_ip(request))
    db.commit()
    return _tokens(db, user)


@router.post("/refresh", response_model=TokenOut)
def refresh(body: RefreshIn, db: Session = Depends(get_db)):
    user_id, tv = decode_token(body.refresh_token, "refresh")
    user = db.get(User, user_id)
    if not user or not user.is_active or user.deleted_at or user.token_version != tv:
        raise AppError("UNAUTHORIZED", "Please log in again.", "कृपया पुन्हा लॉगिन करा.", 401)
    return _tokens(db, user)


@router.post("/logout")
def logout(request: Request, user: User = Depends(get_current_user),
           db: Session = Depends(get_db)) -> dict:
    user.token_version += 1  # revokes every refresh and access token of this user
    write_audit(db, actor_id=user.id, action="logout", entity="user", entity_id=user.id,
                ip=client_ip(request))
    db.commit()
    return {"ok": True}
