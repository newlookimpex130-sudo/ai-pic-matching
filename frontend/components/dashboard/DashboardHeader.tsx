import Link from "next/link";
import { ArrowLeft, ScanFace } from "lucide-react";
import type { AuthStatus } from "@/lib/types";

export default function DashboardHeader({
  status,
  onDisconnect,
  disconnecting,
}: {
  status: AuthStatus | null;
  onDisconnect: () => void;
  disconnecting: boolean;
}) {
  return (
    <header className="border-b border-navy-100 bg-white/90 backdrop-blur-xl">
      <div className="container-x flex h-16 items-center justify-between gap-4 sm:h-20">
        <div className="flex min-w-0 items-center gap-3">
          <Link href="/" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-navy-900 text-accent-400" aria-label="Back to home">
            <ScanFace className="h-5 w-5" />
          </Link>
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-navy-900 sm:text-base">AI Photo Finder</p>
            <p className="hidden text-[11px] text-navy-500 sm:block">Find Every Moment. Find Every Face.</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          {status?.connected && (
            <span className="hidden items-center gap-1.5 text-xs text-navy-500 sm:inline-flex">
              <span className="h-1.5 w-1.5 rounded-full bg-accent-500" />
              {status.email || "Google Drive connected"}
            </span>
          )}
          {status?.connected && (
            <button
              type="button"
              onClick={onDisconnect}
              disabled={disconnecting}
              className="rounded-lg border border-navy-200 px-3 py-2 text-xs font-semibold text-navy-700 transition-colors hover:border-red-200 hover:bg-red-50 hover:text-red-700 disabled:opacity-50"
            >
              {disconnecting ? "Disconnecting…" : "Disconnect"}
            </button>
          )}
          <Link href="/" className="flex items-center gap-1.5 text-xs font-semibold text-navy-600 hover:text-navy-900">
            <ArrowLeft className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Home</span>
          </Link>
        </div>
      </div>
    </header>
  );
}
