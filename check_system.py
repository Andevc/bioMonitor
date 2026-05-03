#!/usr/bin/env python
"""
🔍 DIAGNÓSTICO DEL SISTEMA - BioMonitor IoT
Verifica el estado de todos los componentes y detecta problemas.
"""
import sys
import time
from datetime import datetime
from pathlib import Path

# Colores
class Color:
    VERDE = "\033[92m"
    AMARILLO = "\033[93m"
    ROJO = "\033[91m"
    AZUL = "\033[94m"
    CYAN = "\033[96m"
    RESET = "\033[0m"

def print_header(texto):
    print(f"\n{Color.AZUL}{'='*60}")
    print(f"  {texto}")
    print(f"{'='*60}{Color.RESET}\n")

def print_ok(texto):
    print(f"{Color.VERDE}✓ {texto}{Color.RESET}")

def print_error(texto):
    print(f"{Color.ROJO}✗ {texto}{Color.RESET}")

def print_info(texto):
    print(f"{Color.AMARILLO}ℹ {texto}{Color.RESET}")

def print_diag(titulo, contenido):
    print(f"{Color.CYAN}{titulo}{Color.RESET}")
    print(contenido)
    print()

# 1. VERIFICAR CONEXIONES
def test_mongodb():
    try:
        from pymongo import MongoClient
        from config.settings import settings
        
        client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=3000)
        client.server_info()
        db = client[settings.MONGO_DB]
        
        # Contar pacientes
        pacientes_count = db.pacientes.count_documents({})
        mediciones_count = db.mediciones.count_documents({})
        alertas_count = db.alertas.count_documents({})
        
        print_ok(f"MongoDB conectado ({settings.MONGO_URI})")
        print_diag("  Estadísticas de MongoDB", 
            f"    • Pacientes: {pacientes_count}\n"
            f"    • Mediciones: {mediciones_count}\n"
            f"    • Alertas: {alertas_count}")
        
        client.close()
        return True, {
            "pacientes": pacientes_count,
            "mediciones": mediciones_count,
            "alertas": alertas_count
        }
    except Exception as e:
        print_error(f"MongoDB no disponible: {e}")
        return False, None

def test_redis():
    try:
        import redis
        from config.settings import settings
        
        r = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            socket_connect_timeout=3
        )
        r.ping()
        
        # Verificar datos en stream
        stream_key = settings.STREAM_KEY
        stream_len = r.xlen(stream_key)
        
        # Verificar alertas en cache
        alertas_cache = r.keys("alerta:*")
        alertas_cache_count = len(alertas_cache)
        
        print_ok(f"Redis conectado ({settings.REDIS_HOST}:{settings.REDIS_PORT})")
        print_diag("  Estadísticas de Redis",
            f"    • Stream '{stream_key}': {stream_len} mensajes\n"
            f"    • Alertas en cache: {alertas_cache_count}\n"
            f"    • Base de datos: {settings.REDIS_DB}")
        
        r.close()
        return True, {
            "stream_count": stream_len,
            "cache_alerts": alertas_cache_count
        }
    except Exception as e:
        print_error(f"Redis no disponible: {e}")
        return False, None

# 2. VERIFICAR PROCESOS
def check_ports():
    print_header("VERIFICANDO PUERTOS")
    
    import socket
    
    ports = [
        (27017, "MongoDB"),
        (6379, "Redis"),
        (5000, "Flask"),
    ]
    
    for port, servicio in ports:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        resultado = sock.connect_ex(('localhost', port))
        sock.close()
        
        if resultado == 0:
            print_ok(f"Puerto {port:5d} ({servicio:15s}) - En uso")
        else:
            print_error(f"Puerto {port:5d} ({servicio:15s}) - No disponible")

# 3. VERIFICAR CONFIGURACIÓN
def check_configuration():
    print_header("VERIFICANDO CONFIGURACIÓN")
    
    from config.settings import settings
    
    print_diag("Configuración actual:",
        f"MongoDB URI: {settings.MONGO_URI}\n"
        f"MongoDB DB: {settings.MONGO_DB}\n"
        f"Redis Host: {settings.REDIS_HOST}:{settings.REDIS_PORT}\n"
        f"Stream Key: {settings.STREAM_KEY}\n"
        f"Stream Group: {settings.STREAM_GROUP}\n"
        f"Pacientes simulados: {settings.SIMULATION_PATIENTS}\n"
        f"Hz simulación: {settings.SIMULATION_HZ}")
    
    # Verificar archivos
    archivos = [
        ".env",
        "run.py",
        "scripts/seed_patients.py",
        "scripts/start_simulator.py",
        "scripts/start_consumer.py",
        "presentation/templates/dashboard.html",
        "presentation/static/js/dashboard.js",
    ]
    
    print_diag("Archivos necesarios:",
        "\n".join(
            f"{'✓' if Path(f).exists() else '✗'} {f}"
            for f in archivos
        ))

# 4. DIAGNÓSTICO AVANZADO
def test_api():
    print_header("PROBANDO API ENDPOINTS")
    
    try:
        import requests
        
        endpoints = [
            ("/", "Dashboard HTML"),
            ("/api/dashboard", "Datos globales"),
            ("/api/pacientes", "Lista de pacientes"),
            ("/api/alertas/activas", "Alertas activas"),
        ]
        
        for endpoint, desc in endpoints:
            try:
                resp = requests.get(f"http://localhost:5000{endpoint}", timeout=2)
                status = f"{resp.status_code}"
                if 200 <= resp.status_code < 300:
                    print_ok(f"{endpoint:30s} {desc:25s} [{status}]")
                else:
                    print_error(f"{endpoint:30s} {desc:25s} [{status}]")
            except requests.exceptions.ConnectionError:
                print_info(f"{endpoint:30s} {desc:25s} [Flask no está corriendo]")
                break
            except Exception as e:
                print_error(f"{endpoint:30s} {desc:25s} [Error: {e}]")
    except ImportError:
        print_info("Instala 'requests' para probar API endpoints")

# 5. RESUMEN Y RECOMENDACIONES
def generate_recommendations(mongo_ok, redis_ok, stats_mongo, stats_redis):
    print_header("RESUMEN Y RECOMENDACIONES")
    
    if not mongo_ok and not redis_ok:
        print_error("❌ SISTEMA NO OPERATIVO - Faltan MongoDB y Redis")
        print_info("Inicia los servicios e intenta de nuevo")
        return
    
    if not mongo_ok:
        print_error("MongoDB no disponible - Algunos datos no se guardarán")
        return
    
    if not redis_ok:
        print_error("Redis no disponible - El streaming en tiempo real no funcionará")
        return
    
    print_ok("✓ Servicios básicos disponibles")
    
    # Verificar si hay datos
    if stats_mongo and stats_mongo["pacientes"] == 0:
        print_info("\n📌 Primer arranque detectado:")
        print_info("   1. Ejecuta: python scripts/seed_patients.py")
        print_info("   2. Luego: python run_all.py")
    else:
        print_ok("\n✓ Sistema listo para ejecutarse")
        print_info("   Ejecuta: python run_all.py")
    
    print_info("\nDetalles importantes:")
    print_info("  • Flask está disponible en http://localhost:5000")
    print_info("  • SSE (tiempo real) depende de que Consumer esté corriendo")
    print_info("  • Simulador genera 1 medición/segundo por paciente")

def main():
    print(f"\n{Color.CYAN}🔍 BioMonitor IoT - Diagnóstico del Sistema{Color.RESET}")
    print(f"{Color.CYAN}Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Color.RESET}\n")
    
    # 1. Verificar puertos
    check_ports()
    
    # 2. Verificar conexiones
    print_header("VERIFICANDO BASES DE DATOS")
    mongo_ok, stats_mongo = test_mongodb()
    redis_ok, stats_redis = test_redis()
    
    # 3. Verificar configuración
    check_configuration()
    
    # 4. Probar API
    test_api()
    
    # 5. Recomendaciones
    generate_recommendations(mongo_ok, redis_ok, stats_mongo, stats_redis)
    
    print(f"\n{Color.CYAN}{'='*60}{Color.RESET}\n")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print_error(f"Error durante diagnóstico: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
