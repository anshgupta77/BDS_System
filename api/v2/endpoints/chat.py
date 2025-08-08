# api/v1/endpoints/chat.py
from fastapi import APIRouter, HTTPException
from schemas.chatbot import ChatRequest, ChatResponse
from api.v2.endpoints.documents import document_store, chat_manager
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/{doc_id}", response_model=ChatResponse)
async def chat_with_document(
    doc_id: str,
    request: ChatRequest
):
    """Chat with a specific document using AI."""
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