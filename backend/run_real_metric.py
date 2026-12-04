import uuid
import json
import time

from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.models.project import Project
from app.models.paper import Paper
from app.models.user import User

from app.services.research_gap_service import ResearchGapService
from app.services.paper_analysis_service import PaperAnalysisService
from app.services.search_service import SearchPipelineService
from app.services.llm_service import LLMService

def run():
    print("=========================================================")
    print("Real llama3.1:8b End-to-End Performance Measurement")
    print("=========================================================\n")

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    user = User(id=uuid.uuid4(), username=f"test_{uuid.uuid4()}@example.com", hashed_password="pw")
    db.add(user)
    db.commit()
    db.refresh(user)

    project = Project(
        name="Clinical AI Synthesis Project (Real Run)",
        description="Real run for metrics extraction.",
        user_id=user.id
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    # Note: We need real extracted text so the LLM has something to analyze.
    p1 = Paper(project_id=project.id, title="Convolutional Neural Networks for Medical Image Segmentation", original_filename="cnn.pdf", file_path="path/to/cnn", processing_status="COMPLETED", extracted_text="CNNs on BraTS achieve high Dice score but struggle with tiny lesions. A major limitation of our method is the high GPU memory requirement for 3D convolutions.")
    p2 = Paper(project_id=project.id, title="Transformer Models for Clinical Text Classification", original_filename="transformer.pdf", file_path="path/to/transformer", processing_status="COMPLETED", extracted_text="BERT on MIMIC-III shows good classification but lacks explainability. Future work should explore attention visualizations to address the interpretability bottleneck.")
    p3 = Paper(project_id=project.id, title="Federated Learning for Cross-hospital Data Privacy", original_filename="federated.pdf", file_path="path/to/federated", processing_status="COMPLETED", extracted_text="Federated learning protects privacy but suffers from non-IID data distributions. The model experiences severe weight divergence when hospitals have non-overlapping patient demographics.")
    
    db.add_all([p1, p2, p3])
    db.commit()

    search_service = SearchPipelineService()
    search_service.clear_index()

    # Indexing
    search_service.index_paper(paper_id=p1.id, paper_title=p1.title, text=p1.extracted_text, project_id=project.id)
    search_service.index_paper(paper_id=p2.id, paper_title=p2.title, text=p2.extracted_text, project_id=project.id)
    search_service.index_paper(paper_id=p3.id, paper_title=p3.title, text=p3.extracted_text, project_id=project.id)

    llm = LLMService(provider="ollama", model="llama3.1:8b")
    
    # 1. Batch paper analysis
    print("--- 1. Batch Paper Analysis ---")
    analysis_svc = PaperAnalysisService(llm_service=llm)
    
    analysis_start_time = time.monotonic()
    per_paper_timings = {}
    for p in [p1, p2, p3]:
        paper_start = time.monotonic()
        analysis = analysis_svc.run_analysis(paper_id=p.id, db=db, search_service=search_service)
        paper_end = time.monotonic()
        per_paper_timings[p.title] = paper_end - paper_start
    
    analysis_total_duration = time.monotonic() - analysis_start_time
    
    print(f"Total Duration: {analysis_total_duration:.2f}s")
    for title, duration in per_paper_timings.items():
        print(f" - {title}: {duration:.2f}s")
    
    print("\n--- 2. Research Gap Detection ---")
    gap_svc = ResearchGapService(search_service=search_service, llm_service=llm)
    
    from app.services.operation_service import get_operation_registry
    registry = get_operation_registry()
    op = registry.create_operation("gap_detection", {"project_id": str(project.id)})
    report_op_id = op.operation_id
    
    report = gap_svc.run_gap_detection(project_id=project.id, db=db, search_service=search_service, operation_id=report_op_id)
    
    op_state = registry.get_operation(report_op_id)
    print(f"Candidate Generation Duration: {op_state.stage_timings.get('candidate_generation_ms', 0) / 1000:.2f}s")
    print(f"Evidence Retrieval Duration: {op_state.stage_timings.get('evidence_retrieval_ms', 0) / 1000:.2f}s")
    print(f"Successful Synthesis Duration: {op_state.stage_timings.get('successful_synthesis_ms', 0) / 1000:.2f}s")
    print(f"Failed Synthesis Duration: {op_state.stage_timings.get('failed_synthesis_ms', 0) / 1000:.2f}s")
    print(f"Synthesis Status: {op_state.stage_timings.get('synthesis_status', 'UNKNOWN')}")
    print(f"Failed Candidates Count: {op_state.stage_timings.get('failed_candidate_count', 0)}")
    print(f"Total GAP Detection Duration: {(op_state.duration_ms or 0) / 1000:.2f}s")
    
    print("\n--- 3. Overall Result ---")
    print(f"Status: {op_state.status.value}")
    print(f"Operation ID: {op_state.operation_id}")
    total_overall = analysis_total_duration + ((op_state.duration_ms or 0) / 1000)
    print(f"Total Pipeline Duration: {total_overall:.2f}s")
    
    print("\n--- 4. Hardware & LLM Inference Metrics ---")
    ollama_metrics = op_state.metadata.get('ollama_metrics', [])
    if ollama_metrics:
        total_tokens = sum(m.get('eval_count', 0) for m in ollama_metrics)
        avg_tps = sum(m.get('tokens_per_second', 0) for m in ollama_metrics) / len(ollama_metrics) if ollama_metrics else 0
        print(f"Total Tokens Generated: {total_tokens}")
        print(f"Average Inference Speed: {avg_tps:.2f} Tokens Per Second (TPS)")
    else:
        print("Hardware metrics not available (did not run via Ollama/Local).")

    print("\nConfirmation: The provider was actively configured to 'ollama' and 'llama3.1:8b'.")

    # Cleanup
    db.delete(project)
    db.commit()
    db.close()

if __name__ == "__main__":
    run()
