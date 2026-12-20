export interface SourceReference {
  document_id: string;
  act_name: string;
  act_number: string | null;
  section_number: number | null;
  section_title: string;
  chapter: string | null;
  gazette_start_page: number | null;
  pdf_start_page: number | null;
  pdf_end_page: number | null;
  source_file: string | null;
  translation_status: string;
  verification_status: string;
  similarity_score: number;
  excerpt: string;
}

export interface RetrievalInfo {
  retrieved_count: number;
  threshold_used: number;
  sufficient_evidence: boolean;
  model_used: string | null;
}

export interface ChatResponse {
  answer: string;
  sources: SourceReference[];
  section_references: string[];
  verification_warnings: string[];
  disclaimer: string;
  retrieval_info: RetrievalInfo;
}

export interface ActSourceSummary {
  act_name: string;
  act_number: string | null;
  section_count: number;
  translation_status: string;
  verification_status: string;
  source_files: string[];
}

export interface SourcesListResponse {
  total_sections: number;
  acts: ActSourceSummary[];
}

export interface HealthResponse {
  status: string;
  environment: string;
  vector_store_ready: boolean;
  indexed_sections: number;
  gemini_configured: boolean;
}
