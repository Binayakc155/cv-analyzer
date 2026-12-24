from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def validate_password(value: str) -> str:
    if len(value) < 12 or not any(c.isupper() for c in value) or not any(c.islower() for c in value) or not any(c.isdigit() for c in value):
        raise ValueError("Password must be at least 12 characters with upper, lower, and numeric characters")
    return value


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: str
    role: str = Field(default="candidate", pattern="^(candidate|employer)$")
    display_name: str | None = Field(default=None, max_length=200)
    organization_name: str | None = Field(default=None, max_length=255)

    _password = field_validator("password")(validate_password)


class SupabaseRegistrationIntentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    role: str = Field(pattern="^(candidate|employer)$")
    display_name: str | None = Field(default=None, max_length=200)
    organization_name: str | None = Field(default=None, max_length=255)


class SupabaseRegistrationIntentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    registration_proof: str


class SupabaseEmailProvisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    registration_proof: str | None = Field(default=None, min_length=32, max_length=4096)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    refresh_token: str = Field(min_length=20)


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str
    new_password: str
    _password = field_validator("new_password")(validate_password)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    # Legacy fictional seed records can use reserved test domains.
    email: str
    role: str
    status: str
    created_at: datetime
    display_name: str | None = None
    location: str | None = None
    organization_name: str | None = None


class ProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    organization_name: str | None = Field(default=None, max_length=255)


class StatusUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(pattern="^(active|disabled)$")


class RegistrationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verification_required: bool = True
    message: str


class EmailAddressRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr


class EmailTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=32, max_length=512)


class PasswordResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=32, max_length=512)
    new_password: str
    _password = field_validator("new_password")(validate_password)


class EmailActionResponse(BaseModel):
    message: str
