import type {
  CandidateComparisonResponse,
  CandidateListResponse,
  CandidateRecord,
  ErrorResponse,
  HealthResponse,
  JobInput,
  JobListResponse,
  JobRecord,
  JobRequirements,
  ScreeningSummaryResponse,
  UploadBatchResponse,
} from "../types/api";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");

export class ApiError extends Error {
  code: string;
  status: number;
  details: string[];

  constructor(message: string, status: number, code = "API_ERROR", details: string[] = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function parseJsonSafe(res: Response): Promise<unknown> {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, init);
  } catch {
    throw new ApiError(
      `Unable to reach the FastAPI backend at ${API_BASE_URL}. Make sure the server is running.`,
      0,
      "NETWORK_ERROR"
    );
  }

  const data = await parseJsonSafe(response);

  // Special case: /resumes/upload returns 207 (mixed) or 422 (all failed) with valid UploadBatchResponse body
  if (path === "/resumes/upload" && data && typeof data === "object" && "results" in data) {
    return data as T;
  }

  if (!response.ok) {
    const errBody = data as ErrorResponse | null;
    if (errBody && errBody.error) {
      throw new ApiError(
        errBody.error.message || `Request failed (${response.status})`,
        response.status,
        errBody.error.code || "HTTP_ERROR",
        errBody.error.details || []
      );
    }
    throw new ApiError(`Request failed with status ${response.status}.`, response.status);
  }

  return data as T;
}

export const api = {
  health(): Promise<HealthResponse> {
    return request<HealthResponse>("/health");
  },

  uploadResumes(files: File[]): Promise<UploadBatchResponse> {
    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));
    return request<UploadBatchResponse>("/resumes/upload", {
      method: "POST",
      body: formData,
    });
  },

  listCandidates(): Promise<CandidateListResponse> {
    return request<CandidateListResponse>("/candidates");
  },

  getCandidate(candidateId: string): Promise<CandidateRecord> {
    return request<CandidateRecord>(`/candidates/${encodeURIComponent(candidateId)}`);
  },

  deleteCandidate(candidateId: string): Promise<{ deleted: boolean; candidate_id: string }> {
    return request(`/candidates/${encodeURIComponent(candidateId)}`, {
      method: "DELETE",
    });
  },

  listJobs(): Promise<JobListResponse> {
    return request<JobListResponse>("/jobs");
  },

  createJob(payload: JobInput): Promise<JobRecord> {
    return request<JobRecord>("/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  updateJob(jobId: string, payload: Partial<JobInput>): Promise<JobRecord> {
    return request<JobRecord>(`/jobs/${encodeURIComponent(jobId)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  deleteJob(jobId: string): Promise<{ deleted: boolean; job_id: string }> {
    return request(`/jobs/${encodeURIComponent(jobId)}`, {
      method: "DELETE",
    });
  },

  analyzeJob(payload: JobInput): Promise<JobRequirements> {
    return request<JobRequirements>("/jobs/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  screenCandidates(
    jobId: string,
    candidateIds?: string[]
  ): Promise<ScreeningSummaryResponse> {
    return request<ScreeningSummaryResponse>(
      `/jobs/${encodeURIComponent(jobId)}/screen`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(
          candidateIds && candidateIds.length > 0 ? { candidate_ids: candidateIds } : {}
        ),
      }
    );
  },

  getScreeningResults(jobId: string): Promise<ScreeningSummaryResponse> {
    return request<ScreeningSummaryResponse>(
      `/jobs/${encodeURIComponent(jobId)}/results`
    );
  },

  compareCandidates(
    jobId: string,
    candidateIds?: string[]
  ): Promise<CandidateComparisonResponse> {
    return request<CandidateComparisonResponse>(
      `/jobs/${encodeURIComponent(jobId)}/compare`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(
          candidateIds && candidateIds.length > 0 ? { candidate_ids: candidateIds } : {}
        ),
      }
    );
  },
};
