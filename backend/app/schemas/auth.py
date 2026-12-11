"""Request and response schemas for account authentication."""

import re
from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class UserPublic(BaseModel):
    """Safe public profile returned by authentication endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: EmailStr
    username: str
    is_active: bool
    created_at: datetime


class RegisterRequest(BaseModel):
    """Validated account registration payload."""

    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=12, max_length=128)
    confirm_password: str = Field(min_length=12, max_length=128)

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Enter your full name.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{3,30}", cleaned):
            raise ValueError("Use 3–30 letters, numbers, or underscores.")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        requirements = (
            (len(value) >= 12, "at least 12 characters"),
            (re.search(r"[a-z]", value), "a lowercase letter"),
            (re.search(r"[A-Z]", value), "an uppercase letter"),
            (re.search(r"\d", value), "a number"),
            (re.search(r"[^A-Za-z0-9]", value), "a symbol"),
        )
        missing = [description for passed, description in requirements if not passed]
        if missing:
            raise ValueError("Password must include " + ", ".join(missing) + ".")
        return value

    @model_validator(mode="after")
    def validate_password_confirmation(self) -> Self:
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class LoginRequest(BaseModel):
    """Login credentials and optional persistent-session preference."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    remember_me: bool = False

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class AuthResponse(BaseModel):
    """Authentication result; CSRF token is intentionally readable by the client."""

    user: UserPublic
    csrf_token: str
    message: str


class RegistrationResponse(BaseModel):
    """Registration result that never contains password material."""

    user: UserPublic
    message: str
