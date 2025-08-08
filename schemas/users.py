from pydantic import BaseModel, EmailStr, field_validator, field_serializer
from typing import Optional
from uuid import UUID
from datetime import datetime

class UserCreate(BaseModel):
    spoc_name: str
    spoc_title: Optional[str] = None
    email: EmailStr
    phone_number: Optional[str] = None
    is_primary_spoc: bool = False
    password: str
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

class UserResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    spoc_name: str
    spoc_title: Optional[str] = None
    email: str
    phone_number: Optional[str] = None
    is_primary_spoc: bool
    role: str
    is_active: bool
    last_login: Optional[datetime] = None
    created_at: datetime
    
    @field_serializer('id', 'tenant_id')
    def serialize_uuid(self, uuid_obj: UUID, _info=None):
        return str(uuid_obj)
    
    class Config:
        from_attributes = True

class UserStatusUpdate(BaseModel):
    is_active: bool