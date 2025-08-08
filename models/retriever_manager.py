# models/retriever_manager.py
import os
from typing import Optional, List
from langchain.text_splitter import CharacterTextSplitter
from langchain_core.documents import Document
from langchain.document_loaders import TextLoader, PyPDFLoader
import logging

from services.embeddings import EmbeddingsService
from services.vectorstore import PineconeVectorStore
from config import settings

logger = logging.getLogger(__name__)

class RetrieverManager:
    def __init__(
        self,
        embedding_model: Optional[EmbeddingsService] = None,
        chunk_size: int = None,
        chunk_overlap: int = None
    ):
        self.embedding_model = embedding_model 
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
        self.vectorstore = PineconeVectorStore(self.embedding_model)
        self.current_document_id = None

    def load_documents(self, file_path: str) -> List[Document]:
        """Load and split documents from a file."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Use appropriate loader based on file extension
        if file_path.lower().endswith('.pdf'):
            loader = PyPDFLoader(file_path)
        else:
            loader = TextLoader(file_path)
            
        documents = loader.load()
        
        splitter = CharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )
        return splitter.split_documents(documents)

    def create_vectorstore(self, documents: List[Document], document_id: str) -> List[str]:
        """Embed and store documents in Pinecone."""
        try:
            vector_ids = self.vectorstore.add_documents(documents, document_id)
            self.current_document_id = document_id
            logger.info(f"Created vectorstore for document {document_id} with {len(vector_ids)} vectors")
            return vector_ids
        except Exception as e:
            logger.error(f"Error creating vectorstore: {e}")
            raise

    def get_retriever(self, document_id: str, k: int = 5, score_threshold: float = 0.5):
        """Return retriever function for similarity search."""
        def retrieve(query: str) -> List[Document]:
            return self.vectorstore.similarity_search(
                query=query,
                document_id=document_id,
                k=k,
                score_threshold=score_threshold
            )
        return retrieve

    def delete_document(self, document_id: str) -> bool:
        """Delete document from vectorstore."""
        return self.vectorstore.delete_document(document_id)

    # Legacy methods for backward compatibility (deprecated)
    def save_vectorstore(self, path: str):
        """Deprecated: Pinecone stores vectors in the cloud."""
        logger.warning("save_vectorstore is deprecated with Pinecone. Vectors are automatically stored in the cloud.")

    def load_vectorstore(self, path: str):
        """Deprecated: Use document_id for retrieval instead."""
        logger.warning("load_vectorstore is deprecated with Pinecone. Use document_id for retrieval.")