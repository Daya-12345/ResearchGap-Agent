export interface ProjectReport {
  id: string;
  project_id: string;
  operation_id?: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  error_message?: string;
  summary?: string;
  file_path_pdf?: string;
  file_path_md?: string;
  created_at: string;
  updated_at: string;
  completed_at?: string;
}
