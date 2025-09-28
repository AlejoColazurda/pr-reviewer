# PR Reviewer — Local Dev

Sigue estos pasos:

## 1) Backend
```bash
cd backend
python -m venv .venv
# Win PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux:    source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Crear backend/.env o copiar desde backend/.env.example
# OPENAI_API_KEY=<tu_key>
# ALLOWED_ORIGINS=http://localhost:5173

uvicorn app:app --reload  # http://127.0.0.1:8000/docs
```

## 2) Frontend
```bash
cd ../frontend
npm install
# Crear frontend/.env o copiar desde frontend/.env.example
# VITE_API_URL=http://127.0.0.1:8000
npm run dev  # http://localhost:5173
```

## 3) Smoke tests
```bash
# Health
curl http://127.0.0.1:8000/health

# Resumen (usa OPENAI_API_KEY si existe)
curl -X POST http://127.0.0.1:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"findings":[{"file":"api.ts","kind":"express_route_removed","detail":"GET /v1/users","severity":"high"}]}'
```

> No subas tu key al repo. Usa `backend/.env` local (gitignored).

