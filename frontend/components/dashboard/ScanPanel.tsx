"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { CircleCheck, Loader2, Play, RotateCcw, Square, XCircle } from "lucide-react";
import { api } from "@/lib/api";
import type { ScanProgress, ScanState } from "@/lib/types";

const ACTIVE: ScanState[] = ["pending", "discovering", "processing"];

const stateLabel: Record<ScanState, string> = {
  pending: "Pending",
  discovering: "Discovering images",
  processing: "Processing faces",
  completed: "Completed",
  partially_completed: "Partially completed",
  failed: "Failed",
  cancelled: "Cancelled",
};

export default function ScanPanel({
  folderId,
  selfieId,
  disabled,
  onComplete,
}: {
  folderId: string | null;
  selfieId: string | null;
  disabled: boolean;
  onComplete: (jobId: string) => void;
}) {
  const [jobId, setJobId] = useState<string | null>(null);
  const [progress, setProgress] = useState<ScanProgress | null>(null);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");
  const completedRef = useRef<string | null>(null);

  const poll = useCallback(async (id: string) => {
    try {
      const p = await api.scan(id);
      setError("");
      setProgress(p);
      if (!ACTIVE.includes(p.state) && completedRef.current !== id) {
        completedRef.current = id;
        onComplete(id);
      }
      return p;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not read scan progress.");
      return null;
    }
  }, [onComplete]);

  useEffect(() => {
    if (!jobId || !progress || !ACTIVE.includes(progress.state)) return;
    const timer = setInterval(() => { void poll(jobId); }, 2000);
    return () => clearInterval(timer);
  }, [jobId, progress, poll]);

  async function start() {
    if (!folderId || !selfieId) return;
    setStarting(true);
    setError("");
    completedRef.current = null;
    try {
      const res = await api.startScan(folderId, selfieId);
      setJobId(res.job_id);
      await poll(res.job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start scan.");
    } finally {
      setStarting(false);
    }
  }

  async function action(kind: "cancel" | "retry") {
    if (!jobId) return;
    setError("");
    try {
      const res = kind === "cancel" ? await api.cancelScan(jobId) : await api.retryScan(jobId);
      if (kind === "retry") completedRef.current = null;
      await poll(res.job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : `Could not ${kind} scan.`);
    }
  }

  const isActive = progress ? ACTIVE.includes(progress.state) : false;

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm font-bold text-navy-900">Scan the selected album</p>
          <p className="mt-1 text-xs text-navy-500">Progress comes from the live background job.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => void start()} disabled={disabled || starting || isActive} className="btn-accent !px-5 !py-2.5">
            {starting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            {progress ? "Start new scan" : "Start scanning"}
          </button>
          {jobId && isActive && (
            <button type="button" onClick={() => void action("cancel")} className="btn-ghost !px-4 !py-2.5 !text-red-600">
              <Square className="h-3.5 w-3.5" /> Cancel
            </button>
          )}
          {jobId && progress && ["failed", "partially_completed"].includes(progress.state) && (
            <button type="button" onClick={() => void action("retry")} className="btn-ghost !px-4 !py-2.5">
              <RotateCcw className="h-3.5 w-3.5" /> Retry
            </button>
          )}
        </div>
      </div>

      {!progress && !isActive && (
        <p className="rounded-xl border border-dashed border-navy-200 bg-navy-50/40 px-4 py-5 text-center text-xs text-navy-500">
          {disabled ? "Select a folder and add a reference selfie first." : "Ready when you are."}
        </p>
      )}

      {progress && (
        <div className="rounded-xl border border-navy-100 bg-navy-50/50 p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-bold ${progress.state === "completed" ? "bg-accent-500/15 text-accent-700" : progress.state === "failed" || progress.state === "cancelled" ? "bg-red-50 text-red-600" : "bg-navy-900 text-white"}`}>
              {progress.state === "completed" ? <CircleCheck className="h-3 w-3" /> : progress.state === "failed" || progress.state === "cancelled" ? <XCircle className="h-3 w-3" /> : <Loader2 className="h-3 w-3 animate-spin" />}
              {stateLabel[progress.state]}
            </span>
            <span className="text-xs font-bold text-navy-800">{progress.percent}%</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-navy-200/60">
            <div
              className={`h-full rounded-full transition-all duration-500 ${progress.state === "failed" ? "bg-red-400" : "bg-gradient-to-r from-accent-600 to-accent-400"}`}
              style={{ width: `${Math.min(100, Math.max(0, progress.percent))}%` }}
            />
          </div>
          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            {[
              ["Total images", progress.total_images],
              ["Processed", progress.processed_images],
              ["Remaining", progress.remaining_images],
              ["Faces detected", progress.faces_detected],
              ["Matches", progress.matching_photos],
              ["Failed", progress.failed_images],
            ].map(([label, value]) => (
              <div key={String(label)} className="rounded-lg bg-white px-3 py-2.5">
                <p className="text-[10px] uppercase tracking-wide text-navy-400">{label}</p>
                <p className="mt-1 text-lg font-bold text-navy-900">{String(value)}</p>
              </div>
            ))}
          </div>
          {progress.message && <p className="mt-3 text-[11px] text-navy-500">{progress.message}</p>}
          {jobId && <p className="mt-2 font-mono text-[10px] text-navy-400">Job {jobId}</p>}
        </div>
      )}

      {error && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{error}</p>}
    </div>
  );
}
