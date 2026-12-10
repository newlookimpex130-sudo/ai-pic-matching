"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";

const CALLBACK = "https://ai-pic-matching.vercel.app/api/v1/auth/google/callback";
const OAUTH_START = "/api/v1/auth/google/start";

const steps = [
  { title: "Open Google Cloud", body: "Open console.cloud.google.com and create or select a project.", href: "https://console.cloud.google.com/" },
  { title: "Enable Drive", body: "Open APIs & Services → Library, find Google Drive API, and enable it." },
  { title: "Configure consent", body: "Configure OAuth consent screen, support/contact emails, audience and test users. Apps in Testing only authorize listed test users." },
  { title: "Add scopes", body: "Add only openid, email, and https://www.googleapis.com/auth/drive.readonly." },
  { title: "Create OAuth Client ID", body: "Open Credentials → Create credentials → OAuth client ID. Choose Web application." },
  { title: "Add redirect URI", body: "Add this exact Authorized redirect URI. Matching must be byte-for-byte.", callback: true },
  { title: "Return to AI Photo Finder", body: "Create credentials, then add Client ID + Client Secret to your server environment. Easy Setup needs no customer credentials." },
];

export default function GoogleDriveConnectionWizard({ configured }: { configured: boolean }) {
  const [advanced, setAdvanced] = useState(false);
  const [step, setStep] = useState(0);
  const [copied, setCopied] = useState(false);
  const [byoMessage, setByoMessage] = useState("");

  async function copyCallback() {
    await navigator.clipboard.writeText(CALLBACK);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="mt-7">
      <div className="grid gap-3 sm:grid-cols-2">
        <button type="button" onClick={() => setAdvanced(false)} className={!advanced ? "rounded-xl border-2 border-accent-500 bg-accent-500/5 p-4 text-left" : "rounded-xl border border-navy-200 p-4 text-left"}>
          <span className="block text-sm font-bold text-navy-900">Connect Google Drive</span>
          <span className="mt-1 block text-xs text-navy-500">Securely connect your Google account to find photos in your authorized folders.</span>
        </button>
        <button type="button" onClick={() => setAdvanced(true)} className={advanced ? "rounded-xl border-2 border-accent-500 bg-accent-500/5 p-4 text-left" : "rounded-xl border border-navy-200 p-4 text-left"}>
          <span className="block text-sm font-bold text-navy-900">Use your own Google Cloud credentials</span>
          <span className="mt-1 block text-xs text-navy-500">Advanced users can create a Google OAuth application.</span>
        </button>
      </div>

      {!advanced ? (
        <div className="mt-5">
          <p className="text-sm font-bold text-navy-900">Connect Google Drive</p>
          <p className="mt-1 text-xs text-navy-500">Securely connect your Google account to find photos in your authorized folders.</p>
          {configured ? <a href={OAUTH_START} className="btn-accent mt-4">Connect with Google</a> : <p className="mt-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-800">Set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET and GOOGLE_REDIRECT_URI on the backend.</p>}
        </div>
      ) : (
        <div className="mt-5 space-y-4">
          <div className="rounded-xl border border-navy-200 p-4">
            <p className="text-xs font-bold text-navy-900">Google Cloud setup</p>
            <p className="mt-2 text-xs text-navy-500">Step {step + 1} of {steps.length}: {steps[step].title}</p>
            <p className="mt-2 text-xs leading-relaxed text-navy-600">{steps[step].body}</p>
            {steps[step].href && <a href={steps[step].href} target="_blank" rel="noreferrer" className="mt-3 inline-block text-xs font-semibold text-accent-600">Open Google Cloud Console</a>}
            {steps[step].callback && <button type="button" onClick={() => void copyCallback()} className="btn-ghost mt-3 !px-3 !py-2 !text-xs"><Copy className="h-3.5 w-3.5" />{copied ? "Copied" : "Copy callback URL"}</button>}
            {steps[step].callback && <code className="mt-3 block break-all rounded-lg bg-navy-50 p-3 text-[11px]">{CALLBACK}</code>}
            <div className="mt-4 flex flex-wrap gap-2">
              <button type="button" onClick={() => setStep(Math.max(0, step - 1))} disabled={step === 0} className="btn-ghost !px-3 !py-2 !text-xs">Back</button>
              {step < steps.length - 1 ? <button type="button" onClick={() => setStep(step + 1)} className="btn-primary !px-3 !py-2 !text-xs">Next</button> : null}
              <a href="https://console.cloud.google.com/apis/credentials" target="_blank" rel="noreferrer" className="btn-ghost !px-3 !py-2 !text-xs"><Check className="h-3.5 w-3.5" />How to create credentials</a>
            </div>
          </div>

          <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-800">
            <strong>Advanced BYO credentials are not enabled yet.</strong> This release cannot securely store per-session Client ID/Secret or route token exchange through customer-owned Google projects. No customer credentials are requested, sent, logged, or stored here. Add server-level `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`, then use Easy Setup; or implement secure BYO separately.
            <div className="mt-3 flex flex-wrap gap-2">
              <button type="button" disabled className="btn-ghost !px-3 !py-2 !text-xs" onClick={() => setByoMessage("BYO validation unavailable.")}>Validate credentials</button>
              <button type="button" disabled className="btn-ghost !px-3 !py-2 !text-xs">Connect Google Drive</button>
            </div>
            {byoMessage && <p>{byoMessage}</p>}
          </div>
        </div>
      )}
    </div>
  );
}
