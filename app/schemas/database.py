from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str
    role: str = Field(pattern="^(candidate|employer|administrator)$")


class UserRead(UserCreate):
    id: UUID
    status: str
    model_config = ConfigDict(from_attributes=True)


class JobCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    employer_id: UUID
    title: str
    description: str
    status: str = "draft"


class JobRead(JobCreate):
    id: UUID
    model_config = ConfigDict(from_attributes=True)
