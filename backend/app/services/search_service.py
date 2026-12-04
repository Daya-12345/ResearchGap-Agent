"""
Semantic Search Pipeline service connecting PDF extraction text,
text processing & chunking, sentence transformer embeddings, and FAISS vector storage.
"""

from pathlib import Path
from typing import List, Optional
from uuid import UUID

from app.schemas.search import SearchResultItem
from app.services.embedding_service import EmbeddingService
from app.services.pdf_extractor import PDFExtractorService
from app.services.text_processor import TextProcessor
from app.services.vector_store import VectorStoreService
from app.utils.timing import measure_time

# Default persistence directory: backend/data/vector_store
DEFAULT_VECTOR_STORE_DIR = (
    Path(__file__).resolve().parent.parent.parent / "data" / "vector_store"
)


class SearchPipelineService:
    """
    Orchestrates the semantic search pipeline:
    1. Text cleaning, normalization, and chunking (TextProcessor).
    2. Dense vector embedding generation (EmbeddingService).
    3. Indexing & retrieval with metadata (VectorStoreService / FAISS).
    """

    def __init__(
        self,
        embedding_service: Optional[EmbeddingService] = None,
        vector_store: Optional[VectorStoreService] = None,
        pdf_extractor: Optional[PDFExtractorService] = None,
        default_dir: Optional[str] = None,
    ):
        """
        Initialize SearchPipelineService with modular service instances.
        """
        self.embedding_service = (
            embedding_service if embedding_service is not None else EmbeddingService()
        )
        self.vector_store = (
            vector_store if vector_store is not None else VectorStoreService(dimension=384)
        )
        self.pdf_extractor = (
            pdf_extractor if pdf_extractor is not None else PDFExtractorService()
        )
        self.text_processor = TextProcessor()
        self.default_dir = (
            default_dir if default_dir is not None else str(DEFAULT_VECTOR_STORE_DIR)
        )

        # Attempt to load existing index from default directory if available
        if Path(self.default_dir).exists():
            try:
                self.vector_store.load(self.default_dir)
            except Exception:
                pass  # Start with empty index if loading fails or files absent

    def index_paper(
        self,
        paper_id: UUID,
        paper_title: str,
        text: str,
        project_id: UUID,
        auto_save: bool = True,
    ) -> List[str]:
        """
        Clean, normalize, chunk, embed, and index research paper text.

        Args:
            paper_id: Unique UUID of the paper.
            paper_title: Title of the research paper.
            text: Raw extracted text of the paper.
            project_id: Unique UUID of the associated project.
            auto_save: Whether to persist index state to disk after indexing.

        Returns:
            List of generated vector document IDs.
        """
        if not text or not text.strip():
            return []

        cleaned_text = self.text_processor.clean_text(text)
        
        def _record_chunking(ms: int):
            import logging
            logging.getLogger(__name__).info(f"Text processing/chunking took {ms}ms")

        with measure_time(_record_chunking):
            normalized_text = self.text_processor.normalize_text(cleaned_text)

            if not normalized_text:
                return []

            chunks = self.text_processor.chunk_text(
                normalized_text, chunk_size=1000, overlap=200
            )

        if not chunks:
            return []

        def _record_embedding(ms: int):
            import logging
            logging.getLogger(__name__).info(f"Embedding generation took {ms}ms")

        with measure_time(_record_embedding):
            embeddings = self.embedding_service.generate_embeddings(chunks)

        metadatas = [
            {
                "paper_id": str(paper_id),
                "project_id": str(project_id),
                "paper_title": paper_title,
                "chunk_index": idx,
                "text": chunk,
            }
            for idx, chunk in enumerate(chunks)
        ]

        def _record_indexing(ms: int):
            import logging
            logging.getLogger(__name__).info(f"FAISS indexing took {ms}ms")
            
        with measure_time(_record_indexing):
            doc_ids = self.vector_store.add_vectors(embeddings, metadatas=metadatas)

            if auto_save:
                try:
                    self.save_index()
                except Exception:
                    pass

        return doc_ids

    def search(
        self,
        query: str,
        project_id: Optional[UUID] = None,
        top_k: int = 5,
        score_threshold: Optional[float] = None,
    ) -> List[SearchResultItem]:
        """
        Search vector store for chunks semantically matching natural-language query.

        Args:
            query: Natural language query string.
            project_id: Optional project UUID filter.
            top_k: Number of search results to return.
            score_threshold: Minimum similarity score threshold.

        Returns:
            List of structured SearchResultItem objects.
        """
        if not query or not query.strip():
            raise ValueError("Query string cannot be empty or whitespace-only.")

        if not isinstance(top_k, int) or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")

        if self.vector_store.count() == 0:
            return []

        def _record_retrieval(ms: int):
            import logging
            logging.getLogger(__name__).info(f"Semantic retrieval took {ms}ms for query: {query}")
            
        with measure_time(_record_retrieval):
            query_embedding = self.embedding_service.generate_embedding(query.strip())

        # Candidate pool expansion when project_id filter is requested
        total_vectors = self.vector_store.count()
        if project_id is not None:
            candidate_k = min(total_vectors, max(top_k * 10, 50))
        else:
            candidate_k = min(total_vectors, top_k)

        raw_results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=candidate_k,
            score_threshold=score_threshold,
        )

        search_items: List[SearchResultItem] = []
        target_project_str = str(project_id) if project_id is not None else None

        for item in raw_results:
            meta = item.get("metadata", {})
            item_project_id = meta.get("project_id")

            if target_project_str is not None and item_project_id != target_project_str:
                continue

            try:
                item_paper_id = UUID(meta["paper_id"])
                item_proj_id = UUID(meta["project_id"])
            except (KeyError, ValueError, TypeError):
                continue

            search_item = SearchResultItem(
                doc_id=str(item.get("doc_id")),
                paper_id=item_paper_id,
                project_id=item_proj_id,
                paper_title=str(meta.get("paper_title", "Untitled")),
                chunk_index=int(meta.get("chunk_index", 0)),
                text=str(meta.get("text", "")),
                score=float(item.get("score", 0.0)),
                metadata=meta,
            )
            search_items.append(search_item)

            if len(search_items) >= top_k:
                break

        return search_items

    def save_index(self, dir_path: Optional[str] = None) -> None:
        """Save FAISS index and metadata store to directory."""
        target_dir = dir_path if dir_path is not None else self.default_dir
        self.vector_store.save(target_dir)

    def load_index(self, dir_path: Optional[str] = None) -> None:
        """Load FAISS index and metadata store from directory."""
        target_dir = dir_path if dir_path is not None else self.default_dir
        self.vector_store.load(target_dir)

    def clear_index(self) -> None:
        """Reset index state and clear metadata."""
        self.vector_store.clear()
