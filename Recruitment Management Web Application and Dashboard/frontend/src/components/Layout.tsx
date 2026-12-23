import React from "react";
import {
  Briefcase,
  LayoutDashboard,
  RefreshCw,
  Sparkles,
  Upload,
  Users,
  Menu,
  X,
} from "lucide-react";
import type { HealthResponse } from "../types/api";
import { ModeBadge } from "./StatusBadge";

export type NavTab = "overview" | "resumes" | "jobs" | "candidates" | "screening";

interface LayoutProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  health: HealthResponse | null;
  healthError: string | null;
  onRefresh: () => void;
  refreshing: boolean;
  children: React.ReactNode;
}

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: React.ReactNode }> = [
  { id: "overview", label: "Overview", icon: <LayoutDashboard className="h-4 w-4" /> },
  { id: "resumes", label: "Upload Resumes", icon: <Upload className="h-4 w-4" /> },
  { id: "jobs", label: "Job Descriptions", icon: <Briefcase className="h-4 w-4" /> },
  { id: "candidates", label: "Candidates", icon: <Users className="h-4 w-4" /> },
  { id: "screening", label: "AI Screening", icon: <Sparkles className="h-4 w-4" /> },
];

export const Layout: React.FC<LayoutProps> = ({
  activeTab,
  onSelectTab,
  health,
  healthError,
  onRefresh,
  refreshing,
  children,
}) => {
  const [mobileOpen, setMobileOpen] = React.useState(false);

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Mobile backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-slate-900 text-slate-100 flex flex-col transform transition-transform duration-200 lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-5 py-5 border-b border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-indigo-500 flex items-center justify-center font-bold text-white shadow">
              H
            </div>
            <div>
              <p className="font-bold text-base leading-tight tracking-tight">HireWise AI</p>
              <p className="text-[11px] text-slate-400">Recruiter Dashboard</p>
            </div>
          </div>
          <button
            type="button"
            className="lg:hidden text-slate-400 hover:text-white"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV_ITEMS.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onSelectTab(item.id);
                  setMobileOpen(false);
                }}
                className={`w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-indigo-600 text-white shadow-sm"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`}
              >
                {item.icon}
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 text-xs text-slate-400 space-y-2">
          <div className="flex items-center justify-between">
            <span>API Status</span>
            <span
              className={`font-semibold ${
                health && !healthError ? "text-emerald-400" : "text-rose-400"
              }`}
            >
              {health && !healthError ? "Connected" : "Offline"}
            </span>
          </div>
          {health && (
            <div className="flex items-center justify-between">
              <span>Database</span>
              <span className="font-semibold text-slate-200 uppercase">
                {health.database_status}
              </span>
            </div>
          )}
          <p className="text-[11px] text-slate-500 pt-1">
            AI output is decision support only. Recruiters make final hiring decisions.
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-slate-200 bg-white/95 backdrop-blur px-4 sm:px-6 lg:px-8 py-3.5">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden rounded-lg p-1.5 text-slate-600 hover:bg-slate-100"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-lg font-semibold text-slate-900 truncate">
              {NAV_ITEMS.find((n) => n.id === activeTab)?.label}
            </h1>
          </div>

          <div className="flex items-center gap-3">
            {health && <ModeBadge mode={health.ai_mode} />}
            <button
              type="button"
              onClick={onRefresh}
              disabled={refreshing}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
};
