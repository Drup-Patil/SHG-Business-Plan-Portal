from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import client_ip, get_current_user
from app.core.errors import AppError
from app.core.passwords import hash_password, verify_password
from app.core.security import utcnow
from app.models import User
from app.schemas.auth import ConsentIn, MeOut, MeUpdate, PasswordChangeIn
from app.services.audit import snapshot, write_audit
from app.services.users import me_out

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=MeOut)
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return me_out(db, user)


@router.patch("", response_model=MeOut)
def update_me(body: MeUpdate, request: Request, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    before = snapshot(user)
    for k, v in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(user, k, v)
    write_audit(db, actor_id=user.id, action="update", entity="user", entity_id=user.id,
                before=before, after=snapshot(user), ip=client_ip(request))
    db.commit()
    return me_out(db, user)


@router.post("/consent", response_model=MeOut)
def give_consent(body: ConsentIn, request: Request, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    """First login: language choice and consent to data use (FR-1.4)."""
    user.language = body.language
    if user.consent_at is None:
        user.consent_at = utcnow()
    write_audit(db, actor_id=user.id, action="consent", entity="user", entity_id=user.id,
                after={"language": body.language.value}, ip=client_ip(request))
    db.commit()
    return me_out(db, user)


@router.post("/password")
def change_password(body: PasswordChangeIn, request: Request,
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    """Staff change their own password. Other sessions are logged out."""
    if user.uses_otp:
        raise AppError("OTP_USER", "You log in with OTP; no password needed.",
                       "तुम्ही OTP ने लॉगिन करता; पासवर्ड लागत नाही.", 400)
    if not verify_password(body.current_password, user.password_hash):
        raise AppError("WRONG_PASSWORD", "Current password is wrong.",
                       "सध्याचा पासवर्ड चुकीचा आहे.", 400)
    user.password_hash = hash_password(body.new_password)
    user.token_version += 1
    write_audit(db, actor_id=user.id, action="password_change", entity="user",
                entity_id=user.id, ip=client_ip(request))
    db.commit()
    return {"ok": True}
