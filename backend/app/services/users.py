from sqlalchemy.orm import Session

from app.models import User
from app.schemas.auth import MeOut, ScopeOut
from app.services.scope import user_scopes


def mask_mobile(mobile: str) -> str:
    return "XXXXXX" + mobile[-4:]


def me_out(db: Session, user: User) -> MeOut:
    return MeOut(
        id=user.id, name=user.name, role=user.role, language=user.language,
        mobile_masked=mask_mobile(user.mobile), consent_at=user.consent_at,
        login_method="otp" if user.uses_otp else "password",
        scopes=[ScopeOut.model_validate(s) for s in user_scopes(db, user)],
    )
