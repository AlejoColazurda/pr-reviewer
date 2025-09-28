# 🚀 Deployment Guide

Esta guía cubre el despliegue de PR Reviewer en diferentes entornos.

## 📋 Prerrequisitos

- Python 3.8+
- Node.js 16+
- Git
- OpenAI API Key (para resúmenes AI)

## 🏠 Desarrollo Local

### Setup Rápido
```bash
# Clonar repositorio
git clone <tu-repo>
cd pr-reviewer

# Ejecutar script de setup
./setup.sh          # Linux/macOS
# o
.\setup.ps1         # Windows PowerShell
```

### Setup Manual
```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Editar .env con tu API key

# Frontend
cd ../frontend
npm install
cp .env.example .env

# Ejecutar
# Terminal 1: Backend
cd backend && source .venv/bin/activate && uvicorn app:app --reload

# Terminal 2: Frontend
cd frontend && npm run dev
```

## 🐳 Docker

### Dockerfile Backend
```dockerfile
FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Install git for repository cloning
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose
```yaml
version: '3.8'

services:
  backend:
    build: 
      context: .
      dockerfile: backend/Dockerfile
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ALLOWED_ORIGINS=http://localhost:3000
      - GITHUB_TOKEN=${GITHUB_TOKEN}
    volumes:
      - /tmp:/tmp  # For git operations

  frontend:
    build:
      context: frontend
    ports:
      - "3000:3000"
    environment:
      - VITE_API_URL=http://localhost:8000
    depends_on:
      - backend
```

## ☁️ Cloud Deployment

### Render.com

1. **Backend (Web Service)**
   ```yaml
   # render.yaml
   services:
     - type: web
       name: pr-reviewer-api
       env: python
       buildCommand: "pip install -r requirements.txt"
       startCommand: "uvicorn app:app --host 0.0.0.0 --port $PORT"
       envVars:
         - key: OPENAI_API_KEY
           sync: false
         - key: ALLOWED_ORIGINS
           value: "https://your-frontend.onrender.com"
   ```

2. **Frontend (Static Site)**
   ```bash
   # Build command
   npm run build
   
   # Publish directory
   dist
   ```

### Vercel

1. **Frontend**
   ```json
   // vercel.json
   {
     "builds": [
       { "src": "package.json", "use": "@vercel/static-build" }
     ],
     "env": {
       "VITE_API_URL": "https://your-backend.render.com"
     }
   }
   ```

### Railway

1. **Backend**
   ```toml
   # railway.toml
   [build]
   builder = "NIXPACKS"
   
   [deploy]
   startCommand = "uvicorn app:app --host 0.0.0.0 --port $PORT"
   ```

## 🔧 Variables de Entorno

### Backend
```bash
# Requeridas
OPENAI_API_KEY=sk-proj-your-key-here
ALLOWED_ORIGINS=https://your-frontend.com

# Opcionales
GITHUB_TOKEN=ghp_your-token-here
GITHUB_WEBHOOK_SECRET=your-webhook-secret
```

### Frontend
```bash
VITE_API_URL=https://your-backend.com
```

## 🌐 GitHub Webhooks

### Configuración
1. Ve a tu repositorio en GitHub
2. Settings → Webhooks → Add webhook
3. Payload URL: `https://your-backend.com/webhook/github`
4. Content type: `application/json`
5. Secret: tu `GITHUB_WEBHOOK_SECRET`
6. Events: `Pull requests`

### Eventos Soportados
- `pull_request.opened`
- `pull_request.synchronize` 
- `pull_request.reopened`

## 📊 Monitoreo

### Health Check
```bash
curl https://your-backend.com/health
```

### Logs
```bash
# Desarrollo
uvicorn app:app --log-level debug

# Producción  
uvicorn app:app --log-level info
```

## 🔒 Seguridad

### API Keys
- Nunca commitear API keys
- Usar variables de entorno
- Rotar keys regularmente

### CORS
```python
# Producción
ALLOWED_ORIGINS=https://your-domain.com

# Desarrollo
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

### Webhooks
- Siempre verificar signatures
- Usar HTTPS en producción
- Validar payloads

## 🚨 Troubleshooting

### Problemas Comunes

1. **Error de CORS**
   ```bash
   # Verificar ALLOWED_ORIGINS
   echo $ALLOWED_ORIGINS
   ```

2. **Git clone falla**
   ```bash
   # Verificar token GitHub
   git clone https://token:x-oauth-basic@github.com/user/repo.git
   ```

3. **OpenAI timeout**
   ```python
   # Aumentar timeout en cliente
   client = OpenAI(api_key=api_key, timeout=60)
   ```

### Logs Útiles
```bash
# Backend logs
tail -f /var/log/pr-reviewer/app.log

# Git operations
export GIT_CURL_VERBOSE=1
```

## 📈 Performance

### Optimizaciones
- Usar `--filter=blob:none` para clones grandes
- Limitar profundidad con `--depth=50`
- Cache de análisis (Redis/Memcached)
- Queue de trabajos (Celery/RQ)

### Scaling
- Múltiples workers: `uvicorn app:app --workers 4`
- Load balancer (Nginx/Traefik)
- CDN para frontend (Cloudflare)

## 🔄 CI/CD

### GitHub Actions
```yaml
# .github/workflows/deploy.yml
name: Deploy
on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Deploy to Render
        run: curl -X POST ${{ secrets.RENDER_DEPLOY_HOOK }}
```

---

**¿Problemas?** Abre un issue con:
- Logs de error
- Variables de entorno (sin valores sensibles)
- Versión de Python/Node.js
- Plataforma de despliegue