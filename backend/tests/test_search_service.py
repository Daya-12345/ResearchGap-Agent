"""
Unit tests for SearchPipelineService.
"""

from uuid import uuid4
import pytest

from app.services.embedding_service import EmbeddingService
from app.services.search_service import SearchPipelineService
from app.services.vector_store import VectorStoreService


@pytest.fixture(scope="module")
def shared_embedding_service():
    """Module-scoped embedding service to avoid reloading transformer model."""
    return EmbeddingService()


@pytest.fixture
def search_service(shared_embedding_service, tmp_path):
    """Fresh SearchPipelineService with temporary vector store path."""
    vs = VectorStoreService(dimension=384)
    temp_dir = str(tmp_path / "vector_store")
    return SearchPipelineService(
        embedding_service=shared_embedding_service,
        vector_store=vs,
        default_dir=temp_dir,
    )


class TestSearchPipelineIndexing:
    def test_index_paper_success(self, search_service):
        paper_id = uuid4()
        project_id = uuid4()
        text = (
            "Machine learning algorithms can analyze vast literature datasets. "
            "Natural language processing provides vector representations for semantic search."
        )

        doc_ids = search_service.index_paper(
            paper_id=paper_id,
            paper_title="AI Research Paper",
            text=text,
            project_id=project_id,
        )

        assert len(doc_ids) > 0
        assert search_service.vector_store.count() > 0

    def test_index_paper_empty_text_handled_gracefully(self, search_service):
        doc_ids = search_service.index_paper(
            paper_id=uuid4(),
            paper_title="Empty Paper",
            text="   \n  ",
            project_id=uuid4(),
        )
        assert doc_ids == []
        assert search_service.vector_store.count() == 0


class TestSearchPipelineExecution:
    def test_search_relevant_chunks(self, search_service):
        proj_id = uuid4()
        p1_id = uuid4()
        p2_id = uuid4()

        text1 = "Deep neural networks excel at image classification and object recognition."
        text2 = "Baking chocolate chip cookies requires flour, sugar, butter, and oven heating."

        search_service.index_paper(p1_id, "Vision Paper", text1, proj_id)
        search_service.index_paper(p2_id, "Baking Paper", text2, proj_id)

        results = search_service.search("computer vision neural networks", project_id=proj_id, top_k=1)

        assert len(results) == 1
        assert results[0].paper_id == p1_id
        assert results[0].paper_title == "Vision Paper"
        assert "neural networks" in results[0].text

    def test_project_id_filtering_isolation(self, search_service):
        proj_a = uuid4()
        proj_b = uuid4()

        search_service.index_paper(uuid4(), "Paper A", "Transformer models in NLP.", proj_a)
        search_service.index_paper(uuid4(), "Paper B", "Transformer models in NLP.", proj_b)

        results_a = search_service.search("Transformer models", project_id=proj_a, top_k=5)
        results_b = search_service.search("Transformer models", project_id=proj_b, top_k=5)

        assert all(r.project_id == proj_a for r in results_a)
        assert all(r.project_id == proj_b for r in results_b)

    def test_expanded_candidate_pool_for_project_filtering(self, search_service):
        target_proj = uuid4()
        other_proj = uuid4()

        # Add 15 papers to other_proj that match query well
        for i in range(15):
            search_service.index_paper(
                uuid4(),
                f"Other Paper {i}",
                "Quantum computing architectures and qubit coherence.",
                other_proj,
            )

        # Add 3 papers to target_proj
        for i in range(3):
            search_service.index_paper(
                uuid4(),
                f"Target Paper {i}",
                "Quantum computing architectures and qubit coherence.",
                target_proj,
            )

        # Ensure search retrieves top_k=3 target_proj results even when other_proj dominates initial score list
        results = search_service.search("Quantum computing qubit", project_id=target_proj, top_k=3)
        assert len(results) == 3
        assert all(r.project_id == target_proj for r in results)

    def test_invalid_query_raises_error(self, search_service):
        with pytest.raises(ValueError):
            search_service.search("")
        with pytest.raises(ValueError):
            search_service.search("   ")

    def test_invalid_top_k_raises_error(self, search_service):
        with pytest.raises(ValueError):
            search_service.search("valid query", top_k=0)
        with pytest.raises(ValueError):
            search_service.search("valid query", top_k=-1)

    def test_search_empty_store_returns_empty(self, search_service):
        results = search_service.search("quantum mechanics", top_k=5)
        assert results == []


class TestSearchPipelinePersistence:
    def test_save_and_load_pipeline(self, search_service, tmp_path):
        save_dir = str(tmp_path / "saved_store")
        p_id = uuid4()
        proj_id = uuid4()

        search_service.index_paper(
            paper_id=p_id,
            paper_title="Persisted Paper",
            text="Reinforcement learning from human feedback.",
            project_id=proj_id,
            auto_save=False,
        )

        search_service.save_index(save_dir)

        # Create new service instance loading from save_dir
        new_vs = VectorStoreService(dimension=384)
        new_service = SearchPipelineService(
            embedding_service=search_service.embedding_service,
            vector_store=new_vs,
            default_dir=save_dir,
        )

        results = new_service.search("reinforcement learning", project_id=proj_id, top_k=1)
        assert len(results) == 1
        assert results[0].paper_id == p_id
        assert results[0].paper_title == "Persisted Paper"
