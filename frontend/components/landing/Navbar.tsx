"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowUpRight, Menu, ScanFace, X } from "lucide-react";

const links = [
  { label: "How it works", href: "#how-it-works" },
  { label: "Features", href: "#features" },
  { label: "Use cases", href: "#use-cases" },
  { label: "Privacy", href: "#privacy" },
  { label: "FAQ", href: "#faq" },
];

export default function Navbar() {
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 border-b border-navy-100/70 bg-white/80 backdrop-blur-xl">
      <nav className="container-x flex h-16 items-center justify-between sm:h-20">
        <Link href="/" className="flex items-center gap-2.5" aria-label="AI Photo Finder home">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-navy-900 text-accent-400 shadow-soft">
            <ScanFace className="h-5 w-5" />
          </span>
          <span className="text-[15px] font-bold tracking-tight text-navy-900 sm:text-base">
            AI Photo <span className="text-accent-600">Finder</span>
          </span>
        </Link>

        <div className="hidden items-center gap-8 lg:flex">
          {links.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="text-sm font-medium text-navy-600 transition-colors hover:text-navy-900"
            >
              {link.label}
            </a>
          ))}
        </div>

        <div className="flex items-center gap-3">
          <Link href="/dashboard" className="btn-primary hidden !px-5 !py-2.5 sm:inline-flex">
            Find My Photos
            <ArrowUpRight className="h-4 w-4" />
          </Link>
          <button
            type="button"
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
            onClick={() => setOpen((v) => !v)}
            className="flex h-10 w-10 items-center justify-center rounded-xl border border-navy-200 text-navy-800 lg:hidden"
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </nav>

      {open && (
        <div className="border-t border-navy-100 bg-white lg:hidden">
          <div className="container-x flex flex-col gap-1 py-4">
            {links.map((link) => (
              <a
                key={link.href}
                href={link.href}
                onClick={() => setOpen(false)}
                className="rounded-lg px-3 py-2.5 text-sm font-medium text-navy-700 hover:bg-navy-50"
              >
                {link.label}
              </a>
            ))}
            <Link href="/dashboard" className="btn-primary mt-2 w-full">
              Find My Photos <ArrowUpRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}
