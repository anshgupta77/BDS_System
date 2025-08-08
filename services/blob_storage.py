import os
import uuid
from typing import BinaryIO, Optional
from azure.storage.blob import BlobServiceClient, BlobClient
import logging
from config import settings

logger = logging.getLogger(__name__)

class BlobStorageService:
    def __init__(self):
        self.blob_service_client = BlobServiceClient.from_connection_string(
            settings.AZURE_STORAGE_CONNECTION_STRING
        )
        self.container_name = settings.BLOB_CONTAINER_NAME
        self._ensure_container_exists()
    
    def _ensure_container_exists(self):
        """Ensure the container exists, create if it doesn't"""
        try:
            container_client = self.blob_service_client.get_container_client(
                self.container_name
            )
            if not container_client.exists():
                container_client.create_container()
                logger.info(f"Created container: {self.container_name}")
        except Exception as e:
            logger.error(f"Error ensuring container exists: {e}")
            raise
    
    def upload_pdf(self, file_content: bytes, filename: str) -> str:
        """
        Upload PDF to blob storage
        Returns the blob name/path
        """
        try:
            # Generate unique blob name
            blob_name = f"pdfs/{uuid.uuid4()}_{filename}"
            
            # Upload file
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )
            
            blob_client.upload_blob(
                file_content, 
                overwrite=True,
                metadata={"original_filename": filename}
            )
            
            logger.info(f"Uploaded PDF: {blob_name}")
            return blob_name
            
        except Exception as e:
            logger.error(f"Error uploading PDF: {e}")
            raise
    
    def download_pdf(self, blob_name: str) -> bytes:
        """Download PDF from blob storage"""
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )
            return blob_client.download_blob().readall()
        except Exception as e:
            logger.error(f"Error downloading PDF: {e}")
            raise
    
    def delete_pdf(self, blob_name: str) -> bool:
        """Delete PDF from blob storage"""
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )
            blob_client.delete_blob()
            logger.info(f"Deleted PDF: {blob_name}")
            return True
        except Exception as e:
            logger.error(f"Error deleting PDF: {e}")
            return False
    
    def get_blob_url(self, blob_name: str) -> str:
        """Get blob URL for direct access"""
        blob_client = self.blob_service_client.get_blob_client(
            container=self.container_name,
            blob=blob_name
        )
        return blob_client.url