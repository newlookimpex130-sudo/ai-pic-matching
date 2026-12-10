import Link from "next/link";
import { ArrowRight, LockKeyhole, PlayCircle } from "lucide-react";
import HeroVisual from "./HeroVisual";

export default function Hero() {
  return (
    <section className="relative overflow-hidden bg-gradient-to-b from-navy-50/80 via-white to-white pt-14 sm:pt-20 lg:pt-24">
      <div className="grid-texture pointer-events-none absolute inset-0 opacity-60 [mask-image:linear-gradient(to_bottom,black,transparent_75%)]" />
      <div className="pointer-events-none absolute -right-40 -top-40 h-[32rem] w-[32rem] rounded-full bg-accent-500/10 blur-3xl" />
      <div className="container-x relative grid items-center gap-14 pb-24 lg:grid-cols-2 lg:gap-12 lg:pb-32">
        <div className="reveal">
          <span className="eyebrow">
            <span className="h-1.5 w-1.5 rounded-full bg-accent-500" />
            AI-powered photo discovery
          </span>
          <h1 className="mt-7 text-[2.6rem] font-bold leading-[1.08] tracking-tight text-navy-900 sm:text-5xl lg:text-[3.65rem]">
            Find Yourself in <span className="gradient-text">Thousands of Photos.</span>
          </h1>
          <p className="mt-6 max-w-xl text-base leading-relaxed text-navy-600 sm:text-lg">
            Stop searching through hundreds or thousands of event photographs manually.
            Let AI find the moments that matter.
          </p>
          <div className="mt-9 flex flex-col gap-3 sm:flex-row sm:items-center">
            <Link href="/dashboard" className="btn-accent group">
              Find My Photos
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
            </Link>
            <a href="#how-it-works" className="btn-ghost">
              <PlayCircle className="h-4 w-4" />
              How It Works
            </a>
          </div>
          <div className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-navy-500">
            <span className="inline-flex items-center gap-1.5">
              <LockKeyhole className="h-3.5 w-3.5 text-accent-600" />
              You authorize access to your own Drive
            </span>
            <span className="h-1 w-1 rounded-full bg-navy-300" />
            <span>No account needed</span>
          </div>
        </div>

        <div className="reveal [animation-delay:150ms]">
          <HeroVisual />
        </div>
      </div>
    </section>
  );
}
