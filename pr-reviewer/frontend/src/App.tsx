import React, { useState } from "react";
import { analyze, summarize } from "./api";

type Finding = { file:string; kind:string; detail:string; severity:"high"|"medium"|"low" };

export default function App() {
  const [repoUrl, setRepoUrl] = useState("https://github.com/ORG/REPO.git");
  const [baseRef, setBaseRef] = useState("origin/main");
  const [headRef, setHeadRef] = useState("origin/feature");
  const [token, setToken] = useState("");
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<any>(null);
  const [summary, setSummary] = useState<any>(null);
  const [error, setError] = useState<string>("");

  const onAnalyze = async () => {
    setLoading(true); setError(""); setReport(null); setSummary(null);
    const res = await analyze({ repo_url: repoUrl, base_ref: baseRef, head_ref: headRef, token: token || undefined });
    setLoading(false);
    if (!res.ok) { setError(res.error || "Error desconocido"); return; }
    setReport(res.report);
  };

  const onSummarize = async () => {
    if (!report) return;
    const res = await summarize(report.findings || []);
    if (res.ok) setSummary(res.summary); else setError(res.error || "Error en resumen");
  };

  const sevColor = (s: string) => s === "high" ? "bg-red-600" : s === "medium" ? "bg-yellow-600" : "bg-zinc-600";

  return (
    <div className="max-w-6xl mx-auto p-6">
      <h1 className="text-2xl font-bold mb-4">PR Pre-Review — Breaking Changes</h1>

      <div className="grid md:grid-cols-4 gap-3 mb-4">
        <input className="px-3 py-2 rounded bg-zinc-800" value={repoUrl} onChange={e=>setRepoUrl(e.target.value)} placeholder="https://github.com/org/repo.git"/>
        <input className="px-3 py-2 rounded bg-zinc-800" value={baseRef} onChange={e=>setBaseRef(e.target.value)} placeholder="origin/main"/>
        <input className="px-3 py-2 rounded bg-zinc-800" value={headRef} onChange={e=>setHeadRef(e.target.value)} placeholder="origin/feature"/>
        <input className="px-3 py-2 rounded bg-zinc-800" value={token} onChange={e=>setToken(e.target.value)} placeholder="(opcional) token GH para privados"/>
      </div>

      <div className="flex gap-3 mb-6">
        <button onClick={onAnalyze} disabled={loading} className="px-4 py-2 rounded bg-blue-600 hover:bg-blue-500 disabled:opacity-50">{loading ? "Analizando..." : "Analizar PR"}</button>
        <button onClick={onSummarize} disabled={!report} className="px-4 py-2 rounded bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50">Resumen + Test Plan</button>
      </div>

      {error && <div className="p-3 rounded bg-red-900 mb-4">{error}</div>}

      {report && (
        <>
          <div className="mb-4">
            <p>Archivos cambiados: <b>{report.files_changed}</b></p>
            <p>Puntaje de riesgo: <b>{report.score}</b></p>
          </div>

          <h2 className="text-xl font-semibold mb-2">Hallazgos</h2>
          {report.findings?.length ? (
            <div className="overflow-auto rounded border border-zinc-700 mb-6">
              <table className="min-w-full text-sm">
                <thead className="bg-zinc-900">
                  <tr>
                    <th className="text-left p-2">Sev</th>
                    <th className="text-left p-2">Kind</th>
                    <th className="text-left p-2">File</th>
                    <th className="text-left p-2">Detail</th>
                  </tr>
                </thead>
                <tbody>
                  {report.findings.map((f: Finding, i: number) => (
                    <tr key={i} className="border-t border-zinc-800">
                      <td className="p-2"><span className={`px-2 py-1 rounded text-xs ${sevColor(f.severity)}`}>{f.severity}</span></td>
                      <td className="p-2">{f.kind}</td>
                      <td className="p-2">{f.file}</td>
                      <td className="p-2">{f.detail}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <div className="mb-6">✅ Sin hallazgos heurísticos</div>}

          <h2 className="text-xl font-semibold mb-2">Archivos</h2>
          <div className="overflow-auto rounded border border-zinc-700">
            <table className="min-w-full text-sm">
              <thead className="bg-zinc-900">
                <tr>
                  <th className="text-left p-2">Change</th>
                  <th className="text-left p-2">File</th>
                  <th className="text-left p-2">+bytes</th>
                  <th className="text-left p-2">-bytes</th>
                </tr>
              </thead>
              <tbody>
                {report.file_summary?.map((f: any, i: number) => (
                  <tr key={i} className="border-t border-zinc-800">
                    <td className="p-2">{f.change}</td>
                    <td className="p-2">{f.file}</td>
                    <td className="p-2">{f.added_bytes}</td>
                    <td className="p-2">{f.removed_bytes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {summary && (
            <div className="mt-6 space-y-3">
              <h2 className="text-xl font-semibold">Resumen asistido</h2>
              <p>{summary.resumen}</p>

              <h3 className="font-semibold">Riesgos principales</h3>
              <ul className="list-disc pl-6">
                {summary.riesgos_principales?.map((r:string, i:number)=><li key={i}>{r}</li>)}
              </ul>

              <h3 className="font-semibold">Test plan</h3>
              <ul className="list-disc pl-6">
                {summary.test_plan_priorizado?.map((t:any,i:number)=><li key={i}><b>{t.tipo}</b>: {t.descripcion}</li>)}
              </ul>

              <h3 className="font-semibold">Checklist de release</h3>
              <ul className="list-disc pl-6">
                {summary.checklist_release?.map((c:string,i:number)=><li key={i}>{c}</li>)}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  );
}
