import { DatabaseZap, EyeOff, KeyRound, ShieldCheck, Trash2, Unplug } from "lucide-react";

const points = [
  {
    icon: KeyRound,
    title: "Access is authorized by you",
    text: "Google Drive access is granted through Google's own OAuth flow. You choose what to connect and can revoke it at any time.",
  },
  {
    icon: EyeOff,
    title: "Images processed for your search",
    text: "Photos from the selected folder are read only to run the requested search. They are not used for any other purpose.",
  },
  {
    icon: Trash2,
    title: "Temporary by design",
    text: "Reference selfies and face embeddings are temporary and deleted when processing finishes, within a maximum retention window.",
  },
  {
    icon: DatabaseZap,
    title: "No permanent biometric profile",
    text: "We do not build stored biometric identities. Match metadata exists only for the active session and is subject to cleanup.",
  },
  {
    icon: Unplug,
    title: "Disconnect whenever you like",
    text: "An explicit disconnect action removes the stored connection and revokes the Google authorization.",
  },
  {
    icon: ShieldCheck,
    title: "No public sharing",
    text: "Nothing is shared publicly without an explicit action from you. Results use short-lived, secured access.",
  },
];

export default function Privacy() {
  return (
    <section id="privacy" className="section relative overflow-hidden bg-navy-950">
      <div className="pointer-events-none absolute -right-32 top-0 h-96 w-96 rounded-full bg-accent-500/10 blur-3xl" />
      <div className="pointer-events-none absolute -left-32 bottom-0 h-96 w-96 rounded-full bg-navy-500/20 blur-3xl" />
      <div className="container-x relative">
        <div className="grid gap-12 lg:grid-cols-[0.85fr_1.15fr] lg:gap-16">
          <div>
            <span className="eyebrow border-white/15 bg-white/5 text-accent-400">
              <span className="h-1.5 w-1.5 rounded-full bg-accent-500" />
              Privacy
            </span>
            <h2 className="mt-6 text-3xl font-bold leading-tight tracking-tight text-white sm:text-4xl">
              Your photos. Your authorization. <span className="text-accent-400">Nothing permanent.</span>
            </h2>
            <p className="mt-6 max-w-lg text-base leading-relaxed text-navy-300">
              AI Photo Finder is built around temporary, purpose-limited processing. Read the
              details below — and check the source, because claims are easy to make.
            </p>
            <div className="mt-8 rounded-2xl border border-white/10 bg-white/5 p-5">
              <p className="text-xs leading-relaxed text-navy-300">
                This MVP has no application accounts, passwords or subscriptions. The only
                connection is Google OAuth for Drive access, handled entirely by Google.
              </p>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {points.map((p) => (
              <div key={p.title} className="rounded-2xl border border-white/10 bg-white/[0.04] p-5 transition-colors hover:border-accent-500/30">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-500/10 text-accent-400">
                  <p.icon className="h-5 w-5" />
                </span>
                <h3 className="mt-4 text-sm font-bold text-white">{p.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-navy-300">{p.text}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
