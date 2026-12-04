"""
Automated Pytest Suite for Server-Side Operation Cancellation.
Covers operation registration, streaming Ollama socket closure, batch interruption,
database preservation, and idempotent cancellation.
"""

from unittest.mock import MagicMock, patch
import uuid

import httpx
import pytest
from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.models.paper import Paper
from app.models.paper_analysis import PaperAnalysis
from app.models.project import Project
from app.models.research_gap import ResearchGapReport
from app.services.llm_service import LLMService
from app.services.operation_service import (
    OperationCancelledException,
    OperationRegistry,
    OperationState,
    get_operation_registry,
)
from app.services.paper_analysis_service import PaperAnalysisService
from app.services.research_gap_service import ResearchGapService


@pytest.fixture
def db():
    """Database session fixture."""
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(autouse=True)
def reset_registry():
    """Reset operation registry singleton between tests."""
    registry = get_operation_registry()
    registry._operations.clear()
    yield
    registry._operations.clear()


def test_operation_registry_lifecycle():
    """Test operation creation, status updates, and retrieval."""
    registry = get_operation_registry()
    op = registry.create_operation("single_paper_analysis", {"paper_id": "test-123"})

    assert op.operation_id is not None
    assert op.type == "single_paper_analysis"
    assert op.status == OperationState.PENDING
    assert not registry.is_cancelled(op.operation_id)

    registry.set_status(op.operation_id, OperationState.RUNNING)
    fetched = registry.get_operation(op.operation_id)
    assert fetched.status == OperationState.RUNNING


def test_idempotent_cancellation():
    """Test repeated cancellation calls on pending, running, and completed operations."""
    registry = get_operation_registry()
    op = registry.create_operation("batch_paper_analysis")

    # Cancel pending
    assert registry.cancel_operation(op.operation_id) is True
    assert registry.is_cancelled(op.operation_id) is True

    # Cancel again (harmless & idempotent)
    assert registry.cancel_operation(op.operation_id) is True

    # Cancel completed (harmless)
    completed_op = registry.create_operation("single_paper_analysis")
    registry.set_status(completed_op.operation_id, OperationState.COMPLETED)
    assert registry.cancel_operation(completed_op.operation_id) is True


def test_response_stream_socket_closure_on_cancel():
    """Test that cancelling an operation forcibly calls response.close() on the active httpx response."""
    registry = get_operation_registry()
    op = registry.create_operation("single_paper_analysis")

    mock_response = MagicMock(spec=httpx.Response)
    registry.attach_response(op.operation_id, mock_response)

    # Trigger cancellation
    registry.cancel_operation(op.operation_id)

    # Verify stream socket was closed
    mock_response.close.assert_called_once()
    assert registry.is_cancelled(op.operation_id) is True


def test_llm_service_streaming_cancellation():
    """Test that LLMService raises OperationCancelledException when cancelled during stream iteration."""
    registry = get_operation_registry()
    op = registry.create_operation("single_paper_analysis")

    llm = LLMService(provider="ollama")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.iter_lines.side_effect = [
        '{"message": {"content": "Chunk 1"}, "done": false}',
        # Simulate cancellation signal triggering stream closure before chunk 2
        httpx.StreamClosed(),
    ]

    with patch("httpx.stream") as mock_stream:
        mock_stream.return_value.__enter__.return_value = mock_response

        # Pre-set cancellation event before line iteration completes
        registry.cancel_operation(op.operation_id)

        with pytest.raises(OperationCancelledException):
            llm._call_ollama_chat(
                messages=[{"role": "user", "content": "Test"}],
                operation_id=op.operation_id,
            )


def test_single_paper_analysis_cancellation_does_not_save_completed(db):
    """Test that cancelling paper analysis does NOT save the paper as COMPLETED."""
    project = Project(name="Cancel Test Project", user_id=uuid.uuid4())
    db.add(project)
    db.commit()

    paper = Paper(
        project_id=project.id,
        title="Test Paper",
        original_filename="paper.pdf",
        file_path="/tmp/paper.pdf",
        extracted_text="Sample paper text context.",
        processing_status="COMPLETED",
    )
    db.add(paper)
    db.commit()

    registry = get_operation_registry()
    op = registry.create_operation("single_paper_analysis", {"paper_id": str(paper.id)})

    mock_llm = MagicMock(spec=LLMService)
    mock_llm.extract_structured_analysis.side_effect = OperationCancelledException("Cancelled mid-stream")

    service = PaperAnalysisService(llm_service=mock_llm)

    with pytest.raises(OperationCancelledException):
        service.run_analysis(paper_id=paper.id, db=db, operation_id=op.operation_id)

    # Verify database state
    analysis = db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == paper.id).first()
    assert analysis is not None
    assert analysis.analysis_status != "COMPLETED"
    assert op.status == OperationState.CANCELLED


def test_cancelled_reanalysis_preserves_previous_completed_analysis(db):
    """Test that cancelling a re-analysis attempt preserves the existing COMPLETED analysis intact."""
    project = Project(name="Reanalysis Project", user_id=uuid.uuid4())
    db.add(project)
    db.commit()

    paper = Paper(
        project_id=project.id,
        title="Existing Paper",
        original_filename="paper.pdf",
        file_path="/tmp/paper.pdf",
        extracted_text="Sample text",
        processing_status="COMPLETED",
    )
    db.add(paper)
    db.commit()

    # Create prior completed analysis
    prior_analysis = PaperAnalysis(
        paper_id=paper.id,
        summary="Prior valid completed summary.",
        analysis_status="COMPLETED",
    )
    db.add(prior_analysis)
    db.commit()

    registry = get_operation_registry()
    op = registry.create_operation("single_paper_analysis", {"paper_id": str(paper.id)})

    mock_llm = MagicMock(spec=LLMService)
    mock_llm.extract_structured_analysis.side_effect = OperationCancelledException("Cancelled mid-stream")

    service = PaperAnalysisService(llm_service=mock_llm)

    with pytest.raises(OperationCancelledException):
        service.run_analysis(paper_id=paper.id, db=db, operation_id=op.operation_id)

    # Verify prior completed analysis was preserved
    analysis = db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == paper.id).first()
    assert analysis is not None
    assert analysis.analysis_status == "COMPLETED"
    assert analysis.summary == "Prior valid completed summary."


def test_batch_analysis_cancellation_halts_remaining_papers(db):
    """Test that batch analysis cancellation halts execution immediately without starting remaining papers."""
    project = Project(name="Batch Project", user_id=uuid.uuid4())
    db.add(project)
    db.commit()

    p1 = Paper(project_id=project.id, title="P1", original_filename="p1.pdf", file_path="p1.pdf", extracted_text="P1 text", processing_status="COMPLETED")
    p2 = Paper(project_id=project.id, title="P2", original_filename="p2.pdf", file_path="p2.pdf", extracted_text="P2 text", processing_status="COMPLETED")
    p3 = Paper(project_id=project.id, title="P3", original_filename="p3.pdf", file_path="p3.pdf", extracted_text="P3 text", processing_status="COMPLETED")
    db.add_all([p1, p2, p3])
    db.commit()

    registry = get_operation_registry()
    op = registry.create_operation("batch_paper_analysis", {"project_id": str(project.id)})

    # Mock LLM to complete p1, then get cancelled on p2
    call_count = 0

    def mock_extract(context_text, paper_title, operation_id=None):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            from app.schemas.paper_analysis import StructuredPaperExtraction
            return StructuredPaperExtraction(summary="P1 summary")
        else:
            raise OperationCancelledException("Cancelled during P2")

    mock_llm = MagicMock(spec=LLMService)
    mock_llm.extract_structured_analysis.side_effect = mock_extract

    service = PaperAnalysisService(llm_service=mock_llm)
    batch_res = service.run_batch_analysis(project_id=project.id, db=db, operation_id=op.operation_id)

    # P1 finished, P2 cancelled, P3 never started
    assert batch_res.completed_papers == 1
    assert call_count == 2  # P3 was never called
    assert op.status == OperationState.CANCELLED

    # P1 remains completed
    p1_analysis = db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == p1.id).first()
    assert p1_analysis.analysis_status == "COMPLETED"


def test_research_gap_cancellation_preserves_previous_report(db):
    """Test that cancelling research gap detection discards partial report and preserves the previous completed report."""
    project = Project(name="Gap Project", user_id=uuid.uuid4())
    db.add(project)
    db.commit()

    # Prior completed report
    prior_report = ResearchGapReport(
        project_id=project.id,
        total_papers_analyzed=2,
        summary="Prior completed gap summary.",
        status="COMPLETED",
    )
    db.add(prior_report)
    db.commit()

    # Add 2 completed papers to meet pre-requisite
    p1 = Paper(project_id=project.id, title="P1", original_filename="p1.pdf", file_path="p1.pdf", extracted_text="Text 1", processing_status="COMPLETED")
    p2 = Paper(project_id=project.id, title="P2", original_filename="p2.pdf", file_path="p2.pdf", extracted_text="Text 2", processing_status="COMPLETED")
    db.add_all([p1, p2])
    db.commit()
    db.add(PaperAnalysis(paper_id=p1.id, analysis_status="COMPLETED", summary="S1"))
    db.add(PaperAnalysis(paper_id=p2.id, analysis_status="COMPLETED", summary="S2"))
    db.commit()

    registry = get_operation_registry()
    op = registry.create_operation("research_gap_detection", {"project_id": str(project.id)})

    mock_llm = MagicMock(spec=LLMService)
    mock_llm.detect_candidate_gaps.side_effect = OperationCancelledException("Cancelled during gap generation")

    service = ResearchGapService(llm_service=mock_llm)

    with pytest.raises(OperationCancelledException):
        service.run_gap_detection(project_id=project.id, db=db, operation_id=op.operation_id)

    # Verify latest report is still the prior completed report
    latest = service.get_latest_report(project_id=project.id, db=db)
    assert latest is not None
    assert latest.id == prior_report.id
    assert latest.summary == "Prior completed gap summary."


@pytest.mark.anyio
async def test_disconnect_monitoring_cancels_operation():
    """Test that run_with_disconnect_monitor cancels operation when request is disconnected."""
    from unittest.mock import AsyncMock
    from app.services.operation_service import run_with_disconnect_monitor

    registry = get_operation_registry()
    op = registry.create_operation("single_paper_analysis")

    mock_request = AsyncMock()
    mock_request.is_disconnected.side_effect = [False, True]

    def worker():
        for _ in range(30):
            if registry.is_cancelled(op.operation_id):
                return "CANCELLED_DETECTED"
            import time
            time.sleep(0.05)
        return "TIMED_OUT"

    result = await run_with_disconnect_monitor(worker, mock_request, op.operation_id)
    assert result == "CANCELLED_DETECTED"
    assert registry.is_cancelled(op.operation_id) is True


def test_batch_operation_progress_lifecycle(db):
    """Test that batch operation progress transitions through RUNNING, updates current paper, and completes."""
    from app.schemas.paper_analysis import StructuredPaperExtraction

    project = Project(name="Progress Test Project", user_id=uuid.uuid4())
    db.add(project)
    db.commit()

    p1 = Paper(project_id=project.id, title="Paper Alpha", original_filename="p1.pdf", file_path="p1.pdf", extracted_text="Alpha text", processing_status="COMPLETED")
    p2 = Paper(project_id=project.id, title="Paper Beta", original_filename="p2.pdf", file_path="p2.pdf", extracted_text="Beta text", processing_status="COMPLETED")
    db.add_all([p1, p2])
    db.commit()

    registry = get_operation_registry()
    op = registry.create_operation("batch_paper_analysis", {"project_id": str(project.id)})

    # Initial state is PENDING with no progress yet
    assert op.status == OperationState.PENDING
    assert op.progress is None

    progress_snapshots = []

    def mock_extract(context_text, paper_title, operation_id=None):
        current_op = registry.get_operation(op.operation_id)
        assert current_op.status == OperationState.RUNNING
        assert current_op.progress is not None
        progress_snapshots.append(dict(current_op.progress))
        return StructuredPaperExtraction(summary=f"Summary for {paper_title}")

    mock_llm = MagicMock(spec=LLMService)
    mock_llm.extract_structured_analysis.side_effect = mock_extract

    service = PaperAnalysisService(llm_service=mock_llm)
    batch_res = service.run_batch_analysis(project_id=project.id, db=db, operation_id=op.operation_id)

    assert batch_res.completed_papers == 2
    assert len(progress_snapshots) == 2

    # First paper snapshot
    snap1 = progress_snapshots[0]
    assert snap1["total"] == 2
    assert snap1["completed"] == 0
    assert snap1["current_index"] == 1
    assert snap1["current_paper_id"] == str(p1.id)
    assert snap1["current_paper_title"] == "Paper Alpha"
    assert snap1["current_status"] == "PROCESSING"

    # Second paper snapshot
    snap2 = progress_snapshots[1]
    assert snap2["total"] == 2
    assert snap2["completed"] == 1
    assert snap2["current_index"] == 2
    assert snap2["current_paper_id"] == str(p2.id)
    assert snap2["current_paper_title"] == "Paper Beta"
    assert snap2["current_status"] == "PROCESSING"

    # Final operation state
    final_op = registry.get_operation(op.operation_id)
    assert final_op.status == OperationState.COMPLETED
    assert final_op.progress["completed"] == 2
    assert final_op.progress["current_status"] == "COMPLETED"


def test_batch_operation_progress_cancellation_and_restart(db):
    """Test cancellation halts batch and restarting creates a clean new operation with no stale progress."""
    from app.schemas.paper_analysis import StructuredPaperExtraction

    project = Project(name="Cancel Restart Project", user_id=uuid.uuid4())
    db.add(project)
    db.commit()

    p1 = Paper(project_id=project.id, title="P1", original_filename="p1.pdf", file_path="p1.pdf", extracted_text="P1 text", processing_status="COMPLETED")
    p2 = Paper(project_id=project.id, title="P2", original_filename="p2.pdf", file_path="p2.pdf", extracted_text="P2 text", processing_status="COMPLETED")
    db.add_all([p1, p2])
    db.commit()

    registry = get_operation_registry()
    op1 = registry.create_operation("batch_paper_analysis", {"project_id": str(project.id)})

    call_count = 0
    def mock_extract_cancel(context_text, paper_title, operation_id=None):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return StructuredPaperExtraction(summary="P1 summary")
        else:
            raise OperationCancelledException("Cancelled during P2")

    mock_llm = MagicMock(spec=LLMService)
    mock_llm.extract_structured_analysis.side_effect = mock_extract_cancel

    service = PaperAnalysisService(llm_service=mock_llm)
    batch_res1 = service.run_batch_analysis(project_id=project.id, db=db, operation_id=op1.operation_id)

    assert batch_res1.completed_papers == 1
    op1_final = registry.get_operation(op1.operation_id)
    assert op1_final.status == OperationState.CANCELLED
    assert op1_final.progress["current_status"] == "CANCELLED"

    # Now restart with a new operation
    op2 = registry.create_operation("batch_paper_analysis", {"project_id": str(project.id)})
    assert op2.operation_id != op1.operation_id
    assert op2.status == OperationState.PENDING
    assert op2.progress is None

    mock_llm.extract_structured_analysis.side_effect = lambda context_text, paper_title, operation_id=None: StructuredPaperExtraction(summary=f"Summary for {paper_title}")
    batch_res2 = service.run_batch_analysis(project_id=project.id, db=db, operation_id=op2.operation_id)

    assert batch_res2.completed_papers == 2
    op2_final = registry.get_operation(op2.operation_id)
    assert op2_final.status == OperationState.COMPLETED
    assert op2_final.progress["completed"] == 2
    assert op2_final.progress["current_status"] == "COMPLETED"


