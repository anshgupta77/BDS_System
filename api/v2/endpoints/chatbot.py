from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import base64
from typing import List, Dict, Any
from schemas.chatbot import (
    DocumentSummary,
    DocumentMetadata,
    ChatMessage,
    ChatRequest,
    ChatResponse,
    DocumentAnalysis,
    ImageData,
    TableData,
    ProcessingResult
)
from services.llm import LLMService
from services.embeddings import EmbeddingsService
from models.document import DocumentProcessor
from models.visual import VisualExtractor
from models.analysis import DocumentAnalyzer
from models.chat import ChatManager
from config import settings
import tempfile
import os
import uuid
import logging
from pathlib import Path


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="PDF Insight AI API",
    description="An API for analyzing and interacting with PDF documents",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize service
embeddings_service = EmbeddingsService()
llm_service = LLMService()
document_processor = DocumentProcessor(embeddings_service)
visual_extractor = VisualExtractor()
document_analyzer = DocumentAnalyzer()
chat_manager = ChatManager(llm_service)

# In-memory storage for demo purposes (replace with DB in production)
document_store = {}
    

@app.post("/upload/", response_model=ProcessingResult)
async def upload_pdf(
    file: UploadFile = File(...),
    extract_visuals: bool = True
):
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

@app.post("/chat/{doc_id}", response_model=ChatResponse)
async def chat_with_document(
    doc_id: str,
    request: ChatRequest
):
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    try:
        doc_data = document_store[doc_id]
        response = chat_manager.process_message(
            request.message,
            request.chat_history,
            doc_data["vectorstore"]
        )
        
        # Update chat history
        document_store[doc_id]["chat_history"].extend([
            {"role": "user", "content": request.message},
            {"role": "assistant", "content": response.message}
        ])
        
        return response
    except Exception as e:
        logger.error(f"Chat failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/summary/{doc_id}", response_model=str)
async def get_document_summary(doc_id: str):
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    try:
        doc_data = document_store[doc_id]
        
        
        return chat_manager.generate_summary(llm_service, doc_data["vectorstore"])
    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/analysis/{doc_id}", response_model=DocumentAnalysis)
async def analyze_document(doc_id: str):
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    try:
        return document_analyzer.analyze_document_structure(
            document_store[doc_id]["vectorstore"]
        )
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/visuals/{doc_id}/images", response_model=List[ImageData])
async def get_document_images(doc_id: str):
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    images = document_store[doc_id]["visuals"].get("images", [])
    
    # Convert bytes to base64 strings for JSON serialization
    converted_images = []
    for img in images:
        # Create a new ImageData object with base64 encoded bytes
        if isinstance(img.image_bytes, bytes):
            converted_img = ImageData(
                image_bytes=img.image_bytes,  # Keep as bytes, Pydantic will serialize
                page=img.page,
                index=img.index,
                width=img.width,
                height=img.height,
                format=img.format
            )
            converted_images.append(converted_img)
        else:
            # Already converted
            converted_images.append(img)
    
    return converted_images

@app.get("/visuals/{doc_id}/tables", response_model=List[TableData])
async def get_document_tables(doc_id: str):
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document_store[doc_id]["visuals"].get("tables", [])

@app.get("/metadata/{doc_id}", response_model=DocumentMetadata)
async def get_document_metadata(doc_id: str):
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document_store[doc_id]["metadata"]

@app.get("/health")
async def health_check():
    return JSONResponse(
        content={"status": "healthy"},
        status_code=200
    )