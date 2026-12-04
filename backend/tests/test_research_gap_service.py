"""
Unit tests for ResearchGapService.
"""

from uuid import uuid4
import pytest

from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.models.paper import Paper
from app.models.paper_analysis import PaperAnalysis
from app.models.project import Project
from app.models.research_gap import ResearchGapReport
from app.services.llm_service import LLMService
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


@pytest.fixture
def gap_service():
    """ResearchGapService fixture using mock LLM provider."""
    return ResearchGapService(llm_service=LLMService(provider="mock"))


class TestResearchGapService:
    def test_2_paper_minimum_requirement(self, db, gap_service):
        from app.models.user import User
        user = User(id=uuid4(), username=f"test_{uuid4()}@example.com", hashed_password="pw")
        db.add(user)
        db.commit()

        project = Project(name="Single Paper Project", user_id=user.id)
        db.add(project)
        db.commit()

        p1 = Paper(
            project_id=project.id,
            title="Paper 1",
            original_filename="p1.pdf",
            file_path="/tmp/p1.pdf",
            extracted_text="Text 1",
            processing_status="COMPLETED",
        )
        db.add(p1)
        db.commit()

        a1 = PaperAnalysis(paper_id=p1.id, analysis_status="COMPLETED", limitations=["Limitation 1"])
        db.add(a1)
        db.commit()

        # Less than 2 analyzed papers must raise ValueError
        with pytest.raises(ValueError) as exc_info:
            gap_service.run_gap_detection(project.id, db=db)
        assert "At least 2 analyzed papers" in str(exc_info.value)

    def test_run_gap_detection_success_and_post_llm_validation(self, db, gap_service):
        from app.models.user import User
        user = User(id=uuid4(), username=f"test_{uuid4()}@example.com", hashed_password="pw")
        db.add(user)
        db.commit()

        project = Project(name="Multi Paper Project", user_id=user.id)
        db.add(project)
        db.commit()

        # Create paper 1
        p1 = Paper(
            project_id=project.id,
            title="Neural Vision Paper",
            original_filename="p1.pdf",
            file_path="/tmp/p1.pdf",
            extracted_text="Convolutional network vision research.",
            processing_status="COMPLETED",
        )
        # Create paper 2
        p2 = Paper(
            project_id=project.id,
            title="Transformer NLP Paper",
            original_filename="p2.pdf",
            file_path="/tmp/p2.pdf",
            extracted_text="Transformer language modeling research.",
            processing_status="COMPLETED",
        )
        db.add_all([p1, p2])
        db.commit()

        a1 = PaperAnalysis(paper_id=p1.id, analysis_status="COMPLETED", limitations=["High GPU memory."])
        a2 = PaperAnalysis(paper_id=p2.id, analysis_status="COMPLETED", limitations=["Requires large corpus."])
        db.add_all([a1, a2])
        db.commit()

        from unittest.mock import MagicMock
        from app.schemas.search import SearchResultItem
        mock_search_service = MagicMock()
        mock_search_service.search.return_value = [
            SearchResultItem(
                doc_id="dummy_doc_id",
                project_id=project.id,
                paper_id=p1.id,
                paper_title=p1.title,
                chunk_index=0,
                text="Fallback snippet.",
                score=0.9
            )
        ]

        report = gap_service.run_gap_detection(project.id, db=db, search_service=mock_search_service)

        assert report is not None
        assert report.project_id == project.id
        assert report.status == "COMPLETED"
        assert report.total_papers_analyzed == 2
        assert len(report.gaps) > 0

        # Validate post-LLM evidence grounding
        valid_paper_ids = {str(p1.id), str(p2.id), "00000000-0000-0000-0000-000000000000"}
        valid_titles = {p1.title, p2.title, "Mock Paper"}

        for gap in report.gaps:
            assert gap.title is not None
            assert gap.category in (
                "METHODOLOGICAL",
                "DATASET_EVALUATION",
                "RECURRING_LIMITATION",
                "FUTURE_WORK_OPPORTUNITY",
            )
            assert 0.0 <= gap.impact_score <= 1.0
            assert len(gap.supporting_evidence) > 0
            assert len(gap.suggested_directions) > 0

            for ev in gap.supporting_evidence:
                assert ev["paper_id"] in valid_paper_ids
                assert ev["paper_title"] in valid_titles
                assert len(ev["text_snippet"]) > 0

    def test_report_history_preservation(self, db, gap_service):
        from app.models.user import User
        user = User(id=uuid4(), username=f"test_{uuid4()}@example.com", hashed_password="pw")
        db.add(user)
        db.commit()

        project = Project(name="History Test Project", user_id=user.id)
        db.add(project)
        db.commit()

        p1 = Paper(project_id=project.id, title="P1", original_filename="p1.pdf", file_path="/tmp/p1.pdf", extracted_text="T1", processing_status="COMPLETED")
        p2 = Paper(project_id=project.id, title="P2", original_filename="p2.pdf", file_path="/tmp/p2.pdf", extracted_text="T2", processing_status="COMPLETED")
        db.add_all([p1, p2])
        db.commit()

        db.add_all([
            PaperAnalysis(paper_id=p1.id, analysis_status="COMPLETED", limitations=["L1"]),
            PaperAnalysis(paper_id=p2.id, analysis_status="COMPLETED", limitations=["L2"]),
        ])
        db.commit()

        # Run 1
        r1 = gap_service.run_gap_detection(project.id, db=db)
        # Run 2
        r2 = gap_service.run_gap_detection(project.id, db=db)

        # Both reports exist
        reports = db.query(ResearchGapReport).filter(ResearchGapReport.project_id == project.id).all()
        assert len(reports) == 2
        assert r1.id != r2.id

        # Latest report fetch returns r2
        latest = gap_service.get_latest_report(project.id, db=db)
        assert latest is not None
        assert latest.id == r2.id
