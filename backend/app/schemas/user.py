from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.user import UserRole


class UserCreate(BaseModel):
    telegram_id: int | None = None
    name: str
    phone: str | None = None
    role: UserRole = UserRole.CLIENT


class UserUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    role: UserRole | None = None
    status: str | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    telegram_id: int | None
    name: str
    phone: str | None
    role: UserRole
    status: str
    created_at: datetime