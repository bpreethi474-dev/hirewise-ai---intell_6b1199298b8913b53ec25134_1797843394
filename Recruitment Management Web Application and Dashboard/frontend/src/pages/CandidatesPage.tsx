import React from "react";
import { Briefcase, GraduationCap, Mail, Phone, Search, Trash2, Users } from "lucide-react";
import { api, ApiError } from "../api/client";
import type { CandidateRecord } from "../types/api";
import { AlertBanner } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { ExtractionStatusBadge } from "../components/StatusBadge";

interface CandidatesPageProps {
  candidates: CandidateRecord[];
  onRefresh: () => Promise<void>;
  onGoUpload: () => void;
}

export const CandidatesPage: React.FC<CandidatesPageProps> = ({
  candidates,
  onRefresh,
  onGoUpload,
}) => {
  const [query, setQuery] = React.useState("");
  const [selectedId, setSelectedId] = React.useState<string | null>(
    candidates[0]?.candidate_id ?? null
  );
  const [error, setError] = React.useState<string | null>(null);

  const filtered = React.useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return candidates;
    return candidates.filter(
      (c) =>
        (c.name ?? "").toLowerCase().includes(q) ||
        c.source_file_name.toLowerCase().includes(q) ||
        c.skills.some((s) => s.toLowerCase().includes(q))
    );
  }, [candidates, query]);

  const selected =
    filtered.find((c) => c.candidate_id === selectedId) ?? filtered[0] ?? null;

  const handleDelete = async (candidateId: string) => {
    setError(null);
    try {
      await api.deleteCandidate(candidateId);
      if (selectedId === candidateId) setSelectedId(null);
      await onRefresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete candidate.");
    }
  };

  if (candidates.length === 0) {
    return (
      <EmptyState
        icon={<Users className="h-6 w-6" />}
        title="No candidates yet"
        description="Upload PDF or DOCX resumes to extract candidate profiles, skills, education, and experience."
        action={
          <button
            type="button"
            onClick={onGoUpload}
            className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Upload Resumes
          </button>
        }
      />
    );
  }

  return (
    <div className="space-y-4">
      {error && <AlertBanner variant="error" message={error} onDismiss={() => setError(null)} />}

      <div className="relative max-w-md">
        <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search by name, skill, or filename..."
          className="w-full rounded-xl border border-slate-300 bg-white pl-9 pr-4 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Directory List */}
        <div className="lg:col-span-1 space-y-2">
          {filtered.map((cand) => {
            const active = selected?.candidate_id === cand.candidate_id;
            return (
              <button
                key={cand.candidate_id}
                type="button"
                onClick={() => setSelectedId(cand.candidate_id)}
                className={`w-full text-left rounded-xl border p-4 transition ${
                  active
                    ? "border-indigo-500 bg-indigo-50/70 shadow-sm"
                    : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="font-semibold text-sm text-slate-900 truncate">
                    {cand.name || "Unnamed Candidate"}
                  </p>
                  <ExtractionStatusBadge status={cand.extraction_status} />
                </div>
                <p className="mt-0.5 text-xs text-slate-500 truncate">{cand.source_file_name}</p>
                <div className="mt-2 flex flex-wrap gap-1">
                  {cand.skills.slice(0, 4).map((skill) => (
                    <span
                      key={skill}
                      className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] text-slate-700"
                    >
                      {skill}
                    </span>
                  ))}
                  {cand.skills.length > 4 && (
                    <span className="text-[11px] text-slate-400">
                      +{cand.skills.length - 4}
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </div>

        {/* Profile Detail */}
        <div className="lg:col-span-2">
          {selected ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-xl font-bold text-slate-900">
                    {selected.name || "Unnamed Candidate"}
                  </h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Source: {selected.source_file_name} · ID:{" "}
                    <code>{selected.candidate_id}</code>
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleDelete(selected.candidate_id)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-red-50 hover:text-red-600"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Delete
                </button>
              </div>

              <div className="flex flex-wrap gap-4 text-sm text-slate-600">
                <span className="inline-flex items-center gap-1.5">
                  <Mail className="h-4 w-4 text-slate-400" />
                  {selected.email || "Not provided"}
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Phone className="h-4 w-4 text-slate-400" />
                  {selected.phone || "Not provided"}
                </span>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                  Extracted Skills ({selected.skills.length})
                </h3>
                {selected.skills.length === 0 ? (
                  <p className="text-sm text-slate-400">No skills extracted.</p>
                ) : (
                  <div className="flex flex-wrap gap-1.5">
                    {selected.skills.map((skill) => (
                      <span
                        key={skill}
                        className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-medium text-indigo-700"
                      >
                        {skill}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2 flex items-center gap-1.5">
                  <Briefcase className="h-3.5 w-3.5" />
                  Experience ({selected.experience.length})
                </h3>
                {selected.experience.length === 0 ? (
                  <p className="text-sm text-slate-400">No experience entries extracted.</p>
                ) : (
                  <div className="space-y-3">
                    {selected.experience.map((exp, idx) => (
                      <div key={idx} className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                        <p className="text-sm font-semibold text-slate-900">
                          {exp.role || "Role unspecified"}
                          {exp.company ? ` — ${exp.company}` : ""}
                        </p>
                        {exp.duration && (
                          <p className="text-xs text-slate-500">{exp.duration}</p>
                        )}
                        {exp.highlights && exp.highlights.length > 0 ? (
                          <ul className="mt-1.5 list-disc list-inside text-xs text-slate-700 space-y-0.5">
                            {exp.highlights.map((h, i) => (
                              <li key={i}>{h}</li>
                            ))}
                          </ul>
                        ) : (
                          exp.raw_text && (
                            <p className="mt-1 text-xs text-slate-600">{exp.raw_text}</p>
                          )
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2 flex items-center gap-1.5">
                  <GraduationCap className="h-3.5 w-3.5" />
                  Education ({selected.education.length})
                </h3>
                {selected.education.length === 0 ? (
                  <p className="text-sm text-slate-400">No education entries extracted.</p>
                ) : (
                  <div className="space-y-2">
                    {selected.education.map((edu, idx) => (
                      <div key={idx} className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                        <p className="text-sm font-semibold text-slate-900">
                          {edu.degree || edu.raw_text || "Education entry"}
                        </p>
                        <p className="text-xs text-slate-500">
                          {[edu.institution, edu.year, edu.gpa ? `GPA: ${edu.gpa}` : null]
                            .filter(Boolean)
                            .join(" · ")}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {selected.warnings.length > 0 && (
                <AlertBanner
                  variant="warning"
                  title="Extraction Warnings"
                  message="Some resume fields were missing or incomplete."
                  details={selected.warnings}
                />
              )}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
};
