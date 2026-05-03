#!/usr/bin/env python
"""
🚀 SCRIPT MAESTRO - BioMonitor IoT
Inicia todos los componentes del sistema en paralelo (Windows + Linux/Mac compatible).
"""
import subprocess
import sys
import time
import os
from pathlib import Path

# Configuración
SCRIPTS = [
    {
        "nombre": "Seed Pacientes",
        "comando": [sys.executable, "scripts/seed_patients.py"],
        "opcional": True,
        "esperar_antes": 0,
    },
    {
        "nombre": "Simulador IoT",
        "comando": [sys.executable, "scripts/start_simulator.py"],
        "opcional": False,
        "esperar_antes": 2,
    },
    {
        "nombre": "Consumer Redis",
        "comando": [sys.executable, "scripts/start_consumer.py"],
        "opcional": False,
        "esperar_antes": 1,
    },
    {
        "nombre": "Servidor Flask",
        "comando": [sys.executable, "run.py"],
        "opcional": False,
        "esperar_antes": 0,
    },
]

# Colores para terminal
class Color:
    VERDE = "\033[92m"
    AMARILLO = "\033[93m"
    ROJO = "\033[91m"
    AZUL = "\033[94m"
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

def check_environment():
    """Verifica que el entorno esté configurado correctamente."""
    print_header("VERIFICANDO ENTORNO")
    
    # Verificar Python
    print_info(f"Python: {sys.version}")
    
    # Verificar dependencias
    try:
        import flask
        import pymongo
        import redis
        import dotenv
        print_ok("Todas las dependencias instaladas")
    except ImportError as e:
        print_error(f"Falta instalar: {e}")
        return False
    
    # Verificar .env
    if not Path(".env").exists():
        print_info("Archivo .env no encontrado, usando valores por defecto")
        if Path(".env.example").exists():
            import shutil
            shutil.copy(".env.example", ".env")
            print_ok("Creado .env desde .env.example")
    else:
        print_ok("Archivo .env encontrado")
    
    return True

def check_services():
    """Verifica que MongoDB y Redis estén disponibles."""
    print_header("VERIFICANDO SERVICIOS")
    
    # Verificar MongoDB
    try:
        from pymongo import MongoClient
        client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=2000)
        client.server_info()
        print_ok("MongoDB disponible")
        client.close()
    except Exception as e:
        print_error(f"MongoDB no disponible: {e}")
        print_info("Inicia MongoDB con:")
        if sys.platform == "win32":
            print_info("  mongod")
        else:
            print_info("  brew services start mongodb-community  # macOS")
            print_info("  sudo systemctl start mongod           # Linux")
        return False
    
    # Verificar Redis
    try:
        import redis
        r = redis.Redis(host="localhost", port=6379, socket_connect_timeout=2)
        r.ping()
        print_ok("Redis disponible")
        r.close()
    except Exception as e:
        print_error(f"Redis no disponible: {e}")
        print_info("Inicia Redis con:")
        if sys.platform == "win32":
            print_info("  redis-server")
        else:
            print_info("  brew services start redis      # macOS")
            print_info("  sudo systemctl start redis     # Linux")
        return False
    
    return True

def run_processes():
    """Inicia los procesos."""
    print_header("INICIANDO PROCESOS")
    
    procesos = []
    
    for script in SCRIPTS:
        if script["opcional"]:
            print_info(f"Ejecutando (una sola vez): {script['nombre']}")
            try:
                subprocess.run(
                    script["comando"],
                    check=True,
                    cwd=Path(__file__).parent,
                    capture_output=True,
                    timeout=30
                )
                print_ok(f"{script['nombre']} completado")
            except Exception as e:
                print_error(f"{script['nombre']} falló (esto es opcional): {e}")
        else:
            print_info(f"Iniciando: {script['nombre']}")
            time.sleep(script["esperar_antes"])
            try:
                p = subprocess.Popen(
                    script["comando"],
                    cwd=Path(__file__).parent,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    universal_newlines=True,
                    bufsize=1
                )
                procesos.append((script["nombre"], p))
                print_ok(f"{script['nombre']} iniciado (PID: {p.pid})")
            except Exception as e:
                print_error(f"No se pudo iniciar {script['nombre']}: {e}")
                # Limpiar procesos iniciados
                for nombre, p in procesos:
                    p.terminate()
                return False
    
    return procesos

def monitor_processes(procesos):
    """Monitorea los procesos en ejecución."""
    print_header("SISTEMA INICIADO")
    print_ok("Todos los componentes están ejecutándose")
    print(f"\n{Color.AMARILLO}Logs en tiempo real:")
    print(f"{'─'*60}{Color.RESET}\n")
    
    try:
        while True:
            for nombre, p in procesos:
                if p.stdout:
                    line = p.stdout.readline()
                    if line:
                        print(f"[{nombre}] {line.rstrip()}")
                
                # Verificar si el proceso terminó
                if p.poll() is not None:
                    print_error(f"{nombre} finalizó inesperadamente")
            
            time.sleep(0.1)
    except KeyboardInterrupt:
        print_header("DETENIENDO SISTEMA")
        for nombre, p in procesos:
            print_info(f"Terminando {nombre}...")
            p.terminate()
            try:
                p.wait(timeout=5)
                print_ok(f"{nombre} terminado")
            except subprocess.TimeoutExpired:
                p.kill()
                print_ok(f"{nombre} forzadamente terminado")
        print_ok("Sistema detenido correctamente")
        sys.exit(0)

def main():
    print_header("BIOMONITOR IoT - Sistema de Monitoreo Biométrico")
    
    # Verificar entorno
    if not check_environment():
        sys.exit(1)
    
    # Verificar servicios
    if not check_services():
        sys.exit(1)
    
    # Iniciar procesos
    procesos = run_processes()
    if not procesos:
        sys.exit(1)
    
    print_info("El sistema estará disponible en http://localhost:5000")
    print_info("(Presiona Ctrl+C para detener)\n")
    
    # Monitorear procesos
    monitor_processes(procesos)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print_info("\nSistema interrumpido por el usuario")
        sys.exit(0)
    except Exception as e:
        print_error(f"Error fatal: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
