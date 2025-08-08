import logging
from typing import Dict, Any, List
from config import settings

logger = logging.getLogger(__name__)

class PineconeService:
    def __init__(self, api_key: str = settings.PINECONE_API_KEY):
        self.api_key = api_key
    
    def get_index_name(self, tenant_id: str) -> str:
        return f"pdf-insights-{tenant_id}"
    
    def create_tenant_index(self, tenant_id: str) -> Dict[str, Any]:
        index_name = self.get_index_name(tenant_id)
        logger.info(f"Creating Pinecone index: {index_name}")
        return {
            "index_name": index_name,
            "status": "created",
            "tenant_id": tenant_id
        }
    
    def store_document_embeddings(self, tenant_id: str, pdf_id: str, embeddings: List[Dict]) -> Dict[str, Any]:
        index_name = self.get_index_name(tenant_id)
        logger.info(f"Storing embeddings for PDF {pdf_id} in index {index_name}")
        return {
            "index_name": index_name,
            "pdf_id": pdf_id,
            "embeddings_count": len(embeddings),
            "status": "stored"
        }