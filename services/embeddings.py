from langchain_huggingface import HuggingFaceEmbeddings
from config import settings
import logging
from typing import List

logger = logging.getLogger(__name__)

class EmbeddingsService:
    def __init__(self):
        self.embeddings = self._initialize_embeddings()
    
    def _initialize_embeddings(self):
        try:
            return HuggingFaceEmbeddings(
                model_name=settings.EMBEDDING_MODEL,
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True}
            )
        except Exception as e:
            logger.error(f"Failed to initialize embeddings: {e}")
            raise
    
    def get_embeddings(self):
        """Returns the embeddings object (for backward compatibility)"""
        return self.embeddings
    
    def get_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        try:
            embedding = self.embeddings.embed_query(text)
            return embedding
        except Exception as e:
            logger.error(f"Error generating embedding for text: {e}")
            raise
    
    def get_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        try:
            embeddings = self.embeddings.embed_documents(texts)
            return embeddings
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            raise