export type ModelMode = "live" | "mock";

export type RecommendationLabel =
  | "strong_match"
  | "good_match"
  | "partial_match"
  | "needs_review"
  | "insufficient_data";

export interface ErrorDetail {
  code: string;
  message: string;
  details: string[];
}

export interface ErrorResponse {
  error: ErrorDetail;
}

export interface HealthResponse {
  status: "ok";
  service: string;
  version: string;
  database_status: "ok" | "error";
  ai_mode: ModelMode;
  gemini_configured: boolean;
  gemini_model: string;
  max_upload_size_mb: number;
  max_upload_files: number;
  allowed_extensions: string[];
  counts: {
    jobs: number;
    candidates: number;
    resumes: number;
    screening_results: number;
  };
}

export interface EducationEntry {
  degree?: string | null;
  institution?: string | null;
  year?: string | null;
  gpa?: string | null;
  raw_text?: string;
}

export interface ExperienceEntry {
  role?: string | null;
  company?: string | null;
  duration?: string | null;
  highlights?: string[];
  raw_text?: string;
}

export interface ProjectEntry {
  name?: string | null;
  description?: string | null;
  technologies?: string[];
  raw_text?: string;
}

export interface CandidateProfile {
  candidate_id: string;
  name: string | null;
  email: string | null;
  phone: string | null;
  skills: string[];
  education: EducationEntry[];
  experience: ExperienceEntry[];
  certifications?: string[];
  projects?: ProjectEntry[];
  source_file_name: string;
  extraction_status: "success" | "partial" | "failed" | string;
  extraction_mode?: string;
  warnings: string[];
}

export interface CandidateRecord extends CandidateProfile {
  file_type?: string | null;
  created_at: string;
  updated_at: string;
}

export interface CandidateListResponse {
  total: number;
  candidates: CandidateRecord[];
}

export interface ResumeUploadItemResult {
  filename: string;
  status: "success" | "partial" | "error";
  file_type?: "pdf" | "docx" | null;
  size_bytes: number;
  storage_reference?: string | null;
  content_hash?: string | null;
  is_duplicate: boolean;
  profile?: CandidateProfile | null;
  warnings: string[];
  error?: ErrorDetail | null;
}

export interface UploadBatchResponse {
  total_files: number;
  succeeded: number;
  partial: number;
  failed: number;
  results: ResumeUploadItemResult[];
}

export interface JobInput {
  job_id?: string;
  title: string;
  description: string;
  required_skills?: string[];
  preferred_skills?: string[];
  education_requirements?: string[];
  experience_requirements?: string | null;
  min_years_experience?: number | null;
  responsibilities?: string[];
  selection_criteria?: string[];
}

export interface JobRequirements {
  job_id: string;
  title: string | null;
  required_skills: string[];
  preferred_skills: string[];
  education_requirements: string[];
  experience_level: string | null;
  min_years_experience: number | null;
  responsibilities: string[];
  selection_criteria: string[];
  warnings: string[];
}

export interface JobRecord {
  job_id: string;
  title: string;
  description: string;
  required_skills: string[];
  preferred_skills: string[];
  education_requirements: string[];
  experience_requirements: string | null;
  min_years_experience: number | null;
  responsibilities: string[];
  selection_criteria: string[];
  warnings: string[];
  screened_count: number;
  created_at: string;
  updated_at: string;
}

export interface JobListResponse {
  total: number;
  jobs: JobRecord[];
}

export interface ScoreBreakdown {
  required_skills_score: number;
  preferred_skills_score: number;
  experience_score: number;
  education_score: number;
  total_score: number;
  weighting_note: string;
}

export interface ExperienceMatch {
  status: string;
  required_min_years?: number | null;
  candidate_estimated_years?: number | null;
  relevant_highlights: string[];
  notes: string;
}

export interface EducationMatch {
  status: string;
  required: string[];
  candidate_education: string[];
  notes: string;
}

export interface ScreeningResult {
  candidate_id: string;
  job_id: string;
  relevance_score: number;
  matching_skills: string[];
  missing_skills: string[];
  matching_preferred_skills: string[];
  missing_preferred_skills: string[];
  relevant_experience: string[];
  explanation: string;
  model_mode: ModelMode;
  review_required: boolean;
  recommendation: RecommendationLabel;
  recommendation_rationale: string;
  strengths: string[];
  gaps: string[];
  score_breakdown?: ScoreBreakdown | null;
  experience_match?: ExperienceMatch | null;
  education_match?: EducationMatch | null;
  warnings: string[];
  candidate_name?: string | null;
  source_file_name?: string | null;
  screened_at?: string | null;
}

export interface ScreeningSummaryResponse {
  job_id: string;
  job_title?: string | null;
  total_candidates: number;
  model_mode: ModelMode;
  review_required: boolean;
  results: ScreeningResult[];
}

export interface CandidateComparisonItem {
  rank: number;
  candidate_id: string;
  relevance_score: number;
  recommendation: RecommendationLabel;
  matching_skills: string[];
  missing_skills: string[];
  matching_preferred_skills: string[];
  explanation: string;
  model_mode: ModelMode;
  review_required: boolean;
}

export interface CandidateComparisonResponse {
  job_id: string;
  model_mode: ModelMode;
  review_required: boolean;
  shared_matching_skills: string[];
  items: CandidateComparisonItem[];
}
