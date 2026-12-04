"""
Unit tests for PaperAnalysisService.
"""

from uuid import uuid4
import pytest

from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.models.paper import Paper
from app.models.paper_analysis import PaperAnalysis
from app.models.project import Project
from app.models.user import User
from app.core.security import get_password_hash
from app.services.llm_service import LLMService
from app.services.paper_analysis_service import PaperAnalysisService


@pytest.fixture
def db():
    """Database session fixture."""
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def test_user(db):
    """Create a test user for project ownership."""
    user = User(username=f"test_analysis_{uuid4().hex[:8]}", hashed_password=get_password_hash("testpass"))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def mock_analysis_service():
    """PaperAnalysisService initialized with mock LLM provider."""
    return PaperAnalysisService(llm_service=LLMService(provider="mock"))


class TestPaperAnalysisService:
    def test_build_paper_context_fallback(self, db, test_user, mock_analysis_service):
        project = Project(name="Context Test Project", user_id=test_user.id)
        db.add(project)
        db.commit()

        text = "Natural language processing techniques for literature synthesis."
        paper = Paper(
            project_id=project.id,
            title="NLP Paper",
            original_filename="nlp.pdf",
            file_path="/tmp/nlp.pdf",
            extracted_text=text,
            processing_status="COMPLETED",
        )
        db.add(paper)
        db.commit()

        context = mock_analysis_service.build_paper_context(paper, search_service=None)
        assert context == text

    def test_run_analysis_lifecycle_and_extraction(self, db, test_user, mock_analysis_service):
        project = Project(name="Lifecycle Test Project", user_id=test_user.id)
        db.add(project)
        db.commit()

        text = (
            "We propose a novel neural architecture for image segmentation. "
            "We evaluate our model on ImageNet and COCO datasets."
        )
        paper = Paper(
            project_id=project.id,
            title="Segmentation Paper",
            original_filename="seg.pdf",
            file_path="/tmp/seg.pdf",
            extracted_text=text,
            processing_status="COMPLETED",
        )
        db.add(paper)
        db.commit()

        analysis = mock_analysis_service.run_analysis(paper.id, db=db)

        assert analysis is not None
        assert analysis.paper_id == paper.id
        assert analysis.analysis_status == "COMPLETED"
        assert analysis.summary is not None
        assert isinstance(analysis.objectives, list)
        assert isinstance(analysis.datasets, list)
        assert isinstance(analysis.algorithms, list)
        assert isinstance(analysis.key_findings, list)
        assert isinstance(analysis.limitations, list)
        assert isinstance(analysis.future_work, list)
        assert analysis.analysis_error is None

    def test_run_analysis_nonexistent_paper_raises_error(self, db, mock_analysis_service):
        with pytest.raises(ValueError):
            mock_analysis_service.run_analysis(uuid4(), db=db)

    def test_run_analysis_empty_text_raises_error(self, db, test_user, mock_analysis_service):
        project = Project(name="Empty Text Project", user_id=test_user.id)
        db.add(project)
        db.commit()

        paper = Paper(
            project_id=project.id,
            title="Empty Text Paper",
            original_filename="empty.pdf",
            file_path="/tmp/empty.pdf",
            extracted_text="   \n ",
            processing_status="COMPLETED",
        )
        db.add(paper)
        db.commit()

        with pytest.raises(ValueError):
            mock_analysis_service.run_analysis(paper.id, db=db)

    def test_run_batch_analysis_summary(self, db, test_user, mock_analysis_service):
        project = Project(name="Batch Analysis Project", user_id=test_user.id)
        db.add(project)
        db.commit()

        # Paper 1: COMPLETED with text
        p1 = Paper(
            project_id=project.id,
            title="Batch Paper 1",
            original_filename="p1.pdf",
            file_path="/tmp/p1.pdf",
            extracted_text="Deep learning research.",
            processing_status="COMPLETED",
        )
        # Paper 2: COMPLETED with text
        p2 = Paper(
            project_id=project.id,
            title="Batch Paper 2",
            original_filename="p2.pdf",
            file_path="/tmp/p2.pdf",
            extracted_text="Reinforcement learning research.",
            processing_status="COMPLETED",
        )
        # Paper 3: UPLOADED without text (should be skipped)
        p3 = Paper(
            project_id=project.id,
            title="Batch Paper 3",
            original_filename="p3.pdf",
            file_path="/tmp/p3.pdf",
            extracted_text=None,
            processing_status="UPLOADED",
        )
        db.add_all([p1, p2, p3])
        db.commit()

        batch_res = mock_analysis_service.run_batch_analysis(project.id, db=db)

        assert batch_res.project_id == project.id
        assert batch_res.total_papers == 3
        assert batch_res.completed_papers == 2
        assert batch_res.skipped_papers == 1
        assert batch_res.failed_papers == 0
        assert len(batch_res.results) == 2

    def test_run_analysis_includes_research_context(self, db, test_user, mock_analysis_service):
        """Verify that completed analysis includes research_context with domain info."""
        project = Project(name="Domain Context Test Project", user_id=test_user.id)
        db.add(project)
        db.commit()

        text = "We study transformer-based language models for text generation."
        paper = Paper(
            project_id=project.id,
            title="Domain Paper",
            original_filename="domain.pdf",
            file_path="/tmp/domain.pdf",
            extracted_text=text,
            processing_status="COMPLETED",
        )
        db.add(paper)
        db.commit()

        analysis = mock_analysis_service.run_analysis(paper.id, db=db)

        assert analysis is not None
        assert analysis.analysis_status == "COMPLETED"
        assert analysis.research_context is not None
        assert isinstance(analysis.research_context, dict)
        assert "domain" in analysis.research_context
        assert "subdomain" in analysis.research_context
        assert "domain_evidence" in analysis.research_context
        assert len(analysis.research_context["domain_evidence"]) > 0

    def test_backward_compat_null_research_context(self, db, test_user, mock_analysis_service):
        """Verify existing analysis with null research_context can be read without error."""
        project = Project(name="Backward Compat Project", user_id=test_user.id)
        db.add(project)
        db.commit()

        paper = Paper(
            project_id=project.id,
            title="Legacy Paper",
            original_filename="legacy.pdf",
            file_path="/tmp/legacy.pdf",
            extracted_text="Some legacy paper text.",
            processing_status="COMPLETED",
        )
        db.add(paper)
        db.commit()

        # Manually create an analysis record without research_context (simulating legacy data)
        legacy_analysis = PaperAnalysis(
            paper_id=paper.id,
            summary="Legacy summary",
            objectives=["Objective 1"],
            methodology="Legacy method",
            datasets=[],
            algorithms=[],
            key_findings=["Finding"],
            limitations=[],
            future_work=[],
            research_context=None,
            analysis_status="COMPLETED",
        )
        db.add(legacy_analysis)
        db.commit()
        db.refresh(legacy_analysis)

        # Validate through Pydantic schema (as API would)
        from app.schemas.paper_analysis import PaperAnalysisRead
        read_model = PaperAnalysisRead.model_validate(legacy_analysis)
        assert read_model.research_context is None
        assert read_model.analysis_status == "COMPLETED"
        assert read_model.summary == "Legacy summary"

