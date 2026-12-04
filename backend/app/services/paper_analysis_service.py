"""
Paper Analysis Service orchestrating structured research information extraction via LLM,
semantic context enhancement, and database persistence.
"""

import logging
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.paper import Paper
from app.models.paper_analysis import PaperAnalysis
from app.models.project import Project
from app.schemas.paper_analysis import (
    BatchAnalysisResponse,
    PaperAnalysisRead,
    StructuredPaperExtraction,
)
from app.services.llm_service import LLMService
from app.services.operation_service import (
    OperationCancelledException,
    OperationState,
    get_operation_registry,
)
from app.services.search_service import SearchPipelineService
from app.utils.timing import measure_time, Timer

logger = logging.getLogger(__name__)


class PaperAnalysisService:
    """
    Orchestrates paper analysis:
    - Primary source: paper.extracted_text.
    - Context enhancement: queries SearchPipelineService for semantic chunks when available.
    - Extraction: calls LLMService and validates with StructuredPaperExtraction Pydantic model.
    - Lifecycle: PENDING -> PROCESSING -> COMPLETED / FAILED.
    """

    def __init__(
        self,
        llm_service: Optional[LLMService] = None,
        search_service: Optional[SearchPipelineService] = None,
    ):
        self.llm_service = llm_service if llm_service is not None else LLMService()
        self.search_service = search_service

    def build_paper_context(
        self, paper: Paper, search_service: Optional[SearchPipelineService] = None
    ) -> str:
        """
        Build high-signal context for LLM extraction.
        With llama3.1's 128K context window, we send the full paper text
        to maximize analysis depth. A generous safety cap at 100K chars
        (~25K tokens) prevents extreme edge cases like 500-page theses.
        """
        raw_text = paper.extracted_text or ""
        if not raw_text.strip():
            return ""

        # Safety cap for extreme edge cases — 100K chars is ~25K tokens,
        # well within llama3.1's 128K context window
        max_chars = 100_000
        if len(raw_text) > max_chars:
            # For very long documents, take a large beginning and end section
            # to capture abstract/intro AND conclusions/future work
            prefix = raw_text[:60_000]
            suffix = raw_text[-40_000:]
            return f"{prefix}\n\n--- [Document truncated for length — Conclusions & Future Work section follows] ---\n\n{suffix}"

        return raw_text

    def run_analysis(
        self,
        paper_id: UUID,
        db: Session,
        search_service: Optional[SearchPipelineService] = None,
        operation_id: Optional[str] = None,
    ) -> PaperAnalysis:
        """
        Run structured research information analysis on a single paper.
        Supports cancellation and preserves existing COMPLETED analyses on cancel.
        """
        overall_timer = Timer()
        registry = get_operation_registry()
        if operation_id and registry.is_cancelled(operation_id):
            raise OperationCancelledException("Operation was cancelled before starting paper analysis.")

        paper = db.query(Paper).filter(Paper.id == paper_id).first()
        if not paper:
            raise ValueError(f"Paper {paper_id} not found.")

        if not paper.extracted_text or not paper.extracted_text.strip():
            raise ValueError(f"Paper {paper_id} has no extracted text to analyze.")

        if operation_id:
            op = registry.get_operation(operation_id)
            if op and op.type != "batch_paper_analysis":
                registry.set_status(operation_id, OperationState.RUNNING)
                registry.update_progress(operation_id, {
                    "total": 1,
                    "completed": 0,
                    "current_index": 1,
                    "current_paper_id": str(paper.id),
                    "current_paper_title": paper.title,
                    "current_status": "PROCESSING",
                })

        # Check existing analysis record and preserve completed status if present
        existing_analysis = (
            db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == paper_id).first()
        )
        was_completed = (
            existing_analysis is not None and existing_analysis.analysis_status == "COMPLETED"
        )

        if not existing_analysis:
            analysis = PaperAnalysis(paper_id=paper_id, analysis_status="PROCESSING")
            db.add(analysis)
        else:
            analysis = existing_analysis
            analysis.analysis_status = "PROCESSING"
            analysis.analysis_error = None

        db.commit()
        db.refresh(analysis)

        try:
            context_text = self.build_paper_context(paper, search_service=search_service)
            
            extraction: Optional[StructuredPaperExtraction] = None
            def _record_llm_analysis(ms: int):
                if operation_id:
                    registry.record_timing(operation_id, "llm_analysis_ms", ms)
                    
            with measure_time(_record_llm_analysis):
                extraction = (
                    self.llm_service.extract_structured_analysis(
                        context_text=context_text, paper_title=paper.title, operation_id=operation_id
                    )
                )

            analysis.summary = extraction.summary
            analysis.objectives = extraction.objectives
            analysis.methodology = extraction.methodology
            analysis.datasets = extraction.datasets
            analysis.algorithms = extraction.algorithms
            analysis.key_findings = extraction.key_findings
            analysis.limitations = extraction.limitations
            analysis.future_work = extraction.future_work
            analysis.research_context = extraction.research_context.model_dump() if extraction.research_context else None
            analysis.analysis_status = "COMPLETED"
            analysis.analysis_error = None
            db.commit()
            db.refresh(analysis)

            if operation_id:
                op = registry.get_operation(operation_id)
                if op and op.type != "batch_paper_analysis":
                    registry.set_status(operation_id, OperationState.COMPLETED)
                    registry.update_progress(operation_id, {
                        "total": 1,
                        "completed": 1,
                        "current_index": 1,
                        "current_paper_id": str(paper.id),
                        "current_paper_title": paper.title,
                        "current_status": "COMPLETED",
                    })
                    registry.set_total_duration(operation_id, overall_timer.elapsed_ms)
            return analysis
        except OperationCancelledException:
            logger.info("Analysis cancelled for paper %s.", paper_id)
            db.rollback()
            analysis = (
                db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == paper_id).first()
            )
            if analysis:
                if was_completed:
                    # Restore previous COMPLETED status if it was completed before this run
                    analysis.analysis_status = "COMPLETED"
                    analysis.analysis_error = None
                else:
                    analysis.analysis_status = "CANCELLED"
                    analysis.analysis_error = "Operation cancelled by user."
                db.commit()
                db.refresh(analysis)

            if operation_id:
                op = registry.get_operation(operation_id)
                if op and op.type != "batch_paper_analysis":
                    registry.set_status(operation_id, OperationState.CANCELLED)
                    registry.update_progress(operation_id, {
                        "total": 1,
                        "completed": 0,
                        "current_index": 1,
                        "current_paper_id": str(paper.id),
                        "current_paper_title": paper.title,
                        "current_status": "CANCELLED",
                    })
                    registry.set_total_duration(operation_id, overall_timer.elapsed_ms)
            raise
        except Exception as exc:
            logger.error("Analysis failed for paper %s: %s", paper_id, exc, exc_info=True)
            db.rollback()
            analysis = (
                db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == paper_id).first()
            )
            if not analysis:
                analysis = PaperAnalysis(paper_id=paper_id)
                db.add(analysis)
            analysis.analysis_status = "FAILED"
            analysis.analysis_error = str(exc)
            db.commit()
            db.refresh(analysis)

            if operation_id:
                op = registry.get_operation(operation_id)
                if op and op.type != "batch_paper_analysis":
                    registry.set_status(operation_id, OperationState.FAILED, error_message=str(exc))
                    registry.update_progress(operation_id, {
                        "total": 1,
                        "completed": 0,
                        "current_index": 1,
                        "current_paper_id": str(paper.id),
                        "current_paper_title": paper.title,
                        "current_status": "FAILED",
                    })
                    registry.set_total_duration(operation_id, overall_timer.elapsed_ms)
            return analysis

    def run_batch_analysis(
        self,
        project_id: UUID,
        db: Session,
        search_service: Optional[SearchPipelineService] = None,
        operation_id: Optional[str] = None,
    ) -> BatchAnalysisResponse:
        """
        Run structured analysis for all papers in a project.
        Tracks live progress in operation registry and interrupts batch immediately
        if operation cancellation is requested.
        """
        overall_timer = Timer()
        registry = get_operation_registry()

        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError(f"Project {project_id} not found.")

        papers = db.query(Paper).filter(Paper.project_id == project_id).all()
        total_papers = len(papers)

        # Filter to papers with extracted text that still need analysis
        # Skip papers that already have a COMPLETED analysis so re-runs resume
        candidate_papers = [
            p for p in papers
            if p.processing_status == "COMPLETED"
            and p.extracted_text
            and (not p.analysis or p.analysis.analysis_status != "COMPLETED")
        ]
        total_candidates = len(candidate_papers)

        # Collect already-completed analyses to include in the response
        already_completed = [
            p for p in papers
            if p.analysis and p.analysis.analysis_status == "COMPLETED"
        ]
        already_completed_count = len(already_completed)

        skipped_count = total_papers - total_candidates - already_completed_count

        if operation_id:
            registry.set_status(operation_id, OperationState.RUNNING)
            first_paper = candidate_papers[0] if candidate_papers else None
            registry.update_progress(operation_id, {
                "total": total_candidates + already_completed_count,
                "completed": already_completed_count,
                "current_index": already_completed_count + 1 if total_candidates > 0 else 0,
                "current_paper_id": str(first_paper.id) if first_paper else None,
                "current_paper_title": first_paper.title if first_paper else None,
                "current_status": "PROCESSING" if total_candidates > 0 else "COMPLETED",
            })

        completed_count = 0
        failed_count = 0
        analysis_results = []
        is_cancelled = False

        # Include already-completed analyses in the results
        for p in already_completed:
            analysis_results.append(PaperAnalysisRead.model_validate(p.analysis))

        for idx, paper in enumerate(candidate_papers):
            if operation_id and registry.is_cancelled(operation_id):
                logger.info("Batch analysis cancelled before paper %s.", paper.id)
                is_cancelled = True
                break

            if operation_id:
                registry.update_progress(operation_id, {
                    "total": total_candidates + already_completed_count,
                    "completed": already_completed_count + completed_count,
                    "current_index": already_completed_count + idx + 1,
                    "current_paper_id": str(paper.id),
                    "current_paper_title": paper.title,
                    "current_status": "PROCESSING",
                })

            try:
                analysis = self.run_analysis(
                    paper_id=paper.id, db=db, search_service=search_service, operation_id=operation_id
                )
                if analysis.analysis_status == "COMPLETED":
                    completed_count += 1
                else:
                    failed_count += 1
                analysis_results.append(PaperAnalysisRead.model_validate(analysis))

                if operation_id:
                    registry.update_progress(operation_id, {
                        "total": total_candidates + already_completed_count,
                        "completed": already_completed_count + completed_count,
                        "current_index": already_completed_count + idx + 1,
                        "current_paper_id": str(paper.id),
                        "current_paper_title": paper.title,
                        "current_status": "PROCESSING" if (idx + 1 < total_candidates) else "COMPLETED",
                    })
            except OperationCancelledException:
                logger.info("Batch analysis cancelled during paper %s execution.", paper.id)
                is_cancelled = True
                break
            except Exception as exc:
                logger.error("Batch item failed for paper %s: %s", paper.id, exc)
                db.rollback()
                failed_count += 1

        if is_cancelled and operation_id:
            registry.set_status(operation_id, OperationState.CANCELLED)
            op = registry.get_operation(operation_id)
            current_prog = (op.progress if op and op.progress else {}).copy()
            current_prog["current_status"] = "CANCELLED"
            registry.update_progress(operation_id, current_prog)
            registry.set_total_duration(operation_id, overall_timer.elapsed_ms)
        elif operation_id:
            registry.set_status(operation_id, OperationState.COMPLETED)
            registry.update_progress(operation_id, {
                "total": total_candidates + already_completed_count,
                "completed": already_completed_count + completed_count,
                "current_index": total_candidates + already_completed_count,
                "current_paper_id": str(candidate_papers[-1].id) if candidate_papers else None,
                "current_paper_title": candidate_papers[-1].title if candidate_papers else None,
                "current_status": "COMPLETED",
            })
            registry.set_total_duration(operation_id, overall_timer.elapsed_ms)
            
            # calculate average per-paper time
            if completed_count > 0:
                avg_time = overall_timer.elapsed_ms // completed_count
                registry.add_metadata_list_item(operation_id, "average_per_paper_ms", avg_time)

        total_completed = already_completed_count + completed_count
        return BatchAnalysisResponse(
            project_id=project_id,
            total_papers=total_papers,
            completed_papers=total_completed,
            failed_papers=failed_count,
            skipped_papers=skipped_count,
            results=analysis_results,
        )

