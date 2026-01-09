"""
Chat and LLM integration with RAG (Retrieval Augmented Generation)
"""
from typing import List, Dict, Optional
from openai import OpenAI
from anthropic import Anthropic
from loguru import logger

from config import settings
from vector_db import vector_db_manager


class ChatService:
    """Chat service with RAG capabilities"""
    
    def __init__(self, llm_provider: str = "openai"):
        """
        Initialize chat service
        
        Args:
            llm_provider: LLM provider to use ('openai' or 'anthropic')
        """
        self.llm_provider = llm_provider
        
        if llm_provider == "openai":
            api_key = settings.OPENAI_API_KEY
            if not api_key or api_key == "your-openai-api-key-here":
                logger.warning("OpenAI API key not configured. Using mock responses for development.")
                self.client = None
                self.mock_mode = True
            else:
                self.client = OpenAI(api_key=api_key)
                self.mock_mode = False
            self.model = settings.DEFAULT_LLM_MODEL
        elif llm_provider == "anthropic":
            api_key = settings.ANTHROPIC_API_KEY
            if not api_key or api_key == "your-anthropic-api-key-here":
                logger.warning("Anthropic API key not configured. Using mock responses for development.")
                self.client = None
                self.mock_mode = True
            else:
                self.client = Anthropic(api_key=api_key)
                self.mock_mode = False
            self.model = "claude-3-sonnet-20240229"
        else:
            raise ValueError(f"Unsupported LLM provider: {llm_provider}")
        
        logger.info(f"Chat service initialized with {llm_provider} (mock_mode: {getattr(self, 'mock_mode', False)})")
    
    def generate_response_openai(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None
    ) -> Dict:
        """
        Generate response using OpenAI
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
        
        Returns:
            Dictionary with response and metadata
        """
        # Check if in mock mode
        if getattr(self, 'mock_mode', False):
            return self._generate_mock_response(messages)
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or settings.TEMPERATURE,
                max_tokens=max_tokens or settings.MAX_TOKENS
            )
            
            return {
                "content": response.choices[0].message.content,
                "model": response.model,
                "tokens_used": response.usage.total_tokens,
                "finish_reason": response.choices[0].finish_reason
            }
        
        except Exception as e:
            logger.error(f"Error generating OpenAI response: {e}")
            raise
    
    def _generate_mock_response(self, messages: List[Dict[str, str]]) -> Dict:
        """
        Generate a mock response for development/testing when API key is not configured
        
        Args:
            messages: List of message dictionaries
        
        Returns:
            Mock response dictionary
        """
        # Get the last user message
        user_messages = [msg for msg in messages if msg["role"] == "user"]
        last_question = user_messages[-1]["content"] if user_messages else "Hello"
        
        # Generate a mock response based on the question
        mock_responses = {
            "hello": "Hello! I'm a helpful AI assistant. How can I help you today?",
            "hi": "Hi there! I'm here to assist you with any questions you might have.",
            "how are you": "I'm doing well, thank you for asking! I'm here and ready to help you.",
            "what can you do": "I can help you with a variety of tasks including answering questions, providing information, and assisting with document analysis when you upload files.",
            "help": "I'm here to help! You can ask me questions, and if you upload documents, I can help analyze them and answer questions about their content.",
        }
        
        # Check for keywords in the question
        question_lower = last_question.lower()
        response = None
        
        for keyword, mock_response in mock_responses.items():
            if keyword in question_lower:
                response = mock_response
                break
        
        # Default response if no keywords match
        if not response:
            response = f"I understand you're asking about: '{last_question}'. This is a demo response since the OpenAI API key is not configured. To get real AI responses, please set up your OPENAI_API_KEY in the .env file."
        
        return {
            "content": response,
            "model": "mock-gpt-4-turbo-preview",
            "tokens_used": len(response.split()) * 2,  # Rough estimate
            "finish_reason": "stop"
        }
    
    def generate_response_anthropic(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None
    ) -> Dict:
        """
        Generate response using Anthropic Claude
        
        Args:
            messages: List of message dictionaries
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
        
        Returns:
            Dictionary with response and metadata
        """
        # Check if in mock mode
        if getattr(self, 'mock_mode', False):
            return self._generate_mock_response(messages)
        
        try:
            # Extract system message if present
            system_message = None
            user_messages = []
            
            for msg in messages:
                if msg["role"] == "system":
                    system_message = msg["content"]
                else:
                    user_messages.append(msg)
            
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens or settings.MAX_TOKENS,
                temperature=temperature or settings.TEMPERATURE,
                system=system_message,
                messages=user_messages
            )
            
            return {
                "content": response.content[0].text,
                "model": response.model,
                "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
                "finish_reason": response.stop_reason
            }
        
        except Exception as e:
            logger.error(f"Error generating Anthropic response: {e}")
            raise
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None
    ) -> Dict:
        """
        Generate response using configured LLM provider
        
        Args:
            messages: List of message dictionaries
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
        
        Returns:
            Dictionary with response and metadata
        """
        if self.llm_provider == "openai":
            return self.generate_response_openai(messages, temperature, max_tokens)
        elif self.llm_provider == "anthropic":
            return self.generate_response_anthropic(messages, temperature, max_tokens)
    
    def chat_with_rag(
        self,
        tenant_id: int,
        user_question: str,
        chat_history: Optional[List[Dict[str, str]]] = None,
        top_k: int = 5
    ) -> Dict:
        """
        Chat with RAG - retrieve relevant documents and generate response
        
        Args:
            tenant_id: Tenant ID for data isolation
            user_question: User's question
            chat_history: Previous chat messages
            top_k: Number of documents to retrieve
        
        Returns:
            Dictionary with answer, sources, and metadata
        """
        logger.info(f"Processing RAG query for tenant {tenant_id}: {user_question}")
        
        # Retrieve relevant documents
        relevant_docs = vector_db_manager.search_documents(
            tenant_id=tenant_id,
            query=user_question,
            top_k=top_k
        )
        
        # Build context from retrieved documents
        context_parts = []
        sources = []
        
        for i, doc in enumerate(relevant_docs, 1):
            context_parts.append(f"Document {i}:\n{doc['text']}\n")
            sources.append({
                "index": i,
                "text": doc['text'][:200] + "...",  # First 200 chars
                "metadata": doc.get('metadata', {}),
                "score": doc.get('score', 0)
            })
        
        context = "\n".join(context_parts)
        
        # Build system prompt
        system_prompt = """You are a helpful AI assistant that answers questions based on provided context.
Use the context below to answer the user's question accurately and concisely.
If the context doesn't contain relevant information, say so honestly.
Always cite the document number when referencing information from the context.

Context:
{context}
"""
        
        # Build messages
        messages = [
            {"role": "system", "content": system_prompt.format(context=context)}
        ]
        
        # Add chat history if provided
        if chat_history:
            messages.extend(chat_history[-10:])  # Last 10 messages for context
        
        # Add current question
        messages.append({"role": "user", "content": user_question})
        
        # Generate response
        response = self.generate_response(messages)
        
        return {
            "answer": response["content"],
            "sources": sources,
            "model": response["model"],
            "tokens_used": response["tokens_used"],
            "retrieved_docs_count": len(relevant_docs)
        }
    
    def chat_without_rag(
        self,
        user_question: str,
        chat_history: Optional[List[Dict[str, str]]] = None,
        system_prompt: Optional[str] = None
    ) -> Dict:
        """
        Chat without RAG - direct conversation with LLM
        
        Args:
            user_question: User's question
            chat_history: Previous chat messages
            system_prompt: Custom system prompt
        
        Returns:
            Dictionary with answer and metadata
        """
        # Build messages
        messages = []
        
        # Add system prompt
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        else:
            messages.append({
                "role": "system",
                "content": "You are a helpful AI assistant."
            })
        
        # Add chat history
        if chat_history:
            messages.extend(chat_history[-10:])
        
        # Add current question
        messages.append({"role": "user", "content": user_question})
        
        # Generate response
        response = self.generate_response(messages)
        
        return {
            "answer": response["content"],
            "model": response["model"],
            "tokens_used": response["tokens_used"]
        }


# Create singleton instances
chat_service_openai = ChatService(llm_provider="openai")

# Try to create Anthropic service if API key is available
try:
    if settings.ANTHROPIC_API_KEY:
        chat_service_anthropic = ChatService(llm_provider="anthropic")
except Exception as e:
    logger.warning(f"Anthropic service not available: {e}")
    chat_service_anthropic = None


def get_chat_service(provider: str = "openai") -> ChatService:
    """
    Get chat service instance
    
    Args:
        provider: LLM provider ('openai' or 'anthropic')
    
    Returns:
        ChatService instance
    """
    if provider == "openai":
        return chat_service_openai
    elif provider == "anthropic":
        if chat_service_anthropic is None:
            raise ValueError("Anthropic service is not available")
        return chat_service_anthropic
    else:
        raise ValueError(f"Unsupported provider: {provider}")
