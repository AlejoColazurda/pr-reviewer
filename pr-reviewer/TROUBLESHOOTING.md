# 🔧 Troubleshooting

## Problemas Comunes

### 🐳 Docker Issues

#### Error: "Cannot connect to Docker daemon"
```bash
# Verificar que Docker esté corriendo
docker --version
docker-compose --version

# En Linux, agregar usuario al grupo docker
sudo usermod -aG docker $USER
# Luego reiniciar sesión
```

#### Error: "Port already in use"
```bash
# Verificar puertos en uso
lsof -i :8000
lsof -i :5173

# Matar procesos si es necesario
kill -9 <PID>
```

### 🔑 API Key Issues

#### Error: "OPENAI_API_KEY not configured"
```bash
# Verificar archivo .env
cat backend/.env

# Debe contener:
OPENAI_API_KEY=sk-proj-tu-key-real
```

#### Error: "Invalid API key"
- Verificar que la key sea válida
- Verificar que tenga créditos disponibles
- Verificar formato: debe empezar con `sk-proj-`

### 🌐 Network Issues

#### Error: "CORS policy"
```bash
# Verificar ALLOWED_ORIGINS en backend/.env
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

#### Error: "Connection refused"
```bash
# Verificar que los servicios estén corriendo
docker-compose ps

# Verificar logs
docker-compose logs backend
docker-compose logs frontend
```

### 🔍 Git Issues

#### Error: "Repository not found"
- Verificar URL del repositorio
- Verificar token de GitHub si es privado
- Verificar permisos del token

#### Error: "Reference not found"
- Verificar que las ramas existan
- Verificar nombres de ramas (case-sensitive)
- Verificar que el repositorio tenga commits

### 🐍 Python Issues

#### Error: "Module not found"
```bash
# Reinstalar dependencias
cd backend
pip install -r requirements.txt
```

#### Error: "Permission denied"
```bash
# Verificar permisos
chmod +x backend/.venv/bin/activate
```

### 📦 Node Issues

#### Error: "Cannot find module"
```bash
# Limpiar y reinstalar
cd frontend
rm -rf node_modules package-lock.json
npm install
```

#### Error: "Port 5173 already in use"
```bash
# Cambiar puerto en vite.config.ts
export default defineConfig({
  server: {
    port: 5174
  }
})
```

## 🔍 Debug Mode

### Backend Debug
```bash
# Ejecutar con logs detallados
LOG_LEVEL=DEBUG uvicorn app:app --reload
```

### Frontend Debug
```bash
# Ejecutar con logs de Vite
npm run dev -- --debug
```

### Docker Debug
```bash
# Ver logs en tiempo real
docker-compose logs -f

# Ejecutar shell en contenedor
docker-compose exec backend bash
docker-compose exec frontend sh
```

## 📊 Performance

### Análisis Lento
- Repositorios muy grandes pueden ser lentos
- Usar `--filter=blob:none` para clonado rápido
- Considerar análisis incremental

### Memoria Alta
- Limitar tamaño de repositorio
- Usar `--shallow` para clonado superficial
- Monitorear uso de memoria

## 🆘 Soporte

### Logs Útiles
```bash
# Backend logs
docker-compose logs backend

# Frontend logs  
docker-compose logs frontend

# Todos los logs
docker-compose logs
```

### Información del Sistema
```bash
# Versiones
python --version
node --version
docker --version

# Espacio en disco
df -h

# Memoria
free -h
```

### Contacto
- Crear issue en GitHub
- Incluir logs relevantes
- Describir pasos para reproducir