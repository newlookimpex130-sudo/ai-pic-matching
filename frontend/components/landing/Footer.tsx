import Link from "next/link";
import { ScanFace } from "lucide-react";

const groups = [
  { title: "Product", links: [{ label: "How it works", href: "#how-it-works" }, { label: "Features", href: "#features" }, { label: "FAQ", href: "#faq" }] },
  { title: "Trust", links: [{ label: "Privacy", href: "#privacy" }, { label: "Use cases", href: "#use-cases" }] },
];

export default function Footer() {
  return (
    <footer className="border-t border-navy-100 bg-white">
      <div className="container-x py-12">
        <div className="grid gap-10 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <Link href="/" className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-navy-900 text-accent-400">
                <ScanFace className="h-4 w-4" />
              </span>
              <span className="text-sm font-bold text-navy-900">AI Photo Finder</span>
            </Link>
            <p className="mt-4 max-w-xs text-xs leading-relaxed text-navy-500">
              Find Every Moment. Find Every Face. Connect your Google Drive, pick an album and
              search by reference photo.
            </p>
          </div>
          {groups.map((g) => (
            <div key={g.title}>
              <h3 className="text-xs font-bold uppercase tracking-wider text-navy-900">{g.title}</h3>
              <ul className="mt-4 space-y-2.5">
                {g.links.map((l) => (
                  <li key={l.href}>
                    <a href={l.href} className="text-xs text-navy-500 transition-colors hover:text-accent-600">
                      {l.label}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ))}
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-navy-900">Get started</h3>
            <p className="mt-4 text-xs leading-relaxed text-navy-500">
              Open the dashboard to connect your Drive and run a search.
            </p>
            <Link href="/dashboard" className="mt-4 inline-flex text-xs font-semibold text-accent-600 hover:text-accent-700">
              Open dashboard →
            </Link>
          </div>
        </div>
        <div className="mt-12 flex flex-col gap-2 border-t border-navy-100 pt-6 text-[11px] text-navy-400 sm:flex-row sm:items-center sm:justify-between">
          <p>© {new Date().getFullYear()} AI Photo Finder. All rights reserved.</p>
          <p>No application accounts. Google Drive access is user-authorized.</p>
        </div>
      </div>
    </footer>
  );
}
