export type ResearchGapCategory =
  | 'METHODOLOGICAL'
  | 'DATASET_EVALUATION'
  | 'RECURRING_LIMITATION'
  | 'FUTURE_WORK_OPPORTUNITY';

export type ReportStatus = 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED';

export interface EvidenceItem {
  paper_id: string;
  paper_title: string;
  evidence_type: string;
  text_snippet: string;
  section_location?: string | null;
  explanation?: string | null;
}

export interface GroundingMetrics {
  evidence_coverage: number;
  citation_support: number;
  retrieval_relevance: number;
  cross_paper_support: number;
  contradiction_indicator: string | null;
  grounding_score: number;
}

export interface DeepResearchGapDetails {
  domain: string;
  subdomain: string;
  problem_statement: string;
  existing_literature_shows: string;
  cross_paper_synthesis: string;
  what_is_missing: string;
  why_this_matters: string;
  proposed_direction: string;
  step_by_step_plan: string[];
  suggested_methodology: string | null;
  suggested_datasets: string[];
  evaluation_metrics: string[];
  expected_contribution: string;
  uncertainty_notes: string | null;
  grounding_metrics?: GroundingMetrics | null;
}

export interface StructuredResearchGap {
  title: string;
  category: ResearchGapCategory | string;
  description: string;
  impact_score: number;
  supporting_evidence: EvidenceItem[];
  suggested_directions: string[];
  gap_details?: DeepResearchGapDetails | null;
}

export interface ResearchGapRead {
  id: string;
  report_id: string;
  title: string;
  category: ResearchGapCategory | string;
  description: string;
  impact_score: number;
  supporting_evidence: EvidenceItem[];
  suggested_directions: string[];
  gap_details?: DeepResearchGapDetails | null;
  created_at: string;
}

export interface ResearchGapReportRead {
  id: string;
  project_id: string;
  summary: string | null;
  total_papers_analyzed: number;
  status: ReportStatus;
  error: string | null;
  gaps: ResearchGapRead[];
  created_at: string;
  updated_at: string;
}
