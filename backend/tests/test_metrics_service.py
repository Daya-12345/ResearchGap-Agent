import uuid
import pytest
from app.schemas.research_gap import EvidenceItem
from app.services.metrics_service import calculate_grounding_metrics

def test_evidence_coverage_calculation():
    # 2 valid evidence items
    ev1 = EvidenceItem(paper_id=uuid.uuid4(), paper_title="T1", evidence_type="LIMITATION", text_snippet="S1")
    ev2 = EvidenceItem(paper_id=uuid.uuid4(), paper_title="T2", evidence_type="LIMITATION", text_snippet="S2")
    metrics = calculate_grounding_metrics([ev1, ev2], [ev1, ev2], [], 2, None)
    assert metrics["evidence_coverage"] == 1.0
    
    # 1 valid evidence item
    metrics_half = calculate_grounding_metrics([ev1], [ev1], [], 2, None)
    assert metrics_half["evidence_coverage"] == 0.5

def test_citation_support_calculation():
    ev1 = EvidenceItem(paper_id=uuid.uuid4(), paper_title="T1", evidence_type="LIMITATION", text_snippet="S1")
    ev2 = EvidenceItem(paper_id=uuid.uuid4(), paper_title="T2", evidence_type="LIMITATION", text_snippet="S2")
    
    # 2 raw, 1 validated = 0.5
    metrics = calculate_grounding_metrics([ev1, ev2], [ev1], [], 2, None)
    assert metrics["citation_support"] == 0.5
    
    # 2 raw, 0 validated = 0.0
    metrics_zero = calculate_grounding_metrics([ev1, ev2], [], [], 2, None)
    assert metrics_zero["citation_support"] == 0.0

def test_retrieval_relevance_calculation():
    p_id = uuid.uuid4()
    ev1 = EvidenceItem(paper_id=p_id, paper_title="T1", evidence_type="LIMITATION", text_snippet="unique snippet text")
    
    retrieved_chunks = [
        {"paper_id": str(p_id), "text": "This is a unique snippet text in the chunk.", "score": 0.85},
        {"paper_id": str(p_id), "text": "Another chunk here.", "score": 0.5}
    ]
    
    metrics = calculate_grounding_metrics([ev1], [ev1], retrieved_chunks, 1, None)
    assert metrics["retrieval_relevance"] == 0.85
    
    # Test case insensitive
    ev2 = EvidenceItem(paper_id=p_id, paper_title="T1", evidence_type="LIMITATION", text_snippet="UNIQUE SNIPPET")
    metrics_ci = calculate_grounding_metrics([ev2], [ev2], retrieved_chunks, 1, None)
    assert metrics_ci["retrieval_relevance"] == 0.85
    
def test_cross_paper_coverage():
    p1 = uuid.uuid4()
    p2 = uuid.uuid4()
    ev1 = EvidenceItem(paper_id=p1, paper_title="T1", evidence_type="LIMITATION", text_snippet="S1")
    ev2 = EvidenceItem(paper_id=p2, paper_title="T2", evidence_type="LIMITATION", text_snippet="S2")
    
    # 2 distinct papers out of 3 total -> min(1.0, 2/2.0) = 1.0
    metrics = calculate_grounding_metrics([ev1, ev2], [ev1, ev2], [], 3, None)
    assert metrics["cross_paper_support"] == 1.0
    
    # 1 distinct paper out of 2 total -> min(1.0, 1/2.0) = 0.5
    metrics_single = calculate_grounding_metrics([ev1], [ev1], [], 2, None)
    assert metrics_single["cross_paper_support"] == 0.5
    
    # 1 distinct paper out of 1 total -> 1.0
    metrics_one_total = calculate_grounding_metrics([ev1], [ev1], [], 1, None)
    assert metrics_one_total["cross_paper_support"] == 1.0

def test_contradiction_indicator():
    # Detects contradiction
    metrics = calculate_grounding_metrics([], [], [], 2, "These papers contradict each other.")
    assert metrics["contradiction_indicator"] == "Potential conflict detected in cross-paper synthesis"
    
    # Does not detect contradiction
    metrics_none = calculate_grounding_metrics([], [], [], 2, "These papers align perfectly.")
    assert metrics_none["contradiction_indicator"] == "None detected"

def test_combined_grounding_score():
    p_id1 = uuid.uuid4()
    p_id2 = uuid.uuid4()
    ev1 = EvidenceItem(paper_id=p_id1, paper_title="T1", evidence_type="LIMITATION", text_snippet="snippet1")
    ev2 = EvidenceItem(paper_id=p_id2, paper_title="T2", evidence_type="LIMITATION", text_snippet="snippet2")
    
    chunks = [
        {"paper_id": str(p_id1), "text": "snippet1", "score": 1.0},
        {"paper_id": str(p_id2), "text": "snippet2", "score": 1.0},
    ]
    
    metrics = calculate_grounding_metrics([ev1, ev2], [ev1, ev2], chunks, 2, "conflict")
    
    # Expected:
    # Coverage: 1.0 * 0.3
    # Citation Support: 1.0 * 0.3
    # Relevance: 1.0 * 0.2
    # Cross Paper: 1.0 * 0.2
    # Total = 1.0
    assert metrics["grounding_score"] == 1.0

def test_zero_missing_evidence():
    metrics = calculate_grounding_metrics([], [], [], 2, None)
    assert metrics["evidence_coverage"] == 0.0
    assert metrics["citation_support"] == 0.0
    assert metrics["retrieval_relevance"] == 0.0
    assert metrics["cross_paper_support"] == 0.0
    assert metrics["grounding_score"] == 0.0

def test_deterministic_repeated_calculation():
    p_id = uuid.uuid4()
    ev1 = EvidenceItem(paper_id=p_id, paper_title="T1", evidence_type="LIMITATION", text_snippet="S1")
    
    metrics1 = calculate_grounding_metrics([ev1], [ev1], [{"paper_id": str(p_id), "text": "S1", "score": 0.5}], 2, None)
    metrics2 = calculate_grounding_metrics([ev1], [ev1], [{"paper_id": str(p_id), "text": "S1", "score": 0.5}], 2, None)
    
    assert metrics1 == metrics2

def test_invalid_evidence():
    # If invalid evidence is provided, metrics handle gracefully
    metrics = calculate_grounding_metrics([], [], [], 0, None)
    assert metrics["grounding_score"] == 0.0
