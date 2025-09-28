import React, { useState, useEffect } from "react";
import { analyze, summarize, checkHealth } from "./api";

type Finding = { file: string; kind: string; detail: string; severity: "high" | "medium" | "low" };
type HealthStatus = { status: string; service: string; version: string; openai_configured: boolean };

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
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [showAdvanced, setShowAdvanced] = useState(false);

  useEffect(() => {
    checkHealth().then(setHealth).catch(() => setHealth(null));
  }, []);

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
      setError(err.message || "Error de conexión");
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
      setError(err.message || "Error de conexión al generar resumen");
    } finally {
      setSummarizing(false);
    }
  };

  const exportReport = () => {
    if (!report) return;
    const data = {
      timestamp: new Date().toISOString(),
      repository: repoUrl,
      comparison: `${baseRef}...${headRef}`,
      report,
      summary
    };
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `pr-review-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const sevColor = (s: string) => s === "high" ? "bg-red-600" : s === "medium" ? "bg-yellow-600" : "bg-zinc-600";
  const sevBorder = (s: string) => s === "high" ? "border-red-500" : s === "medium" ? "border-yellow-500" : "border-zinc-500";

  return (
    <div className="max-w-6xl mx-auto p-6 min-h-screen bg-zinc-950 text-white">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-400 to-emerald-400 bg-clip-text text-transparent">
            PR Pre-Review
          </h1>
          <p className="text-zinc-400 mt-1">Análisis automático de breaking changes</p>
        </div>
        
        <div className="flex items-center gap-3">
          {health && (
            <div className={`flex items-center gap-2 px-3 py-1 rounded-full text-xs ${
              health.status === 'healthy' ? 'bg-emerald-900 text-emerald-300' : 'bg-red-900 text-red-300'
            }`}>
              <div className={`w-2 h-2 rounded-full ${
                health.status === 'healthy' ? 'bg-emerald-400' : 'bg-red-400'
              }`} />
              API {health.status}
              {!health.openai_configured && (
                <span className="text-yellow-400 ml-1" title="OpenAI no configurado">
                  ⚠️
                </span>
              )}
            </div>
          )}
          
          {report && (
            <button
              onClick={exportReport}
              className="px-3 py-1 text-xs bg-zinc-800 hover:bg-zinc-700 rounded border border-zinc-600"
            >
              📄 Exportar
            </button>
          )}
        </div>
      </div>

      <div className="bg-zinc-900 rounded-lg p-6 mb-6 border border-zinc-800">
        <div className="grid md:grid-cols-3 gap-4 mb-4">
          <div>
            <label className="block text-sm font-medium text-zinc-300 mb-2">Repository URL</label>
            <input 
              className="w-full px-3 py-2 rounded-lg bg-zinc-800 border border-zinc-700 focus:border-blue-500 focus:outline-none" 
              value={repoUrl} 
              onChange={e => setRepoUrl(e.target.value)} 
              placeholder="https://github.com/org/repo.git"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-zinc-300 mb-2">Base Branch</label>
            <input 
              className="w-full px-3 py-2 rounded-lg bg-zinc-800 border border-zinc-700 focus:border-blue-500 focus:outline-none" 
              value={baseRef} 
              onChange={e => setBaseRef(e.target.value)} 
              placeholder="origin/main"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-zinc-300 mb-2">Head Branch</label>
            <input 
              className="w-full px-3 py-2 rounded-lg bg-zinc-800 border border-zinc-700 focus:border-blue-500 focus:outline-none" 
              value={headRef} 
              onChange={e => setHeadRef(e.target.value)} 
              placeholder="origin/feature"
            />
          </div>
        </div>
        
        <div className="mb-4">
          <button
            onClick={() => setShowAdvanced(!showAdvanced)}
            className="text-sm text-zinc-400 hover:text-zinc-300 flex items-center gap-2"
          >
            <span>{showAdvanced ? '▼' : '▶'}</span>
            Configuración avanzada
          </button>
          
          {showAdvanced && (
            <div className="mt-3">
              <label className="block text-sm font-medium text-zinc-300 mb-2">GitHub Token (opcional)</label>
              <input 
                type="password"
                className="w-full px-3 py-2 rounded-lg bg-zinc-800 border border-zinc-700 focus:border-blue-500 focus:outline-none" 
                value={token} 
                onChange={e => setToken(e.target.value)} 
                placeholder="ghp_xxxxxxxxxxxxxxxxxxxx (para repos privados)"
              />
              <p className="text-xs text-zinc-500 mt-1">Token necesario solo para repositorios privados</p>
            </div>
          )}
        </div>
      </div>

      <div className="flex gap-3 mb-6">
        <button 
          onClick={onAnalyze} 
          disabled={loading || !repoUrl || !baseRef || !headRef}
          className="px-6 py-3 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed font-medium flex items-center gap-2 transition-colors"
        >
          {loading ? (
            <>
              <div className="animate-spin w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
              Analizando...
            </>
          ) : (
            <>
              🔍 Analizar PR
            </>
          )}
        </button>
        
        <button 
          onClick={onSummarize} 
          disabled={!report || summarizing}
          className="px-6 py-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 disabled:cursor-not-allowed font-medium flex items-center gap-2 transition-colors"
        >
          {summarizing ? (
            <>
              <div className="animate-spin w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
              Generando...
            </>
          ) : (
            <>
              🤖 Resumen + Test Plan
            </>
          )}
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-900 border border-red-700 mb-6 flex items-start gap-3">
          <span className="text-red-400 text-xl">⚠️</span>
          <div>
            <h3 className="font-medium text-red-300 mb-1">Error</h3>
            <p className="text-red-200">{error}</p>
          </div>
        </div>
      )}

      {report && (
        <>
          <div className="grid md:grid-cols-3 gap-4 mb-6">
            <div className="bg-zinc-900 rounded-lg p-4 border border-zinc-800">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-blue-600 rounded-lg">
                  📁
                </div>
                <div>
                  <p className="text-2xl font-bold">{report.files_changed}</p>
                  <p className="text-sm text-zinc-400">Archivos cambiados</p>
                </div>
              </div>
            </div>
            
            <div className="bg-zinc-900 rounded-lg p-4 border border-zinc-800">
              <div className="flex items-center gap-3">
                <div className={`p-2 rounded-lg ${
                  report.score >= 10 ? 'bg-red-600' : 
                  report.score >= 5 ? 'bg-yellow-600' : 'bg-emerald-600'
                }`}>
                  {report.score >= 10 ? '🚨' : report.score >= 5 ? '⚠️' : '✅'}
                </div>
                <div>
                  <p className="text-2xl font-bold">{report.score}</p>
                  <p className="text-sm text-zinc-400">Puntaje de riesgo</p>
                </div>
              </div>
            </div>
            
            <div className="bg-zinc-900 rounded-lg p-4 border border-zinc-800">
              <div className="flex items-center gap-3">
                <div className={`p-2 rounded-lg ${
                  report.findings?.filter((f: Finding) => f.severity === 'high').length > 0 ? 'bg-red-600' : 
                  report.findings?.filter((f: Finding) => f.severity === 'medium').length > 0 ? 'bg-yellow-600' : 'bg-emerald-600'
                }`}>
                  🔍
                </div>
                <div>
                  <p className="text-2xl font-bold">{report.findings?.length || 0}</p>
                  <p className="text-sm text-zinc-400">Hallazgos</p>
                </div>
              </div>
            </div>
          </div>

          <div className="mb-6">
            <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
              🔍 Hallazgos
              {report.findings?.length > 0 && (
                <span className="text-sm bg-zinc-800 px-2 py-1 rounded">
                  {report.findings.length}
                </span>
              )}
            </h2>
            
            {report.findings?.length ? (
              <div className="space-y-3">
                {report.findings.map((f: Finding, i: number) => (
                  <div key={i} className={`p-4 rounded-lg border-l-4 bg-zinc-900 ${sevBorder(f.severity)}`}>
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-2">
                          <span className={`px-2 py-1 rounded text-xs font-medium ${sevColor(f.severity)}`}>
                            {f.severity.toUpperCase()}
                          </span>
                          <span className="text-sm bg-zinc-800 px-2 py-1 rounded font-mono">
                            {f.kind}
                          </span>
                        </div>
                        <p className="font-medium mb-1">{f.detail}</p>
                        <p className="text-sm text-zinc-400 font-mono">{f.file}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 bg-zinc-900 rounded-lg border border-zinc-800">
                <div className="text-4xl mb-2">✅</div>
                <p className="text-lg font-medium text-emerald-400">Sin hallazgos críticos</p>
                <p className="text-sm text-zinc-400">No se detectaron cambios que puedan romper compatibilidad</p>
              </div>
            )}
          </div>

          <div className="mb-6">
            <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
              📄 Archivos modificados
              <span className="text-sm bg-zinc-800 px-2 py-1 rounded">
                {report.file_summary?.length || 0}
              </span>
            </h2>
            
            <div className="bg-zinc-900 rounded-lg border border-zinc-800 overflow-hidden">
              <div className="overflow-x-auto">
                <table className="min-w-full text-sm">
                  <thead className="bg-zinc-800">
                    <tr>
                      <th className="text-left p-3 font-medium">Tipo</th>
                      <th className="text-left p-3 font-medium">Archivo</th>
                      <th className="text-right p-3 font-medium">+bytes</th>
                      <th className="text-right p-3 font-medium">-bytes</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.file_summary?.map((f: any, i: number) => (
                      <tr key={i} className="border-t border-zinc-800 hover:bg-zinc-850">
                        <td className="p-3">
                          <span className={`px-2 py-1 rounded text-xs font-medium ${
                            f.change === 'A' ? 'bg-emerald-900 text-emerald-300' :
                            f.change === 'D' ? 'bg-red-900 text-red-300' :
                            f.change === 'M' ? 'bg-blue-900 text-blue-300' :
                            'bg-zinc-700 text-zinc-300'
                          }`}>
                            {f.change === 'A' ? 'Added' : f.change === 'D' ? 'Deleted' : f.change === 'M' ? 'Modified' : f.change}
                          </span>
                        </td>
                        <td className="p-3 font-mono text-zinc-300">{f.file}</td>
                        <td className="p-3 text-right text-emerald-400">+{f.added_bytes.toLocaleString()}</td>
                        <td className="p-3 text-right text-red-400">-{f.removed_bytes.toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {summary && (
            <div className="mt-6 bg-zinc-900 rounded-lg p-6 border border-zinc-800">
              <div className="flex items-center gap-2 mb-4">
                <h2 className="text-xl font-semibold">🤖 Resumen asistido</h2>
                {summary._demo && (
                  <span className="px-2 py-1 text-xs bg-yellow-900 text-yellow-300 rounded">
                    DEMO
                  </span>
                )}
              </div>
              
              <div className="bg-zinc-800 rounded-lg p-4 mb-6">
                <p className="text-zinc-200">{summary.resumen}</p>
              </div>

              <div className="grid md:grid-cols-2 gap-6">
                <div>
                  <h3 className="font-semibold mb-3 flex items-center gap-2">
                    ⚠️ Riesgos principales
                  </h3>
                  <ul className="space-y-2">
                    {summary.riesgos_principales?.map((r: string, i: number) => (
                      <li key={i} className="flex items-start gap-2">
                        <span className="text-red-400 mt-1">•</span>
                        <span className="text-zinc-300">{r}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div>
                  <h3 className="font-semibold mb-3 flex items-center gap-2">
                    🧪 Test plan
                  </h3>
                  <ul className="space-y-2">
                    {summary.test_plan_priorizado?.map((t: any, i: number) => (
                      <li key={i} className="flex items-start gap-2">
                        <span className={`px-2 py-0.5 text-xs rounded font-medium ${
                          t.tipo === 'e2e' ? 'bg-purple-900 text-purple-300' :
                          t.tipo === 'integration' ? 'bg-blue-900 text-blue-300' :
                          t.tipo === 'contract' ? 'bg-orange-900 text-orange-300' :
                          'bg-emerald-900 text-emerald-300'
                        }`}>
                          {t.tipo}
                        </span>
                        <span className="text-zinc-300">{t.descripcion}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <div className="mt-6">
                <h3 className="font-semibold mb-3 flex items-center gap-2">
                  ✅ Checklist de release
                </h3>
                <div className="grid md:grid-cols-2 gap-2">
                  {summary.checklist_release?.map((c: string, i: number) => (
                    <label key={i} className="flex items-center gap-2 p-2 rounded hover:bg-zinc-800 cursor-pointer">
                      <input type="checkbox" className="rounded" />
                      <span className="text-zinc-300">{c}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          )}
        </>
      )}
      
      <footer className="mt-12 pt-6 border-t border-zinc-800 text-center text-zinc-500 text-sm">
        <p>PR Pre-Review • Detecta breaking changes automáticamente • Powered by OpenAI</p>
      </footer>
    </div>
  );
}
