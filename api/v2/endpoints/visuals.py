# api/v1/endpoints/visuals.py
from fastapi import APIRouter, HTTPException
from typing import List
from schemas.chatbot import ImageData, TableData
from api.v2.endpoints.documents import document_store
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/{doc_id}/images", response_model=List[ImageData])
async def get_document_images(doc_id: str):
    """Get all images extracted from the document."""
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

@router.get("/{doc_id}/tables", response_model=List[TableData])
async def get_document_tables(doc_id: str):
    """Get all tables extracted from the document."""
    if doc_id not in document_store:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document_store[doc_id]["visuals"].get("tables", [])