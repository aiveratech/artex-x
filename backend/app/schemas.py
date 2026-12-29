from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserCreate(BaseModel):
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if value.count("@") != 1 or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("A valid email address is required")
        return value


class UserLogin(BaseModel):
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    is_active: bool


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=4000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Project name must contain at least two non-space characters")
        return cleaned


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None
    created_at: datetime


class AssetCreate(BaseModel):
    kind: Literal["domain", "ip", "url"]
    identifier: str = Field(min_length=3, max_length=512)


class AssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    kind: str
    identifier: str
    created_at: datetime


class AuthorizationCreate(BaseModel):
    scope: list[str] = Field(min_length=1, max_length=100)
    approval_reference: str = Field(min_length=3, max_length=200)
    expires_at: datetime
    confirm_authorized: bool

    @field_validator("approval_reference")
    @classmethod
    def clean_approval_reference(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Approval reference must contain at least three non-space characters")
        return cleaned

    @field_validator("scope")
    @classmethod
    def clean_scope(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(item.strip().lower() for item in values if item.strip()))
        if not cleaned:
            raise ValueError("At least one scope entry is required")
        return cleaned


class AuthorizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scope: list[str]
    approval_reference: str
    approved_at: datetime
    expires_at: datetime
    revoked_at: datetime | None


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_type: str
    resource_type: str
    resource_id: str | None
    details: dict
    created_at: datetime


class AssessmentTaskCreate(BaseModel):
    asset_id: str
    task_type: Literal["inventory", "configuration_review", "source_review"]


class AssessmentTaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    asset_id: str
    task_type: str
    status: str
    created_at: datetime
    updated_at: datetime
    cancelled_at: datetime | None
    finished_at: datetime | None
    result_summary: str | None
