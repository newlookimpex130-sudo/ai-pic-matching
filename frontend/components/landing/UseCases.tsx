import Image from "next/image";
import { ArrowUpRight } from "lucide-react";
import SectionHeading from "@/components/ui/SectionHeading";

const cases = [
  { title: "Wedding photography", image: "/images/wedding.jpg", text: "Find every frame of the people who mattered." },
  { title: "Birthday events", image: "/images/event.jpg", text: "Locate candid moments from a crowded celebration." },
  { title: "Family functions", image: "/images/family.jpg", text: "Collect photos across generations in one place." },
  { title: "Corporate events", image: "/images/corporate.jpg", text: "Retrieve attendee shots from conferences and meetups." },
  { title: "College events", image: "/images/event.jpg", text: "Search campus festivals, batches and reunions." },
  { title: "Photography studios", image: "/images/wedding.jpg", text: "Speed up delivery for client galleries." },
];

export default function UseCases() {
  return (
    <section id="use-cases" className="section bg-white">
      <div className="container-x">
        <SectionHeading
          eyebrow="Use cases"
          title="Made for moments worth finding."
          description="Wherever photographs pile up, a single reference face turns a manual search into a quick discovery."
        />
        <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {cases.map((c) => (
            <article
              key={c.title}
              className="group relative aspect-[4/3] overflow-hidden rounded-2xl bg-navy-900 shadow-soft"
            >
              <Image
                src={c.image}
                alt={c.title}
                fill
                sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 33vw"
                className="object-cover opacity-80 transition-transform duration-700 group-hover:scale-105"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-navy-950 via-navy-950/10 to-transparent" />
              <div className="absolute inset-x-0 bottom-0 flex items-end justify-between gap-3 p-6">
                <div>
                  <h3 className="text-lg font-bold text-white">{c.title}</h3>
                  <p className="mt-1 text-xs text-navy-200">{c.text}</p>
                </div>
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-white/30 text-white transition-colors group-hover:border-accent-400 group-hover:bg-accent-500 group-hover:border-transparent">
                  <ArrowUpRight className="h-4 w-4" />
                </span>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
