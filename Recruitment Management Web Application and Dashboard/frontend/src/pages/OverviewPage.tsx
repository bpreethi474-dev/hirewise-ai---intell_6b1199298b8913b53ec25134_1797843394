import React from "react";
import { ArrowRight, Briefcase, FileCheck2, Sparkles, Upload, Users } from "lucide-react";
import type { CandidateRecord, HealthResponse, JobRecord } from "../types/api";
import type { NavTab } from "../components/Layout";
import { AlertBanner } from "../components/AlertBanner";
import { ModeBadge } from "../components/StatusBadge";

interface OverviewPageProps {
  health: HealthResponse | null;
  healthError: string | null;
  candidates: CandidateRecord[];
  jobs: JobRecord[];
  onNavigate: (tab: NavTab) => void;
  onScreenJob: (jobId: string) => void;
}

export const OverviewPage: React.FC<OverviewPageProps> = ({
  health,
  healthError,
  candidates,
  jobs,
  onNavigate,
  onScreenJob,
}) => {
  const totalScreened = health?.counts?.screening_results ?? 0;

  return (
    <div className="space-y-6">
      {healthError && (
        <AlertBanner variant="error" title="Backend Connection Issue" message={healthError} />
      )}

      <AlertBanner
        variant="review"
        title="Human-in-the-Loop Recruitment Support"
        message="HireWise AI extracts structured candidate evidence and computes transparent relevance scores to assist recruiter review. All final hiring decisions must be made by recruiters."
      />

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Candidates
            </span>
            <Users className="h-5 w-5 text-indigo-600" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{candidates.length}</p>
          <p className="mt-1 text-xs text-slate-500">Extracted from PDF / DOCX</p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Active Jobs
            </span>
            <Briefcase className="h-5 w-5 text-indigo-600" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{jobs.length}</p>
          <p className="mt-1 text-xs text-slate-500">Open job descriptions</p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Screening Results
            </span>
            <FileCheck2 className="h-5 w-5 text-emerald-600" />
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{totalScreened}</p>
          <p className="mt-1 text-xs text-slate-500">Evaluations persisted in DB</p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              AI Engine
            </span>
            <Sparkles className="h-5 w-5 text-amber-500" />
          </div>
          <div className="mt-3">
            <ModeBadge mode={health?.ai_mode ?? "mock"} />
          </div>
          <p className="mt-2 text-xs text-slate-500 truncate">
            {health?.gemini_model ?? "gemini-2.0-flash"}
          </p>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <button
          type="button"
          onClick={() => onNavigate("resumes")}
          className="group rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm hover:border-indigo-300 hover:shadow transition"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
            <Upload className="h-5 w-5" />
          </div>
          <h3 className="mt-4 font-semibold text-slate-900 flex items-center gap-1.5">
            Upload Resumes
            <ArrowRight className="h-4 w-4 text-slate-400 group-hover:translate-x-0.5 transition" />
          </h3>
          <p className="mt-1 text-sm text-slate-500">
            Batch upload PDF or DOCX resumes to extract skills, education, and experience.
          </p>
        </button>

        <button
          type="button"
          onClick={() => onNavigate("jobs")}
          className="group rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm hover:border-indigo-300 hover:shadow transition"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
            <Briefcase className="h-5 w-5" />
          </div>
          <h3 className="mt-4 font-semibold text-slate-900 flex items-center gap-1.5">
            Manage Jobs
            <ArrowRight className="h-4 w-4 text-slate-400 group-hover:translate-x-0.5 transition" />
          </h3>
          <p className="mt-1 text-sm text-slate-500">
            Create job descriptions and analyze required skills and experience criteria.
          </p>
        </button>

        <button
          type="button"
          onClick={() => onNavigate("screening")}
          className="group rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm hover:border-indigo-300 hover:shadow transition"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
            <Sparkles className="h-5 w-5" />
          </div>
          <h3 className="mt-4 font-semibold text-slate-900 flex items-center gap-1.5">
            Run AI Screening
            <ArrowRight className="h-4 w-4 text-slate-400 group-hover:translate-x-0.5 transition" />
          </h3>
          <p className="mt-1 text-sm text-slate-500">
            Rank candidates with explainable skill matches, gaps, and side-by-side comparison.
          </p>
        </button>
      </div>

      {/* Recent Lists */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-slate-900">Recent Job Descriptions</h2>
            <button
              type="button"
              onClick={() => onNavigate("jobs")}
              className="text-xs font-medium text-indigo-600 hover:underline"
            >
              View all
            </button>
          </div>
          {jobs.length === 0 ? (
            <p className="text-sm text-slate-500 py-6 text-center">
              No job descriptions yet. Create your first role to start screening.
            </p>
          ) : (
            <div className="divide-y divide-slate-100">
              {jobs.slice(0, 5).map((job) => (
                <div key={job.job_id} className="py-3 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-medium text-sm text-slate-900 truncate">{job.title}</p>
                    <p className="text-xs text-slate-500">
                      {job.required_skills.length} required skills · {job.screened_count} screened
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => onScreenJob(job.job_id)}
                    className="shrink-0 rounded-lg bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
                  >
                    Screen
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-slate-900">Recent Candidates</h2>
            <button
              type="button"
              onClick={() => onNavigate("candidates")}
              className="text-xs font-medium text-indigo-600 hover:underline"
            >
              View all
            </button>
          </div>
          {candidates.length === 0 ? (
            <p className="text-sm text-slate-500 py-6 text-center">
              No resumes uploaded yet. Upload PDF or DOCX files to populate candidates.
            </p>
          ) : (
            <div className="divide-y divide-slate-100">
              {candidates.slice(0, 5).map((cand) => (
                <div key={cand.candidate_id} className="py-3 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-medium text-sm text-slate-900 truncate">
                      {cand.name || "Unnamed Candidate"}
                    </p>
                    <p className="text-xs text-slate-500 truncate">{cand.source_file_name}</p>
                  </div>
                  <span className="shrink-0 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                    {cand.skills.length} skills
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
