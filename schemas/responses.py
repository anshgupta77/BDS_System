from pydantic import BaseModel
from typing import List

class PolicyViolationResponse(BaseModel):
    error: str
    policy: str
    allowed_roles: List[str]

class PineconeIndexResponse(BaseModel):
    tenant_id: str
    index_name: str
    status: str

class HealthCheckResponse(BaseModel):
    status: str
    timestamp: str