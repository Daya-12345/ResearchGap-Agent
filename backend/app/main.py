from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import all models so Base.metadata knows about every table
from app.models import Project, Paper, PaperAnalysis, ResearchGapReport, ResearchGap, User  # noqa: F401
from app.db.base import Base
from app.db.session import engine
from app.routes.auth import router as auth_router
from app.routes.projects import router as projects_router
from app.routes.papers import router as papers_router
from app.routes.search import router as search_router
from app.routes.paper_analysis import router as paper_analysis_router
from app.routes.research_gap import router as research_gap_router
from app.routes.operations import router as operations_router
from app.routes.reports import router as reports_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables on startup (development convenience)."""
    Base.metadata.create_all(bind=engine)
    yield


openapi_tags = [
    {
        "name": "Projects",
        "description": "Manage research projects and aggregate dashboard summaries.",
    },
    {
        "name": "Papers",
        "description": "Upload PDF research papers and manage extracted text.",
    },
    {
        "name": "Semantic Search",
        "description": "Dense vector similarity search across paper text chunks using FAISS.",
    },
    {
        "name": "Paper Analysis",
        "description": "LLM-based structured information extraction (objectives, methodology, findings, limitations, future work).",
    },
    {
        "name": "Research Gap Detection",
        "description": "Evidence-grounded research gap synthesis across multiple project papers.",
    },
    {
        "name": "Operations",
        "description": "Operation registration, status tracking, and server-side cancellation.",
    },
]

app = FastAPI(
    title="ResearchGap Agent API",
    description="Evidence-grounded AI system for literature synthesis and research gap identification.",
    version="1.0.0",
    openapi_tags=openapi_tags,
    lifespan=lifespan,
)

# CORS configuration for local frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(papers_router)
app.include_router(search_router)
app.include_router(paper_analysis_router)
app.include_router(research_gap_router)
app.include_router(operations_router)
app.include_router(reports_router)


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "ResearchGap Agent API"}
