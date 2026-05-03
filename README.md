# BioMonitor IoT — Sistema de análisis biométrico en tiempo real
**Base de Datos III · INF-262 · UMSA 2026**

Arquitectura: Domain-Driven Design (DDD) · MongoDB + Redis · Flask

---

## Resumen

BioMonitor IoT es un sistema de monitoreo biométrico en tiempo real que simula pacientes hospitalarios, registra mediciones, detecta anomalías y refleja la información en un dashboard con gráficas vivas.

---

## Requisitos

- Python 3.11+
- MongoDB ejecutándose en `localhost:27017`
- Redis ejecutándose en `localhost:6379`

---

## Instalación

```bash
# 1. Crear y activar entorno virtual
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Crear archivo de entorno
copy .env.example .env      # Windows
cp .env.example .env        # Linux/Mac
```

---

## Inicio Rápido

### Opción recomendada

```bash
python run_all.py
```

Esto inicia automáticamente:
- Seed de pacientes si hace falta
- Simulador IoT
- Consumer de Redis Stream
- Servidor Flask

Abre el navegador en:

```bash
http://localhost:5000
```

### Diagnóstico

```bash
python check_system.py
```

Verifica:
- MongoDB y Redis
- Archivos necesarios
- Puertos
- Endpoints principales

### Arranque manual

```bash
# Terminal 1
python scripts/seed_patients.py

# Terminal 2
python scripts/start_simulator.py

# Terminal 3
python scripts/start_consumer.py

# Terminal 4
python run.py
```

---

## Estructura del Proyecto

```text
biomonitor-clean/
├── application/         # Casos de uso
├── config/              # Settings y umbrales
├── domain/              # Entidades, servicios y eventos
├── infrastructure/      # MongoDB, Redis e IoT
├── presentation/        # Flask, templates, JS y CSS
├── scripts/             # Utilidades de arranque y generación
├── run.py               # Entrada principal del servidor
├── run_all.py           # Arranque integrado
└── check_system.py      # Diagnóstico del sistema
```

---

## Arquitectura DDD

```text
Simulador IoT
  → Redis Stream (biomonitor:stream)
    → Consumer group (XREADGROUP)
      → RegistrarMedicion
        → AnalizarSignosVitales
          → MongoDB: insertar medición
          → Redis: publicar evento para SSE
          → Si hay anomalía:
            → MongoDB: insertar alerta
            → Redis: cache de alertas
            → Redis Pub/Sub: alertas por sala
              → Dashboard en vivo
```

---

## Umbrales Clínicos

| Signo vital | Mínimo | Máximo | Anomalías |
|---|---:|---:|---|
| Frecuencia cardíaca | 50 lpm | 120 lpm | BRADICARDIA / TAQUICARDIA |
| SpO2 | 90% | 100% | HIPOXEMIA |
| Temperatura | 36 °C | 38.5 °C | HIPOTERMIA / FIEBRE |

---

## Generación de Pacientes

`scripts/generate_patients.py` soporta tres modos.

### 1. Por cantidad

```bash
python scripts/generate_patients.py --count 20
python scripts/generate_patients.py --count 15 --sala "Cardiología"
python scripts/generate_patients.py --count 30 --reset
```

### 2. Modo interactivo

```bash
python scripts/generate_patients.py --interactive
```

Te pregunta nombre, sala, género y edad uno por uno.

### 3. Carga desde JSON

```bash
python scripts/generate_patients.py --file mis_pacientes.json
```

Ejemplo de archivo:

```json
[
  {
    "nombre": "Laura Quispe",
    "sala": "UCI-Norte",
    "genero": "F",
    "edad": 45
  },
  {
    "nombre": "Marco Condori",
    "sala": "Cardiología",
    "genero": "M",
    "edad": 58
  }
]
```

### Salas disponibles

- UCI-Norte
- UCI-Sur
- UCI-Este
- Cardiología
- Neumonología
- Medicina Interna
- Traumatología
- Infectología
- Pediatría
- Emergencias
- Neurología
- Oncología

### Importante

Después de agregar pacientes nuevos, el simulador debe estar corriendo para que los empiece a leer. Si estaba detenido, vuelve a iniciarlo:

```bash
python scripts/start_simulator.py
```

---

## Qué Debe Verse en la Interfaz

Si todo funciona bien:

1. El selector muestra pacientes
2. Las gráficas se actualizan en tiempo real
3. Las métricas muestran valores reales
4. Las alertas aparecen cuando hay anomalías
5. El estado SSE cambia a `En vivo`

---

## Problemas Comunes

### No aparecen pacientes en el selector

- Verifica que MongoDB esté levantado
- Ejecuta `python scripts/seed_patients.py`
- Revisa `http://localhost:5000/api/pacientes`

### No se actualizan las gráficas

- Verifica que el consumer esté corriendo
- Verifica que Redis esté levantado
- Revisa la consola del navegador por errores JavaScript

### Solo se ve una línea roja grande

- Ya no se usa el flash global del `body`
- La alerta ahora resalta solo el chip de estado SSE

### MongoDB no disponible

```bash
# Windows
mongod

# Linux/Mac
brew services start mongodb-community
```

### Redis no disponible

```bash
# Windows
redis-server

# Linux/Mac
brew services start redis
```

---

## Scripts Útiles

```bash
python run_all.py
python check_system.py
python scripts/seed_patients.py
python scripts/start_simulator.py
python scripts/start_consumer.py
```

---

## Git y Publicación

### Primer push

```bash
git init
git add .
git commit -m "Commit inicial: BioMonitor IoT"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/biomonitor-iot.git
git push -u origin main
```

### Qué se versiona

- Código fuente
- Templates HTML
- CSS y JavaScript
- `requirements.txt`
- `.env.example`
- Documentación

### Qué no se versiona

- `.env`
- `venv/`
- `__pycache__/`
- logs
- archivos temporales

---

## Notas de Implementación

- Los pacientes nuevos se registran en MongoDB con IDs libres
- El simulador consulta la BD y toma pacientes reales
- El dashboard refresca el selector periódicamente
- El flash crítico de alerta se limita al chip SSE

---

## Soporte

Si algo falla:

```bash
python check_system.py
```

Y revisa también la consola del navegador con F12.
