# 🔍 PR Reviewer

**Análisis automático de breaking changes en Pull Requests**

PR Reviewer es una herramienta que analiza automáticamente los cambios en tus Pull Requests para detectar potenciales breaking changes antes de que lleguen a producción. Utiliza análisis estático avanzado y AI para generar reportes detallados y planes de testing.

![PR Reviewer Screenshot](docs/screenshot.png)

## ✨ Características

### 🔍 Análisis Multi-lenguaje
- **JavaScript/TypeScript**: Detecta cambios en funciones exportadas, rutas Express
- **PHP**: Analiza métodos públicos, rutas CakePHP
- **GraphQL**: Monitora cambios en esquemas y tipos
- **OpenAPI**: Detecta modificaciones en endpoints y operaciones
- **SQL**: Identifica migrations destructivas
- **Package.json/Composer**: Detecta major version bumps

### 🤖 Resúmenes Inteligentes
- Resúmenes ejecutivos generados por AI (OpenAI GPT)
- Test plans priorizados por riesgo
- Checklists de release automáticos
- Análisis de impacto y recomendaciones

### 🎨 Interfaz Moderna
- UI responsive con Tailwind CSS
- Estados de carga y manejo de errores
- Exportación de reportes en JSON
- Health monitoring integrado

## 🚀 Instalación Rápida

### Opción 1: Script Automático

**Linux/macOS:**
```bash
git clone <tu-repo>
cd pr-reviewer
./setup.sh
```

**Windows PowerShell:**
```powershell
git clone <tu-repo>
cd pr-reviewer
.\setup.ps1
```

### Opción 2: Manual

1. **Backend Setup:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\Activate.ps1  # Windows

pip install --upgrade pip
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env y agregar tu OPENAI_API_KEY
```

2. **Frontend Setup:**
```bash
cd frontend
npm install
cp .env.example .env
```

3. **Ejecutar:**
```bash
# Terminal 1 - Backend
cd backend
source .venv/bin/activate
uvicorn app:app --reload

# Terminal 2 - Frontend  
cd frontend
npm run dev
```

4. **Abrir:** http://localhost:5173

## ⚙️ Configuración

### Variables de Entorno

**Backend (`backend/.env`):**
```bash
# Requerido para resúmenes AI
OPENAI_API_KEY=sk-proj-your-key-here

# CORS (desarrollo)
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Opcional: Token GitHub para repos privados
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxx
```

**Frontend (`frontend/.env`):**
```bash
# URL del backend API
VITE_API_URL=http://127.0.0.1:8000
```

### Obtener API Keys

1. **OpenAI API Key:**
   - Ve a https://platform.openai.com/api-keys
   - Crea una nueva API key
   - Cópiala en `backend/.env`

2. **GitHub Token (opcional):**
   - Ve a GitHub Settings > Developer settings > Personal access tokens
   - Genera un token con permisos de repo
   - Úsalo para repos privados

## 📖 Uso

### Análisis Básico

1. **Ingresa la información del PR:**
   - Repository URL: `https://github.com/org/repo.git`
   - Base Branch: `origin/main`
   - Head Branch: `origin/feature-branch`

2. **Ejecuta el análisis:**
   - Clic en "🔍 Analizar PR"
   - Espera a que termine el análisis

3. **Revisa los resultados:**
   - Métricas generales (archivos cambiados, score de riesgo)
   - Lista detallada de hallazgos
   - Resumen de archivos modificados

### Resumen Inteligente

1. **Genera resumen AI:**
   - Clic en "🤖 Resumen + Test Plan"
   - El sistema genera automáticamente:
     - Resumen ejecutivo
     - Riesgos principales
     - Plan de testing priorizado
     - Checklist de release

### Exportación

- Clic en "📄 Exportar" para descargar el reporte completo en JSON
- Incluye todos los datos: análisis, resumen, timestamps

## 🔧 API Endpoints

### `GET /health`
Health check del servicio
```json
{
  "status": "healthy",
  "service": "PR Reviewer API", 
  "version": "1.0.0",
  "openai_configured": true
}
```

### `POST /analyze`
Analiza un PR para detectar breaking changes
```json
{
  "repo_url": "https://github.com/org/repo.git",
  "base_ref": "origin/main",
  "head_ref": "origin/feature",
  "token": "optional-github-token"
}
```

### `POST /summarize`
Genera resumen AI de los hallazgos
```json
{
  "findings": [...],
  "model": "gpt-4o-mini"
}
```

## 🧪 Testing

### Test Manual Rápido
```bash
curl -X POST http://127.0.0.1:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"findings":[{"file":"api.ts","kind":"express_route_removed","detail":"GET /v1/users","severity":"high"}]}'
```

### Casos de Prueba Sugeridos
1. **Repo público sin cambios críticos**
2. **Repo con breaking changes (API removida)**
3. **Repo privado (con token)**
4. **Major version bump en dependencies**

## 🏗️ Arquitectura

```
pr-reviewer/
├── backend/                 # FastAPI backend
│   ├── app.py              # API endpoints
│   ├── analyzer.py         # Análisis de cambios
│   ├── requirements.txt    # Dependencies Python
│   └── .env               # Variables de entorno
├── frontend/               # React + TypeScript frontend
│   ├── src/
│   │   ├── App.tsx        # Componente principal
│   │   ├── api.ts         # Cliente API
│   │   └── main.tsx       # Entry point
│   ├── package.json       # Dependencies Node.js
│   └── .env              # Variables de entorno
├── setup.sh              # Script setup Linux/macOS
├── setup.ps1             # Script setup Windows
└── README.md             # Esta documentación
```

## 🔍 Tipos de Detección

| Tipo | Archivos | Detección |
|------|----------|-----------|
| **JS/TS Functions** | `*.js`, `*.ts`, `*.tsx` | Funciones exportadas removidas/modificadas |
| **Express Routes** | `*.js`, `*.ts` | Rutas HTTP removidas |
| **PHP Methods** | `*.php` | Métodos públicos removidos/modificados |
| **CakePHP Routes** | `routes.php` | Rutas removidas |
| **GraphQL Schema** | `*.graphql`, `*.gql` | Tipos y campos removidos |
| **OpenAPI** | `openapi.yaml`, `openapi.json` | Endpoints y operaciones removidas |
| **SQL Migrations** | `*.sql`, `/migrations/` | DROP, ALTER destructivos |
| **Dependencies** | `package.json`, `composer.json` | Major version bumps |

## 🚨 Severidades

- **🔴 High**: Breaking changes confirmados (APIs removidas, signatures cambiadas)
- **🟡 Medium**: Cambios de riesgo (major bumps, migrations)
- **⚪ Low**: Cambios menores que requieren atención

## 📊 Scoring

El score de riesgo se calcula como:
- High severity: 3 puntos
- Medium severity: 2 puntos  
- Low severity: 1 punto

**Interpretación:**
- 0-2: Riesgo bajo ✅
- 3-9: Riesgo medio ⚠️
- 10+: Riesgo alto 🚨

## 🛠️ Desarrollo

### Estructura del Proyecto
- **Backend**: FastAPI con análisis estático usando GitPython
- **Frontend**: React + TypeScript + Tailwind CSS
- **AI**: Integración OpenAI para resúmenes inteligentes

### Extensión
Para agregar nuevos tipos de análisis:

1. Añadir detector en `analyzer.py`
2. Registrar en la función `analyze()`
3. Definir patrones de detección
4. Mapear severidades apropiadas

### Contribución
1. Fork el proyecto
2. Crea una feature branch
3. Commit tus cambios
4. Push y abre un PR

## 📝 Changelog

### v1.0.0
- ✨ Análisis multi-lenguaje completo
- 🤖 Resúmenes AI con OpenAI
- 🎨 UI moderna y responsive  
- 📄 Exportación de reportes
- 🔧 Health monitoring
- 📋 Scripts de setup automático

## 🤝 Soporte

- **Issues**: Reporta bugs en GitHub Issues
- **Features**: Sugiere nuevas características
- **Documentación**: Mejoras a la documentación

## 📄 Licencia

MIT License - ve `LICENSE` para detalles.

---

**¿Preguntas?** Abre un issue o revisa la documentación en `/docs`