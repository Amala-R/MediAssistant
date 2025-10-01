import faiss
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional

from src.config.config import Config

class VectorStore:
    def __init__(self):
        self.config = Config()
        self.index_path = Path(self.config.get('vector_store')['faiss_index_path'])
        self.embedding_dim = self.config.get('vector_store')['embedding_dimension']
        self.similarity_threshold = self.config.get('vector_store')['similarity_threshold']
        
        # Ensure directory exists
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize FAISS index
        self.index = self._load_or_create_index()
        self.doc_id_mapping = {}  # Maps FAISS index positions to document IDs
        
    def _load_or_create_index(self) -> faiss.Index:
        """Load existing FAISS index or create a new one"""
        if self.index_path.exists():
            try:
                index = faiss.read_index(str(self.index_path))
                # Load document ID mapping if it exists
                mapping_path = self.index_path.with_suffix('.mapping.npy')
                if mapping_path.exists():
                    mapping_data = np.load(str(mapping_path), allow_pickle=True).item()
                    self.doc_id_mapping = mapping_data
                return index
            except Exception as e:
                print(f"Error loading FAISS index: {e}. Creating new index.")
        
        # Create new index using Inner Product (for cosine similarity with normalized vectors)
        index = faiss.IndexFlatIP(self.embedding_dim)
        return index
    
    def add_document(self, doc_id: str, embedding: np.ndarray):
        """Add a document embedding to the vector store"""
        if embedding.shape[0] != self.embedding_dim:
            raise ValueError(f"Embedding dimension mismatch. Expected {self.embedding_dim}, got {embedding.shape[0]}")
        
        # Normalize embedding for cosine similarity
        embedding = embedding / np.linalg.norm(embedding)
        
        # Add to FAISS index
        embedding = embedding.reshape(1, -1).astype(np.float32)
        self.index.add(embedding)
        
        # Update document ID mapping
        index_position = self.index.ntotal - 1
        self.doc_id_mapping[index_position] = doc_id
        
        # Save the updated index and mapping
        self._save_index()
    
    def add_documents(self, doc_ids: List[str], embeddings: np.ndarray):
        """Add multiple document embeddings to the vector store"""
        if len(doc_ids) != embeddings.shape[0]:
            raise ValueError("Number of document IDs must match number of embeddings")
        
        if embeddings.shape[1] != self.embedding_dim:
            raise ValueError(f"Embedding dimension mismatch. Expected {self.embedding_dim}, got {embeddings.shape[1]}")
        
        # Normalize embeddings for cosine similarity
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        embeddings = embeddings / norms
        
        # Add to FAISS index
        embeddings = embeddings.astype(np.float32)
        start_position = self.index.ntotal
        self.index.add(embeddings)
        
        # Update document ID mapping
        for i, doc_id in enumerate(doc_ids):
            self.doc_id_mapping[start_position + i] = doc_id
        
        # Save the updated index and mapping
        self._save_index()
    
    def search(
        self, 
        query_vector: np.ndarray, 
        top_k: int = 5, 
        threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents"""
        if self.index.ntotal == 0:
            return []
        
        if query_vector.shape[0] != self.embedding_dim:
            raise ValueError(f"Query vector dimension mismatch. Expected {self.embedding_dim}, got {query_vector.shape[0]}")
        
        # Normalize query vector for cosine similarity
        query_vector = query_vector / np.linalg.norm(query_vector)
        query_vector = query_vector.reshape(1, -1).astype(np.float32)
        
        # Search FAISS index
        scores, indices = self.index.search(query_vector, min(top_k, self.index.ntotal))
        
        # Process results
        results = []
        threshold = threshold or self.similarity_threshold
        
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:  # FAISS returns -1 for invalid results
                continue
                
            # Convert inner product back to cosine similarity (they're the same for normalized vectors)
            similarity_score = float(score)
            
            if similarity_score >= threshold:
                doc_id = self.doc_id_mapping.get(idx)
                if doc_id:
                    results.append({
                        'doc_id': doc_id,
                        'score': similarity_score,
                        'index_position': int(idx)
                    })
        
        return results
    
    def get_index_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store"""
        return {
            'total_documents': self.index.ntotal,
            'embedding_dimension': self.embedding_dim,
            'index_type': type(self.index).__name__,
            'similarity_threshold': self.similarity_threshold
        }
    
    def remove_document(self, doc_id: str) -> bool:
        """Remove a document from the vector store (not directly supported by FAISS)"""
        # FAISS doesn't support direct removal, so we'd need to rebuild the index
        # For now, we'll mark it as removed in the mapping
        positions_to_remove = [pos for pos, id_ in self.doc_id_mapping.items() if id_ == doc_id]
        
        for pos in positions_to_remove:
            del self.doc_id_mapping[pos]
        
        self._save_mapping()
        return len(positions_to_remove) > 0
    
    def build_index(self, documents: List[Dict[str, Any]]):
        """Build FAISS index from documents"""
        if not documents:
            return
        
        from src.utils.embedding_generator import EmbeddingGenerator
        embedding_generator = EmbeddingGenerator()
        
        doc_ids = []
        texts = []
        
        for doc in documents:
            doc_ids.append(doc['id'])
            text = f"{doc.get('title', '')} {doc.get('content', '')}"
            texts.append(text)
        
        embeddings = embedding_generator.generate_embeddings(texts)
        self.add_documents(doc_ids, embeddings)
        
    def _save_index(self):
        """Save the FAISS index and document mapping to disk"""
        try:
            # Save FAISS index
            faiss.write_index(self.index, str(self.index_path))
            
            # Save document ID mapping
            self._save_mapping()
            
        except Exception as e:
            print(f"Error saving FAISS index: {e}")
    
    def _save_mapping(self):
        """Save the document ID mapping to disk"""
        try:
            mapping_path = self.index_path.with_suffix('.mapping.npy')
            np.save(str(mapping_path), self.doc_id_mapping)
        except Exception as e:
            print(f"Error saving document mapping: {e}")
    
    def clear(self):
        """Clear all documents from the vector store"""
        self.index = faiss.IndexFlatIP(self.embedding_dim)
        self.doc_id_mapping = {}
        self._save_index() 