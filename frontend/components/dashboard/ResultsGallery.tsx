"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, Download, Loader2, X, ZoomIn } from "lucide-react";
import { api, imageUrl } from "@/lib/api";
import type { Match } from "@/lib/types";

export default function ResultsGallery({ jobId }: { jobId: string | null }) {
  const [matches, setMatches] = useState<Match[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [preview, setPreview] = useState<Match | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [total, setTotal] = useState(0);

  const load = useCallback(async () => {
    if (!jobId) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.results(jobId, { limit: 200, dateFrom, dateTo });
      setMatches(res.items);
      setTotal(res.total ?? res.items.length);
      setSelected(new Set(res.items.filter((m) => m.review_status === "confirmed").map((m) => m.id)));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load results.");
    } finally {
      setLoading(false);
    }
  }, [jobId, dateFrom, dateTo]);

  useEffect(() => { if (jobId) void load(); }, [jobId, load]);

  async function review(match: Match, status: "confirmed" | "dismissed") {
    setMatches((prev) => prev.map((m) => (m.id === match.id ? { ...m, review_status: status } : m)));
    setSelected((prev) => {
      const next = new Set(prev);
      if (status === "confirmed") next.add(match.id); else next.delete(match.id);
      return next;
    });
    try {
      await api.reviewMatch(match.id, status);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save review.");
      void load();
    }
  }

  function exportSelection() {
    const chosen = matches.filter((m) => selected.has(m.id));
    const payload = {
      exported_at: new Date().toISOString(),
      job_id: jobId,
      count: chosen.length,
      photos: chosen.map((m) => ({ id: m.image_id, name: m.name, confidence: m.confidence, modified_time: m.modified_time })),
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `ai-photo-finder-selection-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  if (!jobId) return null;

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <h3 className="text-sm font-bold text-navy-900 sm:text-base">Matching photographs</h3>
          <p className="mt-1 text-xs text-navy-500">
            {loading ? "Loading…" : `${total} match${total === 1 ? "" : "es"} · ${selected.size} selected`}. Review each result.
          </p>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <label className="text-[11px] text-navy-500">
            From
            <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} className="mt-1 block rounded-lg border border-navy-200 px-2.5 py-2 text-xs outline-none focus:border-accent-500" />
          </label>
          <label className="text-[11px] text-navy-500">
            To
            <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} className="mt-1 block rounded-lg border border-navy-200 px-2.5 py-2 text-xs outline-none focus:border-accent-500" />
          </label>
          <button type="button" onClick={() => void load()} className="btn-ghost !px-3 !py-2 !text-xs">Apply</button>
          <button type="button" onClick={exportSelection} disabled={selected.size === 0} className="btn-primary !px-3 !py-2 !text-xs">
            <Download className="h-3.5 w-3.5" /> Export selected
          </button>
        </div>
      </div>

      {loading && <div className="flex items-center gap-2 py-8 text-xs text-navy-500"><Loader2 className="h-4 w-4 animate-spin" /> Loading results…</div>}
      {!loading && matches.length === 0 && (
        <div className="rounded-xl border border-dashed border-navy-200 bg-navy-50/40 px-4 py-10 text-center text-xs text-navy-500">
          No matches for this filter. Try a wider date range or a different reference selfie.
        </div>
      )}

      {!loading && matches.length > 0 && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {matches.map((m) => {
            const isSelected = selected.has(m.id);
            return (
              <article key={m.id} className={`group relative overflow-hidden rounded-xl border bg-white shadow-soft transition-all ${m.review_status === "dismissed" ? "border-navy-100 opacity-45" : isSelected ? "border-accent-500 ring-2 ring-accent-500/20" : "border-navy-100"}`}>
                <button type="button" onClick={() => setPreview(m)} className="relative block aspect-[4/3] w-full overflow-hidden bg-navy-100" aria-label={`Preview ${m.name}`}>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img src={imageUrl(m.image_url)} alt={m.name} loading="lazy" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105" />
                  <span className="absolute left-2 top-2 rounded-md bg-navy-950/80 px-1.5 py-0.5 text-[10px] font-bold text-accent-400 backdrop-blur">
                    {Math.round(m.confidence * 100)}%
                  </span>
                  <span className="absolute bottom-2 right-2 rounded-md bg-white/90 p-1 text-navy-700 opacity-0 transition-opacity group-hover:opacity-100">
                    <ZoomIn className="h-3.5 w-3.5" />
                  </span>
                </button>
                <div className="p-2.5">
                  <p className="truncate text-[11px] font-semibold text-navy-800" title={m.name}>{m.name}</p>
                  <p className="mt-0.5 text-[10px] text-navy-400">{m.modified_time ? new Date(m.modified_time).toLocaleDateString() : "Date unknown"}</p>
                  <div className="mt-2 flex gap-1.5">
                    <button
                      type="button"
                      onClick={() => void review(m, isSelected ? "dismissed" : "confirmed")}
                      className={`flex-1 rounded-lg px-2 py-1.5 text-[10px] font-bold ${isSelected ? "bg-accent-500 text-white" : "bg-navy-50 text-navy-700 hover:bg-navy-100"}`}
                    >
                      {isSelected ? "Selected" : "Select"}
                    </button>
                    <button
                      type="button"
                      onClick={() => void review(m, "dismissed")}
                      title="Remove false match"
                      className="rounded-lg border border-navy-200 px-2 py-1.5 text-[10px] font-semibold text-navy-500 hover:border-red-200 hover:text-red-600"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {error && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{error}</p>}

      {preview && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-navy-950/85 p-4 backdrop-blur" onClick={() => setPreview(null)}>
          <div className="max-h-[92vh] w-full max-w-4xl overflow-hidden rounded-2xl bg-white shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between gap-3 border-b border-navy-100 px-5 py-3">
              <div className="min-w-0">
                <p className="truncate text-sm font-bold text-navy-900">{preview.name}</p>
                <p className="text-[11px] text-navy-500">Confidence {Math.round(preview.confidence * 100)}%</p>
              </div>
              <button type="button" onClick={() => setPreview(null)} className="rounded-lg p-2 text-navy-500 hover:bg-navy-50" aria-label="Close preview"><X className="h-4 w-4" /></button>
            </div>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={imageUrl(preview.image_url)} alt={preview.name} className="max-h-[65vh] w-full object-contain bg-navy-950" />
            <div className="flex justify-end gap-2 px-5 py-4">
              <button type="button" onClick={() => { void review(preview, "dismissed"); setPreview(null); }} className="btn-ghost !px-4 !py-2 !text-xs">Remove false match</button>
              <button type="button" onClick={() => { void review(preview, "confirmed"); setPreview(null); }} className="btn-accent !px-4 !py-2 !text-xs"><Check className="h-3.5 w-3.5" /> Confirm match</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
