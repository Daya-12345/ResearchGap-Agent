"""
Unit tests for VectorStoreService using FAISS.
"""

import json
import os
import pytest
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import VectorStoreService


@pytest.fixture(scope="module")
def embedding_service():
    """Module-scoped EmbeddingService fixture."""
    return EmbeddingService()


@pytest.fixture
def vector_store():
    """Fresh VectorStoreService fixture for each test."""
    return VectorStoreService(dimension=384)


class TestVectorStoreInitialization:
    def test_initialization_defaults(self, vector_store):
        assert vector_store is not None
        assert vector_store.dimension == 384
        assert vector_store.normalize is True
        assert vector_store.count() == 0

    def test_custom_dimension_initialization(self):
        vs = VectorStoreService(dimension=128, normalize=False)
        assert vs.dimension == 128
        assert vs.normalize is False
        assert vs.count() == 0

    def test_invalid_dimension_raises_error(self):
        with pytest.raises(ValueError):
            VectorStoreService(dimension=0)
        with pytest.raises(ValueError):
            VectorStoreService(dimension=-10)
        with pytest.raises(ValueError):
            VectorStoreService(dimension="384")  # type: ignore


class TestVectorAddition:
    def test_add_single_vector_auto_id(self, vector_store):
        emb = [0.1] * 384
        metadata = {"paper_id": "p1", "text": "Sample text"}
        doc_id = vector_store.add_vector(emb, metadata=metadata)

        assert doc_id is not None
        assert isinstance(doc_id, str)
        assert vector_store.count() == 1

    def test_add_single_vector_custom_id(self, vector_store):
        emb = [0.2] * 384
        custom_id = "doc-custom-123"
        doc_id = vector_store.add_vector(emb, metadata={"title": "Test"}, doc_id=custom_id)

        assert doc_id == custom_id
        assert vector_store.count() == 1

    def test_add_batch_vectors(self, vector_store):
        embeddings = [[0.1] * 384, [0.2] * 384, [0.3] * 384]
        metadatas = [{"chunk": 1}, {"chunk": 2}, {"chunk": 3}]
        doc_ids = ["c1", "c2", "c3"]

        ids = vector_store.add_vectors(embeddings, metadatas=metadatas, doc_ids=doc_ids)

        assert ids == doc_ids
        assert vector_store.count() == 3

    def test_add_batch_vectors_auto_ids(self, vector_store):
        embeddings = [[0.1] * 384, [0.2] * 384]
        ids = vector_store.add_vectors(embeddings)

        assert len(ids) == 2
        assert vector_store.count() == 2

    def test_dimension_mismatch_raises_error(self, vector_store):
        wrong_emb = [0.1] * 128
        with pytest.raises(ValueError):
            vector_store.add_vector(wrong_emb)

    def test_invalid_vector_element_raises_error(self, vector_store):
        invalid_emb = [0.1] * 383 + ["invalid_string"]  # type: ignore
        with pytest.raises(ValueError):
            vector_store.add_vector(invalid_emb)

    def test_invalid_vector_type_raises_error(self, vector_store):
        with pytest.raises(ValueError):
            vector_store.add_vector("not_a_list")  # type: ignore

    def test_mismatched_batch_metadata_length_raises_error(self, vector_store):
        embeddings = [[0.1] * 384, [0.2] * 384]
        metadatas = [{"chunk": 1}]
        with pytest.raises(ValueError):
            vector_store.add_vectors(embeddings, metadatas=metadatas)

    def test_mismatched_batch_doc_ids_length_raises_error(self, vector_store):
        embeddings = [[0.1] * 384, [0.2] * 384]
        doc_ids = ["id1"]
        with pytest.raises(ValueError):
            vector_store.add_vectors(embeddings, doc_ids=doc_ids)


class TestVectorSearch:
    def test_search_empty_index_returns_empty(self, vector_store):
        query = [0.1] * 384
        results = vector_store.search(query, top_k=5)
        assert results == []

    def test_search_exact_match(self, vector_store):
        emb1 = [0.1] * 384
        emb2 = [-0.1] * 384
        vector_store.add_vector(emb1, metadata={"name": "positive"}, doc_id="pos")
        vector_store.add_vector(emb2, metadata={"name": "negative"}, doc_id="neg")

        results = vector_store.search(emb1, top_k=2)
        assert len(results) == 2
        assert results[0]["doc_id"] == "pos"
        assert results[0]["score"] == pytest.approx(1.0, abs=1e-4)

    def test_search_top_k_limit(self, vector_store):
        embeddings = [[float(i)] * 384 for i in range(1, 10)]
        vector_store.add_vectors(embeddings)

        results = vector_store.search(embeddings[0], top_k=3)
        assert len(results) == 3

    def test_search_invalid_top_k_raises_error(self, vector_store):
        query = [0.1] * 384
        with pytest.raises(ValueError):
            vector_store.search(query, top_k=0)
        with pytest.raises(ValueError):
            vector_store.search(query, top_k=-5)

    def test_search_score_threshold_filtering(self, vector_store):
        emb1 = [0.5] * 384
        emb2 = [-0.5] * 384
        vector_store.add_vector(emb1, metadata={"tag": "high"}, doc_id="d1")
        vector_store.add_vector(emb2, metadata={"tag": "low"}, doc_id="d2")

        # Threshold 0.0 should exclude negative similarity vector emb2
        results = vector_store.search(emb1, top_k=5, score_threshold=0.0)
        assert len(results) == 1
        assert results[0]["doc_id"] == "d1"

    def test_unclamped_similarity_scores(self, vector_store):
        emb1 = [0.1] * 384
        vector_store.add_vector(emb1, doc_id="d1")
        results = vector_store.search(emb1, top_k=1)
        assert isinstance(results[0]["score"], float)
        assert results[0]["score"] == pytest.approx(1.0, abs=1e-4)


class TestEmbeddingServiceIntegration:
    def test_search_by_text_integration(self, vector_store, embedding_service):
        texts = [
            "Deep learning and convolutional neural networks for image processing.",
            "Quantum computing architectures and qubit coherence times.",
            "Natural language processing using transformer neural networks.",
        ]
        embeddings = embedding_service.generate_embeddings(texts)
        metadatas = [{"text": text, "index": i} for i, text in enumerate(texts)]
        doc_ids = [f"doc-{i}" for i in range(len(texts))]

        vector_store.add_vectors(embeddings, metadatas=metadatas, doc_ids=doc_ids)

        query = "computer vision CNN models"
        results = vector_store.search_by_text(query, embedding_service, top_k=1)

        assert len(results) == 1
        assert results[0]["doc_id"] == "doc-0"
        assert "Deep learning" in results[0]["metadata"]["text"]

    def test_search_by_text_missing_service_raises_error(self, vector_store):
        with pytest.raises(ValueError):
            vector_store.search_by_text("Query text", None)  # type: ignore


class TestPersistenceAndClear:
    def test_clear_resets_store(self, vector_store):
        vector_store.add_vector([0.1] * 384, metadata={"key": "val"})
        assert vector_store.count() == 1

        vector_store.clear()
        assert vector_store.count() == 0
        assert vector_store.metadata_store == []

    def test_save_and_load_json_metadata(self, vector_store, tmp_path):
        save_dir = str(tmp_path / "vector_index")
        emb1 = [0.1] * 384
        emb2 = [0.9] * 384

        vector_store.add_vector(emb1, metadata={"title": "Paper 1"}, doc_id="p1")
        vector_store.add_vector(emb2, metadata={"title": "Paper 2"}, doc_id="p2")

        vector_store.save(save_dir)

        # Ensure index.faiss and index_metadata.json exist
        assert os.path.exists(os.path.join(save_dir, "index.faiss"))
        assert os.path.exists(os.path.join(save_dir, "index_metadata.json"))

        # Verify JSON content is valid
        with open(os.path.join(save_dir, "index_metadata.json"), "r", encoding="utf-8") as f:
            data = json.load(f)
            assert data["dimension"] == 384
            assert data["normalize"] is True
            assert len(data["metadata_store"]) == 2

        # Load into new VectorStoreService instance
        new_vs = VectorStoreService()
        new_vs.load(save_dir)

        assert new_vs.count() == 2
        assert new_vs.dimension == 384
        assert new_vs.normalize is True

        results = new_vs.search(emb1, top_k=1)
        assert len(results) == 1
        assert results[0]["doc_id"] == "p1"
        assert results[0]["metadata"]["title"] == "Paper 1"

    def test_load_non_existent_directory_raises_error(self, vector_store):
        with pytest.raises(FileNotFoundError):
            vector_store.load("non_existent_path_12345")
