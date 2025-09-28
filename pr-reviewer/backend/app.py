import os, tempfile, shutil, json, subprocess
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from analyzer import analyze
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()  # carga backend/.env en local

API_ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app = FastAPI(title="PR Pre-Review API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in API_ALLOWED_ORIGINS],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"ok": True}

class AnalyzeReq(BaseModel):
    repo_url: str
    base_ref: str
    head_ref: str
    token: Optional[str] = None

class SummarizeReq(BaseModel):
    findings: list
    model: str = "gpt-4o-mini"

@app.post("/analyze")
def analyze_pr(req: AnalyzeReq):
    tmp = tempfile.mkdtemp(prefix="prreview-")
    try:
        repo_url = req.repo_url
        if req.token and repo_url.startswith("https://"):
            parts = repo_url.split("https://", 1)[1]
            repo_url = f"https://{req.token}:x-oauth-basic@{parts}"

        subprocess.check_call(["git", "clone", "--no-checkout", "--filter=blob:none", repo_url, tmp])
        subprocess.check_call(["git", "-C", tmp, "fetch", "--all", "--prune"])
        subprocess.check_call(["git", "-C", tmp, "checkout", req.head_ref, "--", "."])

        report = analyze(tmp, req.base_ref, req.head_ref)
        return {"ok": True, "report": report}
    except subprocess.CalledProcessError as e:
        return {"ok": False, "error": f"git error: {e}"}
    except Exception as e:
        return {"ok": False, "error": str(e)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

@app.post("/summarize")
def summarize(req: SummarizeReq):
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        return {
            "ok": True,
            "summary": {
                "resumen":"Cambio significativo con riesgo en API surface.",
                "riesgos_principales":["Rutas removidas","Cambios de firma","Migrations destructivas","Bump mayor"],
                "test_plan_priorizado":[
                    {"tipo":"contract","descripcion":"Validar OpenAPI/GraphQL contra consumidores"},
                    {"tipo":"integration","descripcion":"Probar endpoints afectados"},
                    {"tipo":"unit","descripcion":"Tests sobre firmas cambiadas"},
                    {"tipo":"e2e","descripcion":"Happy path y rollback con feature flag"}
                ],
                "checklist_release":["Changelog","Comms a consumidores","Canary/Feature flag","Backfill si schema cambió"],
                "_demo": True
            }
        }
    client = OpenAI(api_key=api_key)
    prompt = {
      "rol": "Staff Engineer revisor de PRs",
      "objetivo": "Resumen ejecutivo + test plan priorizado",
      "restricciones": [
        "Ser conciso y accionable",
        "Enfocar en riesgos de breaking (API, rutas, esquemas, migrations)"
      ],
      "formato": {
        "resumen": "string",
        "riesgos_principales": ["string"],
        "test_plan_priorizado":[{"tipo":"unit|integration|contract|e2e","descripcion":"string"}],
        "checklist_release":["string"]
      },
      "hallazgos": req.findings[:200]
    }
    chat = client.chat.completions.create(
        model=req.model,
        temperature=0.2,
        response_format={"type":"json_object"},
        messages=[
            {"role":"system","content":"Sos un Staff Engineer con foco en calidad y compatibilidad."},
            {"role":"user","content": json.dumps(prompt, ensure_ascii=False)}
        ]
    )
    return {"ok": True, "summary": json.loads(chat.choices[0].message.content)}
