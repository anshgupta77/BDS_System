from typing import Dict, Any, List
from schemas.chatbot import DocumentAnalysis
import logging

logger = logging.getLogger(__name__)

class DocumentAnalyzer:
    def analyze_document_structure(self, vectorstore) -> DocumentAnalysis:
        try:
            # Get document chunks for analysis
            docs = vectorstore.similarity_search("", k=200)
            
            # Page distribution analysis
            page_counts = {}
            content_by_page = {}
            
            for doc in docs:
                page = doc.metadata.get('page', 0)
                page_counts[page] = page_counts.get(page, 0) + 1
                
                # Track content length by page
                if page not in content_by_page:
                    content_by_page[page] = 0
                content_by_page[page] += len(doc.page_content)
            
            # Calculate content density by page
            content_density = {
                page: length / page_counts.get(page, 1)
                for page, length in content_by_page.items()
            }
            
            # Calculate chunk length statistics
            chunk_lengths = [len(doc.page_content) for doc in docs]
            avg_length = sum(chunk_lengths) / len(chunk_lengths) if chunk_lengths else 0
            
            return DocumentAnalysis(
                page_distribution=page_counts,
                content_density=content_density,
                total_chunks=len(docs),
                avg_chunk_length=avg_length,
                max_chunk_length=max(chunk_lengths) if chunk_lengths else 0,
                min_chunk_length=min(chunk_lengths) if chunk_lengths else 0
            )
        except Exception as e:
            logger.error(f"Document analysis error: {e}")
            raise