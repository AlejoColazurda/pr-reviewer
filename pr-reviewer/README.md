# 🔍 PR Reviewer

Una herramienta inteligente para analizar cambios breaking en Pull Requests, con resúmenes asistidos por IA.

## ✨ Características

- **Análisis Automático**: Detecta cambios breaking en APIs, rutas, schemas y migrations
- **IA Integrada**: Resúmenes ejecutivos y planes de testing generados por OpenAI
- **Multi-lenguaje**: Soporte para JavaScript/TypeScript, PHP, GraphQL, OpenAPI, SQL
- **UI Moderna**: Interfaz intuitiva con React + Tailwind CSS
- **Docker Ready**: Setup completo con Docker Compose

## 🚀 Inicio Rápido

### Opción 1: Docker Compose (Recomendado)

```bash
# 1. Clonar el repositorio
git clone <tu-repo>
cd pr-reviewer

# 2. Configurar variables de entorno
cp .env.example .env
# Editar .env y agregar tu OPENAI_API_KEY

# 3. Levantar servicios
docker-compose up -d

# 4. Acceder a la aplicación
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000/docs
```

### Opción 2: Desarrollo Local

#### Backend (Python)

```bash
cd backend

# Crear entorno virtual
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables
cp .env.example .env
# Editar .env con tu OPENAI_API_KEY

# Ejecutar servidor
uvicorn app:app --reload
```

#### Frontend (Node.js)

```bash
cd frontend

# Instalar dependencias
npm install

# Configurar variables
cp .env.example .env

# Ejecutar servidor de desarrollo
npm run dev
```

## 🔧 Configuración

### Variables de Entorno

#### Backend (`backend/.env`)
```bash
OPENAI_API_KEY=sk-proj-tu-key-aqui
ALLOWED_ORIGINS=http://localhost:5173
LOG_LEVEL=INFO
```

#### Frontend (`frontend/.env`)
```bash
VITE_API_URL=http://127.0.0.1:8000
```

### GitHub Token (Opcional)

Para repositorios privados, agrega tu token de GitHub en la interfaz web.

## 📊 Tipos de Análisis

### 🔍 Detección Automática

- **APIs**: Cambios en firmas de funciones (JS/TS/PHP)
- **Rutas**: Endpoints removidos (Express, CakePHP)
- **Schemas**: Cambios en OpenAPI/GraphQL
- **Migrations**: Operaciones SQL destructivas
- **Dependencies**: Bumps mayores en package.json/composer.json

### 🎯 Niveles de Riesgo

- **Alto** (≥10 puntos): Cambios breaking críticos
- **Medio** (5-9 puntos): Cambios con impacto moderado
- **Bajo** (<5 puntos): Cambios menores

## 🧪 Testing

### Test Manual

```bash
# Test del endpoint de resumen
curl -X POST http://localhost:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"findings":[{"file":"api.ts","kind":"express_route_removed","detail":"GET /v1/users","severity":"high"}]}'
```

### Test con Docker

```bash
# Test completo con Docker
docker-compose up --build
```

## 🏗️ Arquitectura

```
pr-reviewer/
├── backend/           # API FastAPI
│   ├── app.py        # Endpoints principales
│   ├── analyzer.py   # Lógica de análisis
│   └── requirements.txt
├── frontend/          # UI React
│   ├── src/
│   │   ├── App.tsx   # Componente principal
│   │   └── api.ts    # Cliente API
│   └── package.json
├── docker-compose.yml
└── README.md
```

## 🔒 Seguridad

- ✅ Variables de entorno en `.gitignore`
- ✅ Validación de URLs de repositorio
- ✅ Manejo seguro de tokens
- ✅ CORS configurado para desarrollo

## 🚀 Deployment

### Producción con Docker

```bash
# Build para producción
docker-compose -f docker-compose.prod.yml up -d
```

### Variables de Entorno de Producción

```bash
OPENAI_API_KEY=tu-key-real
ALLOWED_ORIGINS=https://tu-dominio.com
LOG_LEVEL=WARNING
```

## 🛠️ Desarrollo

### Estructura del Proyecto

- **Backend**: FastAPI con análisis de Git
- **Frontend**: React + TypeScript + Tailwind
- **IA**: Integración con OpenAI GPT-4
- **Docker**: Setup completo para desarrollo

### Contribuir

1. Fork el repositorio
2. Crear feature branch
3. Hacer cambios
4. Testear con Docker
5. Crear Pull Request

## 📝 Licencia

MIT License - ver [LICENSE](LICENSE) para detalles.

## 🤝 Soporte

- **Issues**: [GitHub Issues](https://github.com/tu-repo/issues)
- **Documentación**: [Wiki](https://github.com/tu-repo/wiki)
- **Discusiones**: [GitHub Discussions](https://github.com/tu-repo/discussions)

---

**Hecho con ❤️ para mejorar la calidad del código**