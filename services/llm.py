from langchain_groq import ChatGroq
from langchain_community.chat_models import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.chains import create_retrieval_chain, create_history_aware_retriever
from typing import Optional, Any, List, Dict
from config import settings
from schemas.chatbot import ChatMessage
import logging

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        self.primary_llm = None
        self.backup_llm = None
        self.initialize_llms()
    
    def initialize_llms(self):
        try:
            if settings.GROQ_API_KEY:
                self.primary_llm = ChatGroq(
                    api_key=settings.GROQ_API_KEY,
                    model=settings.DEFAULT_LLM,
                    temperature=settings.DEFAULT_TEMPERATURE,
                    max_tokens=2048
                )
                logger.info("Primary LLM initialized successfully")
        except Exception as e:
            logger.error(f"Primary LLM initialization error: {e}")
        
        try:
            if settings.OPENAI_API_KEY:
                self.backup_llm = ChatOpenAI(
                    api_key=settings.OPENAI_API_KEY,
                    model="gpt-3.5-turbo",
                    temperature=settings.DEFAULT_TEMPERATURE,
                    max_tokens=2048
                )
                logger.info("Backup LLM initialized successfully")
        except Exception as e:
            logger.error(f"Backup LLM initialization error: {e}")
    
    def get_llm(self, temperature: float = 0.01) -> Optional[Any]:
        temperature = temperature or settings.DEFAULT_TEMPERATURE
        if self.primary_llm:
            return self.primary_llm
        return self.backup_llm 