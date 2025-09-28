import React, { useState } from "react";
import { analyze, summarize } from "./api";

type Finding = { file:string; kind:string; detail:string; severity:"high"|"medium"|"low" };

interface ApiError {
  detail: string;
  status?: number;
}

export default function App() {
  const [repoUrl, setRepoUrl] = useState("https://github.com/ORG/REPO.git");
  const [baseRef, setBaseRef] = useState("origin/main");
  const [headRef, setHeadRef] = useState("origin/feature");
  const [token, setToken] = useState("");
  const [loading, setLoading] = useState(false);
  const [summarizing, setSummarizing] = useState(false);
  const [report, setReport] = useState<any>(null);
  const [summary, setSummary] = useState<any>(null);
  const [error, setError] = useState<string>("");

  const onAnalyze = async () => {
    setLoading(true); 
    setError(""); 
    setReport(null); 
    setSummary(null);
    
    try {
      const res = await analyze({ 
        repo_url: repoUrl, 
        base_ref: baseRef, 
        head_ref: headRef, 
        token: token || undefined 
      });
      
      if (!res.ok) { 
        setError(res.error || "Error desconocido"); 
        return; 
      }
      setReport(res.report);
    } catch (err: any) {
      console.error("Analysis error:", err);
      if (err.detail) {
        setError(`Error del servidor: ${err.detail}`);
      } else if (err.message) {
        setError(`Error de conexión: ${err.message}`);
      } else {
        setError("Error desconocido durante el análisis");
      }
    } finally {
      setLoading(false);
    }
  };

  const onSummarize = async () => {
    if (!report) return;
    
    setSummarizing(true);
    setError("");
    
    try {
      const res = await summarize(report.findings || []);
      if (res.ok) {
        setSummary(res.summary);
      } else {
        setError(res.error || "Error en resumen");
      }
    } catch (err: any) {
      console.error("Summarize error:", err);
      if (err.detail) {
        setError(`Error del servidor: ${err.detail}`);
      } else if (err.message) {
        setError(`Error de conexión: ${err.message}`);
      } else {
        setError("Error desconocido durante el resumen");
      }
    } finally {
      setSummarizing(false);
    }
  };

  const sevColor = (s: string) => s === "high" ? "badge-high" : s === "medium" ? "badge-medium" : "badge-low";
  
  const isValidUrl = (url: string) => {
    return url.startsWith('https://github.com/') || url.startsWith('git@github.com:');
  };

  const getRiskLevel = (score: number) => {
    if (score >= 10) return { level: "Alto", color: "text-red-400" };
    if (score >= 5) return { level: "Medio", color: "text-yellow-400" };
    return { level: "Bajo", color: "text-green-400" };
  };

  return (
    <div className="max-w-6xl mx-auto p-6">
      <div className="mb-6">
        <h1 className="text-3xl font-bold mb-2">PR Pre-Review</h1>
        <p className="text-zinc-400">Analiza cambios breaking en Pull Requests</p>
      </div>

      <div className="bg-zinc-900 rounded-lg p-6 mb-6">
        <h2 className="text-lg font-semibold mb-4">Configuración del PR</h2>
        <div className="grid md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium mb-2">Repository URL *</label>
            <input 
              className={`input-field ${!isValidUrl(repoUrl) && repoUrl.length > 0 ? 'border-red-500' : ''}`}
              value={repoUrl} 
              onChange={e=>setRepoUrl(e.target.value)} 
              placeholder="https://github.com/org/repo.git"
            />
            {!isValidUrl(repoUrl) && repoUrl.length > 0 && (
              <p className="text-red-400 text-sm mt-1">URL debe ser de GitHub (https:// o git@)</p>
            )}
          </div>
          <div>
            <label className="block text-sm font-medium mb-2">Base Branch</label>
            <input 
              className="input-field"
              value={baseRef} 
              onChange={e=>setBaseRef(e.target.value)} 
              placeholder="origin/main"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-2">Head Branch</label>
            <input 
              className="input-field"
              value={headRef} 
              onChange={e=>setHeadRef(e.target.value)} 
              placeholder="origin/feature"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-2">GitHub Token (opcional)</label>
            <input 
              className="input-field"
              type="password"
              value={token} 
              onChange={e=>setToken(e.target.value)} 
              placeholder="ghp_xxxxxxxxxxxx"
            />
            <p className="text-zinc-500 text-sm mt-1">Para repositorios privados</p>
          </div>
        </div>
      </div>

      <div className="flex gap-3 mb-6">
        <button 
          onClick={onAnalyze} 
          disabled={loading || !repoUrl.trim() || !isValidUrl(repoUrl)} 
          className="btn-primary"
        >
          {loading ? "Analizando..." : "Analizar PR"}
        </button>
        <button 
          onClick={onSummarize} 
          disabled={!report || summarizing} 
          className="btn-secondary"
        >
          {summarizing ? "Generando resumen..." : "Resumen + Test Plan"}
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-900/50 border border-red-800 mb-6">
          <div className="flex items-center">
            <svg className="w-5 h-5 text-red-400 mr-2" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
            </svg>
            <span className="text-red-200">{error}</span>
          </div>
        </div>
      )}

      {report && (
        <>
          <div className="card mb-6">
            <h2 className="text-xl font-semibold mb-4">Resumen del Análisis</h2>
            <div className="grid md:grid-cols-3 gap-4">
              <div className="bg-zinc-800 rounded-lg p-4">
                <div className="text-2xl font-bold text-blue-400">{report.files_changed}</div>
                <div className="text-sm text-zinc-400">Archivos modificados</div>
              </div>
              <div className="bg-zinc-800 rounded-lg p-4">
                <div className={`text-2xl font-bold ${getRiskLevel(report.score).color}`}>{report.score}</div>
                <div className="text-sm text-zinc-400">Puntaje de riesgo</div>
              </div>
              <div className="bg-zinc-800 rounded-lg p-4">
                <div className={`text-2xl font-bold ${getRiskLevel(report.score).color}`}>{getRiskLevel(report.score).level}</div>
                <div className="text-sm text-zinc-400">Nivel de riesgo</div>
              </div>
            </div>
          </div>

          <div className="card mb-6">
            <h2 className="text-xl font-semibold mb-4">Hallazgos de Riesgo</h2>
            {report.findings?.length ? (
              <div className="overflow-auto rounded-lg border border-zinc-700">
                <table className="min-w-full text-sm">
                  <thead className="bg-zinc-800">
                    <tr>
                      <th className="text-left p-3 font-medium">Severidad</th>
                      <th className="text-left p-3 font-medium">Tipo</th>
                      <th className="text-left p-3 font-medium">Archivo</th>
                      <th className="text-left p-3 font-medium">Detalle</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.findings.map((f: Finding, i: number) => (
                      <tr key={i} className="border-t border-zinc-700 hover:bg-zinc-800/50">
                        <td className="p-3">
                          <span className={`px-3 py-1 rounded-full text-xs font-medium ${sevColor(f.severity)}`}>
                            {f.severity.toUpperCase()}
                          </span>
                        </td>
                        <td className="p-3 font-mono text-xs">{f.kind}</td>
                        <td className="p-3 font-mono text-xs text-blue-400">{f.file}</td>
                        <td className="p-3">{f.detail}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-center py-8">
                <div className="text-green-400 text-4xl mb-2">✅</div>
                <div className="text-zinc-400">Sin hallazgos de riesgo detectados</div>
              </div>
            )}
          </div>

          <div className="card mb-6">
            <h2 className="text-xl font-semibold mb-4">Archivos Modificados</h2>
            <div className="overflow-auto rounded-lg border border-zinc-700">
              <table className="min-w-full text-sm">
                <thead className="bg-zinc-800">
                  <tr>
                    <th className="text-left p-3 font-medium">Cambio</th>
                    <th className="text-left p-3 font-medium">Archivo</th>
                    <th className="text-left p-3 font-medium">+bytes</th>
                    <th className="text-left p-3 font-medium">-bytes</th>
                  </tr>
                </thead>
                <tbody>
                  {report.file_summary?.map((f: any, i: number) => (
                    <tr key={i} className="border-t border-zinc-700 hover:bg-zinc-800/50">
                      <td className="p-3">
                        <span className={`px-2 py-1 rounded text-xs font-medium ${
                          f.change === 'A' ? 'bg-green-600' : 
                          f.change === 'D' ? 'bg-red-600' : 
                          f.change === 'M' ? 'bg-blue-600' : 'bg-zinc-600'
                        }`}>
                          {f.change === 'A' ? 'AGREGADO' : f.change === 'D' ? 'ELIMINADO' : f.change === 'M' ? 'MODIFICADO' : f.change}
                        </span>
                      </td>
                      <td className="p-3 font-mono text-xs text-blue-400">{f.file}</td>
                      <td className="p-3 text-green-400">+{f.added_bytes}</td>
                      <td className="p-3 text-red-400">-{f.removed_bytes}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {summary && (
            <div className="card">
              <div className="flex items-center mb-4">
                <div className="w-8 h-8 bg-emerald-600 rounded-full flex items-center justify-center mr-3">
                  <svg className="w-5 h-5 text-white" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                  </svg>
                </div>
                <h2 className="text-xl font-semibold">Resumen Asistido por IA</h2>
                {summary._demo && (
                  <span className="ml-2 px-2 py-1 bg-yellow-600 text-xs rounded-full">DEMO</span>
                )}
              </div>
              
              <div className="space-y-6">
                <div>
                  <h3 className="font-semibold text-lg mb-2">Resumen Ejecutivo</h3>
                  <p className="text-zinc-300 leading-relaxed">{summary.resumen}</p>
                </div>

                <div>
                  <h3 className="font-semibold text-lg mb-3">Riesgos Principales</h3>
                  <div className="grid gap-2">
                    {summary.riesgos_principales?.map((r:string, i:number)=>(
                      <div key={i} className="flex items-center p-3 bg-red-900/20 border border-red-800 rounded-lg">
                        <div className="w-2 h-2 bg-red-400 rounded-full mr-3"></div>
                        <span>{r}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h3 className="font-semibold text-lg mb-3">Plan de Testing Priorizado</h3>
                  <div className="grid gap-3">
                    {summary.test_plan_priorizado?.map((t:any,i:number)=>(
                      <div key={i} className="p-4 bg-zinc-800 rounded-lg border border-zinc-700">
                        <div className="flex items-center mb-2">
                          <span className={`px-3 py-1 rounded-full text-xs font-medium ${
                            t.tipo === 'unit' ? 'bg-blue-600' :
                            t.tipo === 'integration' ? 'bg-green-600' :
                            t.tipo === 'contract' ? 'bg-purple-600' :
                            'bg-orange-600'
                          }`}>
                            {t.tipo.toUpperCase()}
                          </span>
                        </div>
                        <p className="text-zinc-300">{t.descripcion}</p>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h3 className="font-semibold text-lg mb-3">Checklist de Release</h3>
                  <div className="grid gap-2">
                    {summary.checklist_release?.map((c:string,i:number)=>(
                      <div key={i} className="flex items-center p-3 bg-zinc-800 rounded-lg border border-zinc-700">
                        <div className="w-5 h-5 border-2 border-zinc-600 rounded mr-3"></div>
                        <span>{c}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
