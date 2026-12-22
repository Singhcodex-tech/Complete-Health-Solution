from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.core.config import settings
from app.core.ratelimit import (
    check_blocked,
    clear,
    client_ip,
    hit,
    rate_limit,
    record_failure,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.order import OTPPurpose
from app.models.user import User, UserRole
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginOTPPendingResponse,
    LoginOTPVerifyRequest,
    LoginRequest,
    MessageResponse,
    PhoneVerifyRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
)
from app.schemas.user import UserOut
from app.services.otp import OTPError, create_and_send_otp, verify_otp

# Roles that must confirm an SMS code after the password, and the OTP purpose each uses.
def _login_otp_purpose(user: User) -> OTPPurpose | None:
    if user.role == UserRole.RIDER:
        return OTPPurpose.RIDER_LOGIN
    if user.role == UserRole.ADMIN and settings.ADMIN_2FA_REQUIRED:
        return OTPPurpose.ADMIN_LOGIN
    return None


router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("register", 5, 600))],
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    existing = db.query(User).filter(
        (User.email == payload.email) | (User.phone == payload.phone)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or phone already exists",
        )

    # Rider and admin accounts are provisioned by an admin, not self-registered.
    if payload.role in (UserRole.RIDER, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This role cannot self-register. Contact an admin.",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.flush()  # populate user.id before creating the profile row

    # Auto-create the matching profile row so /patients/me or /doctors/me
    # works immediately after registration.
    if payload.role == UserRole.PATIENT:
        db.add(Patient(user_id=user.id))
    elif payload.role == UserRole.DOCTOR:
        db.add(Doctor(user_id=user.id, speciality="General Physician"))

    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id, role=user.role.value)
    return TokenResponse(
        access_token=token, role=user.role, full_name=user.full_name, user_id=user.id
    )


@router.post(
    "/login",
    response_model=TokenResponse | LoginOTPPendingResponse,
    dependencies=[Depends(rate_limit("login", 10, 60))],
)
def login(
    payload: LoginRequest, db: Session = Depends(get_db)
) -> TokenResponse | LoginOTPPendingResponse:
    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect email or password",
    )

    # Temporary lock after repeated wrong passwords for this email.
    email_key = payload.email.lower()
    check_blocked(
        "login-fail",
        email_key,
        settings.LOGIN_MAX_FAILURES,
        settings.LOGIN_LOCK_MINUTES * 60,
        f"Too many failed attempts. Try again in {settings.LOGIN_LOCK_MINUTES} minutes "
        "or reset your password.",
    )

    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        record_failure("login-fail", email_key)
        raise invalid_credentials
    clear("login-fail", email_key)

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="This account has been deactivated"
        )

    # Riders (and admins, unless switched off) get a second factor: the password
    # alone issues no token — an OTP is emailed to them and must be
    # verified via /auth/verify-login-otp.
    purpose = _login_otp_purpose(user)
    if purpose is not None:
        create_and_send_otp(
            db, purpose=purpose, to_email=user.email, to_phone=user.phone, user_id=user.id
        )
        return LoginOTPPendingResponse(user_id=user.id, role=user.role)

    token = create_access_token(subject=user.id, role=user.role.value)
    return TokenResponse(
        access_token=token, role=user.role, full_name=user.full_name, user_id=user.id
    )


@router.post(
    "/verify-login-otp",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit("login-otp", 10, 60))],
)
def verify_login_otp(
    payload: LoginOTPVerifyRequest, db: Session = Depends(get_db)
) -> TokenResponse:
    """Second step of rider/admin login: submit the OTP texted after /auth/login."""
    user = db.get(User, payload.user_id)
    purpose = _login_otp_purpose(user) if user is not None else None
    if user is None or purpose is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")

    try:
        verify_otp(db, purpose=purpose, code=payload.code, user_id=user.id)
    except OTPError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)

    token = create_access_token(subject=user.id, role=user.role.value)
    return TokenResponse(
        access_token=token, role=user.role, full_name=user.full_name, user_id=user.id
    )


# ── Forgot / reset password (code is texted to the phone on the account) ─────
_GENERIC_FORGOT = "If an account exists for that email, a code was sent to it."


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit("forgot", 5, 600))],
)
def forgot_password(
    payload: ForgotPasswordRequest, db: Session = Depends(get_db)
) -> MessageResponse:
    """Always answers the same way, so it can't be used to find out who has an account."""
    try:
        hit("forgot-email", payload.email.lower(), 3, 3600)
    except HTTPException:
        return MessageResponse(message=_GENERIC_FORGOT)

    user = db.query(User).filter(User.email == payload.email).first()
    if user is not None and user.is_active:
        create_and_send_otp(
            db,
            purpose=OTPPurpose.PASSWORD_RESET,
            to_email=user.email,
            to_phone=user.phone,
            user_id=user.id,
        )
    return MessageResponse(message=_GENERIC_FORGOT)


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit("reset", 10, 600))],
)
def reset_password(
    payload: ResetPasswordRequest, db: Session = Depends(get_db)
) -> MessageResponse:
    bad_code = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired code."
    )
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not user.is_active:
        raise bad_code

    try:
        verify_otp(db, purpose=OTPPurpose.PASSWORD_RESET, code=payload.code, user_id=user.id)
    except OTPError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)

    user.hashed_password = hash_password(payload.new_password)
    user.password_changed_at = datetime.now(timezone.utc).replace(tzinfo=None)  # logs out old sessions
    user.phone_verified = True  # the code reached their phone
    db.commit()
    clear("login-fail", payload.email.lower())  # lift any lockout
    return MessageResponse(message="Password updated. You can log in now.")


# ── Phone verification ──────────────────────────────────────────────────────
@router.post("/phone/send-otp", response_model=MessageResponse)
def send_phone_otp(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    if current_user.phone_verified:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Phone already verified.")
    hit("phone-otp-ip", client_ip(request), 10, 600)
    hit("phone-otp-user", current_user.id, 3, 3600, "Too many codes requested. Try again later.")
    create_and_send_otp(
        db,
        purpose=OTPPurpose.PHONE_VERIFY,
        to_email=current_user.email,
        to_phone=current_user.phone,
        user_id=current_user.id,
    )
    return MessageResponse(message="Code sent to your email.")


@router.post("/phone/verify", response_model=UserOut)
def verify_phone(
    payload: PhoneVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    try:
        verify_otp(
            db, purpose=OTPPurpose.PHONE_VERIFY, code=payload.code, user_id=current_user.id
        )
    except OTPError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.message)
    current_user.phone_verified = True
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user
