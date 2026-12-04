import type { PaperList } from './paper';
import type { ResearchGapReportRead } from './researchGap';

export interface ProjectRead {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectCreate {
  name: string;
  description?: string;
}

export interface ProjectUpdate {
  name?: string;
  description?: string;
}

export interface ProjectStats {
  total_papers: number;
  completed_papers: number;
  failed_papers: number;
  analyzed_papers: number;
  total_research_gaps_detected: number;
}

export interface ProjectSummary {
  project: ProjectRead;
  stats: ProjectStats;
  papers: PaperList[];
  latest_research_gap_report: ResearchGapReportRead | null;
}
