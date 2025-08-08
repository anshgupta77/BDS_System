from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores.faiss import FAISS
from typing import Dict, Any, List
from schemas.chatbot import DocumentMetadata
from services.embeddings import EmbeddingsService
import tempfile
import os
import time
from datetime import datetime
import logging
import uuid

logger = logging.getLogger(__name__)

class DocumentProcessor:
    def __init__(self, embeddings_service: EmbeddingsService):
        self.embeddings_service = embeddings_service
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1200,
            chunk_overlap=250,
            separators=["\n\n", "\n", " ", ""]
        )
    
    def process_pdf(self, file_path: str, filename: str) -> Dict[str, Any]:
        try:
            start_time = time.time()
            
            # Load and split PDF
            loader = PyMuPDFLoader(file_path)
            documents = loader.load()
            
            splits = self.text_splitter.split_documents(documents)
            
            # Enhanced metadata
            for idx, doc in enumerate(splits, 1):
                doc.metadata.update({
                    'chunk_id': idx,
                    'source': filename,
                    'page': doc.metadata.get('page', 0) + 1,
                    'preview': doc.page_content[:50] + "...",
                    'content_length': len(doc.page_content)
                })
            
            # Create vector store
            vectorstore = FAISS.from_documents(
                splits, 
                self.embeddings_service.get_embeddings()
            )
            
            metadata = DocumentMetadata(
                filename=filename,
                total_pages=len(documents),
                total_chunks=len(splits),
                chunk_size=1200,
                processed_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
            
            processing_time = time.time() - start_time
            
            return {
                "vectorstore": vectorstore,
                "metadata": metadata,
                "processing_time": processing_time,
                "documents": splits
            }
            
        except Exception as e:
            logger.error(f"PDF Processing Error: {e}")
            raise