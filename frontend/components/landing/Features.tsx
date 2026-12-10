import {
  Camera,
  Cloud,
  FolderSearch,
  Images,
  LockKeyhole,
  ScanFace,
  ShieldCheck,
  Users,
} from "lucide-react";
import SectionHeading from "@/components/ui/SectionHeading";

const features = [
  {
    icon: ScanFace,
    title: "AI-powered person search",
    text: "Compare detected faces against your reference selfie with configurable confidence thresholds.",
  },
  {
    icon: FolderSearch,
    title: "Large album scanning",
    text: "Background jobs page through authorized folders, so big events never block your browser.",
  },
  {
    icon: Camera,
    title: "Live selfie capture",
    text: "Use your camera in a secure context, preview the frame, then retake or remove it.",
  },
  {
    icon: Cloud,
    title: "Google Drive integration",
    text: "Connect through official Google OAuth with minimal Drive scopes and explicit revocation.",
  },
  {
    icon: Images,
    title: "Automatic photo matching",
    text: "Review a confidence-ranked gallery with date metadata and short-lived image access.",
  },
  {
    icon: LockKeyhole,
    title: "Private processing",
    text: "Reference images and embeddings are temporary and removed when processing finishes.",
  },
  {
    icon: ShieldCheck,
    title: "Results gallery",
    text: "Select, deselect and remove false matches before exporting your confirmed selection.",
  },
  {
    icon: Users,
    title: "Future couple & family matching",
    text: "The core is modular so multi-person and any-subset searches can be added later.",
  },
];

export default function Features() {
  return (
    <section id="features" className="section border-y border-navy-100 bg-navy-50/50">
      <div className="container-x">
        <SectionHeading
          eyebrow="Capabilities"
          title="Built for one purpose: finding the right photograph."
          description="Everything you need to search an authorized album, and nothing you don't."
        />
        <div className="mt-14 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((f) => (
            <div key={f.title} className="card-soft group !p-6 hover:border-accent-500/40 hover:shadow-glow">
              <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-navy-50 text-navy-700 transition-colors group-hover:bg-accent-500 group-hover:text-white">
                <f.icon className="h-5 w-5" />
              </span>
              <h3 className="mt-5 text-sm font-bold text-navy-900">{f.title}</h3>
              <p className="mt-2 text-xs leading-relaxed text-navy-600">{f.text}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
