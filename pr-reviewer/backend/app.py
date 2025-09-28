import os, tempfile, shutil, json, subprocess, logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
import hmac
import hashlib
from analyzer import analyze
from openai import OpenAI
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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

class AnalyzeReq(BaseModel):
    repo_url: str
    base_ref: str
    head_ref: str
    token: Optional[str] = None
    
    @validator('repo_url')
    def validate_repo_url(cls, v):
        if not v or not (v.startswith('https://') or v.startswith('git@')):
            raise ValueError('repo_url must be a valid git URL')
        return v
    
    @validator('base_ref', 'head_ref')
    def validate_refs(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('refs cannot be empty')
        return v.strip()

class SummarizeReq(BaseModel):
    findings: List[dict]
    model: str = "gpt-4o-mini"
    
    @validator('model')
    def validate_model(cls, v):
        allowed_models = ['gpt-4o-mini', 'gpt-4o', 'gpt-3.5-turbo']
        if v not in allowed_models:
            raise ValueError(f'model must be one of {allowed_models}')
        return v

class WebhookPayload(BaseModel):
    """GitHub webhook payload for PR events"""
    action: str
    pull_request: Dict[str, Any]
    repository: Dict[str, Any]

@app.get("/health")
def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "service": "PR Reviewer API",
        "version": "1.0.0",
        "openai_configured": bool(os.getenv("OPENAI_API_KEY")),
    "webhook_configured": bool(os.getenv("GITHUB_WEBHOOK_SECRET")),
    "github_token_configured": bool(os.getenv("GITHUB_TOKEN"))
    }

@app.post("/analyze")
def analyze_pr(req: AnalyzeReq):
    """Analyze a PR for breaking changes"""
    logger.info(f"Starting analysis for {req.repo_url} ({req.base_ref}..{req.head_ref})")
    tmp = tempfile.mkdtemp(prefix="prreview-")
    
    try:
        repo_url = req.repo_url
        
        # Add authentication if token provided
        if req.token and repo_url.startswith("https://"):
            parts = repo_url.split("https://", 1)[1]
            repo_url = f"https://{req.token}:x-oauth-basic@{parts}"
        
        # Clone repository with optimizations
        logger.info(f"Cloning repository: {req.repo_url}")
        subprocess.check_call(
            ["git", "clone", "--no-checkout", "--filter=blob:none", "--depth=50", repo_url, tmp],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=300  # 5 minute timeout
        )
        
        # Fetch refs
        subprocess.check_call(
            ["git", "-C", tmp, "fetch", "--all", "--prune"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=120
        )
        
        # Checkout head ref
        subprocess.check_call(
            ["git", "-C", tmp, "checkout", req.head_ref, "--", "."],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=60
        )
        
        # Analyze changes
        logger.info("Running analysis...")
        report = analyze(tmp, req.base_ref, req.head_ref)
        
        logger.info(f"Analysis complete: {report['files_changed']} files, score {report['score']}")
        return {"ok": True, "report": report}
        
    except subprocess.TimeoutExpired:
        logger.error("Git operation timed out")
        raise HTTPException(status_code=408, detail="Repository operation timed out")
    except subprocess.CalledProcessError as e:
        error_msg = e.stderr.decode() if e.stderr else str(e)
        logger.error(f"Git error: {error_msg}")
        if "Authentication failed" in error_msg:
            raise HTTPException(status_code=401, detail="Authentication failed. Check your token.")
        elif "Repository not found" in error_msg:
            raise HTTPException(status_code=404, detail="Repository not found or not accessible")
        else:
            raise HTTPException(status_code=400, detail=f"Git operation failed: {error_msg}")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

@app.post("/summarize")
def summarize(req: SummarizeReq):
    """Generate AI-powered summary and test plan from findings"""
    api_key = os.getenv("OPENAI_API_KEY", "")
    
    if not api_key or api_key.startswith("sk-proj-XXXXXXX"):
        logger.warning("OpenAI API key not configured, returning demo response")
        return {
            "ok": True,
            "summary": {
                "resumen": "Cambio significativo con riesgo en API surface.",
                "riesgos_principales": ["Rutas removidas", "Cambios de firma", "Migrations destructivas", "Bump mayor"],
                "test_plan_priorizado": [
                    {"tipo": "contract", "descripcion": "Validar OpenAPI/GraphQL contra consumidores"},
                    {"tipo": "integration", "descripcion": "Probar endpoints afectados"},
                    {"tipo": "unit", "descripcion": "Tests sobre firmas cambiadas"},
                    {"tipo": "e2e", "descripcion": "Happy path y rollback con feature flag"}
                ],
                "checklist_release": ["Changelog", "Comms a consumidores", "Canary/Feature flag", "Backfill si schema cambió"],
                "_demo": True
            }
        }
    
    if not req.findings:
        return {
            "ok": True,
            "summary": {
                "resumen": "No se detectaron cambios significativos que requieran atención especial.",
                "riesgos_principales": [],
                "test_plan_priorizado": [{"tipo": "unit", "descripcion": "Tests básicos de regresión"}],
                "checklist_release": ["Changelog", "Deploy normal"]
            }
        }
    
    try:
        client = OpenAI(api_key=api_key)
        prompt = {
            "rol": "Staff Engineer revisor de PRs",
            "objetivo": "Resumen ejecutivo + test plan priorizado",
            "restricciones": [
                "Ser conciso y accionable",
                "Enfocar en riesgos de breaking (API, rutas, esquemas, migrations)",
                "Priorizar por severidad: high > medium > low"
            ],
            "formato": {
                "resumen": "string",
                "riesgos_principales": ["string"],
                "test_plan_priorizado": [{"tipo": "unit|integration|contract|e2e", "descripcion": "string"}],
                "checklist_release": ["string"]
            },
            "hallazgos": req.findings[:200]  # Limit to avoid token limits
        }
        
        logger.info(f"Generating summary for {len(req.findings)} findings using {req.model}")
        chat = client.chat.completions.create(
            model=req.model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "Sos un Staff Engineer con foco en calidad y compatibilidad. Responde siempre en JSON válido."},
                {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)}
            ],
            timeout=30
        )
        
        summary = json.loads(chat.choices[0].message.content)
        logger.info("Summary generated successfully")
        return {"ok": True, "summary": summary}
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse OpenAI response: {e}")
        raise HTTPException(status_code=502, detail="Invalid response from AI service")
    except Exception as e:
        logger.error(f"OpenAI API error: {str(e)}")
        if "rate_limit" in str(e).lower():
            raise HTTPException(status_code=429, detail="AI service rate limit exceeded")
        elif "quota" in str(e).lower():
            raise HTTPException(status_code=402, detail="AI service quota exceeded")
        else:
            raise HTTPException(status_code=502, detail=f"AI service error: {str(e)}")

@app.post("/webhook/github")
async def github_webhook(payload: Dict[str, Any], request):
    """GitHub webhook endpoint for automatic PR analysis"""
    
    # Verify webhook signature if secret is configured
    webhook_secret = os.getenv("GITHUB_WEBHOOK_SECRET")
    if webhook_secret:
        signature = request.headers.get("X-Hub-Signature-256")
        if not signature:
            raise HTTPException(status_code=401, detail="Missing signature")
            
        body = await request.body()
        expected_signature = "sha256=" + hmac.new(
            webhook_secret.encode(),
            body,
            hashlib.sha256
        ).hexdigest()
        
        if not hmac.compare_digest(signature, expected_signature):
            raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Process PR events
    if payload.get("action") in ["opened", "synchronize", "reopened"]:
        pr = payload.get("pull_request", {})
        repo = payload.get("repository", {})
        
        if not pr or not repo:
            return {"ok": False, "error": "Invalid payload"}
        
        # Extract PR information
        repo_url = repo.get("clone_url", "")
        base_ref = f"origin/{pr.get('base', {}).get('ref', 'main')}"
        head_ref = f"origin/{pr.get('head', {}).get('ref', 'feature')}"
        pr_number = pr.get("number")
        
        logger.info(f"Processing webhook for PR #{pr_number} in {repo.get('full_name')}")
        
        try:
            # Analyze the PR
            analyze_req = AnalyzeReq(
                repo_url=repo_url,
                base_ref=base_ref,
                head_ref=head_ref,
                token=os.getenv("GITHUB_TOKEN")  # Use server-side token
            )
            
            # This would normally be async and stored in a database
            # For now, just return success
            return {
                "ok": True, 
                "message": f"Queued analysis for PR #{pr_number}",
                "pr_number": pr_number,
                "repository": repo.get("full_name")
            }
            
        except Exception as e:
            logger.error(f"Webhook processing failed: {str(e)}")
            return {"ok": False, "error": str(e)}
    
    return {"ok": True, "message": "Event ignored"}
