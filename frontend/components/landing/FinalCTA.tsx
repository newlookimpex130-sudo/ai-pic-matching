import Link from "next/link";
import { ArrowRight, ScanFace } from "lucide-react";

export default function FinalCTA() {
  return (
    <section className="bg-white pb-20 sm:pb-28">
      <div className="container-x">
        <div className="relative overflow-hidden rounded-[2rem] bg-navy-950 px-6 py-14 text-center shadow-soft sm:px-12 sm:py-20">
          <div className="pointer-events-none absolute -left-24 -top-24 h-80 w-80 rounded-full bg-accent-500/15 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-24 -right-24 h-80 w-80 rounded-full bg-navy-500/40 blur-3xl" />
          <div className="relative">
            <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-accent-500 text-white shadow-glow">
              <ScanFace className="h-6 w-6" />
            </span>
            <h2 className="mt-7 text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Ready to find your photos?
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-base leading-relaxed text-navy-300">
              Connect Google Drive and start your first search. No account creation, no setup wizard.
            </p>
            <Link href="/dashboard" className="btn-accent mt-9 group">
              Find My Photos
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
