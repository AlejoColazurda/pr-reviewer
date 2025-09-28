import os, tempfile, shutil, json, subprocess, logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, validator
from typing import Optional
from analyzer import analyze
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()  # carga backend/.env en local

# Configure logging
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

# Validate required environment variables
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY or OPENAI_API_KEY.startswith("sk-proj-XXXXXXXXXXXXXXXXXXXXXXXX"):
    logger.warning("OPENAI_API_KEY not configured or using placeholder. Summarize endpoint will return demo data.")

API_ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app = FastAPI(title="PR Pre-Review API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in API_ALLOWED_ORIGINS],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AnalyzeReq(BaseModel):
    repo_url: str
    base_ref: str
    head_ref: str
    token: Optional[str] = None
    
    @validator('repo_url')
    def validate_repo_url(cls, v):
        if not v.startswith(('https://', 'git@')):
            raise ValueError('Repository URL must start with https:// or git@')
        return v

class SummarizeReq(BaseModel):
    findings: list
    model: str = "gpt-4o-mini"

@app.post("/analyze")
def analyze_pr(req: AnalyzeReq):
    tmp = tempfile.mkdtemp(prefix="prreview-")
    try:
        logger.info(f"Analyzing PR: {req.repo_url} ({req.base_ref} -> {req.head_ref})")
        
        repo_url = req.repo_url
        if req.token and repo_url.startswith("https://"):
            parts = repo_url.split("https://", 1)[1]
            repo_url = f"https://{req.token}:x-oauth-basic@{parts}"

        # Clone repository with better error handling
        try:
            subprocess.check_call(["git", "clone", "--no-checkout", "--filter=blob:none", repo_url, tmp], 
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode() if e.stderr else "Unknown git error"
            if "Authentication failed" in error_msg:
                raise HTTPException(status_code=401, detail="Repository authentication failed. Check your token.")
            elif "Repository not found" in error_msg:
                raise HTTPException(status_code=404, detail="Repository not found or access denied.")
            else:
                raise HTTPException(status_code=400, detail=f"Git clone failed: {error_msg}")

        # Fetch and checkout
        try:
            subprocess.check_call(["git", "-C", tmp, "fetch", "--all", "--prune"], 
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            subprocess.check_call(["git", "-C", tmp, "checkout", req.head_ref, "--", "."], 
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode() if e.stderr else "Unknown git error"
            if "reference not found" in error_msg:
                raise HTTPException(status_code=400, detail=f"Reference '{req.head_ref}' not found in repository.")
            else:
                raise HTTPException(status_code=400, detail=f"Git checkout failed: {error_msg}")

        report = analyze(tmp, req.base_ref, req.head_ref)
        logger.info(f"Analysis completed. Found {len(report.get('findings', []))} issues.")
        return {"ok": True, "report": report}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

@app.post("/summarize")
def summarize(req: SummarizeReq):
    api_key = OPENAI_API_KEY
    if not api_key or api_key.startswith("sk-proj-XXXXXXXXXXXXXXXXXXXXXXXX"):
        logger.info("Using demo summary (no valid OpenAI API key)")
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
    try:
        logger.info(f"Generating AI summary for {len(req.findings)} findings")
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
        summary = json.loads(chat.choices[0].message.content)
        logger.info("AI summary generated successfully")
        return {"ok": True, "summary": summary}
    except Exception as e:
        logger.error(f"OpenAI API error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate summary: {str(e)}")
