"use client";

import { useEffect, useState } from "react";
import { api, imageUrl } from "@/lib/api";
import type { PeopleCluster } from "@/lib/types";

export default function PeopleCollectionsPanel({ jobId }: { jobId: string }) {
  const [clusters, setClusters] = useState<PeopleCluster[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);
  const [renameValue, setRenameValue] = useState("");
  const [mergeTarget, setMergeTarget] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true); setError("");
    void api.people(jobId).then((result) => { if (active) setClusters(result.items); })
      .catch((e: unknown) => { if (active) setError(e instanceof Error ? e.message : "Could not load People Collections."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [jobId, version]);

  const current = clusters.find((cluster) => cluster.id === selected) ?? null;
  const otherClusters = clusters.filter((cluster) => cluster.id !== current?.id);

  async function correct(operation: Promise<unknown>): Promise<boolean> {
    try { await operation; setVersion((value) => value + 1); return true; }
    catch (e) { setError(e instanceof Error ? e.message : "Could not correct collection."); return false; }
  }

  return <section className="mt-6 rounded-xl border border-navy-100 bg-white p-4" aria-label="Anonymous People Collections">
    <div className="mb-4 flex items-center justify-between gap-3">
      <div><h3 className="text-sm font-bold text-navy-900">People</h3><p className="mt-1 text-xs text-navy-500">Anonymous recurring faces. Review + correct; no identities inferred.</p></div>
      <button type="button" onClick={() => void correct(api.undoPeopleCorrection(jobId))} className="text-xs font-semibold">Undo</button>
    </div>
    {loading && <p className="text-xs text-navy-500">Grouping faces…</p>}
    {error && <p role="alert" className="text-xs text-red-600">{error}</p>}
    {!loading && !error && clusters.length === 0 && <p className="text-xs text-navy-500">No recurring face clusters found.</p>}
    {clusters.length > 0 && <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">{clusters.map((cluster) => <button key={cluster.id} type="button" onClick={() => { setSelected(cluster.id); setRenameValue(cluster.name || ""); setMergeTarget(""); }} className="rounded-xl border border-navy-100 p-2 text-left hover:border-accent-500">
      <span className="block aspect-square overflow-hidden rounded-lg bg-navy-50"><img src={imageUrl(cluster.representative_image_url)} alt={cluster.title} loading="lazy" className="h-full w-full object-cover" /></span>
      <span className="mt-2 block text-xs font-bold text-navy-900">{cluster.name || cluster.title}</span><span className="mt-1 block text-[10px] text-navy-500">{cluster.photo_count} photos · {cluster.member_count} faces</span>
    </button>)}</div>}

    {current && <div className="mt-5 border-t border-navy-100 pt-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2"><h4 className="text-xs font-bold">{current.name || current.title}</h4><button type="button" onClick={() => setSelected(null)} className="text-xs">Close</button></div>
      <div className="mb-4 flex flex-wrap gap-2">
        <input aria-label="Collection name" value={renameValue} onChange={(e) => setRenameValue(e.target.value)} placeholder="Name this person" className="rounded-lg border px-2 py-1 text-xs" />
        <button type="button" onClick={() => void correct(api.renamePerson(jobId, current.id, renameValue))} className="btn-ghost !px-3 !py-1 !text-xs">Rename</button>
        {otherClusters.length > 0 && <><select aria-label="Merge destination" value={mergeTarget} onChange={(e) => setMergeTarget(e.target.value)} className="rounded-lg border px-2 py-1 text-xs"><option value="">Merge into…</option>{otherClusters.map((cluster) => <option key={cluster.id} value={cluster.id}>{cluster.name || cluster.title}</option>)}</select><button type="button" disabled={!mergeTarget} onClick={() => { const target = mergeTarget; void correct(api.mergePerson(jobId, current.id, target)).then((ok) => { if (ok) setSelected(target); }); }} className="btn-ghost !px-3 !py-1 !text-xs">Merge</button></>}
        <button type="button" onClick={() => { void correct(api.removePersonCluster(jobId, current.id)); setSelected(null); }} className="text-xs font-semibold text-red-600">Remove collection</button>
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">{current.members.map((member, index) => <article key={`${member.image_id}-${member.face_index}`}>
        <a href={imageUrl(member.image_url)} target="_blank" rel="noreferrer" className="block"><img src={imageUrl(member.image_url)} alt={`${current.title} match ${index + 1}`} loading="lazy" className="aspect-square w-full rounded-lg object-cover" /><span className="mt-1 block truncate text-[10px] text-navy-500">{member.name}</span></a>
        <div className="mt-1 flex flex-wrap gap-1"><button type="button" onClick={() => void correct(api.splitPerson(jobId, current.id, [index]))} disabled={current.members.length < 2} className="text-[10px]">Split</button><button type="button" onClick={() => void correct(api.removePersonMember(jobId, current.id, index))} className="text-[10px] text-red-600">Remove / exclude</button></div>
        {otherClusters.length > 0 && <select aria-label={`Assign match ${index + 1}`} value="" onChange={(e) => { if (e.target.value) void correct(api.assignPersonMember(jobId, current.id, index, e.target.value)); }} className="mt-1 w-full rounded border p-1 text-[10px]"><option value="">Assign to…</option>{otherClusters.map((cluster) => <option key={cluster.id} value={cluster.id}>{cluster.name || cluster.title}</option>)}</select>}
      </article>)}</div>
    </div>}
  </section>;
}
