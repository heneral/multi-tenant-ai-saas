"""
Vector database management with multi-tenant support
Supports FAISS, Pinecone, and Qdrant
"""
from typing import List, Dict, Optional, Tuple
import os
import pickle
import numpy as np
from abc import ABC, abstractmethod
from pathlib import Path
from loguru import logger

# Vector DB imports
import faiss

try:
    from pinecone import Pinecone, ServerlessSpec
    PINECONE_AVAILABLE = True
except ImportError:
    PINECONE_AVAILABLE = False

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams, PointStruct
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False

from config import settings
from embeddings import get_embeddings_generator


class VectorDBBase(ABC):
    """Abstract base class for vector databases"""
    
    @abstractmethod
    def create_collection(self, tenant_id: int, dimension: int):
        """Create a new collection for a tenant"""
        pass
    
    @abstractmethod
    def add_documents(
        self,
        tenant_id: int,
        embeddings: List[List[float]],
        texts: List[str],
        metadata: List[Dict]
    ):
        """Add documents to tenant's collection"""
        pass
    
    @abstractmethod
    def search(
        self,
        tenant_id: int,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[Dict]:
        """Search for similar documents in tenant's collection"""
        pass
    
    @abstractmethod
    def delete_collection(self, tenant_id: int):
        """Delete tenant's collection"""
        pass


class FAISSVectorDB(VectorDBBase):
    """FAISS-based vector database with local storage"""
    
    def __init__(self, base_dir: str = "./faiss_indexes"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(exist_ok=True)
        self.indexes = {}  # Cache loaded indexes
        logger.info("FAISS Vector DB initialized")
    
    def _get_index_path(self, tenant_id: int) -> Path:
        """Get file path for tenant's index"""
        return self.base_dir / f"tenant_{tenant_id}.index"
    
    def _get_metadata_path(self, tenant_id: int) -> Path:
        """Get file path for tenant's metadata"""
        return self.base_dir / f"tenant_{tenant_id}_metadata.pkl"
    
    def create_collection(self, tenant_id: int, dimension: int):
        """Create FAISS index for tenant"""
        # Create index with L2 distance
        index = faiss.IndexFlatL2(dimension)
        
        # Save index
        index_path = self._get_index_path(tenant_id)
        faiss.write_index(index, str(index_path))
        
        # Initialize empty metadata
        metadata = {"texts": [], "metadata": []}
        metadata_path = self._get_metadata_path(tenant_id)
        with open(metadata_path, 'wb') as f:
            pickle.dump(metadata, f)
        
        self.indexes[tenant_id] = {
            "index": index,
            "metadata": metadata
        }
        
        logger.info(f"Created FAISS collection for tenant {tenant_id}")
    
    def _load_index(self, tenant_id: int):
        """Load index and metadata for tenant"""
        if tenant_id in self.indexes:
            return
        
        index_path = self._get_index_path(tenant_id)
        metadata_path = self._get_metadata_path(tenant_id)
        
        if not index_path.exists():
            raise ValueError(f"No index found for tenant {tenant_id}")
        
        # Load index
        index = faiss.read_index(str(index_path))
        
        # Load metadata
        with open(metadata_path, 'rb') as f:
            metadata = pickle.load(f)
        
        self.indexes[tenant_id] = {
            "index": index,
            "metadata": metadata
        }
    
    def add_documents(
        self,
        tenant_id: int,
        embeddings: List[List[float]],
        texts: List[str],
        metadata: List[Dict]
    ):
        """Add documents to tenant's FAISS index"""
        self._load_index(tenant_id)
        
        # Convert embeddings to numpy array
        embeddings_array = np.array(embeddings, dtype=np.float32)
        
        # Add to index
        self.indexes[tenant_id]["index"].add(embeddings_array)
        
        # Update metadata
        self.indexes[tenant_id]["metadata"]["texts"].extend(texts)
        self.indexes[tenant_id]["metadata"]["metadata"].extend(metadata)
        
        # Save updated index and metadata
        index_path = self._get_index_path(tenant_id)
        faiss.write_index(self.indexes[tenant_id]["index"], str(index_path))
        
        metadata_path = self._get_metadata_path(tenant_id)
        with open(metadata_path, 'wb') as f:
            pickle.dump(self.indexes[tenant_id]["metadata"], f)
        
        logger.info(f"Added {len(embeddings)} documents to tenant {tenant_id}")
    
    def search(
        self,
        tenant_id: int,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[Dict]:
        """Search in tenant's FAISS index"""
        self._load_index(tenant_id)
        
        # Convert query to numpy array
        query_array = np.array([query_embedding], dtype=np.float32)
        
        # Search
        distances, indices = self.indexes[tenant_id]["index"].search(query_array, top_k)
        
        # Prepare results
        results = []
        texts = self.indexes[tenant_id]["metadata"]["texts"]
        metadata = self.indexes[tenant_id]["metadata"]["metadata"]
        
        for idx, distance in zip(indices[0], distances[0]):
            if idx < len(texts):
                results.append({
                    "text": texts[idx],
                    "metadata": metadata[idx],
                    "score": float(1 / (1 + distance))  # Convert distance to similarity
                })
        
        return results
    
    def delete_collection(self, tenant_id: int):
        """Delete tenant's FAISS index"""
        index_path = self._get_index_path(tenant_id)
        metadata_path = self._get_metadata_path(tenant_id)
        
        if index_path.exists():
            index_path.unlink()
        if metadata_path.exists():
            metadata_path.unlink()
        
        if tenant_id in self.indexes:
            del self.indexes[tenant_id]
        
        logger.info(f"Deleted collection for tenant {tenant_id}")


class PineconeVectorDB(VectorDBBase):
    """Pinecone-based vector database"""
    
    def __init__(self):
        if not PINECONE_AVAILABLE:
            raise ImportError("Pinecone is not installed")
        
        self.pc = Pinecone(api_key=settings.PINECONE_API_KEY)
        logger.info("Pinecone Vector DB initialized")
    
    def _get_index_name(self, tenant_id: int) -> str:
        """Get index name for tenant"""
        return f"tenant-{tenant_id}"
    
    def create_collection(self, tenant_id: int, dimension: int):
        """Create Pinecone index for tenant"""
        index_name = self._get_index_name(tenant_id)
        
        # Create index if it doesn't exist
        if index_name not in self.pc.list_indexes().names():
            self.pc.create_index(
                name=index_name,
                dimension=dimension,
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region=settings.PINECONE_ENVIRONMENT
                )
            )
            logger.info(f"Created Pinecone index for tenant {tenant_id}")
    
    def add_documents(
        self,
        tenant_id: int,
        embeddings: List[List[float]],
        texts: List[str],
        metadata: List[Dict]
    ):
        """Add documents to Pinecone index"""
        index_name = self._get_index_name(tenant_id)
        index = self.pc.Index(index_name)
        
        # Prepare vectors
        vectors = []
        for i, (embedding, text, meta) in enumerate(zip(embeddings, texts, metadata)):
            vectors.append({
                "id": f"doc_{i}_{hash(text)}",
                "values": embedding,
                "metadata": {"text": text, **meta}
            })
        
        # Upsert vectors
        index.upsert(vectors=vectors)
        logger.info(f"Added {len(embeddings)} documents to Pinecone tenant {tenant_id}")
    
    def search(
        self,
        tenant_id: int,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[Dict]:
        """Search in Pinecone index"""
        index_name = self._get_index_name(tenant_id)
        index = self.pc.Index(index_name)
        
        # Query
        results = index.query(
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True
        )
        
        # Format results
        formatted_results = []
        for match in results['matches']:
            formatted_results.append({
                "text": match['metadata'].get('text', ''),
                "metadata": match['metadata'],
                "score": match['score']
            })
        
        return formatted_results
    
    def delete_collection(self, tenant_id: int):
        """Delete Pinecone index"""
        index_name = self._get_index_name(tenant_id)
        if index_name in self.pc.list_indexes().names():
            self.pc.delete_index(index_name)
            logger.info(f"Deleted Pinecone index for tenant {tenant_id}")


class VectorDBManager:
    """Manager class to handle different vector DB implementations"""
    
    def __init__(self, db_type: str = None):
        """
        Initialize vector DB manager
        
        Args:
            db_type: Type of vector DB ('faiss', 'pinecone', 'qdrant')
        """
        self.db_type = db_type or settings.VECTOR_DB_TYPE
        
        if self.db_type == "faiss":
            self.db = FAISSVectorDB()
        elif self.db_type == "pinecone":
            if not PINECONE_AVAILABLE:
                raise ImportError("Pinecone is not installed")
            self.db = PineconeVectorDB()
        else:
            raise ValueError(f"Unsupported vector DB type: {self.db_type}")
        
        self.embeddings_gen = get_embeddings_generator(
            use_openai=bool(settings.OPENAI_API_KEY)
        )
        
        logger.info(f"Vector DB Manager initialized with {self.db_type}")
    
    def create_tenant_collection(self, tenant_id: int):
        """Create collection for a new tenant"""
        dimension = self.embeddings_gen.embedding_dim
        self.db.create_collection(tenant_id, dimension)
    
    def index_documents(
        self,
        tenant_id: int,
        texts: List[str],
        metadata: List[Dict]
    ):
        """Generate embeddings and index documents for tenant"""
        # Generate embeddings
        embeddings = self.embeddings_gen.generate_embeddings_batch(texts)
        
        # Add to vector DB
        self.db.add_documents(tenant_id, embeddings, texts, metadata)
    
    def search_documents(
        self,
        tenant_id: int,
        query: str,
        top_k: int = 5
    ) -> List[Dict]:
        """Search for relevant documents in tenant's collection"""
        # Generate query embedding
        query_embedding = self.embeddings_gen.generate_embedding(query)
        
        # Search in vector DB
        results = self.db.search(tenant_id, query_embedding, top_k)
        
        return results
    
    def delete_tenant_collection(self, tenant_id: int):
        """Delete tenant's collection"""
        self.db.delete_collection(tenant_id)


# Create singleton instance
vector_db_manager = VectorDBManager()
