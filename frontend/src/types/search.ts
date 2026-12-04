export interface SearchQueryRequest {
  query: string;
  top_k?: number;
  score_threshold?: number;
}

export interface SearchResultItem {
  doc_id: string;
  paper_id: string;
  project_id: string;
  paper_title: string;
  chunk_index: number;
  text: string;
  score: number;
  metadata: Record<string, unknown>;
}

export interface SearchResponse {
  query: string;
  total_results: number;
  results: SearchResultItem[];
}
