"""
Unit tests for EmbeddingService.
"""

import pytest
from app.services.embedding_service import EmbeddingService


@pytest.fixture(scope="module")
def service():
    """Module-scoped fixture to avoid repeated model loading across tests."""
    return EmbeddingService()


class TestEmbeddingServiceInitialization:
    def test_initialization_success(self, service):
        assert service is not None
        assert isinstance(service, EmbeddingService)

    def test_model_available(self, service):
        assert service.model is not None


class TestSingleEmbedding:
    def test_generate_embedding_valid_text(self, service):
        text = "Machine learning is used for research."
        embedding = service.generate_embedding(text)
        assert embedding is not None

    def test_result_is_python_list(self, service):
        text = "Natural language processing."
        embedding = service.generate_embedding(text)
        assert isinstance(embedding, list)

    def test_result_is_not_empty(self, service):
        text = "Computer vision models."
        embedding = service.generate_embedding(text)
        assert len(embedding) > 0

    def test_values_are_float(self, service):
        text = "Artificial intelligence in medicine."
        embedding = service.generate_embedding(text)
        assert all(isinstance(x, float) for x in embedding)

    def test_dimension_consistency(self, service):
        text1 = "First text sample"
        text2 = "Second text sample with a completely different length and sentence structure"
        emb1 = service.generate_embedding(text1)
        emb2 = service.generate_embedding(text2)
        assert len(emb1) == 384
        assert len(emb2) == 384
        assert len(emb1) == len(emb2)

    def test_invalid_text_raises_error(self, service):
        with pytest.raises(ValueError):
            service.generate_embedding("")
        with pytest.raises(ValueError):
            service.generate_embedding("   ")
        with pytest.raises(ValueError):
            service.generate_embedding(None)  # type: ignore


class TestBatchEmbeddings:
    def test_generate_embeddings_multiple_texts(self, service):
        texts = [
            "Deep learning research",
            "Natural language processing",
            "Computer vision models",
        ]
        embeddings = service.generate_embeddings(texts)
        assert len(embeddings) == 3

    def test_number_of_output_equals_input(self, service):
        texts = ["Text 1", "Text 2", "Text 3", "Text 4"]
        embeddings = service.generate_embeddings(texts)
        assert len(embeddings) == len(texts)

    def test_every_embedding_is_list(self, service):
        texts = ["Query sentence", "Document sentence"]
        embeddings = service.generate_embeddings(texts)
        assert all(isinstance(emb, list) for emb in embeddings)

    def test_input_order_preserved(self, service):
        texts = ["Alpha text", "Beta text", "Gamma text"]
        embeddings = service.generate_embeddings(texts)
        for i, text in enumerate(texts):
            single_emb = service.generate_embedding(text)
            assert service.calculate_similarity(embeddings[i], single_emb) == pytest.approx(1.0, abs=1e-4)

    def test_empty_list_handling(self, service):
        result = service.generate_embeddings([])
        assert result == []

    def test_invalid_list_contents_raises_error(self, service):
        with pytest.raises(ValueError):
            service.generate_embeddings(["Valid text", ""])
        with pytest.raises(ValueError):
            service.generate_embeddings(["Valid text", None])  # type: ignore
        with pytest.raises(ValueError):
            service.generate_embeddings("not a list")  # type: ignore


class TestSimilarity:
    def test_self_similarity(self, service):
        text = "Cosine similarity test."
        emb = service.generate_embedding(text)
        sim = service.calculate_similarity(emb, emb)
        assert sim == pytest.approx(1.0, abs=1e-4)

    def test_relative_similarity(self, service):
        emb_base = service.generate_embedding("Machine learning algorithms and neural networks")
        emb_similar = service.generate_embedding("Deep learning models and artificial intelligence")
        emb_unrelated = service.generate_embedding("Baking chocolate chip cookies in an oven")

        sim_similar = service.calculate_similarity(emb_base, emb_similar)
        sim_unrelated = service.calculate_similarity(emb_base, emb_unrelated)

        assert sim_similar > sim_unrelated

    def test_similarity_returns_float(self, service):
        emb1 = service.generate_embedding("Text one")
        emb2 = service.generate_embedding("Text two")
        sim = service.calculate_similarity(emb1, emb2)
        assert isinstance(sim, float)

    def test_dimension_mismatch_raises_error(self, service):
        emb1 = [0.1, 0.2, 0.3]
        emb2 = [0.1, 0.2]
        with pytest.raises(ValueError):
            service.calculate_similarity(emb1, emb2)

    def test_empty_embeddings_handled_safely(self, service):
        with pytest.raises(ValueError):
            service.calculate_similarity([], [0.1, 0.2])
        with pytest.raises(ValueError):
            service.calculate_similarity([0.1, 0.2], [])

    def test_invalid_embedding_input_handled_safely(self, service):
        with pytest.raises(ValueError):
            service.calculate_similarity("not a list", [0.1, 0.2])  # type: ignore
        with pytest.raises(ValueError):
            service.calculate_similarity([0.1, "invalid_val"], [0.1, 0.2])  # type: ignore
        with pytest.raises(ValueError):
            service.calculate_similarity([True, False], [0.1, 0.2])  # type: ignore
