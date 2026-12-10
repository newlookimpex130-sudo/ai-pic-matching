"use client";

import { useEffect, useRef, useState } from "react";
import { Camera, CheckCircle2, Loader2, RefreshCw, Trash2, UploadCloud, X } from "lucide-react";
import { api, imageUrl } from "@/lib/api";
import type { SelfieResult } from "@/lib/types";

const ACCEPTED = ["image/jpeg", "image/png", "image/webp", "image/heic", "image/heif", "image/heic-sequence", "image/heif-sequence"];
const MAX_BYTES = 25 * 1024 * 1024;

type Props = {
  selfie: SelfieResult | null;
  onChange: (selfie: SelfieResult | null) => void;
};

export default function SelfiePanel({ selfie, onChange }: Props) {
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);
  const [cameraOn, setCameraOn] = useState(false);
  const [cameraStarting, setCameraStarting] = useState(false);
  const [localPreview, setLocalPreview] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const streamRef = useRef<MediaStream | null>(null);

  function stopCamera() {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setCameraOn(false);
  }

  useEffect(() => () => stopCamera(), []);

  async function startCamera() {
    setError("");
    if (!window.isSecureContext) {
      setError("Camera access requires a secure browser context (HTTPS or localhost).");
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("This browser does not support camera capture.");
      return;
    }
    setCameraStarting(true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 1280 } },
        audio: false,
      });
      streamRef.current = stream;
      setCameraOn(true);
      requestAnimationFrame(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          void videoRef.current.play();
        }
      });
    } catch (e) {
      const name = e instanceof DOMException ? e.name : "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        setError("Camera permission was denied. Allow camera access in your browser, or upload a photo instead.");
      } else if (name === "NotFoundError") {
        setError("No camera was found on this device.");
      } else {
        setError("Could not start the camera. You can upload a photo instead.");
      }
    } finally {
      setCameraStarting(false);
    }
  }

  function capture() {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas || !video.videoWidth) return;
    const size = Math.min(video.videoWidth, video.videoHeight);
    canvas.width = size;
    canvas.height = size;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const offsetX = (video.videoWidth - size) / 2;
    ctx.drawImage(video, offsetX, 0, size, size, 0, 0, size, size);
    canvas.toBlob((blob) => {
      if (!blob) return;
      const file = new File([blob], `selfie-capture-${Date.now()}.jpg`, { type: "image/jpeg" });
      stopCamera();
      void upload(file);
    }, "image/jpeg", 0.92);
  }

  async function upload(file: File) {
    setError("");
    if (!ACCEPTED.includes(file.type) && !/\.(jpe?g|png|webp|heic|heif)$/i.test(file.name)) {
      setError("Unsupported format. Use JPG, JPEG, PNG, WebP, HEIC or HEIF.");
      return;
    }
    if (file.size > MAX_BYTES) {
      setError("Image is larger than the 25 MB limit.");
      return;
    }
    const objectUrl = URL.createObjectURL(file);
    setLocalPreview(objectUrl);
    setUploading(true);
    try {
      const result = await api.uploadSelfie(file);
      onChange(result);
      if (!result.face_detected) {
        setError("No clear face was detected. Try another photo with your face fully visible.");
      } else if (!result.quality.passed) {
        setError(`Quality check: ${result.quality.issues.join(", ")}. You can still continue, but results may be worse.`);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed.");
    } finally {
      setUploading(false);
      URL.revokeObjectURL(objectUrl);
      setLocalPreview(null);
    }
  }

  async function remove() {
    setError("");
    if (selfie) {
      try { await api.deleteSelfie(selfie.selfie_id); } catch { /* local removal still applies */ }
    }
    onChange(null);
  }

  const previewSrc = selfie ? imageUrl(selfie.preview_url) : localPreview;

  return (
    <div className="space-y-4">
      <input
        type="file"
        id="selfie-file"
        accept=".jpg,.jpeg,.png,.webp,.heic,.heif,image/jpeg,image/png,image/webp,image/heic,image/heif"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) void upload(f);
          e.target.value = "";
        }}
      />
      <canvas ref={canvasRef} className="hidden" />

      {cameraOn && (
        <div className="relative overflow-hidden rounded-xl bg-navy-950">
          <video ref={videoRef} playsInline muted className="mx-auto aspect-square w-full max-w-sm object-cover" />
          <div className="absolute inset-x-0 bottom-0 flex justify-center gap-2 bg-gradient-to-t from-navy-950 to-transparent p-4">
            <button type="button" onClick={capture} className="btn-accent !py-2">Capture</button>
            <button type="button" onClick={stopCamera} className="btn-ghost !border-white/30 !bg-white/10 !py-2 !text-white">Cancel</button>
          </div>
        </div>
      )}

      {!selfie && !cameraOn && (
        <div className="flex flex-col items-center gap-3 rounded-xl border-2 border-dashed border-navy-200 bg-navy-50/40 px-5 py-9 text-center">
          {previewSrc && uploading ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={previewSrc} alt="Uploading preview" className="h-28 w-28 rounded-full object-cover" />
          ) : (
            <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white text-navy-700 shadow-soft">
              <UploadCloud className="h-5 w-5" />
            </span>
          )}
          <div>
            <p className="text-sm font-semibold text-navy-900">{uploading ? "Checking image…" : "Add a reference selfie"}</p>
            <p className="mt-1 text-xs text-navy-500">JPG, PNG, WebP or HEIC · max 25 MB</p>
          </div>
          <div className="flex flex-wrap justify-center gap-2">
            <button type="button" onClick={() => document.getElementById("selfie-file")?.click()} disabled={uploading} className="btn-primary !px-4 !py-2.5">
              {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Upload photo"}
            </button>
            <button type="button" onClick={() => void startCamera()} disabled={uploading || cameraStarting} className="btn-ghost !px-4 !py-2.5">
              {cameraStarting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Camera className="h-4 w-4" />}
              Use camera
            </button>
          </div>
        </div>
      )}

      {selfie && !cameraOn && (
        <div className="flex flex-col gap-4 rounded-xl border border-accent-500/30 bg-accent-500/5 p-4 sm:flex-row sm:items-center">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={imageUrl(selfie.preview_url)} alt="Reference selfie" className="h-24 w-24 shrink-0 rounded-xl object-cover" />
          <div className="min-w-0 flex-1">
            <p className="flex items-center gap-1.5 text-sm font-bold text-navy-900">
              {selfie.face_detected ? <CheckCircle2 className="h-4 w-4 text-accent-600" /> : <X className="h-4 w-4 text-red-500" />}
              {selfie.face_detected ? "Reference ready" : "Face not detected"}
            </p>
            <p className="mt-1 text-[11px] text-navy-500">
              {selfie.width} × {selfie.height} · {selfie.quality.passed ? "Quality check passed" : selfie.quality.issues.join(", ")}
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <button type="button" onClick={() => document.getElementById("selfie-file")?.click()} className="btn-ghost !px-3 !py-2 !text-xs">
                <RefreshCw className="h-3.5 w-3.5" /> Replace
              </button>
              <button type="button" onClick={() => void startCamera()} className="btn-ghost !px-3 !py-2 !text-xs">
                <Camera className="h-3.5 w-3.5" /> Retake with camera
              </button>
              <button type="button" onClick={() => void remove()} className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 px-3 py-2 text-xs font-semibold text-red-600 hover:bg-red-50">
                <Trash2 className="h-3.5 w-3.5" /> Remove
              </button>
            </div>
          </div>
        </div>
      )}

      {error && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-xs leading-relaxed text-red-700">{error}</p>}
      <p className="text-[11px] leading-relaxed text-navy-400">
        The selfie and its embedding are temporary and are deleted when processing finishes.
      </p>
    </div>
  );
}
