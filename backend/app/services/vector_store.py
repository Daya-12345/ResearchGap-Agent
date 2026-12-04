"""
Vector Store service using FAISS for storing vector embeddings
and performing semantic similarity searches with metadata support.
"""

import json
import os
import uuid
from typing import TYPE_CHECKING, Any, Dict, List, Optional
import faiss
import numpy as np

if TYPE_CHECKING:
    from app.services.embedding_service import EmbeddingService


class VectorStoreService:
    """
    In-memory vector store backed by FAISS IndexFlatIP.
    Supports single/batch vector storage with JSON-serializable metadata,
    L2 normalization for cosine similarity, persistence, and semantic search.
    """

    def __init__(self, dimension: int = 384, normalize: bool = True):
        """
        Initialize VectorStoreService.

        Args:
            dimension: Length of vector embeddings (default: 384 for all-MiniLM-L6-v2).
            normalize: Whether to L2-normalize vectors for cosine similarity search.
        """
        if not isinstance(dimension, int) or dimension <= 0:
            raise ValueError("Dimension must be a positive integer.")

        self.dimension = dimension
        self.normalize = normalize
        self.index: faiss.Index = faiss.IndexFlatIP(dimension)
        self.metadata_store: List[Dict[str, Any]] = []

    def _prepare_vector(self, embedding: List[float]) -> np.ndarray:
        """
        Validate and format a single embedding vector into a 2D numpy float32 array.
        Applies L2 normalization if self.normalize is True.
        """
        if not isinstance(embedding, list):
            raise ValueError("Embedding vector must be a list of float values.")
        if len(embedding) != self.dimension:
            raise ValueError(
                f"Dimension mismatch: expected vector of length {self.dimension}, "
                f"got {len(embedding)}."
            )
        for idx, val in enumerate(embedding):
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                raise ValueError(f"Element at index {idx} of embedding vector is not numeric.")

        vec = np.array([embedding], dtype=np.float32)
        if self.normalize:
            faiss.normalize_L2(vec)
        return vec

    def _prepare_vectors(self, embeddings: List[List[float]]) -> np.ndarray:
        """
        Validate and format multiple embedding vectors into a 2D numpy float32 array.
        Applies L2 normalization if self.normalize is True.
        """
        if not isinstance(embeddings, list):
            raise ValueError("Embeddings must be a list of embedding vectors.")
        if len(embeddings) == 0:
            return np.empty((0, self.dimension), dtype=np.float32)

        for idx, emb in enumerate(embeddings):
            if not isinstance(emb, list):
                raise ValueError(f"Embedding at index {idx} must be a list.")
            if len(emb) != self.dimension:
                raise ValueError(
                    f"Dimension mismatch at index {idx}: expected vector of length {self.dimension}, "
                    f"got {len(emb)}."
                )
            for v_idx, val in enumerate(emb):
                if not isinstance(val, (int, float)) or isinstance(val, bool):
                    raise ValueError(
                        f"Element at index {v_idx} of embedding at index {idx} is not numeric."
                    )

        vecs = np.array(embeddings, dtype=np.float32)
        if self.normalize:
            faiss.normalize_L2(vecs)
        return vecs

    def add_vector(
        self,
        embedding: List[float],
        metadata: Optional[Dict[str, Any]] = None,
        doc_id: Optional[str] = None,
    ) -> str:
        """
        Add a single vector with associated metadata to the FAISS index.

        Args:
            embedding: Vector embedding list.
            metadata: Optional dictionary of metadata fields.
            doc_id: Optional unique identifier for document chunk (auto-generated if omitted).

        Returns:
            The doc_id assigned to this entry.
        """
        vec = self._prepare_vector(embedding)
        assigned_id = doc_id if doc_id is not None else str(uuid.uuid4())
        meta = dict(metadata) if metadata is not None else {}
        meta["doc_id"] = assigned_id

        self.index.add(vec)
        self.metadata_store.append(meta)
        return assigned_id

    def add_vectors(
        self,
        embeddings: List[List[float]],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        doc_ids: Optional[List[str]] = None,
    ) -> List[str]:
        """
        Add multiple vectors with associated metadatas to the FAISS index.

        Args:
            embeddings: List of embedding vectors.
            metadatas: Optional list of metadata dictionaries.
            doc_ids: Optional list of document identifiers.

        Returns:
            List of doc_ids assigned to the entries.
        """
        if not isinstance(embeddings, list):
            raise ValueError("Embeddings must be a list of vectors.")
        if len(embeddings) == 0:
            return []

        if metadatas is not None:
            if not isinstance(metadatas, list) or len(metadatas) != len(embeddings):
                raise ValueError("Metadatas list length must match embeddings length.")
        else:
            metadatas = [{} for _ in range(len(embeddings))]

        if doc_ids is not None:
            if not isinstance(doc_ids, list) or len(doc_ids) != len(embeddings):
                raise ValueError("Doc IDs list length must match embeddings length.")
            assigned_ids = doc_ids
        else:
            assigned_ids = [str(uuid.uuid4()) for _ in range(len(embeddings))]

        vecs = self._prepare_vectors(embeddings)
        self.index.add(vecs)

        for meta, doc_id in zip(metadatas, assigned_ids):
            meta_copy = dict(meta) if meta is not None else {}
            meta_copy["doc_id"] = doc_id
            self.metadata_store.append(meta_copy)

        return assigned_ids

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        score_threshold: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for the top_k nearest vectors given a query embedding.

        Args:
            query_embedding: Embedding vector list.
            top_k: Maximum number of search results to return.
            score_threshold: Optional similarity score threshold.

        Returns:
            List of result dictionaries containing 'doc_id', 'score', and 'metadata'.
        """
        if not isinstance(top_k, int) or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")

        if self.count() == 0:
            return []

        vec = self._prepare_vector(query_embedding)
        k = min(top_k, self.count())

        scores, indices = self.index.search(vec, k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            raw_score = float(score)
            if score_threshold is not None and raw_score < score_threshold:
                continue
            meta = self.metadata_store[idx]
            results.append(
                {
                    "doc_id": meta.get("doc_id"),
                    "score": raw_score,
                    "metadata": meta,
                }
            )
        return results

    def search_by_text(
        self,
        query_text: str,
        embedding_service: "EmbeddingService",
        top_k: int = 5,
        score_threshold: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search vector store by converting query text to an embedding via EmbeddingService.
        """
        if embedding_service is None:
            raise ValueError("EmbeddingService instance is required for search_by_text.")
        query_embedding = embedding_service.generate_embedding(query_text)
        return self.search(query_embedding, top_k=top_k, score_threshold=score_threshold)

    def count(self) -> int:
        """Return total number of indexed vectors."""
        return self.index.ntotal

    def clear(self) -> None:
        """Reset index and clear metadata store."""
        self.index.reset()
        self.metadata_store.clear()

    def save(self, dir_path: str) -> None:
        """
        Save FAISS index and metadata store to directory path.
        Metadata is stored strictly as JSON (index_metadata.json). Pickle is not used.
        """
        os.makedirs(dir_path, exist_ok=True)
        index_file = os.path.join(dir_path, "index.faiss")
        metadata_file = os.path.join(dir_path, "index_metadata.json")

        faiss.write_index(self.index, index_file)
        payload = {
            "dimension": self.dimension,
            "normalize": self.normalize,
            "metadata_store": self.metadata_store,
        }
        with open(metadata_file, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

    def load(self, dir_path: str) -> None:
        """
        Load FAISS index and metadata store from directory path.
        """
        index_file = os.path.join(dir_path, "index.faiss")
        metadata_file = os.path.join(dir_path, "index_metadata.json")

        if not os.path.exists(index_file) or not os.path.exists(metadata_file):
            raise FileNotFoundError(f"Vector store files not found in {dir_path}")

        loaded_index = faiss.read_index(index_file)
        with open(metadata_file, "r", encoding="utf-8") as f:
            payload = json.load(f)

        self.dimension = payload["dimension"]
        self.normalize = payload["normalize"]
        self.metadata_store = payload["metadata_store"]
        self.index = loaded_index
