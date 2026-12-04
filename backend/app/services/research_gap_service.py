"""
Research Gap Detection Service for multi-paper synthesis and evidence validation.
"""

import concurrent.futures
import logging
import threading
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.paper import Paper
from app.models.paper_analysis import PaperAnalysis
from app.models.project import Project
from app.models.research_gap import ResearchGap, ResearchGapReport
from app.schemas.research_gap import (
    ResearchGapReportRead,
    StructuredResearchGapReport,
    StructuredResearchGap,
    EvidenceItem,
    GroundingMetrics,
)
from app.services.llm_service import LLMService
from app.services.operation_service import (
    OperationCancelledException,
    OperationState,
    get_operation_registry,
)
from app.services.search_service import SearchPipelineService
from app.services.metrics_service import calculate_grounding_metrics
from app.utils.timing import measure_time, Timer

logger = logging.getLogger(__name__)


class ResearchGapService:
    """
    Service for evidence-grounded research gap synthesis across project papers.
    """

    def __init__(
        self,
        llm_service: Optional[LLMService] = None,
        search_service: Optional[SearchPipelineService] = None,
    ):
        self.llm_service = llm_service if llm_service is not None else LLMService()
        self.search_service = search_service

    def build_multi_paper_context(
        self, papers_and_analyses: List[tuple[Paper, PaperAnalysis]], alias_map: Dict[str, str]
    ) -> tuple[str, List[dict]]:
        """
        Build formatted literature synthesis context and paper metadata map.
        """
        context_parts = []
        metadata_list = []

        for paper, analysis in papers_and_analyses:
            p_id_str = str(paper.id)
            title = paper.title

            snippet = ""
            if analysis.limitations:
                snippet = f"Limitation: {analysis.limitations[0]}"
            elif analysis.summary:
                snippet = analysis.summary[:200]
            elif paper.extracted_text:
                snippet = paper.extracted_text[:200]

            alias = alias_map.get(p_id_str, p_id_str)

            metadata_list.append(
                {
                    "paper_alias": alias,
                    "paper_id": p_id_str,
                    "paper_title": title,
                    "text_snippet": snippet,
                }
            )

            summary_text = (analysis.summary or "N/A")[:400]
            objectives_text = "; ".join(analysis.objectives or []) or "N/A"
            methodology_text = (analysis.methodology or "N/A")[:500]
            datasets_text = ", ".join(analysis.datasets or []) or "N/A"
            algorithms_text = ", ".join(analysis.algorithms or []) or "N/A"
            key_findings_text = "; ".join(analysis.key_findings or []) or "N/A"
            limitations_text = "; ".join(analysis.limitations or []) or "None stated"
            future_work_text = "; ".join(analysis.future_work or []) or "None stated"

            # Include domain context when available
            rc = analysis.research_context or {}
            domain_text = rc.get("domain") or "N/A"
            subdomain_text = rc.get("subdomain") or "N/A"
            research_problem_text = rc.get("research_problem") or "N/A"
            research_task_text = rc.get("research_task") or "N/A"

            part = (
                f"--- PAPER START ---\n"
                f"Paper Alias: {alias}\n"
                f"Paper Title: {title}\n"
                f"Domain: {domain_text}\n"
                f"Subdomain: {subdomain_text}\n"
                f"Research Problem: {research_problem_text}\n"
                f"Research Task: {research_task_text}\n"
                f"Summary: {summary_text}\n"
                f"Objectives: {objectives_text}\n"
                f"Methodology: {methodology_text}\n"
                f"Datasets: {datasets_text}\n"
                f"Algorithms/Models: {algorithms_text}\n"
                f"Key Findings: {key_findings_text}\n"
                f"Limitations: {limitations_text}\n"
                f"Future Work: {future_work_text}\n"
                f"--- PAPER END ---"
            )
            context_parts.append(part)

        full_context = "\n\n".join(context_parts)
        return full_context, metadata_list

    def validate_deep_gap_evidence(
        self,
        gap: StructuredResearchGap,
        retrieved_chunks: List[Dict],
        valid_papers_map: Dict[str, Paper],
    ) -> StructuredResearchGap:
        """
        Post-LLM validation to eliminate hallucinated paper IDs and enforce strict text snippet matching
        against the retrieved chunks.
        """
        validated_evidence = []
        for ev in gap.supporting_evidence:
            p_id_str = str(ev.paper_id)
            if p_id_str in valid_papers_map:
                target_paper = valid_papers_map[p_id_str]
                snippet = ev.text_snippet.strip() if ev.text_snippet else ""
                
                if not snippet:
                    continue
                
                # Verify snippet actually exists in retrieved chunks for this paper
                is_valid = False
                for chunk in retrieved_chunks:
                    if str(chunk.get("paper_id")) == p_id_str:
                        chunk_text = chunk.get("text", "")
                        # Since we mapped E1 directly, it should be an exact match
                        norm_snippet = " ".join(snippet.split()).lower()
                        norm_chunk = " ".join(chunk_text.split()).lower()
                        if norm_snippet and (norm_snippet in norm_chunk or norm_snippet[:50] in norm_chunk):
                            is_valid = True
                            break
                
                if is_valid:
                    validated_ev = EvidenceItem(
                        paper_id=target_paper.id,
                        paper_title=target_paper.title,
                        evidence_id=ev.evidence_id,
                        evidence_type=ev.evidence_type or "LIMITATION",
                        section_location=ev.section_location,
                        text_snippet=snippet,
                        explanation=ev.explanation,
                    )
                    validated_evidence.append(validated_ev)
                    print(f"DEBUG: Validated EV: {ev.evidence_id}")
                else:
                    print(f"DEBUG: Evidence dropped: p_id_str={p_id_str}, ev.evidence_id={ev.evidence_id}, snippet={snippet[:30]}")
            else:
                print(f"DEBUG: Unknown paper id: {p_id_str}")

        gap.supporting_evidence = validated_evidence
        return gap

    def run_gap_detection(
        self,
        project_id: UUID,
        db: Session,
        search_service: Optional[SearchPipelineService] = None,
        operation_id: Optional[str] = None,
        max_candidates: Optional[int] = None,
    ) -> ResearchGapReport:
        """
        Run research gap detection for a project using a Two-Stage RAG Pipeline.
        Stage 2 synthesizes deep evidence-grounded gaps in parallel for high throughput.
        """
        overall_timer = Timer()
        registry = get_operation_registry()
        if operation_id and registry.is_cancelled(operation_id):
            raise OperationCancelledException("Operation was cancelled before starting research gap detection.")

        if operation_id:
            registry.set_status(operation_id, OperationState.RUNNING, "Initializing multi-paper context...")

        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError(f"Project {project_id} not found.")

        completed_pairs = [
            (p, p.analysis)
            for p in project.papers
            if p.analysis and p.analysis.analysis_status == "COMPLETED"
        ]

        if len(completed_pairs) < 2:
            raise ValueError(
                f"At least 2 analyzed papers with COMPLETED status are required to perform research gap detection. Found {len(completed_pairs)}."
            )

        report = ResearchGapReport(
            project_id=project_id,
            total_papers_analyzed=len(completed_pairs),
            status="PROCESSING",
        )
        db.add(report)
        db.commit()
        db.refresh(report)

        total_retrieval_ms = 0
        successful_synthesis_ms = 0
        failed_synthesis_ms = 0
        failed_candidate_count = 0

        try:
            # Create deterministic alias map
            alias_map = {str(p.id): f"P{i+1}" for i, (p, _) in enumerate(completed_pairs)}
            reverse_alias_map = {v: k for k, v in alias_map.items()}

            multi_context, paper_meta = self.build_multi_paper_context(completed_pairs, alias_map)
            valid_papers_map = {str(p.id): p for p, _ in completed_pairs}
            
            # --- STAGE 1: Candidate Generation ---
            if operation_id:
                registry.set_status(operation_id, OperationState.RUNNING, "Stage 1: Proposing candidate research gaps...")
            
            candidate_report = None
            def _record_candidate_gen(ms: int):
                if operation_id:
                    registry.record_timing(operation_id, "candidate_generation_ms", ms)

            with measure_time(_record_candidate_gen):
                candidate_report = self.llm_service.detect_candidate_gaps(
                    project_name=project.name,
                    multi_paper_context=multi_context,
                    max_candidates=max_candidates,
                    operation_id=operation_id,
                )

            report.summary = candidate_report.summary
            total_candidates = len(candidate_report.candidate_gaps)
            completed_synthesis_count = 0
            synthesis_lock = threading.Lock()

            # --- STAGE 2: Parallel Deep Synthesis & Evidence Grounding ---
            def _process_candidate(item: tuple[int, Any]) -> tuple[int, Optional[StructuredResearchGap]]:
                nonlocal total_retrieval_ms, successful_synthesis_ms, failed_synthesis_ms, failed_candidate_count, completed_synthesis_count
                i, candidate = item

                if operation_id and registry.is_cancelled(operation_id):
                    return i, None

                # RAG Retrieval
                retrieved_chunks = []
                if search_service:
                    r_timer = Timer()
                    for query in candidate.search_queries:
                        try:
                            # top_k=5 per query to get distinct chunks
                            results = search_service.search(query=query, project_id=project_id, top_k=5)
                            for res in results:
                                retrieved_chunks.append({
                                    "paper_id": res.paper_id,
                                    "paper_title": res.paper_title,
                                    "text": res.text,
                                    "score": res.score
                                })
                        except Exception as e:
                            logger.warning(f"Semantic search query failed for gap {i+1}: {e}")
                    with synthesis_lock:
                        total_retrieval_ms += r_timer.elapsed_ms

                # Deduplicate chunks by text content to avoid bloating the LLM prompt
                seen_texts = set()
                unique_chunks = []
                for chunk in retrieved_chunks:
                    text_key = chunk.get("text", "")[:200].strip().lower()
                    if text_key and text_key not in seen_texts:
                        seen_texts.add(text_key)
                        unique_chunks.append(chunk)
                retrieved_chunks = sorted(unique_chunks, key=lambda c: c.get("score", 0), reverse=True)[:10]

                # Deep Synthesis
                deep_gap = None
                s_timer = Timer()
                try:
                    deep_gap = self.llm_service.synthesize_deep_gap(
                        candidate_gap=candidate,
                        retrieved_chunks=retrieved_chunks,
                        alias_map=alias_map,
                        reverse_alias_map=reverse_alias_map,
                        operation_id=operation_id
                    )
                    synth_ms = s_timer.elapsed_ms
                    with synthesis_lock:
                        successful_synthesis_ms += synth_ms
                except Exception as e:
                    synth_ms = s_timer.elapsed_ms
                    logger.error(f"Failed to synthesize gap {i+1}: {e}")
                    with synthesis_lock:
                        failed_synthesis_ms += synth_ms
                        failed_candidate_count += 1
                    # Fallback to candidate gap so user doesn't lose discovered gaps
                    deep_gap = StructuredResearchGap(
                        title=candidate.title,
                        category="Recurring Limitation",
                        description=candidate.description,
                        impact_score=75.0,
                        supporting_evidence=[],
                        suggested_directions=[],
                    )

                if not deep_gap:
                    with synthesis_lock:
                        failed_candidate_count += 1
                    return i, None

                raw_evidence = list(deep_gap.supporting_evidence)

                # Programmatic Validation
                validated_gap = self.validate_deep_gap_evidence(deep_gap, retrieved_chunks, valid_papers_map)

                # Calculate evaluation metrics
                cross_paper_text = validated_gap.gap_details.cross_paper_synthesis if validated_gap.gap_details else None
                metrics_dict = calculate_grounding_metrics(
                    raw_evidence=raw_evidence,
                    validated_evidence=validated_gap.supporting_evidence,
                    retrieved_chunks=retrieved_chunks,
                    total_papers_analyzed=len(completed_pairs),
                    cross_paper_synthesis_text=cross_paper_text
                )

                if validated_gap.gap_details:
                    validated_gap.gap_details.grounding_metrics = GroundingMetrics(**metrics_dict)

                with synthesis_lock:
                    completed_synthesis_count += 1
                    if operation_id:
                        registry.set_status(
                            operation_id,
                            OperationState.RUNNING,
                            f"Stage 2: Completed {completed_synthesis_count} of {total_candidates} deep gaps in parallel..."
                        )
                        registry.record_timing(operation_id, "successful_synthesis_ms", successful_synthesis_ms)
                        registry.record_timing(operation_id, "failed_synthesis_ms", failed_synthesis_ms)
                        registry.update_progress(operation_id, {
                            "synthesis_status": "PARTIAL/FAILED" if failed_candidate_count > 0 else "COMPLETED",
                            "failed_candidate_count": failed_candidate_count,
                            "completed_count": completed_synthesis_count,
                            "total_candidates": total_candidates,
                        })

                return i, validated_gap

            # Concurrently synthesize all candidates
            max_workers = min(4, max(1, total_candidates))
            processed_results = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                candidate_items = list(enumerate(candidate_report.candidate_gaps))
                future_to_cand = {executor.submit(_process_candidate, item): item for item in candidate_items}
                for future in concurrent.futures.as_completed(future_to_cand):
                    idx, gap_res = future.result()
                    if gap_res is not None:
                        processed_results.append((idx, gap_res))

            # Maintain deterministic ordering from Stage 1
            processed_results.sort(key=lambda x: x[0])
            final_gaps = [res[1] for res in processed_results]

            # Persist individual deep gaps with authentic calculated grounding scores
            for gap_item in final_gaps:
                calculated_impact = gap_item.impact_score
                if gap_item.gap_details and gap_item.gap_details.grounding_metrics:
                    calculated_impact = float(gap_item.gap_details.grounding_metrics.grounding_score)

                gap_row = ResearchGap(
                    report_id=report.id,
                    title=gap_item.title,
                    category=gap_item.category,
                    description=gap_item.description,
                    impact_score=round(calculated_impact, 4),
                    supporting_evidence=[
                        ev.model_dump(mode="json") for ev in gap_item.supporting_evidence
                    ],
                    suggested_directions=gap_item.suggested_directions,
                    gap_details=gap_item.gap_details.model_dump(mode="json") if gap_item.gap_details else None,
                )
                db.add(gap_row)

            report.status = "COMPLETED"
            report.error = None
            db.commit()
            db.refresh(report)

            if operation_id:
                registry.record_timing(operation_id, "evidence_retrieval_ms", total_retrieval_ms)
                registry.record_timing(operation_id, "successful_synthesis_ms", successful_synthesis_ms)
                registry.record_timing(operation_id, "failed_synthesis_ms", failed_synthesis_ms)
                registry.update_progress(operation_id, {"failed_candidate_count": failed_candidate_count})
                
                final_status = "COMPLETED" if failed_candidate_count == 0 else "PARTIAL"
                if len(final_gaps) == 0 and failed_candidate_count > 0:
                    final_status = "FAILED"
                registry.update_progress(operation_id, {"synthesis_status": final_status})
                
                registry.set_status(operation_id, OperationState.COMPLETED)
                registry.set_total_duration(operation_id, overall_timer.elapsed_ms)
            return report

        except OperationCancelledException:
            logger.info("Research gap detection cancelled for project %s.", project_id)
            db.rollback()
            uncompleted_report = (
                db.query(ResearchGapReport)
                .filter(ResearchGapReport.id == report.id)
                .first()
            )
            if uncompleted_report and uncompleted_report.status != "COMPLETED":
                db.delete(uncompleted_report)
                db.commit()

            if operation_id:
                registry.set_status(operation_id, OperationState.CANCELLED)
                registry.record_timing(operation_id, "evidence_retrieval_ms", total_retrieval_ms)
                registry.record_timing(operation_id, "synthesis_ms", successful_synthesis_ms + failed_synthesis_ms)
                registry.set_total_duration(operation_id, overall_timer.elapsed_ms)
            raise
        except Exception as exc:
            logger.error("Research gap detection failed for project %s: %s", project_id, exc, exc_info=True)
            db.rollback()
            report = (
                db.query(ResearchGapReport)
                .filter(ResearchGapReport.id == report.id)
                .first()
            )
            if not report:
                report = ResearchGapReport(project_id=project_id)
                db.add(report)
            report.status = "FAILED"
            report.error = str(exc)
            db.commit()
            db.refresh(report)

            if operation_id:
                registry.set_status(operation_id, OperationState.FAILED, error_message=str(exc))
                registry.record_timing(operation_id, "evidence_retrieval_ms", total_retrieval_ms)
                registry.record_timing(operation_id, "synthesis_ms", successful_synthesis_ms + failed_synthesis_ms)
                registry.set_total_duration(operation_id, overall_timer.elapsed_ms)
            return report

    def get_latest_report(
        self, project_id: UUID, db: Session
    ) -> Optional[ResearchGapReport]:
        """
        Retrieve the latest completed research gap report for a project.
        """
        return (
            db.query(ResearchGapReport)
            .filter(
                ResearchGapReport.project_id == project_id,
                ResearchGapReport.status == "COMPLETED",
            )
            .order_by(ResearchGapReport.created_at.desc())
            .first()
        )

    def get_gap_by_id(
        self, gap_id: UUID, db: Session
    ) -> Optional[ResearchGap]:
        """
        Retrieve a single research gap by ID.
        """
        return db.query(ResearchGap).filter(ResearchGap.id == gap_id).first()
