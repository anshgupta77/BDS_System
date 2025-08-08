from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum
from pydantic import BaseModel,EmailStr, Field, field_serializer, field_validator #type:  ignore
import base64

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"

class DocumentSummary(BaseModel):
    main_topics: List[str] = Field(..., description="Main topics covered in the document")
    key_points: List[str] = Field(..., description="Key points extracted from the document")
    summary: str = Field(..., description="Concise summary of the document")

class DocumentMetadata(BaseModel):
    filename: str
    total_pages: int
    total_chunks: int
    chunk_size: int
    total_images: int = 0
    total_tables: int = 0
    processed_at: str

class ChatMessage(BaseModel):
    role: MessageRole
    content: str

class ChatRequest(BaseModel):
    message: str
    chat_history: List[ChatMessage] = []

class SourceDocument(BaseModel):
    content: str
    page: int
    source: str
    score: float

class ChatResponse(BaseModel):
    message: str
    sources: List[SourceDocument] = []

class DocumentAnalysis(BaseModel):
    page_distribution: Dict[int, int]
    content_density: Dict[int, float]
    total_chunks: int
    avg_chunk_length: float
    max_chunk_length: int
    min_chunk_length: int

class ImageData(BaseModel):
    image_bytes: bytes
    page: int
    index: int
    width: int
    height: int
    format: str
    
    # Serialize bytes to base64 string for JSON
    @field_serializer('image_bytes')
    def serialize_image_bytes(self, value: bytes) -> str:
        return base64.b64encode(value).decode('utf-8')
    
    # Validate/deserialize base64 string back to bytes
    @field_validator('image_bytes', mode='before')
    @classmethod
    def validate_image_bytes(cls, value):
        if isinstance(value, str):
            return base64.b64decode(value)
        return value

class TableData(BaseModel):
    data: List[Dict[str, Any]]
    page: int
    columns: List[str]

class ProcessingResult(BaseModel):
    document_id: str
    metadata: DocumentMetadata
    processing_time: float

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[str] = None
    tenant_id: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None

class OTPVerifyRequest(BaseModel):
    otp: str
    email: Optional[EmailStr] = None  # Optional if OTP is unique enough

class OTPRequest(BaseModel):
    email: EmailStr