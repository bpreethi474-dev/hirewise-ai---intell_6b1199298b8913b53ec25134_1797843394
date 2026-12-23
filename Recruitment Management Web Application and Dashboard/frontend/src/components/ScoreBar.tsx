import React from "react";
import type { ScoreBreakdown } from "../types/api";

interface ScoreBarProps {
  score: number;
  label?: string;
  max?: number;
  showValue?: boolean;
}

export const ScoreBar: React.FC<ScoreBarProps> = ({
  score,
  label,
  max = 100,
  showValue = true,
}) => {
  const pct = Math.max(0, Math.min(100, (score / max) * 100));
  const color =
    pct >= 75
      ? "bg-emerald-500"
      : pct >= 50
        ? "bg-indigo-500"
        : pct >= 30
          ? "bg-amber-500"
          : "bg-rose-500";

  return (
    <div className="w-full">
      {(label || showValue) && (
        <div className="flex items-center justify-between text-xs mb-1">
          {label && <span className="text-slate-600 font-medium">{label}</span>}
          {showValue && (
            <span className="font-semibold text-slate-800">
              {score.toFixed(1)} / {max}
            </span>
          )}
        </div>
      )}
      <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-300 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
};

export const ScoreBreakdownPanel: React.FC<{ breakdown: ScoreBreakdown }> = ({
  breakdown,
}) => (
  <div className="space-y-2.5 rounded-lg bg-slate-50 border border-slate-200 p-3">
    <p className="text-xs font-semibold text-slate-700 uppercase tracking-wide">
      Score Breakdown (Decision Support)
    </p>
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <ScoreBar label="Required Skills (55%)" score={breakdown.required_skills_score} max={55} />
      <ScoreBar label="Preferred Skills (15%)" score={breakdown.preferred_skills_score} max={15} />
      <ScoreBar label="Experience (20%)" score={breakdown.experience_score} max={20} />
      <ScoreBar label="Education (10%)" score={breakdown.education_score} max={10} />
    </div>
    <p className="text-[11px] text-slate-500">{breakdown.weighting_note}</p>
  </div>
);
