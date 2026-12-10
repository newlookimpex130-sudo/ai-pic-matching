import Image from "next/image";
import { Check, CircleCheck, ScanFace, Sparkles } from "lucide-react";

const matches = [
  { src: "/images/wedding.jpg", confidence: "98%", label: "Wedding · 2024" },
  { src: "/images/event.jpg", confidence: "96%", label: "Birthday event" },
  { src: "/images/family.jpg", confidence: "94%", label: "Family function" },
  { src: "/images/corporate.jpg", confidence: "91%", label: "Corporate event" },
];

export default function HeroVisual() {
  return (
    <div className="relative mx-auto w-full max-w-[620px]">
      <div className="absolute -inset-8 rounded-[3rem] bg-gradient-to-br from-accent-500/15 via-navy-100/40 to-transparent blur-2xl" />
      <div className="relative overflow-hidden rounded-3xl border border-navy-200/80 bg-white shadow-soft">
        <div className="flex items-center justify-between border-b border-navy-100 bg-navy-950 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent-500/15 text-accent-400">
              <ScanFace className="h-4 w-4" />
            </span>
            <div>
              <p className="text-xs font-semibold text-white">Search dashboard</p>
              <p className="text-[10px] text-navy-400">AI Photo Finder</p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-accent-500/15 px-2.5 py-1 text-[10px] font-semibold text-accent-400">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent-400" />
            Scanning
          </span>
        </div>

        <div className="grid grid-cols-[104px_1fr] gap-4 p-4 sm:grid-cols-[130px_1fr] sm:gap-5 sm:p-6">
          <div>
            <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-navy-400">
              Reference
            </p>
            <div className="relative aspect-square overflow-hidden rounded-xl border-2 border-accent-500/50">
              <Image
                src="/images/portrait.jpg"
                alt="Reference selfie preview"
                fill
                sizes="130px"
                className="object-cover"
                priority
              />
              <span className="absolute bottom-1.5 left-1.5 rounded bg-accent-500 px-1.5 py-0.5 text-[9px] font-bold text-white">
                Selfie
              </span>
            </div>
            <div className="mt-3 space-y-1.5">
              <div className="flex items-center gap-1.5 text-[10px] text-navy-600">
                <Check className="h-3 w-3 text-accent-600" /> Face detected
              </div>
              <div className="flex items-center gap-1.5 text-[10px] text-navy-600">
                <Check className="h-3 w-3 text-accent-600" /> Quality OK
              </div>
            </div>
          </div>

          <div className="min-w-0">
            <div className="mb-3 flex items-center justify-between gap-2">
              <div>
                <p className="text-xs font-semibold text-navy-900 sm:text-sm">
                  Wedding Album 2024
                </p>
                <p className="text-[10px] text-navy-500">Google Drive · 1,248 images</p>
              </div>
              <span className="hidden rounded-lg bg-navy-50 px-2 py-1 text-[10px] font-medium text-navy-600 sm:block">
                842 / 1,248
              </span>
            </div>

            <div className="mb-4 h-1.5 w-full overflow-hidden rounded-full bg-navy-100">
              <div className="relative h-full w-[68%] overflow-hidden rounded-full bg-gradient-to-r from-accent-500 to-accent-400">
                <span className="absolute inset-0 animate-scan bg-white/40" />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              {matches.map((m) => (
                <div key={m.label} className="group relative aspect-square overflow-hidden rounded-lg bg-navy-100">
                  <Image
                    src={m.src}
                    alt={m.label}
                    fill
                    sizes="(max-width: 640px) 25vw, 120px"
                    className="object-cover transition-transform duration-500 group-hover:scale-110"
                  />
                  <span className="absolute right-1 top-1 rounded bg-navy-950/80 px-1.5 py-0.5 text-[9px] font-bold text-accent-400 backdrop-blur">
                    {m.confidence}
                  </span>
                </div>
              ))}
            </div>

            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[10px] text-navy-500">
              <span className="inline-flex items-center gap-1">
                <CircleCheck className="h-3 w-3 text-accent-600" /> 96 faces detected
              </span>
              <span className="inline-flex items-center gap-1">
                <Sparkles className="h-3 w-3 text-accent-600" /> 24 matches found
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="absolute -bottom-5 -left-3 hidden items-center gap-3 rounded-2xl border border-navy-100 bg-white px-4 py-3 shadow-soft sm:flex">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent-500/10 text-accent-600">
          <ScanFace className="h-4 w-4" />
        </span>
        <div>
          <p className="text-xs font-semibold text-navy-900">Person matched</p>
          <p className="text-[10px] text-navy-500">Confidence threshold met</p>
        </div>
      </div>
    </div>
  );
}
