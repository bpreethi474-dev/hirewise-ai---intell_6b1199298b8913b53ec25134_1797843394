import React from "react";
import { CheckCircle2, FileText, Loader2, Trash2, UploadCloud, XCircle } from "lucide-react";
import { api, ApiError } from "../api/client";
import type { UploadBatchResponse } from "../types/api";
import { AlertBanner } from "../components/AlertBanner";
import { ExtractionStatusBadge } from "../components/StatusBadge";

interface ResumesPageProps {
  maxSizeMb: number;
  maxFiles: number;
  onUploadComplete: () => Promise<void>;
}

export const ResumesPage: React.FC<ResumesPageProps> = ({
  maxSizeMb,
  maxFiles,
  onUploadComplete,
}) => {
  const [selectedFiles, setSelectedFiles] = React.useState<File[]>([]);
  const [dragActive, setDragActive] = React.useState(false);
  const [uploading, setUploading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [batchResult, setBatchResult] = React.useState<UploadBatchResponse | null>(null);
  const inputRef = React.useRef<HTMLInputElement | null>(null);

  const addFiles = (incoming: FileList | null) => {
    if (!incoming) return;
    setError(null);
    const list = Array.from(incoming);
    const valid: File[] = [];
    const rejected: string[] = [];

    for (const file of list) {
      const lower = file.name.toLowerCase();
      if (!lower.endsWith(".pdf") && !lower.endsWith(".docx")) {
        rejected.push(`${file.name}: unsupported extension (PDF or DOCX only)`);
        continue;
      }
      if (file.size > maxSizeMb * 1024 * 1024) {
        rejected.push(`${file.name}: exceeds ${maxSizeMb} MB limit`);
        continue;
      }
      valid.push(file);
    }

    if (rejected.length > 0) {
      setError(`Skipped invalid file(s): ${rejected.join("; ")}`);
    }

    setSelectedFiles((prev) => {
      const combined = [...prev, ...valid];
      if (combined.length > maxFiles) {
        setError(`Maximum ${maxFiles} files per upload batch.`);
        return combined.slice(0, maxFiles);
      }
      return combined;
    });
  };

  const removeFile = (index: number) => {
    setSelectedFiles((prev) => prev.filter((_, idx) => idx !== index));
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0) return;
    setUploading(true);
    setError(null);
    setBatchResult(null);
    try {
      const res = await api.uploadResumes(selectedFiles);
      setBatchResult(res);
      setSelectedFiles([]);
      await onUploadComplete();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to upload resumes. Please try again."
      );
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      {error && (
        <AlertBanner variant="error" message={error} onDismiss={() => setError(null)} />
      )}

      {/* Dropzone */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900">Upload PDF or DOCX Resumes</h2>
        <p className="mt-1 text-sm text-slate-500">
          Files are validated, parsed with PyPDF / python-docx, and structured into candidate
          profiles automatically. Max {maxSizeMb} MB per file, up to {maxFiles} files per batch.
        </p>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragActive(false);
            addFiles(e.dataTransfer.files);
          }}
          onClick={() => inputRef.current?.click()}
          className={`mt-5 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-12 text-center transition ${
            dragActive
              ? "border-indigo-500 bg-indigo-50"
              : "border-slate-300 bg-slate-50 hover:border-indigo-400 hover:bg-indigo-50/40"
          }`}
        >
          <UploadCloud className="h-10 w-10 text-indigo-500" />
          <p className="mt-3 text-sm font-semibold text-slate-800">
            Drag and drop resumes here, or click to browse
          </p>
          <p className="mt-1 text-xs text-slate-500">Accepted formats: .pdf, .docx</p>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".pdf,.docx"
            className="hidden"
            onChange={(e) => {
              addFiles(e.target.files);
              e.target.value = "";
            }}
          />
        </div>

        {selectedFiles.length > 0 && (
          <div className="mt-5 space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-slate-700">
                {selectedFiles.length} file(s) ready to upload
              </p>
              <button
                type="button"
                onClick={() => setSelectedFiles([])}
                className="text-xs text-slate-500 hover:text-slate-800"
              >
                Clear all
              </button>
            </div>

            <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white">
              {selectedFiles.map((file, idx) => (
                <div
                  key={`${file.name}-${idx}`}
                  className="flex items-center justify-between gap-3 px-4 py-2.5 text-sm"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <FileText className="h-4 w-4 text-indigo-500 shrink-0" />
                    <span className="truncate font-medium text-slate-800">{file.name}</span>
                    <span className="text-xs text-slate-400 shrink-0">
                      {(file.size / 1024).toFixed(1)} KB
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => removeFile(idx)}
                    className="text-slate-400 hover:text-red-600"
                    aria-label={`Remove ${file.name}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>

            <button
              type="button"
              onClick={handleUpload}
              disabled={uploading}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-60"
            >
              {uploading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Processing Resumes...
                </>
              ) : (
                <>
                  <UploadCloud className="h-4 w-4" />
                  Upload & Extract Profiles
                </>
              )}
            </button>
          </div>
        )}
      </div>

      {/* Per-File Upload Results */}
      {batchResult && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-base font-semibold text-slate-900">Upload Batch Results</h3>
            <div className="flex items-center gap-2 text-xs font-semibold">
              <span className="rounded-full bg-emerald-100 text-emerald-800 px-2.5 py-0.5">
                {batchResult.succeeded} Succeeded
              </span>
              {batchResult.partial > 0 && (
                <span className="rounded-full bg-amber-100 text-amber-800 px-2.5 py-0.5">
                  {batchResult.partial} Partial
                </span>
              )}
              {batchResult.failed > 0 && (
                <span className="rounded-full bg-red-100 text-red-800 px-2.5 py-0.5">
                  {batchResult.failed} Failed
                </span>
              )}
            </div>
          </div>

          <div className="space-y-3">
            {batchResult.results.map((item, idx) => (
              <div
                key={`${item.filename}-${idx}`}
                className="rounded-xl border border-slate-200 p-4 space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    {item.status === "error" ? (
                      <XCircle className="h-4 w-4 text-red-600 shrink-0" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                    )}
                    <span className="font-medium text-sm text-slate-900 truncate">
                      {item.filename}
                    </span>
                    {item.is_duplicate && (
                      <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                        DUPLICATE
                      </span>
                    )}
                  </div>
                  <ExtractionStatusBadge status={item.status} />
                </div>

                {item.error && (
                  <p className="text-xs text-red-700 bg-red-50 rounded-lg px-3 py-2">
                    <strong>{item.error.code}:</strong> {item.error.message}
                  </p>
                )}

                {item.profile && (
                  <div className="text-xs text-slate-600 space-y-1.5 pt-1">
                    <div className="flex flex-wrap gap-x-4 gap-y-1">
                      <span>
                        <strong>Name:</strong> {item.profile.name || "Not found"}
                      </span>
                      <span>
                        <strong>Email:</strong> {item.profile.email || "Not found"}
                      </span>
                      <span>
                        <strong>Skills:</strong> {item.profile.skills.length}
                      </span>
                    </div>
                    {item.profile.skills.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {item.profile.skills.slice(0, 12).map((skill) => (
                          <span
                            key={skill}
                            className="rounded-full bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700"
                          >
                            {skill}
                          </span>
                        ))}
                        {item.profile.skills.length > 12 && (
                          <span className="text-[11px] text-slate-400">
                            +{item.profile.skills.length - 12} more
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {item.warnings.length > 0 && (
                  <p className="text-[11px] text-amber-700">
                    Warnings: {item.warnings.join(", ")}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
