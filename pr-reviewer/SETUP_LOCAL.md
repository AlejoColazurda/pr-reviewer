# 🚀 Configuración Local - PR Reviewer

## ⚠️ IMPORTANTE: Crear archivos .env

### 1. Backend - Crear `backend/.env`:
```bash
# En el directorio backend/
OPENAI_API_KEY=sk-proj-XXXXXXXXXXXXXXXXXXXXXXXX-REEMPLAZAR
ALLOWED_ORIGINS=http://localhost:5173
```

**Reemplaza `sk-proj-XXXXXXXXXXXXXXXXXXXXXXXX-REEMPLAZAR` con tu API key real de OpenAI.**

### 2. Frontend - Crear `frontend/.env`:
```bash
# En el directorio frontend/
VITE_API_URL=http://127.0.0.1:8000
```

## 🔧 Setup Rápido

### Backend:
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
uvicorn app:app --reload
```

### Frontend:
```bash
cd frontend
npm install
npm run dev
```

## ✅ URLs:
- **Backend API**: http://127.0.0.1:8000/docs
- **Frontend**: http://localhost:5173

## 🧪 Test rápido:
```bash
curl -X POST http://127.0.0.1:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"findings":[{"file":"api.ts","kind":"express_route_removed","detail":"GET /v1/users","severity":"high"}]}'
```

## 🔐 Seguridad:
- Los archivos `.env` están en `.gitignore` - **NO se suben al repo**
- La API key solo se usa localmente
- CORS configurado para desarrollo local
