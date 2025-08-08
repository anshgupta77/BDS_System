# api/v1/endpoints/analysis.py
from fastapi import APIRouter, HTTPException
from schemas.chatbot import DocumentAnalysis
from api.v2.endpoints.documents import document_store, document_analyzer, chat_manager, llm_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/{doc_id}/summary", response_model=str)
async def get_document_summary(doc_id: str):
    """Generate a summary of the document."""
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    try:
        doc_data = document_store[doc_id]
        return chat_manager.generate_summary(llm_service, doc_data["vectorstore"])
    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{doc_id}/structure", response_model=DocumentAnalysis)
async def analyze_document(doc_id: str):
    """Analyze the structure of the document."""
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    try:
        return document_analyzer.analyze_document_structure(
            document_store[doc_id]["vectorstore"]
        )
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))