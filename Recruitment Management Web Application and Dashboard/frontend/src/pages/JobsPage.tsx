import React from "react";
import { Briefcase, Loader2, Pencil, Plus, Sparkles, Trash2, Wand2 } from "lucide-react";
import { api, ApiError } from "../api/client";
import type { JobRecord, JobRequirements } from "../types/api";
import { AlertBanner } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";

interface JobsPageProps {
  jobs: JobRecord[];
  onRefresh: () => Promise<void>;
  onScreenJob: (jobId: string) => void;
}

const splitCsv = (raw: string): string[] =>
  raw
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

export const JobsPage: React.FC<JobsPageProps> = ({ jobs, onRefresh, onScreenJob }) => {
  const [title, setTitle] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [requiredSkills, setRequiredSkills] = React.useState("");
  const [preferredSkills, setPreferredSkills] = React.useState("");
  const [minYears, setMinYears] = React.useState("");
  const [editingJobId, setEditingJobId] = React.useState<string | null>(null);

  const [saving, setSaving] = React.useState(false);
  const [analyzing, setAnalyzing] = React.useState(false);
  const [analysis, setAnalysis] = React.useState<JobRequirements | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [success, setSuccess] = React.useState<string | null>(null);

  const resetForm = () => {
    setTitle("");
    setDescription("");
    setRequiredSkills("");
    setPreferredSkills("");
    setMinYears("");
    setEditingJobId(null);
    setAnalysis(null);
  };

  const handleAnalyze = async () => {
    if (!description.trim()) {
      setError("Enter a job description before running analysis.");
      return;
    }
    setAnalyzing(true);
    setError(null);
    try {
      const reqs = await api.analyzeJob({
        title: title.trim() || "Untitled Role",
        description: description.trim(),
        required_skills: splitCsv(requiredSkills),
        preferred_skills: splitCsv(preferredSkills),
        min_years_experience: minYears ? Number(minYears) : null,
      });
      setAnalysis(reqs);
      if (!requiredSkills && reqs.required_skills.length > 0) {
        setRequiredSkills(reqs.required_skills.join(", "));
      }
      if (!preferredSkills && reqs.preferred_skills.length > 0) {
        setPreferredSkills(reqs.preferred_skills.join(", "));
      }
      if (!minYears && reqs.min_years_experience !== null) {
        setMinYears(String(reqs.min_years_experience));
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to analyze job description.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !description.trim()) {
      setError("Job title and description are required.");
      return;
    }
    setSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const payload = {
        title: title.trim(),
        description: description.trim(),
        required_skills: splitCsv(requiredSkills),
        preferred_skills: splitCsv(preferredSkills),
        min_years_experience: minYears ? Number(minYears) : null,
      };
      if (editingJobId) {
        await api.updateJob(editingJobId, payload);
        setSuccess("Job description updated.");
      } else {
        await api.createJob(payload);
        setSuccess("Job description created and analyzed.");
      }
      resetForm();
      await onRefresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save job description.");
    } finally {
      setSaving(false);
    }
  };

  const handleEdit = (job: JobRecord) => {
    setEditingJobId(job.job_id);
    setTitle(job.title);
    setDescription(job.description);
    setRequiredSkills(job.required_skills.join(", "));
    setPreferredSkills(job.preferred_skills.join(", "));
    setMinYears(job.min_years_experience !== null ? String(job.min_years_experience) : "");
    setAnalysis(null);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleDelete = async (jobId: string) => {
    setError(null);
    try {
      await api.deleteJob(jobId);
      if (editingJobId === jobId) resetForm();
      await onRefresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete job.");
    }
  };

  return (
    <div className="space-y-6">
      {error && <AlertBanner variant="error" message={error} onDismiss={() => setError(null)} />}
      {success && (
        <AlertBanner variant="success" message={success} onDismiss={() => setSuccess(null)} />
      )}

      {/* Job Form */}
      <form
        onSubmit={handleSubmit}
        className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4"
      >
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900">
            {editingJobId ? "Edit Job Description" : "Create Job Description"}
          </h2>
          {editingJobId && (
            <button
              type="button"
              onClick={resetForm}
              className="text-xs font-medium text-slate-500 hover:text-slate-800"
            >
              Cancel Edit
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="md:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Job Title *</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Senior Python & FastAPI Engineer"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Min Experience (Years)
            </label>
            <input
              type="number"
              min="0"
              step="0.5"
              value={minYears}
              onChange={(e) => setMinYears(e.target.value)}
              placeholder="e.g. 3"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Job Description *
          </label>
          <textarea
            rows={5}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Paste the full job description including responsibilities, required skills, preferred skills, and education criteria..."
            className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Required Skills (comma-separated, optional)
            </label>
            <input
              type="text"
              value={requiredSkills}
              onChange={(e) => setRequiredSkills(e.target.value)}
              placeholder="Python, FastAPI, PostgreSQL, Docker"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Preferred Skills (comma-separated, optional)
            </label>
            <input
              type="text"
              value={preferredSkills}
              onChange={(e) => setPreferredSkills(e.target.value)}
              placeholder="React, TypeScript, AWS, LangGraph"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
            />
          </div>
        </div>

        {analysis && (
          <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-4 text-xs space-y-1.5">
            <p className="font-semibold text-indigo-900">Extracted Criteria Preview</p>
            <p className="text-indigo-800">
              <strong>Required:</strong>{" "}
              {analysis.required_skills.join(", ") || "None detected"}
            </p>
            <p className="text-indigo-800">
              <strong>Preferred:</strong>{" "}
              {analysis.preferred_skills.join(", ") || "None detected"}
            </p>
            {analysis.education_requirements.length > 0 && (
              <p className="text-indigo-800">
                <strong>Education:</strong> {analysis.education_requirements.join(", ")}
              </p>
            )}
          </div>
        )}

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-60"
          >
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
            {editingJobId ? "Update Job" : "Save Job Description"}
          </button>

          <button
            type="button"
            onClick={handleAnalyze}
            disabled={analyzing}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            {analyzing ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Wand2 className="h-4 w-4 text-indigo-600" />
            )}
            Analyze JD
          </button>
        </div>
      </form>

      {/* Jobs List */}
      <div className="space-y-4">
        <h2 className="text-base font-semibold text-slate-900">
          Saved Job Descriptions ({jobs.length})
        </h2>
        {jobs.length === 0 ? (
          <EmptyState
            icon={<Briefcase className="h-6 w-6" />}
            title="No job descriptions yet"
            description="Create a job description above to analyze requirements and screen candidates."
          />
        ) : (
          <div className="grid grid-cols-1 gap-4">
            {jobs.map((job) => (
              <div
                key={job.job_id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="text-base font-semibold text-slate-900">{job.title}</h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      ID: <code className="text-[11px]">{job.job_id}</code> · {job.screened_count}{" "}
                      candidate(s) screened
                      {job.min_years_experience !== null
                        ? ` · ${job.min_years_experience}+ yrs`
                        : ""}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => onScreenJob(job.job_id)}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                    >
                      <Sparkles className="h-3.5 w-3.5" />
                      Screen Candidates
                    </button>
                    <button
                      type="button"
                      onClick={() => handleEdit(job)}
                      className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50"
                      aria-label="Edit job"
                    >
                      <Pencil className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(job.job_id)}
                      className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-red-50 hover:text-red-600"
                      aria-label="Delete job"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                <p className="text-sm text-slate-600 line-clamp-2">{job.description}</p>

                <div className="flex flex-wrap gap-1.5">
                  {job.required_skills.map((skill) => (
                    <span
                      key={`req-${skill}`}
                      className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-medium text-indigo-700"
                    >
                      {skill}
                    </span>
                  ))}
                  {job.preferred_skills.map((skill) => (
                    <span
                      key={`pref-${skill}`}
                      className="rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-xs font-medium text-slate-600"
                    >
                      {skill} (preferred)
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
