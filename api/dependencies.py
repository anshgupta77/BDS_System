from fastapi import Depends, HTTPException, status, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from datetime import datetime
from typing import Optional
from database.models import User
from database.session import get_db
from schemas.auth import TokenData
from config import settings
from sqlalchemy.orm import Session
from services.llm import LLMService
from services.embeddings import EmbeddingsService
from models.document import DocumentProcessor
from models.visual import VisualExtractor
from models.analysis import DocumentAnalyzer
from models.chat import ChatManager
from typing import Dict, Any


security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security),
    db: Session = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(credentials.credentials, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("user_id")
        tenant_id: str = payload.get("tenant_id")
        email: str = payload.get("email")
        role: str = payload.get("role")
        
        if user_id is None or tenant_id is None:
            raise credentials_exception
            
        token_data = TokenData(user_id=user_id, tenant_id=tenant_id, email=email, role=role)
    except JWTError:
        raise credentials_exception
    
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def check_tenant_access(user: User, tenant_id: str):
    if str(user.tenant_id) != tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Insufficient permissions for this tenant"
        )


# Global services (consider using dependency injection container)
_embeddings_service = None
_llm_service = None
_document_processor = None
_visual_extractor = None
_document_analyzer = None
_chat_manager = None
_document_store: Dict[str, Any] = {}

def get_embeddings_service() -> EmbeddingsService:
    global _embeddings_service
    if _embeddings_service is None:
        _embeddings_service = EmbeddingsService()
    return _embeddings_service

def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service

def get_document_processor(
    embeddings_service: EmbeddingsService = Depends(get_embeddings_service)
) -> DocumentProcessor:
    global _document_processor
    if _document_processor is None:
        _document_processor = DocumentProcessor(embeddings_service)
    return _document_processor

def get_visual_extractor() -> VisualExtractor:
    global _visual_extractor
    if _visual_extractor is None:
        _visual_extractor = VisualExtractor()
    return _visual_extractor

def get_document_analyzer() -> DocumentAnalyzer:
    global _document_analyzer
    if _document_analyzer is None:
        _document_analyzer = DocumentAnalyzer()
    return _document_analyzer

def get_chat_manager(
    llm_service: LLMService = Depends(get_llm_service)
) -> ChatManager:
    global _chat_manager
    if _chat_manager is None:
        _chat_manager = ChatManager(llm_service)
    return _chat_manager

def get_document_store() -> Dict[str, Any]:
    return _document_store

def get_document_or_404(doc_id: str) -> Dict[str, Any]:
    """Dependency to get document data or raise 404 if not found."""
    document_store = get_document_store()
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    return document_store[doc_id]