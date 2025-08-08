# api/v1/endpoints/documents.py
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import Dict, Any
from schemas.chatbot import * 
from services.llm import LLMService
from services.embeddings import EmbeddingsService
from models.document import DocumentProcessor
from models.visual import VisualExtractor
from models.analysis import DocumentAnalyzer
from models.chat import ChatManager
import tempfile
import os
import uuid
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize services (consider moving to dependency injection)
embeddings_service = EmbeddingsService()
llm_service = LLMService()
document_processor = DocumentProcessor(embeddings_service)
visual_extractor = VisualExtractor()
document_analyzer = DocumentAnalyzer()
chat_manager = ChatManager(llm_service)

# In-memory storage for demo purposes (replace with DB in production)
document_store: Dict[str, Any] = {}

@router.post("/upload", response_model=ProcessingResult)
async def upload_pdf(
    file: UploadFile = File(...),
    extract_visuals: bool = True
):
    """Upload and process a PDF document."""
    try:
        # Validate file type
        if not file.filename or not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        # Create temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name
        
        try:
            # Process document
            result = document_processor.process_pdf(temp_path, file.filename or "unknown.pdf")
            
            # Extract visuals if requested
            visuals = {}
            if extract_visuals:
                visuals["images"] = visual_extractor.extract_images(temp_path)
                visuals["tables"] = visual_extractor.extract_tables(temp_path)
                result["metadata"].total_images = len(visuals["images"])
                result["metadata"].total_tables = len(visuals["tables"])
            
            # Store results
            doc_id = str(uuid.uuid4())
            document_store[doc_id] = {
                "vectorstore": result["vectorstore"],
                "metadata": result["metadata"],
                "documents": result["documents"],
                "visuals": visuals,
                "chat_history": []
            }
            
            return ProcessingResult(
                document_id=doc_id,
                metadata=result["metadata"],
                processing_time=result["processing_time"]
            )
        finally:
            # Clean up temp file
            try:
                os.unlink(temp_path)
            except Exception as e:
                logger.warning(f"Failed to delete temp file: {e}")
    
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{doc_id}/metadata", response_model=DocumentMetadata)
async def get_document_metadata(doc_id: str):
    """Get metadata for a specific document."""
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document_store[doc_id]["metadata"]