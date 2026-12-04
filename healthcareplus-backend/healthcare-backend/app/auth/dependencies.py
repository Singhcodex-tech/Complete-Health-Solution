from datetime import timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_access_token
from app.database import get_db
from app.models.user import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_access_token(token)
    if payload is None:
        raise credentials_error

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_error

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_error

    # A password reset logs out every older session.
    if user.password_changed_at is not None:
        iat = payload.get("iat")
        if iat is None or int(iat) < int(user.password_changed_at.replace(tzinfo=timezone.utc).timestamp()):
            raise credentials_error

    return user


def require_roles(*allowed_roles: UserRole):
    """Dependency factory: restrict an endpoint to specific user roles.

    Usage: Depends(require_roles(UserRole.ADMIN, UserRole.DOCTOR))
    """

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return current_user

    return dependency


def require_verified_patient(current_user: User = Depends(require_roles(UserRole.PATIENT))) -> User:
    """Patient who may place bookings/orders (phone must be verified when enforced)."""
    if settings.REQUIRE_PHONE_VERIFIED_FOR_BOOKING and not current_user.phone_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your phone number before booking.",
        )
    return current_user
