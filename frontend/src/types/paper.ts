export type ProcessingStatus = 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED';

export interface PaperRead {
  id: string;
  project_id: string;
  title: string;
  original_filename: string;
  file_path: string;
  extracted_text: string | null;
  page_count: number | null;
  processing_status: ProcessingStatus;
  processing_error: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaperList {
  id: string;
  project_id: string;
  title: string;
  original_filename: string;
  page_count: number | null;
  processing_status: ProcessingStatus;
  created_at: string;
  updated_at: string;
}
