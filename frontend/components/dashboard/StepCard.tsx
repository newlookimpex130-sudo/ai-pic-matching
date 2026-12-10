import type { ReactNode } from "react";

type Props = {
  step: number;
  title: string;
  description: string;
  children: ReactNode;
  done?: boolean;
  locked?: boolean;
};

export default function StepCard({ step, title, description, children, done, locked }: Props) {
  return (
    <section className={`rounded-2xl border bg-white shadow-soft transition-opacity ${locked ? "border-navy-100 opacity-60" : "border-navy-200"}`}>
      <header className="flex items-start gap-3 border-b border-navy-100 px-5 py-4 sm:px-6">
        <span
          className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-xs font-bold ${done ? "bg-accent-500 text-white" : "bg-navy-900 text-white"}`}
        >
          {done ? "✓" : step}
        </span>
        <div className="min-w-0">
          <h2 className="text-sm font-bold text-navy-900 sm:text-base">{title}</h2>
          <p className="mt-0.5 text-xs leading-relaxed text-navy-500">{description}</p>
        </div>
      </header>
      <div className="p-5 sm:p-6">{children}</div>
    </section>
  );
}
