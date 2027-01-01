"""Authentication request and response schemas."""

from __future__ import annotations

from pydantic import Field, field_validator

from app.schemas.common import ApiModel, Email
from app.schemas.profile import AcademicOut, ProfileOut
from app.security import password_problem


class RegisterIn(ApiModel):
    name: str = Field(min_length=1, max_length=80)
    email: Email
    password: str = Field(min_length=8, max_length=72)
    # Explicit consent: a missing field must never be read as agreement.
    accept_terms: bool

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        problem = password_problem(value)
        if problem:
            raise ValueError(problem)
        return value

    @field_validator("accept_terms")
    @classmethod
    def must_accept(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Accept the privacy policy and terms to continue.")
        return value


class LoginIn(ApiModel):
    email: Email
    password: str = Field(min_length=1, max_length=128)


class RefreshIn(ApiModel):
    refresh_token: str = Field(min_length=10)


class TokenOut(ApiModel):
    access_token: str
    refresh_token: str
    expires_in: int
    token_type: str = "bearer"
    user: ProfileOut | None = None
    academic: AcademicOut | None = None


class RegisterOut(ApiModel):
    user: ProfileOut
    requires_verification: bool
    message: str
    dev_verification_token: str | None = None
    tokens: "TokenOut | None" = None


class EmailIn(ApiModel):
    email: Email


class VerifyEmailIn(ApiModel):
    token: str = Field(min_length=10)


class ResetPasswordIn(ApiModel):
    token: str = Field(min_length=10)
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        problem = password_problem(value)
        if problem:
            raise ValueError(problem)
        return value


class ChangePasswordIn(ApiModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        problem = password_problem(value)
        if problem:
            raise ValueError(problem)
        return value


class DeleteAccountIn(ApiModel):
    password: str = Field(min_length=1, max_length=128)
