# ⚡ GUÍA RÁPIDA DE INICIO - BioMonitor IoT

## 🔧 Requisitos Previos

Asegúrate de tener instalados:
- **Python 3.11+**
- **MongoDB** (ejecutándose en localhost:27017)
- **Redis** (ejecutándose en localhost:6379)

---

## 📦 Instalación Inicial (Primera Vez)

### 1️⃣ Instalar dependencias
```bash
pip install -r requirements.txt
```

### 2️⃣ Crear archivo .env (si no existe)
```bash
# En Windows
copy .env.example .env

# En Linux/Mac
cp .env.example .env
```

---

## 🚀 OPCIÓN 1: Arranque Automático (RECOMENDADO)

### En Windows:
```bash
python run_all.py
```

### En Linux/Mac:
```bash
python3 run_all.py
```

Esto iniciará automáticamente:
- ✅ Seed de pacientes (solo si es necesario)
- ✅ Simulador IoT
- ✅ Consumer de Redis Stream
- ✅ Servidor Flask

**Luego abre: http://localhost:5000**

---

## 🔍 OPCIÓN 2: Diagnóstico del Sistema

Si algo no funciona, ejecuta:
```bash
python check_system.py
```

Esto verificará:
- ✓ MongoDB y Redis
- ✓ Configuración
- ✓ Archivos necesarios
- ✓ Puertos disponibles

---

## ⚙️ OPCIÓN 3: Arranque Manual (4 Terminales)

### Terminal 1 - Generar pacientes (solo la primera vez)
```bash
python scripts/seed_patients.py
```

### Terminal 2 - Simulador IoT
```bash
python scripts/start_simulator.py
```

### Terminal 3 - Consumer (procesa mediciones)
```bash
python scripts/start_consumer.py
```

### Terminal 4 - Servidor Flask
```bash
python run.py
```

**Luego abre: http://localhost:5000**

---

## 📊 ¿Qué Debería Ver?

Si todo funciona correctamente:
1. **Dashboard** muestra pacientes en el selector
2. **Gráficas** se actualizan en tiempo real
3. **Métricas** muestran números reales (no "—")
4. **Alertas** aparecen cuando hay anomalías
5. **Estado SSE** muestra "En vivo" (arriba a la derecha)

---

## 🆘 Solución de Problemas

### ❌ "Conectando..." - SSE no se conecta
**Causa**: El Consumer no está corriendo
**Solución**: Asegúrate de que `start_consumer.py` esté ejecutándose

### ❌ No hay pacientes en el selector
**Causa**: Base de datos vacía
**Solución**: Ejecuta `python scripts/seed_patients.py`

### ❌ "MongoDB no disponible"
**Causa**: MongoDB no está corriendo
**Solución**: 
- Windows: `mongod`
- Mac: `brew services start mongodb-community`
- Linux: `sudo systemctl start mongod`

### ❌ "Redis no disponible"
**Causa**: Redis no está corriendo
**Solución**:
- Windows: `redis-server`
- Mac: `brew services start redis`
- Linux: `sudo systemctl start redis`

### ❌ Error: "Element not found"
**Causa**: Las gráficas tienen errores de JavaScript
**Solución**: 
- Abre Chrome DevTools (F12)
- Verifica la consola por errores
- Recarga la página (F5)

---

## 📝 Próximos Pasos

- Ver [README.md](README.md) para arquitectura completa
- Ver [SCRIPT_GUIDE.md](SCRIPT_GUIDE.md) para generar datos específicos
- Ver [CONTRIBUTING.md](CONTRIBUTING.md) para contribuir

---

## 🎯 Flujo de Datos

```
Simulador IoT → Redis Stream → Consumer → MongoDB
                                       ↓
                             Redis Pub/Sub → SSE → Dashboard (Tiempo Real)
```

¡Cualquier problema? Ejecuta `python check_system.py` para diagnosticar.
