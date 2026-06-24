import uuid
from datetime import datetime

from pydantic import BaseModel, field_validator


class ApplicationCreate(BaseModel):
    proposal: str

    @field_validator("proposal")
    @classmethod
    def proposal_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Proposal is required")
        return v.strip()


class ApplicationResponse(BaseModel):
    id: uuid.UUID
    grant_id: uuid.UUID
    grantee_id: uuid.UUID
    proposal: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ApplicationListResponse(BaseModel):
    applications: list[ApplicationResponse]
