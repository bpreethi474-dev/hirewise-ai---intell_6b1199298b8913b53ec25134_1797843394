import React from "react";
import type { ModelMode, RecommendationLabel } from "../types/api";

export const ModeBadge: React.FC<{ mode: ModelMode }> = ({ mode }) =>
  mode === "live" ? (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800 border border-emerald-200">
      <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
      Gemini Live
    </span>
  ) : (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800 border border-amber-200">
      <span className="h-1.5 w-1.5 rounded-full bg-amber-500" />
      Mock Mode
    </span>
  );

const REC_STYLES: Record<RecommendationLabel, { label: string; cls: string }> = {
  strong_match: {
    label: "Strong Match",
    cls: "bg-emerald-100 text-emerald-800 border-emerald-200",
  },
  good_match: {
    label: "Good Match",
    cls: "bg-indigo-100 text-indigo-800 border-indigo-200",
  },
  partial_match: {
    label: "Partial Match",
    cls: "bg-amber-100 text-amber-800 border-amber-200",
  },
  needs_review: {
    label: "Needs Review",
    cls: "bg-slate-100 text-slate-700 border-slate-200",
  },
  insufficient_data: {
    label: "Insufficient Data",
    cls: "bg-rose-100 text-rose-800 border-rose-200",
  },
};

export const RecommendationBadge: React.FC<{ recommendation: RecommendationLabel }> = ({
  recommendation,
}) => {
  const meta = REC_STYLES[recommendation] ?? REC_STYLES.needs_review;
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta.cls}`}
    >
      {meta.label}
    </span>
  );
};

export const ExtractionStatusBadge: React.FC<{ status: string }> = ({ status }) => {
  if (status === "success") {
    return (
      <span className="inline-flex items-center rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
        Parsed
      </span>
    );
  }
  if (status === "partial") {
    return (
      <span className="inline-flex items-center rounded-full bg-amber-50 border border-amber-200 px-2.5 py-0.5 text-xs font-medium text-amber-700">
        Partial
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full bg-red-50 border border-red-200 px-2.5 py-0.5 text-xs font-medium text-red-700">
      Failed
    </span>
  );
};
