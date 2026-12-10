"use client";

import { useState } from "react";
import { Minus, Plus } from "lucide-react";
import SectionHeading from "@/components/ui/SectionHeading";

const faqs = [
  {
    q: "How does AI photo matching work?",
    a: "The app reads the images in the folder you authorize, detects faces in each image, extracts a numerical face representation with a configurable recognition provider, and compares it against your reference selfie. Matches above your configured confidence threshold appear in the results gallery for human review.",
  },
  {
    q: "Which image formats are supported?",
    a: "JPG, JPEG, PNG and WebP are supported. HEIC/HEIF is supported where decoding support is available on the server. Very large files are rejected by the configured size limit.",
  },
  {
    q: "What Google Drive permissions are requested?",
    a: "Only the Drive scopes needed to list folders and read the image files you select. The app does not request broad write access to your Drive. Google shows the exact permissions on the consent screen before you approve.",
  },
  {
    q: "How are my photos and selfie protected?",
    a: "The selfie and its derived embedding are temporary and deleted when processing finishes, with a maximum retention window. Google tokens are encrypted at rest on the server and never sent to the browser. You can disconnect and revoke access at any time. No public sharing happens without your explicit action.",
  },
  {
    q: "How accurate is recognition?",
    a: "Accuracy depends on image quality, lighting, pose and the recognition model in use. The app does not claim a fixed accuracy figure. Match confidence is shown for every result and you should review results manually, removing false matches before use.",
  },
  {
    q: "What happens with a large album?",
    a: "Scanning runs as a background job with real progress from the backend. It paginates through Drive metadata, supports retry on rate limits, and can be cancelled. You can leave the page and check progress when you return.",
  },
];

export default function FAQ() {
  const [open, setOpen] = useState<number | null>(0);

  return (
    <section id="faq" className="section bg-white">
      <div className="container-x">
        <SectionHeading
          eyebrow="Questions"
          title="Good questions, straight answers."
          description="If something is unclear, it probably should be. Here is how the MVP actually behaves."
        />
        <div className="mx-auto mt-12 max-w-3xl divide-y divide-navy-100 rounded-2xl border border-navy-100 bg-white px-5 shadow-soft sm:px-8">
          {faqs.map((f, i) => {
            const isOpen = open === i;
            return (
              <div key={f.q}>
                <button
                  type="button"
                  aria-expanded={isOpen}
                  onClick={() => setOpen(isOpen ? null : i)}
                  className="flex w-full items-center justify-between gap-6 py-5 text-left"
                >
                  <span className="text-sm font-semibold text-navy-900 sm:text-base">{f.q}</span>
                  <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border transition-colors ${isOpen ? "border-accent-500 bg-accent-500 text-white" : "border-navy-200 text-navy-500"}`}>
                    {isOpen ? <Minus className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
                  </span>
                </button>
                {isOpen && (
                  <p className="pb-6 pr-12 text-sm leading-relaxed text-navy-600">{f.a}</p>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
