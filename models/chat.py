from typing import List, Dict, Any, Optional
from schemas.chatbot import ChatMessage, ChatResponse, SourceDocument
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda
# Try different import locations based on LangChain version
try:
    from langchain.chains import create_history_aware_retriever, create_retrieval_chain
    from langchain.chains.combine_documents import create_stuff_documents_chain
except ImportError:
    try:
        from langchain_core.runnables import create_history_aware_retriever, create_retrieval_chain
        from langchain_core.chains import create_stuff_documents_chain # type: ignore
    except ImportError:
        # Fallback for older versions - we'll implement manually
        create_history_aware_retriever = None
        create_stuff_documents_chain = None
        create_retrieval_chain = None
import logging

logger = logging.getLogger(__name__)

class ChatManager:
    def __init__(self, llm_service):
        self.llm_service = llm_service
    
    def process_message_with_context(
        self,
        message: str,
        chat_history: List[ChatMessage],
        relevant_docs: List[Document]
    ) -> ChatResponse:
        """Process a message with pre-retrieved context documents."""
        try:
            llm = self.llm_service.get_llm()
            if not llm:
                raise ValueError("No LLM available for processing")
            
            # Convert chat history to LangChain format
            lc_chat_history = []
            for msg in chat_history:
                if msg.role == "user":
                    lc_chat_history.append(HumanMessage(content=msg.content))
                else:
                    lc_chat_history.append(AIMessage(content=msg.content))
            
            # Format context from relevant documents
            context = "\n\n".join([
                f"Document chunk (Page {doc.metadata.get('page', 'Unknown')}): {doc.page_content}"
                for doc in relevant_docs
            ])
            
            # Create QA prompt
            qa_prompt = ChatPromptTemplate.from_messages([
                ("system", """You are an advanced AI document assistant. Provide comprehensive, detailed answers
                based on the document context provided. Your responses should be informative and thorough.

                Important Guidelines:
                - Provide detailed, comprehensive answers using ALL relevant information from the context
                - Structure your response clearly with proper paragraphs and organization
                - Include specific details, dates, names, numbers, and facts from the document
                - When multiple pieces of information are relevant, connect them logically
                - Cite page numbers when mentioning specific information (e.g., "As mentioned on page 2...")
                - If the context contains lists, projects, or structured information, present it clearly
                - Provide context and explanations, not just brief answers
                - If information spans multiple sections, synthesize it into a coherent response
                - Only state you cannot find information if the context truly doesn't contain relevant details
                
                Document Context:
                {context}"""),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{input}"),
            ])
            
            # Create and invoke the chain
            chain = qa_prompt | llm | StrOutputParser()
            
            response = chain.invoke({
                "context": context,
                "input": message,
                "chat_history": lc_chat_history
            })
            
            return ChatResponse(message=response)
            
        except Exception as e:
            logger.error(f"Chat processing error: {e}")
            raise
    
    def process_message(
        self,
        message: str,
        chat_history: List[ChatMessage],
        vectorstore
    ) -> ChatResponse:
        try:
            llm = self.llm_service.get_llm()
            if not llm:
                raise ValueError("No LLM available for processing")
            
            # Convert chat history to LangChain format
            lc_chat_history = []
            for msg in chat_history:
                if msg.role == "user":
                    lc_chat_history.append(HumanMessage(content=msg.content))
                else:
                    lc_chat_history.append(AIMessage(content=msg.content))
            
            # Create retriever
            retriever = vectorstore.as_retriever(
                search_kwargs={"k": 5, "score_threshold": 0.5}
            )
            
            # Create the retrieval chain using the helper method
            retrieval_chain = self.create_retrieval_pipeline(llm, retriever)
            
            # Invoke the chain
            response = retrieval_chain.invoke({
                "input": message,
                "chat_history": lc_chat_history
            })
            
            # Return only the answer without sources
            return ChatResponse(
                message=response.get("answer", str(response))
            )

            
        except Exception as e:
            logger.error(f"Chat processing error: {e}")
            raise

    def generate_summary_from_docs(self, relevant_docs: List[Document]) -> str:
        """Generate a summary from provided documents."""
        try:
            llm = self.llm_service.get_llm()
            if not llm:
                raise ValueError("No LLM available for processing")
            
            if not relevant_docs:
                return "No relevant content found for summary generation."
            
            # Format context from documents
            context = "\n\n".join([
                f"Chunk {i+1} (Page {doc.metadata.get('page', 'Unknown')}): {doc.page_content}"
                for i, doc in enumerate(relevant_docs)
            ])
            
            # Create summary prompt
            summary_prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a document analysis expert specialized in creating comprehensive summaries. 
                Analyze the provided document chunks thoroughly and create a well-structured summary that captures 
                the essence and key details of the document.
                
                Your summary must include:
                
                1. DOCUMENT OVERVIEW: Start with a concise paragraph describing what this document is about,
                its purpose, intended audience, and general scope.
                
                2. MAIN TOPICS: List and briefly explain 3-7 major topics or themes covered in the document.
                Focus on substantive content rather than document sections.
                
                3. KEY POINTS: Summarize 5-10 key points, findings, arguments, or conclusions from the document.
                Be specific and include important details, facts, numbers, or recommendations.
                
                4. NOTABLE ELEMENTS: Mention any notable elements such as important visual aids, data,
                frameworks, or methodologies presented in the document.
                
                5. DOCUMENT STRUCTURE: Briefly describe how the document is organized and structured.
                
                Ensure your summary is coherent, well-structured, and reflects the document's actual content
                without adding external information. Use bullet points for clarity where appropriate."""),
                ("human", "Document chunks for analysis: {context}")
            ])
            
            # Create and invoke the chain
            chain = summary_prompt | llm | StrOutputParser()
            summary = chain.invoke({"context": context})
            
            return summary
            
        except Exception as e:
            logger.error(f"Summary generation error: {e}")
            return f"Error generating summary: {str(e)}"

    def create_retrieval_pipeline(self, llm, retriever):
        """Create advanced retrieval and QA pipeline with improved prompts."""
        
        # Check if we have the required functions available
        if all([create_history_aware_retriever, create_stuff_documents_chain, create_retrieval_chain]):
            return self._create_advanced_retrieval_pipeline(llm, retriever)
        else:
            # Fallback to simpler implementation
            return self._create_simple_retrieval_pipeline(llm, retriever)
    
    def _create_advanced_retrieval_pipeline(self, llm, retriever):
        """Create advanced pipeline with LangChain's built-in functions."""
        # Enhanced context-aware query reformulation
        contextualize_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert in document analysis and information retrieval.
            Given the conversation history and the user's latest question, reformulate 
            the question to be comprehensive, standalone, and optimized for semantic search.
            
            Focus on:
            1. Including key entities, concepts, and relationships from both the question 
               and relevant context from chat history
            2. Expanding abbreviations and technical terms
            3. Adding relevant context from previous questions and answers
            4. Maintaining the original intent and scope of the question
            
            Your reformulation should be precise, targeted, and include all necessary context 
            to improve retrieval quality. Generate a single, well-structured query."""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
        ])

        # Significantly improved QA system prompt
        qa_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an advanced AI document assistant. Provide comprehensive, detailed answers
            based on the document context provided. Your responses should be informative and thorough.

            Important Guidelines:
            - Provide detailed, comprehensive answers using ALL relevant information from the context
            - Structure your response clearly with proper paragraphs and organization
            - Include specific details, dates, names, numbers, and facts from the document
            - When multiple pieces of information are relevant, connect them logically
            - Cite page numbers when mentioning specific information (e.g., "As mentioned on page 2...")
            - If the context contains lists, projects, or structured information, present it clearly
            - Provide context and explanations, not just brief answers
            - If information spans multiple sections, synthesize it into a coherent response
            - Only state you cannot find information if the context truly doesn't contain relevant details
            
            Document Context:
            {context}"""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
        ])

        # Create the enhanced chain with proper components
        history_aware_retriever = create_history_aware_retriever(
            llm, retriever, contextualize_prompt
        )
        
        document_chain = create_stuff_documents_chain(llm, qa_prompt)
        retrieval_chain = create_retrieval_chain(history_aware_retriever, document_chain)
        
        return retrieval_chain
    
    def _create_simple_retrieval_pipeline(self, llm, retriever):
        """Fallback implementation using basic LangChain components."""
        from langchain_core.output_parsers import StrOutputParser
        from langchain_core.runnables import RunnableLambda
        
        # Simple QA prompt
        qa_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an advanced AI document assistant. Provide comprehensive, detailed answers
            based on the document context provided. Your responses should be informative and thorough.

            Important Guidelines:
            - Provide detailed, comprehensive answers using ALL relevant information from the context
            - Structure your response clearly with proper paragraphs and organization
            - Include specific details, dates, names, numbers, and facts from the document
            - When multiple pieces of information are relevant, connect them logically
            - Cite page numbers when mentioning specific information (e.g., "As mentioned on page 2...")
            - If the context contains lists, projects, or structured information, present it clearly
            - Provide context and explanations, not just brief answers
            - If information spans multiple sections, synthesize it into a coherent response
            
            Document Context:
            {context}"""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
        ])
        
        def retrieve_and_format(inputs):
            """Custom function to retrieve and format documents."""
            query = inputs["input"]
            chat_history = inputs.get("chat_history", [])
            
            # Simple retrieval without history awareness
            docs = retriever.get_relevant_documents(query)
            
            # Format context
            context = "\n\n".join([doc.page_content for doc in docs])
            
            return {
                "context": context,
                "input": query,
                "chat_history": chat_history,
                "documents": docs  # Store for source extraction
            }
        
        # Create simple chain
        chain = (
            RunnableLambda(retrieve_and_format)
            | qa_prompt
            | llm
            | StrOutputParser()
        )
        
        # Wrap to return proper format
        def format_response(inputs):
            result = chain.invoke(inputs)
            retrieved_docs = retriever.get_relevant_documents(inputs["input"])
            return {
                "answer": result,
                "context": retrieved_docs
            }
        
        return RunnableLambda(format_response)

    def get_relevant_documents(self, query: str, vectorstore, k: int = 5) -> List[Document]:
        """Helper method to get relevant documents directly from vectorstore."""
        try:
            retriever = vectorstore.as_retriever(
                search_kwargs={"k": k, "score_threshold": 0.5}
            )
            return retriever.get_relevant_documents(query)
        except Exception as e:
            logger.error(f"Error retrieving documents: {e}")
            return []

    def format_sources(self, documents: List[Document]) -> List[SourceDocument]:
        """Helper method to format documents as SourceDocument objects."""
        sources = []
        for doc in documents:
            sources.append(SourceDocument(
                content=doc.page_content,
                page=doc.metadata.get("page", 0),
                source=doc.metadata.get("source", "unknown"),
                score=doc.metadata.get("score", 0.0)
            ))
        return sources

    def generate_summary(self, llm, vectorstore) -> str:
        """Generate a comprehensive summary of the document."""
        try:
            # First, try to get all documents from the vectorstore
            # Try to get all documents directly
            llm = llm.get_llm() 
            all_docs = list(vectorstore.docstore._dict.values())
            logger.info(f"Retrieved {len(all_docs)} documents from vectorstore") 

            if len(all_docs) == 0:
                raise Exception("No documents found in vectorstore") 
        
            # Create summary prompt
            summary_prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a document analysis expert specialized in creating comprehensive summaries. 
                Analyze the provided document chunks thoroughly and create a well-structured summary that captures 
                the essence and key details of the document.
                
                Your summary must include:
                
                1. DOCUMENT OVERVIEW: Start with a concise paragraph describing what this document is about,
                its purpose, intended audience, and general scope.
                
                2. MAIN TOPICS: List and briefly explain 3-7 major topics or themes covered in the document.
                Focus on substantive content rather than document sections.
                
                3. KEY POINTS: Summarize 5-10 key points, findings, arguments, or conclusions from the document.
                Be specific and include important details, facts, numbers, or recommendations.
                
                4. NOTABLE ELEMENTS: Mention any notable elements such as important visual aids, data,
                frameworks, or methodologies presented in the document.
                
                5. DOCUMENT STRUCTURE: Briefly describe how the document is organized and structured.
                
                Ensure your summary is coherent, well-structured, and reflects the document's actual content
                without adding external information. Use bullet points for clarity where appropriate."""),
                ("human", "Document chunks for analysis: {context}")
            ])
            
            # Create and invoke the chain
            chain = summary_prompt | llm | StrOutputParser()

            retriever = vectorstore.as_retriever(search_type="similarity", search_kwargs={"k": 15})

            # Get relevant documents focusing on key sections
            key_queries = [
                "introduction overview summary executive", 
                "conclusion findings results key points",
                "methodology framework approach",
                "recommendations next steps future"
            ]
            
            docs = []
            for query in key_queries:
                docs.extend(retriever.get_relevant_documents(query))
            
            # Deduplicate documents
            unique_docs = []
            seen_content = set()
            for doc in docs:
                if doc.page_content not in seen_content:
                    seen_content.add(doc.page_content)
                    unique_docs.append(doc)
            
            # Format context with page numbers for better traceability
            context = "\n\n---\n\n".join([
                f"Chunk {i+1} (Page {doc.metadata.get('page', 'Unknown')}): {doc.page_content}" 
                for i, doc in enumerate(unique_docs[:15])  # Limit to 15 most relevant chunks
            ])
            
            summary = chain.invoke({"context": context})
            return summary
            
        except Exception as e:
            logger.error(f"Summary generation error: {e}")
            return f"Error generating summary: {str(e)}"

    def generate_key_insights(self, llm, vectorstore) -> Dict[str, Any]:
        """Generate key insights and analysis from the document."""
        try:
            retriever = vectorstore.as_retriever(
                search_kwargs={"k": 15, "score_threshold": 0.3}
                
            )
            
            # Get diverse content for analysis
            docs = retriever.get_relevant_documents(
                "important facts statistics conclusions recommendations analysis findings"
            )
            
            if not docs:
                return {"error": "No content available for analysis"}
            
            combined_content = "\n\n".join([doc.page_content for doc in docs[:10]])
            
            insights_prompt = ChatPromptTemplate.from_messages([
                ("system", """You are an expert document analyst. Analyze the provided content and extract:

                1. Key Facts & Statistics (if any)
                2. Main Conclusions or Findings
                3. Important Recommendations or Action Items
                4. Critical Insights or Observations
                5. Notable Patterns or Trends

                Present your analysis in a structured format. If certain categories don't apply, 
                indicate "Not applicable" or "Not found in the content."

                Document Content:
                {content}"""),
                ("human", "Analyze this document and provide key insights."),
            ])
            
            chain = insights_prompt | llm | StrOutputParser()
            analysis = chain.invoke({"content": combined_content})
            
            return {
                "insights": analysis,
                "source_pages": len(set(doc.metadata.get("page", 0) for doc in docs))
            }
            
        except Exception as e:
            logger.error(f"Insights generation error: {e}")
            return {"error": f"Error generating insights: {str(e)}"}

    def answer_specific_question(self, question: str, llm, vectorstore) -> str:
        """Answer a specific question about the document without chat history."""
        try:
            retriever = vectorstore.as_retriever(
                search_kwargs={"k": 5, "score_threshold": 0.5}
            )
            
            relevant_docs = retriever.get_relevant_documents(question)
            
            if not relevant_docs:
                return "I couldn't find relevant information to answer your question."
            
            context = "\n\n".join([doc.page_content for doc in relevant_docs])
            
            qa_prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a helpful assistant that answers questions based on document content.
                
                Guidelines:
                - Answer based ONLY on the provided context
                - Be specific and cite page numbers when available
                - If the context doesn't contain the answer, say so clearly
                - Provide detailed, helpful responses when possible
                
                Context:
                {context}"""),
                ("human", "{question}"),
            ])
            
            chain = qa_prompt | llm | StrOutputParser()
            answer = chain.invoke({"context": context, "question": question})
            
            return answer
            
        except Exception as e:
            logger.error(f"Question answering error: {e}")
            return f"Error processing question: {str(e)}"