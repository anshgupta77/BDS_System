from pydantic import BaseModel, EmailStr
from datetime import datetime
from uuid import UUID
from typing import Optional

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: str
    tenant_id: str
    email: str
    role: str
class OTPVerifyRequest(BaseModel):
    otp: str
    email: Optional[EmailStr] = None  

class OTPRequest(BaseModel):
    email: EmailStr