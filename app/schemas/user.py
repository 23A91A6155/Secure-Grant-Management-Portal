import uuid
from datetime import datetime

from pydantic import BaseModel, field_validator


class UserResponse(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    roles: list[str] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AssignRoleRequest(BaseModel):
    roleName: str

    @field_validator("roleName")
    @classmethod
    def valid_role(cls, v: str) -> str:
        allowed = ["ADMIN", "GRANTOR", "GRANTEE"]
        if v.upper() not in allowed:
            raise ValueError(f"Role must be one of: {allowed}")
        return v.upper()


class AssignRoleResponse(BaseModel):
    message: str


class UserListResponse(BaseModel):
    users: list[UserResponse]
