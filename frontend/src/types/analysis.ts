export type AnalysisStatus = 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED';

export interface DomainEvidence {
  snippet: string;
  explanation: string;
}

export interface ResearchContext {
  domain: string | null;
  subdomain: string | null;
  research_problem: string | null;
  research_task: string | null;
  methods: string[];
  application_area: string | null;
  keywords: string[];
  domain_evidence: DomainEvidence[];
}

export interface StructuredPaperExtraction {
  summary: string | null;
  objectives: string[];
  methodology: string | null;
  datasets: string[];
  algorithms: string[];
  key_findings: string[];
  limitations: string[];
  future_work: string[];
  research_context: ResearchContext | null;
}

export interface PaperAnalysisRead {
  id: string;
  paper_id: string;
  summary: string | null;
  objectives: string[];
  methodology: string | null;
  datasets: string[];
  algorithms: string[];
  key_findings: string[];
  limitations: string[];
  future_work: string[];
  research_context: ResearchContext | null;
  analysis_status: AnalysisStatus;
  analysis_error: string | null;
  created_at: string;
  updated_at: string;
}

export interface BatchAnalysisResponse {
  project_id: string;
  total_papers: number;
  completed_papers: number;
  failed_papers: number;
  skipped_papers: number;
  results: PaperAnalysisRead[];
}
