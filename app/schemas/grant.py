import uuid
from datetime import datetime

from pydantic import BaseModel, field_validator


class GrantCreate(BaseModel):
    title: str
    description: str
    amount: float

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Title is required")
        return v.strip()

    @field_validator("description")
    @classmethod
    def description_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Description is required")
        return v.strip()

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Amount must be greater than 0")
        return v


class GrantUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    amount: float | None = None

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v: float | None) -> float | None:
        if v is not None and v <= 0:
            raise ValueError("Amount must be greater than 0")
        return v


class GrantResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str
    amount: float
    grantor_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class GrantListResponse(BaseModel):
    grants: list[GrantResponse]
