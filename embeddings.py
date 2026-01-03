"""
Embeddings generation for document chunks using OpenAI or local models
"""
from typing import List
import numpy as np
from openai import OpenAI
from sentence_transformers import SentenceTransformer
from loguru import logger

from config import settings


class EmbeddingsGenerator:
    """Generate embeddings for text using various models"""
    
    def __init__(self, model_type: str = "openai"):
        """
        Initialize embeddings generator
        
        Args:
            model_type: Type of model to use ('openai' or 'local')
        """
        self.model_type = model_type
        
        if model_type == "openai":
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
            self.model_name = settings.DEFAULT_EMBEDDING_MODEL
            self.embedding_dim = 1536  # OpenAI ada-002 dimension
        
        elif model_type == "local":
            # Use sentence-transformers for local embeddings
            self.model_name = "all-MiniLM-L6-v2"
            logger.info(f"Loading local embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            self.embedding_dim = 384  # MiniLM dimension
        
        else:
            raise ValueError(f"Unsupported model type: {model_type}")
        
        logger.info(f"Embeddings generator initialized with {model_type} model")
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Text to embed
        
        Returns:
            Embedding vector as list of floats
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")
        
        try:
            if self.model_type == "openai":
                response = self.client.embeddings.create(
                    model=self.model_name,
                    input=text
                )
                return response.data[0].embedding
            
            elif self.model_type == "local":
                embedding = self.model.encode(text, convert_to_numpy=True)
                return embedding.tolist()
        
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise
    
    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batch
        
        Args:
            texts: List of texts to embed
        
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        # Filter out empty texts
        valid_texts = [text for text in texts if text and text.strip()]
        
        if not valid_texts:
            return []
        
        try:
            if self.model_type == "openai":
                # OpenAI supports batch embeddings
                response = self.client.embeddings.create(
                    model=self.model_name,
                    input=valid_texts
                )
                embeddings = [item.embedding for item in response.data]
                return embeddings
            
            elif self.model_type == "local":
                # Sentence-transformers batch encoding
                embeddings = self.model.encode(
                    valid_texts,
                    convert_to_numpy=True,
                    show_progress_bar=len(valid_texts) > 10
                )
                return embeddings.tolist()
        
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            raise
    
    def compute_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Compute cosine similarity between two embeddings
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
        
        Returns:
            Similarity score between 0 and 1
        """
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        # Cosine similarity
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        return float(similarity)


# Create singleton instances
embeddings_generator_openai = EmbeddingsGenerator(model_type="openai")
embeddings_generator_local = EmbeddingsGenerator(model_type="local")


def get_embeddings_generator(use_openai: bool = True) -> EmbeddingsGenerator:
    """
    Get embeddings generator instance
    
    Args:
        use_openai: Whether to use OpenAI (True) or local model (False)
    
    Returns:
        EmbeddingsGenerator instance
    """
    if use_openai and settings.OPENAI_API_KEY:
        return embeddings_generator_openai
    else:
        return embeddings_generator_local
