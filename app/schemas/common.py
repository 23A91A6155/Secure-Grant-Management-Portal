from pydantic import BaseModel
from typing import Any


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    errors: list[str] = []


class SuccessResponse(BaseModel):
    success: bool = True
    message: str
    data: Any = None
