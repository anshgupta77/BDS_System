import os
from typing import Optional, List
from langchain.vectorstores import FAISS
from langchain.text_splitter import CharacterTextSplitter
from langchain_core.documents import Document
from langchain.document_loaders import TextLoader

from services.embeddings import EmbeddingsService

class RetrieverManager:
    def __init__(
        self,
        embedding_model: Optional[EmbeddingsService] = None,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ):
        self.embedding_model = embedding_model 
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.vectorstore = None

    def load_documents(self, file_path: str) -> List[Document]:
        """Load and split documents from a file."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        loader = TextLoader(file_path)
        documents = loader.load()
        
        splitter = CharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )
        return splitter.split_documents(documents)

    def create_vectorstore(self, documents: List[Document]):
        """Embed and create vectorstore from documents."""
        self.vectorstore = FAISS.from_documents(documents, self.embedding_model)

    def save_vectorstore(self, path: str):
        """Save vectorstore to disk."""
        if not self.vectorstore:
            raise ValueError("Vectorstore has not been created yet.")
        self.vectorstore.save_local(path)

    def load_vectorstore(self, path: str):
        """Load vectorstore from disk."""
        self.vectorstore = FAISS.load_local(path, self.embedding_model)

    def get_retriever(self, k: int = 5, score_threshold: float = 0.5):
        """Return retriever with search settings."""
        if not self.vectorstore:
            raise ValueError("Vectorstore is not loaded or created.")
        return self.vectorstore.as_retriever(
            search_kwargs={"k": k, "score_threshold": score_threshold}
        )
