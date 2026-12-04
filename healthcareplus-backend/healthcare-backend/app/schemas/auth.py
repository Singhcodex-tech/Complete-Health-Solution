import re

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import UserRole


def check_password_strength(value: str) -> str:
    if len(value) < 8 or not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        raise ValueError("Password must be at least 8 characters and include a letter and a number.")
    return value


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=20)
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.PATIENT

    @field_validator("password")
    @classmethod
    def _strong_password(cls, v: str) -> str:
        return check_password_strength(v)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole
    full_name: str
    user_id: str


class LoginOTPPendingResponse(BaseModel):
    otp_required: bool = True
    user_id: str
    role: UserRole | None = None
    message: str = "OTP sent to your registered phone number."


class LoginOTPVerifyRequest(BaseModel):
    user_id: str
    code: str = Field(min_length=4, max_length=8)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str = Field(min_length=4, max_length=8)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def _strong_password(cls, v: str) -> str:
        return check_password_strength(v)


class PhoneVerifyRequest(BaseModel):
    code: str = Field(min_length=4, max_length=8)


class MessageResponse(BaseModel):
    message: str
