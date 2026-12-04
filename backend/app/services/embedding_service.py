"""
Embedding service for generating vector representations of text
and calculating cosine similarity using Sentence Transformers.
"""

import math
from typing import List, Dict
from sentence_transformers import SentenceTransformer


class EmbeddingService:
    """
    Service for loading embedding models, generating vector embeddings
    for text strings, and calculating cosine similarities.
    """

    _model_cache: Dict[str, SentenceTransformer] = {}

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize EmbeddingService with specified model.
        Loads model efficiently using internal class caching.

        Args:
            model_name: Identifier of the SentenceTransformer model to load.
        """
        self.model_name = model_name
        if model_name not in EmbeddingService._model_cache:
            EmbeddingService._model_cache[model_name] = SentenceTransformer(model_name)
        self.model = EmbeddingService._model_cache[model_name]

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate a single vector embedding for an input string.

        Args:
            text: Single text string to embed.

        Returns:
            List of float values representing the embedding vector.

        Raises:
            ValueError: If input text is invalid or empty.
        """
        if not isinstance(text, str):
            raise ValueError("Input text must be a string.")
        if not text.strip():
            raise ValueError("Input text cannot be empty or whitespace-only.")

        embedding = self.model.encode(text, convert_to_numpy=True)
        return [float(x) for x in embedding.tolist()]

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate vector embeddings for a list of text strings in batch.

        Args:
            texts: List of text strings to embed.

        Returns:
            List of embedding vectors (each vector is a list of floats).

        Raises:
            ValueError: If input is not a list or contains invalid/empty entries.
        """
        if not isinstance(texts, list):
            raise ValueError("Input texts must be a list of strings.")
        if len(texts) == 0:
            return []

        for idx, item in enumerate(texts):
            if not isinstance(item, str):
                raise ValueError(f"Item at index {idx} is not a string.")
            if not item.strip():
                raise ValueError(f"Item at index {idx} cannot be empty or whitespace-only.")

        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return [[float(x) for x in emb] for emb in embeddings]

    def calculate_similarity(
        self,
        embedding1: List[float],
        embedding2: List[float],
    ) -> float:
        """
        Calculate the cosine similarity between two vector embeddings.

        Args:
            embedding1: First embedding vector.
            embedding2: Second embedding vector.

        Returns:
            Cosine similarity score as float (range approx -1.0 to 1.0).

        Raises:
            ValueError: If inputs are invalid, empty, contain non-numeric values,
                        or have mismatched dimensions.
        """
        if not isinstance(embedding1, list) or not isinstance(embedding2, list):
            raise ValueError("Embeddings must be lists of float values.")

        if len(embedding1) == 0 or len(embedding2) == 0:
            raise ValueError("Embeddings cannot be empty.")

        for idx, val in enumerate(embedding1):
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                raise ValueError(f"Element at index {idx} of embedding1 is not numeric.")

        for idx, val in enumerate(embedding2):
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                raise ValueError(f"Element at index {idx} of embedding2 is not numeric.")

        if len(embedding1) != len(embedding2):
            raise ValueError(
                f"Dimension mismatch: embedding1 has dimension {len(embedding1)}, "
                f"but embedding2 has dimension {len(embedding2)}."
            )

        dot_product = sum(x * y for x, y in zip(embedding1, embedding2))
        norm1 = math.sqrt(sum(x * x for x in embedding1))
        norm2 = math.sqrt(sum(y * y for y in embedding2))

        if norm1 == 0.0 or norm2 == 0.0:
            return 0.0

        similarity = dot_product / (norm1 * norm2)
        similarity = max(-1.0, min(1.0, float(similarity)))
        return similarity
