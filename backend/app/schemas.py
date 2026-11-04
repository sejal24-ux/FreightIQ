
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# Authentication schemas

class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Shipment schemas

class ShipmentCreate(BaseModel):
    origin_port: str = Field(min_length=2, max_length=100)
    destination_port: str = Field(min_length=2, max_length=100)
    cargo_type: str = Field(min_length=2, max_length=100)
    vessel_type: str = Field(min_length=2, max_length=100)
    cargo_quantity: float = Field(gt=0)
    distance_km: float | None = Field(default=None, gt=0)


class ShipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    origin_port: str
    destination_port: str
    cargo_type: str
    vessel_type: str
    cargo_quantity: float
    distance_km: float | None
