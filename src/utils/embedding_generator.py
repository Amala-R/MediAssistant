import numpy as np
from typing import List, Union
from sentence_transformers import SentenceTransformer

from src.config.config import Config

class EmbeddingGenerator:
    def __init__(self):
        self.config = Config()
        self.model_name = self.config.get('embedding')['model_name']
        self.batch_size = self.config.get('embedding')['batch_size']
        self.max_length = self.config.get('embedding')['max_length']
        
        # Load the embedding model
        self.model = SentenceTransformer(self.model_name)
        
    def generate_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for a single text"""
        if not text or not text.strip():
            # Return zero vector for empty text
            return np.zeros(self.model.get_sentence_embedding_dimension())
        
        # Truncate text if too long
        if len(text) > self.max_length:
            text = text[:self.max_length]
        
        # Generate embedding
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding
    
    def generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for multiple texts"""
        if not texts:
            return np.array([])
        
        # Filter and truncate texts
        processed_texts = []
        for text in texts:
            if text and text.strip():
                if len(text) > self.max_length:
                    text = text[:self.max_length]
                processed_texts.append(text)
            else:
                processed_texts.append("")  # Empty string for empty inputs
        
        # Generate embeddings in batches
        embeddings = self.model.encode(
            processed_texts,
            batch_size=self.batch_size,
            convert_to_numpy=True,
            show_progress_bar=False
        )
        
        return embeddings
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings produced by this model"""
        return self.model.get_sentence_embedding_dimension()
    
    def calculate_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Calculate cosine similarity between two embeddings"""
        # Normalize embeddings
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        # Calculate cosine similarity
        similarity = np.dot(embedding1, embedding2) / (norm1 * norm2)
        return float(similarity) 