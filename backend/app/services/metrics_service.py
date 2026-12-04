from typing import List, Dict, Optional, Any
from app.schemas.research_gap import EvidenceItem

def calculate_grounding_metrics(
    raw_evidence: List[EvidenceItem],
    validated_evidence: List[EvidenceItem],
    retrieved_chunks: List[Dict[str, Any]],
    total_papers_analyzed: int,
    cross_paper_synthesis_text: Optional[str]
) -> Dict[str, Any]:
    """
    Calculate programmatically derived evaluation metrics for research gap grounding.
    """
    # A. Evidence Coverage
    # Simple proxy: capped at 1.0 based on having at least 2 validated evidence items.
    evidence_coverage = min(1.0, len(validated_evidence) / 2.0) if validated_evidence else 0.0

    # B. Evidence Citation Support
    # Measure whether each returned evidence item is actually supported by retrieved paper text.
    if len(raw_evidence) > 0:
        citation_support = len(validated_evidence) / len(raw_evidence)
    else:
        citation_support = 1.0 if len(validated_evidence) > 0 else 0.0

    # C. Retrieval Relevance
    # Measure the relevance of retrieved evidence to the corresponding gap/candidate.
    matched_scores = []
    for ev in validated_evidence:
        p_id_str = str(ev.paper_id)
        snippet = ev.text_snippet.strip() if ev.text_snippet else ""
        norm_snippet = " ".join(snippet.split()).lower()
        
        # Find the max score among matching chunks
        best_score = 0.0
        for chunk in retrieved_chunks:
            if str(chunk.get("paper_id")) == p_id_str:
                chunk_text = chunk.get("text", "")
                norm_chunk = " ".join(chunk_text.split()).lower()
                if norm_snippet in norm_chunk or (len(norm_snippet) > 50 and norm_snippet[:50] in norm_chunk):
                    score = chunk.get("score", 0.0)
                    if score > best_score:
                        best_score = score
        if best_score > 0.0:
            matched_scores.append(best_score)
    
    retrieval_relevance = sum(matched_scores) / len(matched_scores) if matched_scores else 0.0

    # D. Cross-Paper Evidence Coverage
    unique_papers = len(set(str(ev.paper_id) for ev in validated_evidence))
    if total_papers_analyzed >= 2:
        cross_paper_support = min(1.0, unique_papers / 2.0)
    else:
        cross_paper_support = 1.0 if unique_papers >= 1 else 0.0

    # E. Contradiction Indicator
    contradiction_indicator = None
    if cross_paper_synthesis_text:
        lower_text = cross_paper_synthesis_text.lower()
        conflict_keywords = ["contradict", "conflict", "disagree", "oppose", "inconsistent"]
        if any(kw in lower_text for kw in conflict_keywords):
            contradiction_indicator = "Potential conflict detected in cross-paper synthesis"
        else:
            contradiction_indicator = "None detected"
    else:
        contradiction_indicator = "None detected"

    # 2. Grounding Score
    # Combined score based on the above metrics.
    # Weights:
    # Evidence Coverage: 30%
    # Citation Support: 30%
    # Retrieval Relevance: 20%
    # Cross-Paper Support: 20%
    grounding_score = (
        (evidence_coverage * 0.3) +
        (citation_support * 0.3) +
        (retrieval_relevance * 0.2) +
        (cross_paper_support * 0.2)
    )

    return {
        "evidence_coverage": evidence_coverage,
        "citation_support": citation_support,
        "retrieval_relevance": retrieval_relevance,
        "cross_paper_support": cross_paper_support,
        "contradiction_indicator": contradiction_indicator,
        "grounding_score": grounding_score
    }
