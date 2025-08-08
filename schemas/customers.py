from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
from uuid import UUID
from datetime import datetime

class CustomerCreate(BaseModel):
    company_name: str
    website: Optional[str] = None
    primary_spoc_name: str
    primary_spoc_title: Optional[str] = None
    registered_email: EmailStr
    phone_number: Optional[str] = None
    number_of_users: int = 1

class CustomerOnboardingRequest(BaseModel):
    company_name: str
    website: Optional[str] = None
    registered_email: EmailStr
    phone_number: Optional[str] = None
    number_of_users: int = 1
    primary_spoc_name: str
    primary_spoc_title: Optional[str] = None
    primary_spoc_email: EmailStr
    primary_spoc_phone: Optional[str] = None
    primary_spoc_password: str
    
    @field_validator('primary_spoc_password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

class CustomerResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    company_name: str
    website: Optional[str] = None
    primary_spoc_name: str
    primary_spoc_title: Optional[str] = None
    registered_email: str
    phone_number: Optional[str] = None
    number_of_users: int
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True