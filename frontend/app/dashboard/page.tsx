"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, Cloud, Loader2, ShieldCheck } from "lucide-react";
import DashboardHeader from "@/components/dashboard/DashboardHeader";
import StepCard from "@/components/dashboard/StepCard";
import DrivePanel from "@/components/dashboard/DrivePanel";
import SelfiePanel from "@/components/dashboard/SelfiePanel";
import ScanPanel from "@/components/dashboard/ScanPanel";
import ResultsGallery from "@/components/dashboard/ResultsGallery";
import PeopleCollectionsPanel from "@/components/dashboard/PeopleCollectionsPanel";
import GoogleDriveConnectionWizard from "@/components/dashboard/GoogleDriveConnectionWizard";
import { api } from "@/lib/api";
import type { AuthStatus, DriveFolder, SelfieResult } from "@/lib/types";

function connectionErrorMessage(error: string) {
  const messages: Record<string, string> = {
    invalid_oauth_state: "Your Google authorization session expired. Please start again.",
    expired_oauth_state: "Your Google authorization session expired. Please start again.",
    oauth_callback_session_mismatch: "Your Google authorization session expired. Please start again.",
    redirect_uri_mismatch: "The redirect URL in Google Cloud does not match this application.",
    invalid_client: "Check your Google OAuth Client ID and Client Secret.",
    drive_api_disabled: "Enable Google Drive API in your Google Cloud project.",
    access_denied: "You did not grant the requested Google Drive permissions.",
    not_configured: "Google OAuth credentials are not configured on the server.",
  };
  return messages[error] || `Google connection failed. Please retry. (${error})`;
}

export default function DashboardPage() {
  const [status, setStatus] = useState<AuthStatus | null>(null);
  const [statusError, setStatusError] = useState("");
  const [notice, setNotice] = useState("");
  const [canRetry, setCanRetry] = useState(false);
  const [disconnecting, setDisconnecting] = useState(false);
  const [folder, setFolder] = useState<DriveFolder | null>(null);
  const [selfie, setSelfie] = useState<SelfieResult | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);

  const refreshStatus = useCallback(async () => {
    setStatusError("");
    try {
      setStatus(await api.authStatus());
    } catch (e) {
      setStatusError(e instanceof Error ? e.message : "Backend is unavailable.");
    }
  }, []);

  useEffect(() => {
    void refreshStatus();
    const params = new URLSearchParams(window.location.search);
    if (params.get("connected") === "1") { setNotice("Google Drive connected. Choose an album to begin."); setCanRetry(false); }
    const error = params.get("error");
    if (error) { setNotice(connectionErrorMessage(error)); setCanRetry(true); }
  }, [refreshStatus]);

  async function disconnect() {
    setDisconnecting(true);
    try {
      await api.disconnect();
      setFolder(null);
      setSelfie(null);
      setJobId(null);
      setNotice("Google Drive disconnected and authorization revoked.");
      await refreshStatus();
    } catch (e) {
      setStatusError(e instanceof Error ? e.message : "Could not disconnect.");
    } finally {
      setDisconnecting(false);
    }
  }

  return (
    <main className="min-h-screen bg-navy-50/50">
      <DashboardHeader status={status} onDisconnect={() => void disconnect()} disconnecting={disconnecting} />

      <div className="container-x py-8 sm:py-12">
        <div className="mb-8 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <span className="eyebrow"><span className="h-1.5 w-1.5 rounded-full bg-accent-500" /> Photo finder</span>
            <h1 className="mt-4 text-2xl font-bold tracking-tight text-navy-900 sm:text-3xl">Find your photos</h1>
            <p className="mt-2 max-w-2xl text-sm text-navy-600">
              Connect Drive, choose an authorized folder, add a reference selfie and scan. No application account required.
            </p>
          </div>
          <div className="inline-flex w-fit items-center gap-2 rounded-xl border border-navy-200 bg-white px-3 py-2 text-xs text-navy-600">
            <ShieldCheck className="h-4 w-4 text-accent-600" /> Temporary biometric processing
          </div>
        </div>

        {(statusError || notice) && (
          <div className={`mb-6 flex items-start gap-2 rounded-xl px-4 py-3 text-xs ${statusError ? "bg-red-50 text-red-700" : "bg-accent-500/10 text-accent-800"}`}>
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span className="flex-1">{statusError || notice}</span>
            {canRetry && !statusError && <a href="/api/v1/auth/google/start" className="font-bold">Retry</a>}
            <button type="button" onClick={() => { setNotice(""); setStatusError(""); setCanRetry(false); }} className="font-bold">×</button>
          </div>
        )}

        {!status && !statusError && (
          <div className="flex items-center gap-2 rounded-xl border border-navy-100 bg-white px-5 py-10 text-sm text-navy-500">
            <Loader2 className="h-4 w-4 animate-spin" /> Checking Google Drive connection…
          </div>
        )}

        {status && !status.connected && (
          <div className="overflow-hidden rounded-2xl border border-navy-200 bg-white shadow-soft">
            <div className="grid gap-8 p-6 sm:p-10 lg:grid-cols-[1fr_0.8fr] lg:items-center">
              <div>
                <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-navy-900 text-accent-400"><Cloud className="h-6 w-6" /></span>
                <h2 className="mt-6 text-2xl font-bold text-navy-900">Connect your Google Drive</h2>
                <p className="mt-3 max-w-lg text-sm leading-relaxed text-navy-600">
                  {status.configured
                    ? "Google OAuth is configured. You will be asked to authorize access to Google Drive. The app requests only the scopes it needs."
                    : status.message || "Google OAuth credentials are not configured on the server. Add them to the backend .env file to enable connection."}
                </p>
                <GoogleDriveConnectionWizard configured={status.configured} />
                <p className="mt-4 text-[11px] text-navy-400">
                  Google authorization is separate from any application account. There is no application login.
                </p>
              </div>
              <div className="rounded-2xl bg-navy-950 p-6 text-white">
                <p className="text-xs font-bold uppercase tracking-wider text-accent-400">What happens next</p>
                <ol className="mt-5 space-y-4 text-xs text-navy-200">
                  {["Google asks you to approve Drive access.", "Pick a folder you are authorized to read.", "Add a selfie and start a background scan.", "Review confirmed matches in the gallery."].map((s, i) => (
                    <li key={s} className="flex gap-3"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-accent-500/20 text-[10px] font-bold text-accent-400">{i + 1}</span>{s}</li>
                  ))}
                </ol>
              </div>
            </div>
          </div>
        )}

        {status?.connected && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center gap-2 rounded-xl border border-accent-500/30 bg-accent-500/5 px-4 py-3 text-xs text-accent-800">
              <span className="h-2 w-2 rounded-full bg-accent-500" /> Google Drive connected{status.email ? ` as ${status.email}` : ""}. You can disconnect at any time.
            </div>

            <StepCard step={1} title="Select a photo album" description="Browse folders or paste a link you are authorized to access." done={!!folder}>
              <DrivePanel selected={folder} onSelect={setFolder} />
            </StepCard>

            <StepCard step={2} title="Add a reference selfie" description="Upload a photo or capture one live. Used only for this search." done={!!selfie?.face_detected} locked={!folder}>
              {folder ? <SelfiePanel selfie={selfie} onChange={setSelfie} /> : <p className="text-xs text-navy-500">Select a folder first.</p>}
            </StepCard>

            <StepCard step={3} title="Scan and review" description="Real progress from the background job, then a reviewable gallery." locked={!folder || !selfie?.face_detected}>
              <ScanPanel
                folderId={folder?.id || null}
                selfieId={selfie?.selfie_id || null}
                disabled={!folder || !selfie?.face_detected}
                onComplete={setJobId}
              />
              {jobId && (
                <div className="mt-6 border-t border-navy-100 pt-6">
                  <ResultsGallery jobId={jobId} />
                  <PeopleCollectionsPanel jobId={jobId} />
                </div>
              )}
            </StepCard>

            <div className="flex items-center justify-between gap-4 rounded-xl border border-navy-100 bg-white px-5 py-4 text-[11px] text-navy-500">
              <p>Temporary selfies and embeddings are deleted after processing. Results stay only for this session.</p>
              <Link href="/#privacy" className="shrink-0 font-semibold text-accent-700">Privacy details →</Link>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
