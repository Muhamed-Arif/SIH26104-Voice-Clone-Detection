import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field, field_validator


class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, description="Unique alphanumeric username")
    password: str = Field(..., min_length=8, max_length=128, description="User password (min 8 chars)")
    role: str = Field(default="analyst", description="User role (analyst, admin, guest)")
    email: Optional[str] = Field(default=None, description="Optional contact email")

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        allowed = {"analyst", "admin", "guest"}
        role = v.lower().strip()
        if role not in allowed:
            raise ValueError(f"Invalid role '{v}'. Allowed roles: {', '.join(sorted(allowed))}")
        return role

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        v = v.strip()
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Username may only contain alphanumeric characters, underscores, or hyphens")
        return v


class UserLoginRequest(BaseModel):
    username: str = Field(..., min_length=1, description="Username")
    password: str = Field(..., min_length=1, description="Password")


class TokenResponse(BaseModel):
    access_token: str = Field(..., description="Signed JWT bearer access token")
    token_type: str = Field(default="bearer", description="Token authorization type")
    expires_in: int = Field(..., description="Token lifespan in seconds")
    user_id: uuid.UUID = Field(..., description="User unique identifier")
    role: str = Field(..., description="User role")
    username: str = Field(..., description="User username")


class UserResponse(BaseModel):
    id: uuid.UUID = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    role: str = Field(..., description="Assigned role")
    created_at: datetime = Field(..., description="Account creation timestamp")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Safe user metadata (no password hashes)")
