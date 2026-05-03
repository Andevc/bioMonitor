# 🚀 Guía de Configuración del Repositorio Git

Este documento explica cómo inicializar y subir el proyecto BioMonitor a un repositorio remoto.

---

## 📋 Prerequisitos

- Git instalado en tu sistema
- Cuenta en GitHub, GitLab, Bitbucket, o similar
- Un repositorio remoto creado (vacío)

---

## 🔧 Configuración Inicial de Git

### 1️⃣ Configurar Git (primera vez)

```bash
git config --global user.name "Tu Nombre"
git config --global user.email "tu.email@ejemplo.com"
```

### 2️⃣ Inicializar el repositorio local

```bash
# En la raíz del proyecto
git init
```

---

## 📤 Primer Push a Repositorio Remoto

### Opción A: Desde GitHub (Recomendado)

1. **Crea un repositorio en GitHub:**
   - Ve a https://github.com/new
   - Nombre: `biomonitor-iot`
   - Descripción: "Sistema de análisis biométrico en tiempo real"
   - Privado o público (tu elección)
   - NO inicialices con README, .gitignore, ni licencia
   - Click en "Create repository"

2. **Conecta el repositorio local al remoto:**

```bash
git remote add origin https://github.com/TU_USUARIO/biomonitor-iot.git
# O si usas SSH:
git remote add origin git@github.com:TU_USUARIO/biomonitor-iot.git
```

3. **Verifica la conexión:**

```bash
git remote -v
# Deberías ver:
# origin  https://github.com/TU_USUARIO/biomonitor-iot.git (fetch)
# origin  https://github.com/TU_USUARIO/biomonitor-iot.git (push)
```

### Opción B: Desde GitLab

```bash
git remote add origin https://gitlab.com/TU_USUARIO/biomonitor-iot.git
```

### Opción C: Desde Bitbucket

```bash
git remote add origin https://bitbucket.org/TU_USUARIO/biomonitor-iot.git
```

---

## 📝 Agregar Archivos y Hacer Commit

```bash
# Ver estado actual
git status

# Agregar todos los archivos (respetará .gitignore)
git add .

# Ver los archivos que se van a subir
git status

# Hacer commit inicial
git commit -m "🎉 Commit inicial: Proyecto BioMonitor IoT con arquitectura DDD"
```

---

## 🚀 Subir el Código

### Si es la primera vez:

```bash
# Cambiar rama a 'main' (si viene como 'master')
git branch -M main

# Subir al repositorio remoto
git push -u origin main
```

### Próximos commits (más simple):

```bash
git push
```

---

## 📊 Verificar el Resultado

1. Ve a tu repositorio remoto (GitHub, GitLab, etc.)
2. Deberías ver todos los archivos del proyecto
3. El `.gitignore` habrá evitado que se suban:
   - `venv/`, `.env`
   - `__pycache__/`, `*.pyc`
   - `.vscode/`, `.idea/`
   - Archivos de logs
   - Base de datos local

---

## 🔄 Configuración de Colaboradores

Para que otros puedan trabajar en el proyecto:

### En GitHub:
1. Ve a Settings → Collaborators
2. Click en "Add people"
3. Busca por nombre de usuario o email

### En GitLab:
1. Ve a Members
2. Click en "Invite member"
3. Selecciona el rol (Developer, Maintainer, etc.)

---

## 💡 Flujo de Trabajo Recomendado

```bash
# 1. Crear rama para una feature
git checkout -b feature/nueva-funcionalidad

# 2. Hacer cambios y commits
git add .
git commit -m "Describir el cambio"

# 3. Subir la rama
git push -u origin feature/nueva-funcionalidad

# 4. Crear Pull Request en el repositorio remoto

# 5. Una vez aprobado, mergear a main
git checkout main
git pull
git merge feature/nueva-funcionalidad
git push
```

---

## 🔒 Secrets y Variables Sensibles

**⚠️ IMPORTANTE: NO subas `.env` con datos reales**

- El archivo `.env` está en `.gitignore`
- Se proporciona `.env.example` con valores por defecto
- Los colaboradores copian `.env.example` → `.env`
- Cada uno configura sus valores locales

---

## 📌 Archivo .env.example (Incluir en Repositorio)

```bash
# Este archivo SÍ se versiona
# Los colaboradores lo copian: cp .env.example .env
MONGO_URI=mongodb://localhost:27017
MONGO_DB=biomonitor
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
FLASK_SECRET=dev-secret-change-in-production
FLASK_DEBUG=true
STREAM_KEY=biomonitor:stream
STREAM_GROUP=biomonitor-consumers
SIMULATION_PATIENTS=5
SIMULATION_HZ=1
```

---

## 🆘 Problemas Comunes

### ❌ Error: "fatal: not a git repository"
```bash
# Solución: Asegúrate de estar en la raíz del proyecto
cd /ruta/a/biomonitor-iot
git init
```

### ❌ Error: "remote origin already exists"
```bash
# Solución: Elimina el remote anterior
git remote remove origin
git remote add origin <nueva-url>
```

### ❌ Error: "Permission denied (publickey)"
```bash
# Necesitas generar una clave SSH
ssh-keygen -t ed25519 -C "tu.email@ejemplo.com"
# Luego agrega la clave pública a tu cuenta GitHub/GitLab
```

### ❌ Se subió accidentalmente un archivo sensible
```bash
# Elimina de git pero mantén en local
git rm --cached .env
git commit -m "Remover .env del repositorio"
git push
```

---

## 📚 Recursos Útiles

- [Git Documentation](https://git-scm.com/doc)
- [GitHub Guides](https://guides.github.com)
- [GitLab Documentation](https://docs.gitlab.com)
- [Commit Message Convention](https://www.conventionalcommits.org/)

---

## ✅ Checklist Final

- [ ] `.env` no está versionado (está en `.gitignore`)
- [ ] `.env.example` está versionado con valores por defecto
- [ ] `requirements.txt` está versionado
- [ ] `README.md` tiene instrucciones claras
- [ ] Primera rama es `main`
- [ ] Descripción del repositorio es clara
- [ ] Licencia está configurada (LICENSE)

¡Listo! Tu proyecto está listo para ser compartido y colaborar con otros desarrolladores. 🚀
