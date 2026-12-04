import uuid
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import RoleName

SupportedLanguage = Literal["en", "kn", "hi"]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    preferred_language: SupportedLanguage = "en"
    ward_id: uuid.UUID | None = None
    address_summary: str | None = Field(default=None, max_length=255)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class UserProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    phone: str | None = None
    preferred_language: str
    role: RoleName
    is_active: bool
    ward_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    designation: str | None = None
    address_summary: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserProfile


class UserUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    preferred_language: SupportedLanguage | None = None
    address_summary: str | None = Field(default=None, max_length=255)


class AdminCreateUserRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    preferred_language: SupportedLanguage = "en"
    role: RoleName
    ward_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    designation: str | None = Field(default=None, max_length=120)
    is_ward_officer: bool = True


class AdminUpdateUserRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    is_active: bool | None = None
    ward_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    designation: str | None = Field(default=None, max_length=120)


class WardSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    center_lat: float | None = None
    center_lng: float | None = None
