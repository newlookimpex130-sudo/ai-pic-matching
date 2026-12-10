"use client";

import { useCallback, useEffect, useState } from "react";
import { ChevronRight, FileImage, Folder, FolderOpen, Link2, Loader2, RefreshCw } from "lucide-react";
import { api } from "@/lib/api";
import type { DriveFolder, DriveImage } from "@/lib/types";

type Props = {
  selected: DriveFolder | null;
  onSelect: (folder: DriveFolder | null) => void;
};

export default function DrivePanel({ selected, onSelect }: Props) {
  const [stack, setStack] = useState<DriveFolder[]>([]);
  const [folders, setFolders] = useState<DriveFolder[]>([]);
  const [folderToken, setFolderToken] = useState<string | null>(null);
  const [folderTokens, setFolderTokens] = useState<string[]>([]);
  const [link, setLink] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const parentId = stack.length ? stack[stack.length - 1].id : "root";

  const loadFolders = useCallback(async (parent: string, token: string | null = null) => {
    setLoading(true);
    setError("");
    try {
      const res = await api.folders(parent, token);
      setFolders(res.items);
      setFolderToken(res.next_page_token || null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load folders.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadFolders(parentId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [parentId, loadFolders]);

  function enterFolder(folder: DriveFolder) {
    setFolderTokens((t) => [...t, folderToken || ""]);
    setStack((s) => [...s, folder]);
    setFolderToken(null);
    void loadFolders(folder.id);
  }

  function goBack(index: number) {
    const nextStack = stack.slice(0, index);
    setStack(nextStack);
    setFolderTokens((t) => t.slice(0, index));
    const token = index === 0 ? null : folderTokens[index - 1] || null;
    void loadFolders(nextStack.length ? nextStack[nextStack.length - 1].id : "root", token);
  }

  async function validateLink() {
    if (!link.trim()) return;
    setBusy(true);
    setError("");
    try {
      const found = await api.validateFolder(link.trim());
      const folder: DriveFolder = { id: found.id, name: found.name, mimeType: found.mimeType };
      onSelect(folder);
      setLink("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Invalid folder link.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <label htmlFor="folder-link" className="mb-2 block text-xs font-semibold text-navy-700">
          Paste an authorized Google Drive folder link
        </label>
        <div className="flex flex-col gap-2 sm:flex-row">
          <div className="relative flex-1">
            <Link2 className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-navy-400" />
            <input
              id="folder-link"
              value={link}
              onChange={(e) => setLink(e.target.value)}
              placeholder="https://drive.google.com/drive/folders/…"
              className="w-full rounded-xl border border-navy-200 bg-white py-3 pl-10 pr-3 text-sm outline-none transition focus:border-accent-500 focus:ring-2 focus:ring-accent-500/15"
            />
          </div>
          <button type="button" onClick={() => void validateLink()} disabled={busy || !link.trim()} className="btn-ghost !py-3 disabled:opacity-50">
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : "Validate"}
          </button>
        </div>
        <p className="mt-2 text-[11px] text-navy-400">
          Access is checked against your own authorized Google account. A link alone is never enough.
        </p>
      </div>

      <div className="rounded-xl border border-navy-100 bg-navy-50/50 p-4">
        <div className="mb-3 flex items-center justify-between gap-2">
          <span className="text-xs font-bold text-navy-800">Browse folders</span>
          <button type="button" onClick={() => void loadFolders(parentId)} className="inline-flex items-center gap-1 text-[11px] font-semibold text-navy-500 hover:text-accent-600">
            <RefreshCw className="h-3 w-3" /> Refresh
          </button>
        </div>

        <nav aria-label="Folder path" className="mb-3 flex flex-wrap items-center gap-1 text-[11px] text-navy-500">
          <button type="button" onClick={() => goBack(0)} className="rounded px-1.5 py-1 hover:bg-white hover:text-navy-900">
            My Drive
          </button>
          {stack.map((f, i) => (
            <span key={f.id} className="inline-flex items-center gap-1">
              <ChevronRight className="h-3 w-3" />
              <button type="button" onClick={() => goBack(i + 1)} className="max-w-[160px] truncate rounded px-1.5 py-1 hover:bg-white hover:text-navy-900">
                {f.name}
              </button>
            </span>
          ))}
        </nav>

        {loading ? (
          <div className="flex items-center gap-2 py-6 text-xs text-navy-500">
            <Loader2 className="h-4 w-4 animate-spin" /> Loading folders…
          </div>
        ) : folders.length === 0 ? (
          <p className="py-5 text-center text-xs text-navy-500">No subfolders here.</p>
        ) : (
          <ul className="max-h-64 space-y-1 overflow-y-auto pr-1">
            {folders.map((f) => (
              <li key={f.id}>
                <div className="flex items-center gap-2 rounded-lg border border-transparent px-2 py-2 hover:border-navy-200 hover:bg-white">
                  <Folder className="h-4 w-4 shrink-0 text-amber-500" />
                  <button type="button" onClick={() => enterFolder(f)} className="min-w-0 flex-1 truncate text-left text-xs font-medium text-navy-800">
                    {f.name}
                  </button>
                  <button type="button" onClick={() => onSelect(f)} className={`shrink-0 rounded-lg px-2.5 py-1.5 text-[11px] font-semibold ${selected?.id === f.id ? "bg-accent-500 text-white" : "bg-navy-900 text-white hover:bg-navy-800"}`}>
                    {selected?.id === f.id ? "Selected" : "Select"}
                  </button>
                  <button type="button" onClick={() => enterFolder(f)} className="shrink-0 rounded-lg p-1.5 text-navy-400 hover:bg-navy-100" aria-label={`Open ${f.name}`}>
                    <ChevronRight className="h-4 w-4" />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}

        {folderToken && (
          <button type="button" onClick={() => void loadFolders(parentId, folderToken)} className="mt-3 w-full rounded-lg border border-navy-200 bg-white py-2 text-[11px] font-semibold text-navy-600 hover:bg-navy-50">
            Load more folders
          </button>
        )}
      </div>

      {selected && <SelectedFolder folder={selected} onClear={() => onSelect(null)} />}
      {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{error}</p>}
    </div>
  );
}

function SelectedFolder({ folder, onClear }: { folder: DriveFolder; onClear: () => void }) {
  const [images, setImages] = useState<DriveImage[]>([]);
  const [token, setToken] = useState<string | null>(null);
  const [tokens, setTokens] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load(t: string | null = null) {
    setLoading(true);
    setError("");
    try {
      const res = await api.images(folder.id, t);
      setImages((prev) => (t ? [...prev, ...res.items] : res.items));
      setToken(res.next_page_token || null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not list images.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { void load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [folder.id]);

  return (
    <div className="rounded-xl border border-accent-500/40 bg-accent-500/5 p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-2">
          <FolderOpen className="h-5 w-5 shrink-0 text-accent-600" />
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-navy-900">{folder.name}</p>
            <p className="text-[11px] text-navy-500">
              {loading ? "Counting images…" : `${images.length}${token ? "+" : ""} image${images.length === 1 ? "" : "s"} listed`}
            </p>
          </div>
        </div>
        <button type="button" onClick={onClear} className="text-[11px] font-semibold text-navy-500 hover:text-red-600">Change</button>
      </div>

      {images.length > 0 && (
        <ul className="mt-3 max-h-40 space-y-1 overflow-y-auto rounded-lg bg-white/70 p-2">
          {images.slice(0, 12).map((img) => (
            <li key={img.id} className="flex items-center gap-2 rounded px-1.5 py-1 text-[11px] text-navy-600">
              <FileImage className="h-3 w-3 shrink-0 text-navy-400" />
              <span className="min-w-0 flex-1 truncate">{img.name}</span>
              {img.modifiedTime && <span className="shrink-0 text-navy-400">{new Date(img.modifiedTime).toLocaleDateString()}</span>}
            </li>
          ))}
        </ul>
      )}
      {token && (
        <button type="button" onClick={() => { setTokens((t) => [...t, token]); void load(token); }} className="mt-3 w-full rounded-lg border border-accent-500/30 bg-white py-2 text-[11px] font-semibold text-accent-700 hover:bg-accent-50">
          Load more images
        </button>
      )}
      {error && <p className="mt-2 text-[11px] text-red-600">{error}</p>}
    </div>
  );
}
