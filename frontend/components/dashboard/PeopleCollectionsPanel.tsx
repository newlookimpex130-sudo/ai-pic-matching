"use client";

import { useEffect, useState } from "react";
import { api, imageUrl } from "@/lib/api";
import type { PeopleCluster } from "@/lib/types";

export default function PeopleCollectionsPanel({ jobId }: { jobId: string }) {
  const [clusters, setClusters] = useState<PeopleCluster[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true); setError(""); setSelected(null);
    void api.people(jobId).then((result) => { if (active) setClusters(result.items); })
      .catch((e: unknown) => { if (active) setError(e instanceof Error ? e.message : "Could not load People Collections."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [jobId]);

  const current = clusters.find((cluster) => cluster.id === selected) ?? null;

  return (
    <section className="mt-6 rounded-xl border border-navy-100 bg-white p-4" aria-label="Anonymous People Collections">
      <div className="mb-4 flex items-center justify-between gap-3">
        <div><h3 className="text-sm font-bold text-navy-900">People</h3><p className="mt-1 text-xs text-navy-500">Anonymous recurring faces. Review needed; no identities inferred.</p></div>
        <span className="text-xs font-semibold text-navy-500">{clusters.length}</span>
      </div>
      {loading && <p className="text-xs text-navy-500">Grouping faces…</p>}
      {error && <p role="alert" className="text-xs text-red-600">{error}</p>}
      {!loading && !error && clusters.length === 0 && <p className="text-xs text-navy-500">No recurring face clusters found.</p>}
      {clusters.length > 0 && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {clusters.map((cluster) => (
            <button key={cluster.id} type="button" onClick={() => setSelected(cluster.id)} className="rounded-xl border border-navy-100 p-2 text-left hover:border-accent-500">
              <span className="block aspect-square overflow-hidden rounded-lg bg-navy-50"><img src={imageUrl(cluster.representative_image_url)} alt={cluster.title} loading="lazy" className="h-full w-full object-cover" /></span>
              <span className="mt-2 block text-xs font-bold text-navy-900">{cluster.name || cluster.title}</span>
              <span className="mt-1 block text-[10px] text-navy-500">{cluster.photo_count} photos · {cluster.member_count} faces</span>
            </button>
          ))}
        </div>
      )}
      {current && (
        <div className="mt-5 border-t border-navy-100 pt-4">
          <div className="mb-3 flex items-center justify-between"><h4 className="text-xs font-bold">{current.name || current.title}</h4><button type="button" onClick={() => setSelected(null)} className="text-xs">Close</button></div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
            {current.members.map((member, index) => <a key={`${member.image_id}-${member.face_index}`} href={imageUrl(member.image_url)} target="_blank" rel="noreferrer" className="block"><img src={imageUrl(member.image_url)} alt={`${current.title} match ${index + 1}`} loading="lazy" className="aspect-square w-full rounded-lg object-cover" /><span className="mt-1 block truncate text-[10px] text-navy-500">{member.name}</span></a>)}
          </div>
        </div>
      )}
    </section>
  );
}
