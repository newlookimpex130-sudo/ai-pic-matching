import { FolderSearch, ScanFace, Sparkles } from "lucide-react";
import SectionHeading from "@/components/ui/SectionHeading";

const steps = [
  {
    n: "01",
    icon: FolderSearch,
    title: "Connect Google Drive",
    text: "Authorize access to your own Google Drive and choose the folder that holds your event photos.",
    accent: "from-accent-500/15 to-transparent",
  },
  {
    n: "02",
    icon: ScanFace,
    title: "Upload or capture a selfie",
    text: "Add a clear reference photo, or use your camera live. It is used only for this search and then removed.",
    accent: "from-navy-500/10 to-transparent",
  },
  {
    n: "03",
    icon: Sparkles,
    title: "Discover matching photographs",
    text: "Watch real scan progress and review a gallery of every image containing the selected person.",
    accent: "from-accent-500/15 to-transparent",
  },
];

export default function HowItWorks() {
  return (
    <section id="how-it-works" className="section bg-white">
      <div className="container-x">
        <SectionHeading
          eyebrow="How it works"
          title={
            <>
              From a folder of thousands to <span className="gradient-text">the right photos</span> in three steps.
            </>
          }
          description="A focused workflow designed for one job: finding a person in a photo collection you are authorized to access."
        />

        <div className="relative mt-14 grid gap-6 md:grid-cols-3">
          <div className="absolute left-[16%] right-[16%] top-12 hidden h-px bg-gradient-to-r from-navy-100 via-accent-500/40 to-navy-100 md:block" />
          {steps.map((step) => (
            <div key={step.n} className="card-soft group relative overflow-hidden !p-7 hover:-translate-y-1">
              <div className={`pointer-events-none absolute -right-10 -top-10 h-40 w-40 rounded-full bg-gradient-to-br ${step.accent} blur-2xl`} />
              <div className="relative flex items-center justify-between">
                <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-navy-900 text-accent-400 shadow-soft">
                  <step.icon className="h-5 w-5" />
                </span>
                <span className="text-3xl font-bold text-navy-100">{step.n}</span>
              </div>
              <h3 className="relative mt-6 text-lg font-bold text-navy-900">{step.title}</h3>
              <p className="relative mt-2.5 text-sm leading-relaxed text-navy-600">{step.text}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
