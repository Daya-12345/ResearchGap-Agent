import logging
import os
import uuid
import markdown
from datetime import datetime, timezone
from typing import Optional, List
from xhtml2pdf import pisa
from io import BytesIO

from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.report import ProjectReport, ReportState
from app.models.research_gap import ResearchGapReport
from app.services.llm_service import LLMService
from app.services.operation_service import (
    OperationCancelledException,
    OperationState,
    get_operation_registry,
)

logger = logging.getLogger(__name__)

# Base CSS for PDF styling
PDF_CSS = """
@page {
    size: a4;
    margin: 2cm 2cm 2.5cm 2cm;
    @frame footer {
        -pdf-frame-content: footerContent;
        bottom: 0.5cm;
        margin-left: 2cm;
        margin-right: 2cm;
        height: 1cm;
    }
}
body {
    font-family: Helvetica, Arial, sans-serif;
    font-size: 10.5pt;
    line-height: 1.6;
    color: #2d2d2d;
}
h1 {
    font-size: 26pt;
    color: #1a0f3c;
    text-align: center;
    margin-bottom: 8px;
    padding-bottom: 12px;
    border-bottom: 3px solid #4f3b9c;
}
h2 {
    font-size: 16pt;
    color: #2b1c54;
    border-bottom: 2px solid #e0d8f0;
    padding-bottom: 6px;
    margin-top: 28px;
    margin-bottom: 12px;
    page-break-after: avoid;
}
h3 {
    font-size: 13pt;
    color: #3b2a75;
    margin-top: 20px;
    margin-bottom: 8px;
    page-break-after: avoid;
}
h4 {
    font-size: 11pt;
    color: #4f3b9c;
    margin-top: 16px;
    margin-bottom: 6px;
    page-break-after: avoid;
}
p {
    margin-bottom: 8px;
    text-align: justify;
}
table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 12px;
    margin-bottom: 12px;
}
th, td {
    border: 1px solid #c8c0d8;
    padding: 7px 10px;
    text-align: left;
    font-size: 10pt;
}
th {
    background-color: #e8e2f4;
    color: #1a0f3c;
    font-weight: bold;
}
tr:nth-child(even) td {
    background-color: #f8f6fc;
}
ul {
    margin-top: 4px;
    margin-bottom: 8px;
    padding-left: 20px;
}
li {
    margin-bottom: 4px;
}
blockquote {
    background-color: #f4f2fa;
    border-left: 4px solid #6366f1;
    padding: 10px 14px;
    margin: 10px 0;
    font-size: 9.5pt;
    color: #3d3d3d;
    line-height: 1.5;
}
blockquote p {
    margin: 0;
}
.cover-meta {
    text-align: center;
    color: #555555;
    font-size: 11pt;
    margin-top: 4px;
}
.gap-header {
    background-color: #f0ecfa;
    padding: 10px 14px;
    border-radius: 4px;
    margin-bottom: 12px;
}
.section-break {
    page-break-before: always;
}
strong {
    color: #1a0f3c;
}
em {
    color: #4a4a4a;
}
hr {
    border: none;
    border-top: 1px solid #d0cce0;
    margin: 20px 0;
}
"""

class ReportGenerationService:
    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm_service = llm_service or LLMService()
        self.reports_dir = os.path.join(os.getcwd(), "data", "reports")
        os.makedirs(self.reports_dir, exist_ok=True)

    def _generate_markdown(self, project: Project, latest_gap_report: Optional[ResearchGapReport], llm_summary: str, llm_cross_paper: str, llm_synthesis: str) -> str:
        """Assembles the full deterministic markdown report."""
        md = []

        # 1. Title / Cover Page
        md.append(f"# Research Report: {project.name}")
        md.append(f"\n**Generated on:** {datetime.now().astimezone().strftime('%Y-%m-%d %I:%M:%S %p %Z')}")
        
        completed_papers = [p for p in project.papers if p.analysis and p.analysis.analysis_status == "COMPLETED"]
        md.append(f"\n**Total Uploaded Papers:** {len(project.papers)}")
        md.append(f"**Analyzed Papers:** {len(completed_papers)}")
        
        if latest_gap_report and latest_gap_report.gaps:
            md.append(f"**Detected Research Gaps:** {len(latest_gap_report.gaps)}")
        else:
            md.append("**Detected Research Gaps:** 0")
            
        md.append("\n---\n")

        # 2. Executive Summary (LLM-generated)
        md.append("## 1. Executive Summary")
        md.append(llm_summary)
        md.append("\n---\n")

        # 3. Papers Overview Table
        md.append("## 2. Uploaded Papers Overview")
        if not project.papers:
            md.append("No papers uploaded for this project.")
        else:
            md.append("| # | Title | Processing Status | Analysis Status | File |")
            md.append("|---|---|---|---|---|")
            for idx, paper in enumerate(project.papers, 1):
                analysis_status = paper.analysis.analysis_status if paper.analysis else "NONE"
                md.append(f"| {idx} | {paper.title} | {paper.processing_status} | {analysis_status} | {paper.original_filename} |")
        md.append("\n---\n")

        # 4. Individual Paper Analysis (Expanded)
        md.append("## 3. Individual Paper Analysis")
        if not completed_papers:
            md.append("No completed paper analyses available.")
        else:
            for p_idx, p in enumerate(completed_papers, 1):
                a = p.analysis
                if not a:
                    continue
                md.append(f"### 3.{p_idx}. {p.title}")
                
                # Research Context
                rc = a.research_context or {}
                md.append(f"\n**Research Context:**")
                md.append(f"- **Domain:** {rc.get('domain') or 'Not clearly established'}")
                md.append(f"- **Subdomain:** {rc.get('subdomain') or 'Not clearly established'}")
                if rc.get('research_problem'):
                    md.append(f"- **Research Problem:** {rc.get('research_problem')}")
                md.append(f"- **Research Task:** {rc.get('research_task') or 'Not clearly established'}")
                if rc.get('application_area'):
                    md.append(f"- **Application Area:** {rc.get('application_area')}")
                if rc.get('keywords'):
                    keywords = rc.get('keywords', [])
                    if isinstance(keywords, list) and keywords:
                        md.append(f"- **Keywords:** {', '.join(keywords)}")
                
                # Summary
                md.append(f"\n**Summary:**\n\n{a.summary or 'Not available.'}")
                
                # Objectives
                if a.objectives:
                    md.append("\n**Research Objectives:**")
                    for obj in a.objectives:
                        md.append(f"- {obj}")
                
                # Methodology
                md.append(f"\n**Methodology:**\n\n{a.methodology or 'Not available.'}")
                
                # Algorithms/Models
                if a.algorithms:
                    md.append("\n**Algorithms & Models:**")
                    for alg in a.algorithms:
                        md.append(f"- {alg}")
                
                # Datasets
                if a.datasets:
                    md.append("\n**Datasets:**")
                    for ds in a.datasets:
                        md.append(f"- {ds}")
                else:
                    md.append("\n**Datasets:** Not clearly established")
                
                # Key Findings
                md.append("\n**Key Findings:**")
                if a.key_findings:
                    for f in a.key_findings:
                        md.append(f"- {f}")
                else:
                    md.append("- No key findings extracted.")
                
                # Limitations
                md.append("\n**Limitations:**")
                if a.limitations:
                    for l in a.limitations:
                        md.append(f"- {l}")
                else:
                    md.append("- No limitations identified.")
                
                # Future Work
                md.append("\n**Future Work:**")
                if a.future_work:
                    for fw in a.future_work:
                        md.append(f"- {fw}")
                else:
                    md.append("- No future work directions identified.")
                
                md.append("")  # spacing between papers
                
        md.append("\n---\n")

        # 5. Cross-Paper / Combined Analysis (LLM-generated)
        md.append("## 4. Cross-Paper Analysis")
        md.append(llm_cross_paper)
        md.append("\n---\n")

        # 6. Research Gap Analysis & Evidence
        md.append("## 5. Research Gap Analysis & Evidence Trace")
        if not latest_gap_report or not latest_gap_report.gaps:
            md.append("No research gaps were detected or gap detection has not been completed.")
        else:
            for i, gap in enumerate(latest_gap_report.gaps):
                md.append(f"### 5.{i+1}. Gap: {gap.title}")
                md.append(f"\n**Category:** {gap.category} | **Impact Score:** {gap.impact_score:.2f}")
                md.append(f"\n**Description:**\n\n{gap.description}")
                
                if gap.gap_details:
                    details = gap.gap_details
                    
                    # Problem Statement
                    if details.get('problem_statement') and details.get('problem_statement') != 'N/A':
                        md.append(f"\n**Problem Statement:**\n\n{details.get('problem_statement')}")
                    
                    # Existing Literature
                    if details.get('existing_literature_shows') and details.get('existing_literature_shows') != 'N/A':
                        md.append(f"\n**Existing Literature Shows:**\n\n{details.get('existing_literature_shows')}")
                    
                    # Cross-Paper Synthesis
                    if details.get('cross_paper_synthesis') and details.get('cross_paper_synthesis') != 'N/A':
                        md.append(f"\n**Cross-Paper Synthesis:**\n\n{details.get('cross_paper_synthesis')}")
                    
                    # What is Missing
                    if details.get('what_is_missing') and details.get('what_is_missing') != 'N/A':
                        md.append(f"\n**What is Missing:**\n\n{details.get('what_is_missing')}")
                    
                    # Why This Matters
                    if details.get('why_this_matters') and details.get('why_this_matters') != 'N/A':
                        md.append(f"\n**Why This Matters:**\n\n{details.get('why_this_matters')}")
                    
                    # Proposed Research Direction
                    if details.get('proposed_direction') and details.get('proposed_direction') != 'N/A':
                        md.append(f"\n**Proposed Research Direction:**\n\n{details.get('proposed_direction')}")
                    
                    # Step-by-Step Research Plan
                    plan = details.get('step_by_step_plan', [])
                    if plan and isinstance(plan, list) and len(plan) > 0:
                        md.append("\n**Step-by-Step Research Plan:**")
                        for step_idx, step in enumerate(plan, 1):
                            md.append(f"{step_idx}. {step}")
                    
                    # Suggested Methodology
                    if details.get('suggested_methodology') and details.get('suggested_methodology') != 'N/A':
                        md.append(f"\n**Suggested Methodology:**\n\n{details.get('suggested_methodology')}")
                    
                    # Suggested Datasets
                    datasets = details.get('suggested_datasets', [])
                    if datasets and isinstance(datasets, list) and len(datasets) > 0:
                        md.append("\n**Suggested Datasets:**")
                        for ds in datasets:
                            md.append(f"- {ds}")
                    
                    # Evaluation Metrics
                    metrics = details.get('evaluation_metrics', [])
                    if metrics and isinstance(metrics, list) and len(metrics) > 0:
                        md.append("\n**Evaluation Metrics:**")
                        for m in metrics:
                            md.append(f"- {m}")
                    
                    # Expected Contribution
                    if details.get('expected_contribution') and details.get('expected_contribution') != 'N/A':
                        md.append(f"\n**Expected Contribution:**\n\n{details.get('expected_contribution')}")
                    
                    # Uncertainty Notes
                    if details.get('uncertainty_notes') and details.get('uncertainty_notes') != 'N/A':
                        md.append(f"\n**Uncertainty Notes:**\n\n{details.get('uncertainty_notes')}")
                    
                    # Grounding Metrics
                    gm = details.get('grounding_metrics', {})
                    if gm:
                        md.append("\n**Grounding Metrics (Heuristic):**")
                        md.append(f"- Grounding Score: {gm.get('grounding_score', 0):.2f}")
                        md.append(f"- Evidence Coverage: {gm.get('evidence_coverage', 0):.2f}")
                        md.append(f"- Citation Support: {gm.get('citation_support', 0):.2f}")
                        md.append(f"- Retrieval Relevance: {gm.get('retrieval_relevance', 0):.2f}")
                        md.append(f"- Cross-Paper Support: {gm.get('cross_paper_support', 0):.2f}")
                        if gm.get('contradiction_indicator'):
                            md.append(f"- Contradiction Indicator: {gm.get('contradiction_indicator')}")

                # Suggested Directions (top-level)
                if gap.suggested_directions:
                    md.append("\n**Suggested Research Directions:**")
                    for d in gap.suggested_directions:
                        md.append(f"- {d}")

                # Evidence Trace
                md.append("\n#### Evidence Trace")
                if gap.supporting_evidence:
                    for ev_idx, ev in enumerate(gap.supporting_evidence, 1):
                        paper_title = ev.get('paper_title', 'Unknown') if isinstance(ev, dict) else getattr(ev, 'paper_title', 'Unknown')
                        ev_type = ev.get('evidence_type', 'Unknown') if isinstance(ev, dict) else getattr(ev, 'evidence_type', 'Unknown')
                        snippet = ev.get('text_snippet', '') if isinstance(ev, dict) else getattr(ev, 'text_snippet', '')
                        explanation = ev.get('explanation', '') if isinstance(ev, dict) else getattr(ev, 'explanation', '')
                        section = ev.get('section_location', None) if isinstance(ev, dict) else getattr(ev, 'section_location', None)
                        
                        snippet_clean = snippet.replace('\n', ' ').strip() if snippet else ''
                        
                        md.append(f"\n**Evidence {ev_idx}:**")
                        md.append(f"- **Paper:** {paper_title}")
                        md.append(f"- **Type:** {ev_type}")
                        if section:
                            md.append(f"- **Section:** {section}")
                        
                        if snippet_clean:
                            md.append(f"\n> \"{snippet_clean}\"")
                        
                        if explanation:
                            md.append(f"\n*Explanation:* {explanation}")
                else:
                    md.append("No explicit evidence mapped for this gap.")
                
                md.append("")  # spacing between gaps
                    
        md.append("\n---\n")

        # 7. Overall Research Synthesis (LLM-generated)
        md.append("## 6. Overall Research Synthesis")
        md.append(llm_synthesis)
        md.append("\n---\n")

        # 8. Limitations of This Report
        md.append("## 7. Limitations of This Report")
        md.append("- This report is based exclusively on the uploaded and analyzed papers — it does not represent the entire body of literature on the topic.")
        md.append("- Results depend on PDF text extraction quality; scanned PDFs or image-heavy papers may have incomplete text extraction.")
        md.append("- Research gap identification is evidence-grounded but does not establish scientific novelty or correctness — independent verification is recommended.")
        md.append("- Grounding metrics are heuristic evaluation measures derived from text matching and are not a substitute for expert peer review.")
        md.append("- The proposed research directions and step-by-step plans are AI-generated suggestions intended to inspire further investigation, not definitive research protocols.")
        md.append("- The system does not claim exhaustive coverage of the entire scientific literature in any domain.")
        md.append("\n---\n")

        # 9. Conclusion
        md.append("## 8. Conclusion")
        md.append("This report provides a comprehensive analysis of the uploaded research corpus, synthesizing individual paper contributions, cross-paper themes, and evidence-grounded research gaps. Each identified gap includes traceable evidence from the analyzed papers, proposed research directions with actionable steps, and heuristic grounding metrics to assess the strength of the evidence. The report is intended to support researchers in identifying promising avenues for future investigation within the analyzed domain.")

        return "\n".join(md)

    def generate_report(self, report_id: uuid.UUID, project_id: uuid.UUID, db_session: Session, operation_id: Optional[str] = None):
        """Generates the full report synchronously. Expected to run in a thread."""
        registry = get_operation_registry()

        def _check_cancel():
            if operation_id and registry.is_cancelled(operation_id):
                raise OperationCancelledException("Report generation cancelled by user.")

        try:
            if operation_id:
                registry.set_status(operation_id, OperationState.RUNNING, "Gathering project data...")

            project = db_session.query(Project).filter(Project.id == project_id).first()
            if not project:
                raise ValueError("Project not found.")

            report_record = db_session.query(ProjectReport).filter(ProjectReport.id == report_id).first()
            if not report_record:
                raise ValueError("Report record not found.")

            report_record.status = ReportState.RUNNING
            if operation_id:
                report_record.operation_id = operation_id
            db_session.commit()

            latest_gap_report = (
                db_session.query(ResearchGapReport)
                .filter(ResearchGapReport.project_id == project_id, ResearchGapReport.status == "COMPLETED")
                .order_by(ResearchGapReport.created_at.desc())
                .first()
            )

            completed_papers = [p for p in project.papers if p.analysis and p.analysis.analysis_status == "COMPLETED"]

            _check_cancel()

            if operation_id:
                registry.set_status(operation_id, OperationState.RUNNING, "Synthesizing cross-paper insights (LLM)...")

            # Prepare comprehensive LLM context — include all analysis data
            context_parts = []
            for p in completed_papers:
                if not p.analysis:
                    continue
                a = p.analysis
                rc = a.research_context or {}
                
                objectives_str = '; '.join(map(str, a.objectives or []))
                key_findings_str = '; '.join(map(str, a.key_findings or []))
                limitations_str = '; '.join(map(str, a.limitations or []))
                future_work_str = '; '.join(map(str, a.future_work or []))
                algorithms_str = ', '.join(map(str, a.algorithms or []))
                datasets_str = ', '.join(map(str, a.datasets or []))
                
                context_parts.append(
                    f"=== Paper: {p.title} ===\n"
                    f"Domain: {rc.get('domain', 'N/A')} | Subdomain: {rc.get('subdomain', 'N/A')}\n"
                    f"Research Problem: {rc.get('research_problem', 'N/A')}\n"
                    f"Summary: {a.summary or 'N/A'}\n"
                    f"Objectives: {objectives_str or 'N/A'}\n"
                    f"Methodology: {a.methodology or 'N/A'}\n"
                    f"Algorithms/Models: {algorithms_str or 'N/A'}\n"
                    f"Datasets: {datasets_str or 'N/A'}\n"
                    f"Key Findings: {key_findings_str or 'N/A'}\n"
                    f"Limitations: {limitations_str or 'N/A'}\n"
                    f"Future Work: {future_work_str or 'N/A'}\n"
                )
            
            gap_parts = []
            if latest_gap_report:
                for g in latest_gap_report.gaps:
                    gap_detail_text = ""
                    if g.gap_details:
                        d = g.gap_details
                        gap_detail_text = (
                            f"\n  Problem: {d.get('problem_statement', 'N/A')}"
                            f"\n  What is Missing: {d.get('what_is_missing', 'N/A')}"
                            f"\n  Why it Matters: {d.get('why_this_matters', 'N/A')}"
                            f"\n  Proposed Direction: {d.get('proposed_direction', 'N/A')}"
                        )
                    gap_parts.append(
                        f"=== Gap: {g.title} ({g.category}) ===\n"
                        f"Description: {g.description}\n"
                        f"Impact Score: {g.impact_score:.2f}"
                        f"{gap_detail_text}\n"
                    )

            bounded_context = (
                "=== ANALYZED PAPERS ===\n" +
                ("\n".join(context_parts) if context_parts else "No completed papers.") +
                "\n\n=== DETECTED RESEARCH GAPS ===\n" +
                ("\n".join(gap_parts) if gap_parts else "No detected gaps.")
            )

            # Generous context limit — 8000 words
            bounded_context = " ".join(bounded_context.split()[:8000])

            llm_summary = "Not generated (insufficient data)."
            llm_cross_paper = "Not generated (insufficient data)."
            llm_synthesis = "Not generated (insufficient data)."

            if completed_papers:
                synthesis_prompt = f"""You are an expert academic research analyst writing a comprehensive research report. Based ONLY on the following context from analyzed papers and detected research gaps, generate three distinct sections. DO NOT invent information, external citations, or data not present in the context.

CONTEXT:
{bounded_context}

OUTPUT FORMAT (write in clean Markdown):
###PART1###
Write a comprehensive executive summary of the research landscape covered by these papers. Cover:
- The overarching research theme and domain
- What the papers collectively study and why it matters
- The major methodological approaches employed across the papers
- Key findings and contributions from the analyzed literature
- The most significant research gaps identified and their implications
- The overall significance of this body of work and where the field is heading

###PART2###
Write a thorough cross-paper analysis. Cover:
- How the papers relate to each other methodologically — compare approaches, architectures, and techniques
- Where findings converge — what do multiple papers agree on?
- Where findings diverge — are there contradictions or different conclusions?
- Complementary contributions — how do different papers fill in each other's gaps?
- Common themes and patterns across the literature
- Shared limitations that appear across multiple papers
- How the collective findings advance understanding of the field

###PART3###
Write a comprehensive research synthesis. Cover:
- The current state of knowledge as established by these papers collectively
- The most critical unresolved challenges and open questions
- How the identified research gaps connect to the broader research landscape
- The most promising and actionable directions for future research
- What impact addressing these gaps would have on the field
- A forward-looking perspective on where this area of research is headed"""
                
                _check_cancel()
                
                # Single LLM call for all three sections
                llm_response = self.llm_service.generate_completion([
                    {"role": "system", "content": "You are an expert academic research analyst. Write detailed, comprehensive, well-structured analysis. Use clear academic language. Be thorough and substantive — not brief or superficial."},
                    {"role": "user", "content": synthesis_prompt}
                ], operation_id=operation_id)
                
                import re
                
                # Debug: save raw LLM response
                with open(os.path.join(self.reports_dir, f"raw_llm_{operation_id}.txt"), "w", encoding="utf-8") as f:
                    f.write(llm_response)

                m1 = re.search(r'(?i)###\s*PART\s*1.*?\n(.*?)(?=###\s*PART\s*2|$)', llm_response, re.DOTALL)
                m2 = re.search(r'(?i)###\s*PART\s*2.*?\n(.*?)(?=###\s*PART\s*3|$)', llm_response, re.DOTALL)
                m3 = re.search(r'(?i)###\s*PART\s*3.*?\n(.*)', llm_response, re.DOTALL)
                
                if m1 or m2 or m3:
                    if m1: llm_summary = m1.group(1).strip()
                    if m2: llm_cross_paper = m2.group(1).strip()
                    if m3: llm_synthesis = m3.group(1).strip()
                else:
                    sum_match = re.search(r'(?i)(?:#+\s*Executive Summary|Summary)(.*?)(?:#+\s*Cross-?Paper Analysis|$)', llm_response, re.DOTALL)
                    cross_match = re.search(r'(?i)(?:#+\s*Cross-?Paper Analysis)(.*?)(?:#+\s*Overall Research Synthesis|#+\s*Research Synthesis|$)', llm_response, re.DOTALL)
                    synth_match = re.search(r'(?i)(?:#+\s*Overall Research Synthesis|#+\s*Research Synthesis)(.*)', llm_response, re.DOTALL)
                    
                    if sum_match or cross_match or synth_match:
                        if sum_match: llm_summary = sum_match.group(1).strip()
                        if cross_match: llm_cross_paper = cross_match.group(1).strip()
                        if synth_match: llm_synthesis = synth_match.group(1).strip()
                    else:
                        llm_summary = llm_response.strip()
                        
            _check_cancel()
            
            if operation_id:
                registry.set_status(operation_id, OperationState.RUNNING, "Assembling Markdown and rendering PDF...")

            md_content = self._generate_markdown(project, latest_gap_report, llm_summary, llm_cross_paper, llm_synthesis)

            # Save MD
            md_filename = f"report_{report_id}.md"
            md_path = os.path.join(self.reports_dir, md_filename)
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md_content)

            # Convert MD to HTML to PDF
            html_content = markdown.markdown(md_content, extensions=['tables'])
            
            # Add footer with page numbers
            footer_html = '<div id="footerContent" style="text-align: center; font-size: 8pt; color: #999;">Research Gap Analysis Report &bull; <pdf:pagenumber /></div>'
            
            full_html = f"<html><head><style>{PDF_CSS}</style></head><body>{html_content}{footer_html}</body></html>"
            
            pdf_filename = f"report_{report_id}.pdf"
            pdf_path = os.path.join(self.reports_dir, pdf_filename)
            
            _check_cancel()
            
            with open(pdf_path, "wb") as f:
                pisa.CreatePDF(full_html, dest=f)

            # Update DB
            report_record.status = ReportState.COMPLETED
            report_record.file_path_md = md_path
            report_record.file_path_pdf = pdf_path
            report_record.summary = llm_summary[:500] + "..." if len(llm_summary) > 500 else llm_summary
            report_record.completed_at = datetime.now(timezone.utc)
            db_session.commit()

            if operation_id:
                registry.set_status(operation_id, OperationState.COMPLETED)

        except OperationCancelledException as e:
            logger.info(f"Report generation {report_id} cancelled.")
            report_record = db_session.query(ProjectReport).filter(ProjectReport.id == report_id).first()
            if report_record:
                report_record.status = ReportState.CANCELLED
                db_session.commit()
            if operation_id:
                registry.set_status(operation_id, OperationState.CANCELLED)
        except Exception as e:
            logger.error(f"Report generation {report_id} failed: {e}", exc_info=True)
            report_record = db_session.query(ProjectReport).filter(ProjectReport.id == report_id).first()
            if report_record:
                report_record.status = ReportState.FAILED
                report_record.error_message = str(e)
                db_session.commit()
            if operation_id:
                registry.set_status(operation_id, OperationState.FAILED, error_message=str(e))
