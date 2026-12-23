import React from "react";
import { ChevronDown, ChevronUp, GitCompare, Loader2, Play, Sparkles } from "lucide-react";
import { api, ApiError } from "../api/client";
import type {
  CandidateComparisonResponse,
  CandidateRecord,
  JobRecord,
  ScreeningSummaryResponse,
} from "../types/api";
import { AlertBanner } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { ScoreBar, ScoreBreakdownPanel } from "../components/ScoreBar";
import { ModeBadge, RecommendationBadge } from "../components/StatusBadge";

interface ScreeningPageProps {
  jobs: JobRecord[];
  candidates: CandidateRecord[];
  initialJobId: string | null;
  onRefreshCounts: () => Promise<void>;
  onGoJobs: () => void;
  onGoResumes: () => void;
}

export const ScreeningPage: React.FC<ScreeningPageProps> = ({
  jobs,
  candidates,
  initialJobId,
  onRefreshCounts,
  onGoJobs,
  onGoResumes,
}) => {
  const [selectedJobId, setSelectedJobId] = React.useState<string>(
    initialJobId || jobs[0]?.job_id || ""
  );
  const [summary, setSummary] = React.useState<ScreeningSummaryResponse | null>(null);
  const [comparison, setComparison] = React.useState<CandidateComparisonResponse | null>(null);
  const [expandedId, setExpandedId] = React.useState<string | null>(null);
  const [loadingResults, setLoadingResults] = React.useState(false);
  const [running, setRunning] = React.useState(false);
  const [comparing, setComparing] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (initialJobId) {
      setSelectedJobId(initialJobId);
    } else if (!selectedJobId && jobs[0]) {
      setSelectedJobId(jobs[0].job_id);
    }
  }, [initialJobId, jobs, selectedJobId]);

  const loadResults = React.useCallback(async (jobId: string) => {
    if (!jobId) {
      setSummary(null);
      return;
    }
    setLoadingResults(true);
    setError(null);
    setComparison(null);
    try {
      const data = await api.getScreeningResults(jobId);
      setSummary(data);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to load screening results."
      );
    } finally {
      setLoadingResults(false);
    }
  }, []);

  React.useEffect(() => {
    if (selectedJobId) {
      void loadResults(selectedJobId);
    }
  }, [selectedJobId, loadResults]);

  const handleRunScreening = async () => {
    if (!selectedJobId) return;
    setRunning(true);
    setError(null);
    setComparison(null);
    try {
      await api.screenCandidates(selectedJobId);
      await loadResults(selectedJobId);
      await onRefreshCounts();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to run AI screening.");
    } finally {
      setRunning(false);
    }
  };

  const handleCompare = async () => {
    if (!selectedJobId) return;
    setComparing(true);
    setError(null);
    try {
      const data = await api.compareCandidates(selectedJobId);
      setComparison(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to compare candidates.");
    } finally {
      setComparing(false);
    }
  };

  if (jobs.length === 0) {
    return (
      <EmptyState
        icon={<Sparkles className="h-6 w-6" />}
        title="No job descriptions available"
        description="Create at least one job description before running AI candidate screening."
        action={
          <button
            type="button"
            onClick={onGoJobs}
            className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Create Job Description
          </button>
        }
      />
    );
  }

  return (
    <div className="space-y-6">
      {error && <AlertBanner variant="error" message={error} onDismiss={() => setError(null)} />}

      <AlertBanner
        variant="review"
        title="Recruiter Review Required"
        message="Scores and AI summaries are explainable decision support only. Always verify evidence directly against each candidate's resume before making hiring decisions."
      />

      {/* Controls Bar */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div className="flex-1 min-w-0">
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Select Job Description
          </label>
          <select
            value={selectedJobId}
            onChange={(e) => setSelectedJobId(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
          >
            {jobs.map((job) => (
              <option key={job.job_id} value={job.job_id}>
                {job.title} ({job.required_skills.length} req skills · {job.screened_count}{" "}
                screened)
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={handleRunScreening}
            disabled={running || candidates.length === 0}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-60"
          >
            {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            {running ? "Screening..." : `Screen All (${candidates.length})`}
          </button>

          <button
            type="button"
            onClick={handleCompare}
            disabled={comparing || candidates.length < 2}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            {comparing ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <GitCompare className="h-4 w-4 text-indigo-600" />
            )}
            Compare Side-by-Side
          </button>
        </div>
      </div>

      {/* No candidates warning */}
      {candidates.length === 0 && (
        <AlertBanner
          variant="warning"
          title="No candidates uploaded"
          message="Upload at least one PDF or DOCX resume before running screening."
        />
      )}

      {/* Side-by-Side Comparison */}
      {comparison && comparison.items.length > 0 && (
        <div className="rounded-2xl border border-indigo-200 bg-white p-6 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-semibold text-slate-900">
              Side-by-Side Candidate Comparison
            </h3>
            <ModeBadge mode={comparison.model_mode} />
          </div>

          {comparison.shared_matching_skills.length > 0 && (
            <p className="text-xs text-slate-600">
              <strong>Shared matching skills:</strong>{" "}
              {comparison.shared_matching_skills.join(", ")}
            </p>
          )}

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                  <th className="py-2 pr-4">Rank</th>
                  <th className="py-2 pr-4">Candidate ID</th>
                  <th className="py-2 pr-4">Score</th>
                  <th className="py-2 pr-4">Recommendation</th>
                  <th className="py-2 pr-4">Matching Skills</th>
                  <th className="py-2">Missing Skills</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {comparison.items.map((item) => (
                  <tr key={item.candidate_id}>
                    <td className="py-3 pr-4 font-bold text-slate-800">#{item.rank}</td>
                    <td className="py-3 pr-4 font-mono text-xs text-slate-700">
                      {item.candidate_id}
                    </td>
                    <td className="py-3 pr-4 font-semibold text-slate-900">
                      {item.relevance_score.toFixed(1)}
                    </td>
                    <td className="py-3 pr-4">
                      <RecommendationBadge recommendation={item.recommendation} />
                    </td>
                    <td className="py-3 pr-4 text-xs text-emerald-700">
                      {item.matching_skills.join(", ") || "—"}
                    </td>
                    <td className="py-3 text-xs text-rose-700">
                      {item.missing_skills.join(", ") || "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Results List */}
      {loadingResults ? (
        <div className="flex items-center justify-center py-12 text-slate-500 gap-2 text-sm">
          <Loader2 className="h-5 w-5 animate-spin text-indigo-600" />
          Loading screening results...
        </div>
      ) : !summary || summary.results.length === 0 ? (
        <EmptyState
          icon={<Sparkles className="h-6 w-6" />}
          title="No screening results for this job yet"
          description="Click 'Screen All' above to evaluate candidates using the LangGraph AI screening workflow."
          action={
            candidates.length === 0 ? (
              <button
                type="button"
                onClick={onGoResumes}
                className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                Upload Resumes First
              </button>
            ) : undefined
          }
        />
      ) : (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-slate-900">
              Ranked Candidates ({summary.total_candidates})
            </h2>
            <ModeBadge mode={summary.model_mode} />
          </div>

          {summary.results.map((res, idx) => {
            const isExpanded = expandedId === res.candidate_id;
            return (
              <div
                key={res.candidate_id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
              >
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div className="flex items-start gap-3 min-w-0">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-900 text-sm font-bold text-white">
                      #{idx + 1}
                    </div>
                    <div className="min-w-0">
                      <h3 className="text-base font-semibold text-slate-900 truncate">
                        {res.candidate_name || res.candidate_id}
                      </h3>
                      <p className="text-xs text-slate-500 truncate">
                        {res.source_file_name || `ID: ${res.candidate_id}`}
                      </p>
                      <div className="mt-2 flex flex-wrap items-center gap-2">
                        <RecommendationBadge recommendation={res.recommendation} />
                        <ModeBadge mode={res.model_mode} />
                      </div>
                    </div>
                  </div>

                  <div className="w-full md:w-56 shrink-0">
                    <ScoreBar score={res.relevance_score} label="Relevance Score" max={100} />
                  </div>
                </div>

                {/* Summary */}
                <p className="text-sm text-slate-700 leading-relaxed">{res.explanation}</p>

                {/* Skill Chips */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <p className="text-xs font-semibold text-emerald-700 uppercase tracking-wide mb-1.5">
                      Matching Skills ({res.matching_skills.length})
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {res.matching_skills.length > 0 ? (
                        res.matching_skills.map((skill) => (
                          <span
                            key={skill}
                            className="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-xs font-medium text-emerald-800"
                          >
                            {skill}
                          </span>
                        ))
                      ) : (
                        <span className="text-xs text-slate-400">None matched</span>
                      )}
                    </div>
                  </div>
                  <div>
                    <p className="text-xs font-semibold text-rose-700 uppercase tracking-wide mb-1.5">
                      Missing Required Skills ({res.missing_skills.length})
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {res.missing_skills.length > 0 ? (
                        res.missing_skills.map((skill) => (
                          <span
                            key={skill}
                            className="rounded-full bg-rose-50 border border-rose-200 px-2.5 py-0.5 text-xs font-medium text-rose-800"
                          >
                            {skill}
                          </span>
                        ))
                      ) : (
                        <span className="text-xs text-emerald-700 font-medium">
                          All required skills met
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {/* Expandable Details */}
                <button
                  type="button"
                  onClick={() => setExpandedId(isExpanded ? null : res.candidate_id)}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 hover:text-indigo-800"
                >
                  {isExpanded ? (
                    <>
                      <ChevronUp className="h-4 w-4" /> Hide Detailed Breakdown
                    </>
                  ) : (
                    <>
                      <ChevronDown className="h-4 w-4" /> View Detailed Breakdown & Evidence
                    </>
                  )}
                </button>

                {isExpanded && (
                  <div className="space-y-4 pt-2 border-t border-slate-100">
                    {res.score_breakdown && (
                      <ScoreBreakdownPanel breakdown={res.score_breakdown} />
                    )}

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                      <div className="rounded-lg bg-emerald-50/60 border border-emerald-200 p-3">
                        <p className="font-semibold text-emerald-900 mb-1">Key Strengths</p>
                        {res.strengths.length > 0 ? (
                          <ul className="list-disc list-inside space-y-1 text-emerald-900">
                            {res.strengths.map((s, i) => (
                              <li key={i}>{s}</li>
                            ))}
                          </ul>
                        ) : (
                          <p className="text-emerald-700">No strengths listed.</p>
                        )}
                      </div>

                      <div className="rounded-lg bg-amber-50/60 border border-amber-200 p-3">
                        <p className="font-semibold text-amber-900 mb-1">Identified Gaps</p>
                        {res.gaps.length > 0 ? (
                          <ul className="list-disc list-inside space-y-1 text-amber-900">
                            {res.gaps.map((g, i) => (
                              <li key={i}>{g}</li>
                            ))}
                          </ul>
                        ) : (
                          <p className="text-amber-700">No major gaps identified.</p>
                        )}
                      </div>
                    </div>

                    {res.recommendation_rationale && (
                      <p className="text-xs text-slate-600">
                        <strong>Rationale:</strong> {res.recommendation_rationale}
                      </p>
                    )}

                    {res.warnings.length > 0 && (
                      <p className="text-xs text-amber-700">
                        <strong>Warnings:</strong> {res.warnings.join(" · ")}
                      </p>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
