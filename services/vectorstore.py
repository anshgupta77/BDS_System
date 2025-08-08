from pinecone import Pinecone, ServerlessSpec
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import uuid
import logging
from langchain_core.documents import Document
from langchain.text_splitter import CharacterTextSplitter
from config import settings
from services.embeddings import EmbeddingsService

logger = logging.getLogger(__name__)

class PineconeVectorStore:
    def __init__(self, embeddings_service: EmbeddingsService):
        self.embeddings_service = embeddings_service
        
        # Auto-detect dimension from embeddings service
        self.dimension = self._get_embedding_dimension()
        logger.info(f"Detected embedding dimension: {self.dimension}")
        
        # Initialize Pinecone with new API
        self.pc = Pinecone(
            api_key=settings.PINECONE_API_KEY
        )
        
        self.index_name = settings.PINECONE_INDEX_NAME
        self._ensure_index_exists()
        self.index = self.pc.Index(self.index_name)
    
    def _get_embedding_dimension(self) -> int:
        """Auto-detect the dimension of embeddings"""
        try:
            # Generate a test embedding to get the dimension
            test_embedding = self.embeddings_service.get_embedding("test")
            return len(test_embedding)
        except Exception as e:
            logger.error(f"Error detecting embedding dimension: {e}")
            # Fallback to settings if detection fails
            return getattr(settings, 'EMBEDDING_DIMENSION', 768)
    
    def _ensure_index_exists(self):
        """Ensure Pinecone index exists, create if it doesn't"""
        try:
            existing_indexes = self.pc.list_indexes()
            
            if self.index_name not in existing_indexes.names():
                logger.info(f"Creating new Pinecone index with dimension {self.dimension}")
                self.pc.create_index(
                    name=self.index_name,
                    dimension=self.dimension,
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud='aws',
                        region='us-east-1'  # Change to your preferred region
                    )
                )
                logger.info(f"Created Pinecone index: {self.index_name}")
            else:
                # Check if existing index has correct dimension
                index_info = self.pc.describe_index(self.index_name)
                existing_dimension = index_info.dimension
                
                if existing_dimension != self.dimension:
                    logger.error(f"Dimension mismatch! Index has {existing_dimension}, embeddings have {self.dimension}")
                    raise ValueError(
                        f"Existing index '{self.index_name}' has dimension {existing_dimension}, "
                        f"but your embeddings have dimension {self.dimension}. "
                        f"Please either:\n"
                        f"1. Delete the existing index and recreate it, or\n"
                        f"2. Use a different index name, or\n"
                        f"3. Use an embedding model with {existing_dimension} dimensions"
                    )
                
                logger.info(f"Pinecone index already exists with correct dimension: {self.index_name}")
                
        except Exception as e:
            logger.error(f"Error ensuring Pinecone index exists: {e}")
            raise
    
    def add_documents(self, documents: List[Document], document_id: str) -> List[str]:
        """
        Add documents to Pinecone index
        Returns list of vector IDs
        """
        try:
            vectors_to_upsert = []
            vector_ids = []
            
            for i, doc in enumerate(documents):
                # Generate embedding for document text
                text = doc.page_content
                embedding = self.embeddings_service.get_embedding(text)
                
                # Verify embedding dimension
                if len(embedding) != self.dimension:
                    raise ValueError(f"Embedding dimension mismatch: expected {self.dimension}, got {len(embedding)}")
                
                # Create unique vector ID
                vector_id = f"{document_id}_{i}_{uuid.uuid4().hex[:8]}"
                vector_ids.append(vector_id)
                
                # Prepare metadata ensuring all required fields are present
                from datetime import datetime
                
                # Get existing metadata or set defaults for required fields
                existing_metadata = doc.metadata.copy() if doc.metadata else {}
                
                # Ensure required DocumentMetadata fields are present
                if "chunk_size" not in existing_metadata:
                    existing_metadata["chunk_size"] = len(text)
                if "processed_at" not in existing_metadata:
                    existing_metadata["processed_at"] = datetime.utcnow().isoformat()
                if "total_chunks" not in existing_metadata:
                    existing_metadata["total_chunks"] = len(documents)  # Will be set for all chunks
                
                # Add vector store specific metadata
                metadata = {
                    "document_id": document_id,
                    "page_content": text[:1000],  # Limit metadata size for Pinecone
                    "chunk_index": i,
                    **existing_metadata
                }
                
                vectors_to_upsert.append({
                    "id": vector_id,
                    "values": embedding,
                    "metadata": metadata
                })
            
            # Upsert vectors in batches
            batch_size = 100
            for i in range(0, len(vectors_to_upsert), batch_size):
                batch = vectors_to_upsert[i:i + batch_size]
                self.index.upsert(vectors=batch)
                logger.info(f"Upserted batch {i//batch_size + 1}")
            
            logger.info(f"Added {len(documents)} documents to Pinecone for document {document_id}")
            return vector_ids
            
        except Exception as e:
            logger.error(f"Error adding documents to Pinecone: {e}")
            raise
    
    def similarity_search(self, query: str, document_id: str, k: int = 5, score_threshold: float = 0.5) -> List[Document]:
        """
        Perform similarity search in Pinecone
        """
        try:
            # Get query embedding
            query_embedding = self.embeddings_service.get_embedding(query)
            
            # Verify embedding dimension
            if len(query_embedding) != self.dimension:
                raise ValueError(f"Query embedding dimension mismatch: expected {self.dimension}, got {len(query_embedding)}")
            
            # Search in Pinecone with document filter
            results = self.index.query(
                vector=query_embedding,
                top_k=k,
                include_metadata=True,
                filter={"document_id": {"$eq": document_id}}
            )
            
            # Convert to LangChain Documents
            documents = []
            for match in results['matches']:
                if match['score'] >= score_threshold:
                    doc = Document(
                        page_content=match['metadata'].get('page_content', ''),
                        metadata=match['metadata']
                    )
                    documents.append(doc)
            
            return documents
            
        except Exception as e:
            logger.error(f"Error performing similarity search: {e}")
            raise
    
    def delete_document(self, document_id: str) -> bool:
        """Delete all vectors for a document"""
        try:
            # Query to get all vector IDs for the document
            results = self.index.query(
                vector=[0] * self.dimension,  # Dummy vector
                top_k=10000,  # Large number to get all
                include_metadata=True,
                filter={"document_id": {"$eq": document_id}}
            )
            
            # Extract vector IDs
            vector_ids = [match['id'] for match in results['matches']]
            
            if vector_ids:
                # Delete vectors in batches
                batch_size = 1000
                for i in range(0, len(vector_ids), batch_size):
                    batch = vector_ids[i:i + batch_size]
                    self.index.delete(ids=batch)
                
                logger.info(f"Deleted {len(vector_ids)} vectors for document {document_id}")
                return True
            else:
                logger.info(f"No vectors found for document {document_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting document vectors: {e}")
            return False
from services.embeddings import EmbeddingsService

logger = logging.getLogger(__name__)

class PineconeVectorStore:
    def __init__(self, embeddings_service: EmbeddingsService):
        self.embeddings_service = embeddings_service
        self.dimension = settings.EMBEDDING_DIMENSION
        
        # Initialize Pinecone with new API
        self.pc = Pinecone(
            api_key=settings.PINECONE_API_KEY
        )
        
        self.index_name = settings.PINECONE_INDEX_NAME
        self._ensure_index_exists()
        self.index = self.pc.Index(self.index_name)
    
    def _ensure_index_exists(self):
        """Ensure Pinecone index exists, create if it doesn't"""
        try:
            existing_indexes = self.pc.list_indexes()
            if self.index_name not in existing_indexes.names():
                self.pc.create_index(
                    name=self.index_name,
                    dimension=self.dimension,
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud='aws',
                        region='us-east-1'  # Change to your preferred region
                    )
                )
                logger.info(f"Created Pinecone index: {self.index_name}")
            else:
                logger.info(f"Pinecone index already exists: {self.index_name}")
        except Exception as e:
            logger.error(f"Error ensuring Pinecone index exists: {e}")
            raise
    
    def add_documents(self, documents: List[Document], document_id: str) -> List[str]:
        """
        Add documents to Pinecone index
        Returns list of vector IDs
        """
        try:
            vectors_to_upsert = []
            vector_ids = []
            
            for i, doc in enumerate(documents):
                # Generate embedding for document text
                text = doc.page_content
                embedding = self.embeddings_service.get_embedding(text)  # Fixed: using get_embedding (singular)
                
                # Create unique vector ID
                vector_id = f"{document_id}_{i}_{uuid.uuid4().hex[:8]}"
                vector_ids.append(vector_id)
                
                # Prepare metadata
                metadata = {
                    "document_id": document_id,
                    "page_content": text[:1000],  # Limit metadata size
                    "chunk_index": i,
                    **doc.metadata
                }
                
                vectors_to_upsert.append({
                    "id": vector_id,
                    "values": embedding,
                    "metadata": metadata
                })
            
            # Upsert vectors in batches
            batch_size = 100
            for i in range(0, len(vectors_to_upsert), batch_size):
                batch = vectors_to_upsert[i:i + batch_size]
                self.index.upsert(vectors=batch)
                logger.info(f"Upserted batch {i//batch_size + 1}")
            
            logger.info(f"Added {len(documents)} documents to Pinecone for document {document_id}")
            return vector_ids
            
        except Exception as e:
            logger.error(f"Error adding documents to Pinecone: {e}")
            raise
    
    def similarity_search(self, query: str, document_id: str, k: int = 5, score_threshold: float = 0.5) -> List[Document]:
        """
        Perform similarity search in Pinecone
        """
        try:
            # Get query embedding
            query_embedding = self.embeddings_service.get_embedding(query)  # Fixed: using get_embedding (singular)
            
            # Search in Pinecone with document filter
            results = self.index.query(
                vector=query_embedding,
                top_k=k,
                include_metadata=True,
                filter={"document_id": {"$eq": document_id}}
            )
            
            # Convert to LangChain Documents
            documents = []
            for match in results['matches']:
                if match['score'] >= score_threshold:
                    doc = Document(
                        page_content=match['metadata'].get('page_content', ''),
                        metadata=match['metadata']
                    )
                    documents.append(doc)
            
            return documents
            
        except Exception as e:
            logger.error(f"Error performing similarity search: {e}")
            raise
    
    def delete_document(self, document_id: str) -> bool:
        """Delete all vectors for a document"""
        try:
            # Query to get all vector IDs for the document
            results = self.index.query(
                vector=[0] * self.dimension,  # Dummy vector
                top_k=10000,  # Large number to get all
                include_metadata=True,
                filter={"document_id": {"$eq": document_id}}
            )
            
            # Extract vector IDs
            vector_ids = [match['id'] for match in results['matches']]
            
            if vector_ids:
                # Delete vectors in batches
                batch_size = 1000
                for i in range(0, len(vector_ids), batch_size):
                    batch = vector_ids[i:i + batch_size]
                    self.index.delete(ids=batch)
                
                logger.info(f"Deleted {len(vector_ids)} vectors for document {document_id}")
                return True
            else:
                logger.info(f"No vectors found for document {document_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting document vectors: {e}")
            return False