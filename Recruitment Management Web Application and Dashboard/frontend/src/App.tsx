import React from "react";
import { api, ApiError } from "./api/client";
import type { CandidateRecord, HealthResponse, JobRecord } from "./types/api";
import { Layout, type NavTab } from "./components/Layout";
import { OverviewPage } from "./pages/OverviewPage";
import { ResumesPage } from "./pages/ResumesPage";
import { JobsPage } from "./pages/JobsPage";
import { CandidatesPage } from "./pages/CandidatesPage";
import { ScreeningPage } from "./pages/ScreeningPage";

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = React.useState<NavTab>("overview");
  const [health, setHealth] = React.useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = React.useState<string | null>(null);
  const [candidates, setCandidates] = React.useState<CandidateRecord[]>([]);
  const [jobs, setJobs] = React.useState<JobRecord[]>([]);
  const [refreshing, setRefreshing] = React.useState(false);
  const [screeningJobId, setScreeningJobId] = React.useState<string | null>(null);

  const refreshAll = React.useCallback(async () => {
    setRefreshing(true);
    try {
      const [h, c, j] = await Promise.all([
        api.health(),
        api.listCandidates(),
        api.listJobs(),
      ]);
      setHealth(h);
      setHealthError(null);
      setCandidates(c.candidates);
      setJobs(j.jobs);
    } catch (err) {
      setHealthError(
        err instanceof ApiError
          ? err.message
          : "Unable to connect to the FastAPI backend."
      );
    } finally {
      setRefreshing(false);
    }
  }, []);

  React.useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  const handleScreenJob = (jobId: string) => {
    setScreeningJobId(jobId);
    setActiveTab("screening");
  };

  return (
    <Layout
      activeTab={activeTab}
      onSelectTab={setActiveTab}
      health={health}
      healthError={healthError}
      onRefresh={() => void refreshAll()}
      refreshing={refreshing}
    >
      {activeTab === "overview" && (
        <OverviewPage
          health={health}
          healthError={healthError}
          candidates={candidates}
          jobs={jobs}
          onNavigate={setActiveTab}
          onScreenJob={handleScreenJob}
        />
      )}

      {activeTab === "resumes" && (
        <ResumesPage
          maxSizeMb={health?.max_upload_size_mb ?? 10}
          maxFiles={health?.max_upload_files ?? 20}
          onUploadComplete={refreshAll}
        />
      )}

      {activeTab === "jobs" && (
        <JobsPage
          jobs={jobs}
          onRefresh={refreshAll}
          onScreenJob={handleScreenJob}
        />
      )}

      {activeTab === "candidates" && (
        <CandidatesPage
          candidates={candidates}
          onRefresh={refreshAll}
          onGoUpload={() => setActiveTab("resumes")}
        />
      )}

      {activeTab === "screening" && (
        <ScreeningPage
          jobs={jobs}
          candidates={candidates}
          initialJobId={screeningJobId}
          onRefreshCounts={refreshAll}
          onGoJobs={() => setActiveTab("jobs")}
          onGoResumes={() => setActiveTab("resumes")}
        />
      )}
    </Layout>
  );
};

export default App;
