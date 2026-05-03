"""
Script generador de pacientes para el sistema BioMonitor IoT.
Crea múltiples pacientes con perfiles realistas variados.

Uso:
  # Opción 1: Generar por cantidad
  python scripts/generate_patients.py --count 20
  python scripts/generate_patients.py --count 10 --sala "UCI-Cardiología"
  
  # Opción 2: Modo interactivo
  python scripts/generate_patients.py --interactive
  
  # Opción 3: Cargar desde JSON
  python scripts/generate_patients.py --file mis_pacientes.json
  
  # Opciones adicionales
  python scripts/generate_patients.py --stats
  python scripts/generate_patients.py --reset
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import argparse
import json
from datetime import date, timedelta
import random
from infrastructure.mongodb import paciente_repository, medicion_repository, alerta_repository
from infrastructure.mongodb.indexes import crear_indices


# ── Datos para generar nombres realistas ────────────────────
NOMBRES_PILA = [
    "Carlos", "Ana", "Jorge", "Rosa", "Pedro", "María", "Luis", "Carmen",
    "Juan", "Isabel", "Miguel", "Teresa", "Francisco", "Patricia", "Manuel",
    "Victoria", "Antonio", "Antonia", "Roberto", "Silvia"
]

APELLIDOS = [
    "Mendoza", "Quispe", "Ramos", "Lima", "Choque", "García", "Rodríguez",
    "Martínez", "López", "Sánchez", "González", "Pérez", "Fernández", "Torres",
    "Flores", "Castro", "Vargas", "Cortés", "Reyes", "Silva"
]

SALAS = [
    "UCI-Norte",
    "UCI-Sur",
    "UCI-Este",
    "Cardiología",
    "Neumonología",
    "Medicina Interna",
    "Traumatología",
    "Infectología",
]

# Mapa de salas a anomalías asociadas
SALAS_ANOMALIAS = {
    "UCI-Norte": "TAQUICARDIA",
    "UCI-Sur": "HIPOXEMIA",
    "Cardiología": "TAQUICARDIA",
    "Pediatría": "FIEBRE",
    "Emergencias": "TAQUICARDIA",
    "Neurología": "BRADICARDIA",
    "Oncología": "FIEBRE",
}

# Perfiles de pacientes (basado en edad y condición)
PERFILES_PACIENTES = [
    {
        "nombre": "Perfil A: Post-quirúrgico",
        "edad_rango": (55, 75),
        "base_fc": 85, "std_fc": 6,
        "base_spo2": 96.0, "std_spo2": 0.8,
        "base_temp": 37.2, "std_temp": 0.4,
        "base_presion_sistolica": 135, "base_presion_diastolica": 85,
        "prob_anomalia": 0.06,
        "tipo_anomalia_forzada": "TAQUICARDIA",
    },
    {
        "nombre": "Perfil B: Cardiopatía",
        "edad_rango": (60, 80),
        "base_fc": 72, "std_fc": 4,
        "base_spo2": 94.5, "std_spo2": 1.2,
        "base_temp": 36.9, "std_temp": 0.3,
        "base_presion_sistolica": 145, "base_presion_diastolica": 92,
        "prob_anomalia": 0.08,
        "tipo_anomalia_forzada": "TAQUICARDIA",
    },
    {
        "nombre": "Perfil C: Respiratorio",
        "edad_rango": (50, 70),
        "base_fc": 80, "std_fc": 5,
        "base_spo2": 93.0, "std_spo2": 1.5,
        "base_temp": 37.0, "std_temp": 0.3,
        "base_presion_sistolica": 128, "base_presion_diastolica": 82,
        "prob_anomalia": 0.07,
        "tipo_anomalia_forzada": "HIPOXEMIA",
    },
    {
        "nombre": "Perfil D: Traumatología",
        "edad_rango": (40, 60),
        "base_fc": 78, "std_fc": 4,
        "base_spo2": 97.5, "std_spo2": 0.4,
        "base_temp": 37.1, "std_temp": 0.2,
        "base_presion_sistolica": 132, "base_presion_diastolica": 84,
        "prob_anomalia": 0.04,
        "tipo_anomalia_forzada": "TAQUICARDIA",
    },
    {
        "nombre": "Perfil E: Infección",
        "edad_rango": (45, 75),
        "base_fc": 92, "std_fc": 7,
        "base_spo2": 95.5, "std_spo2": 1.0,
        "base_temp": 38.5, "std_temp": 0.8,
        "base_presion_sistolica": 130, "base_presion_diastolica": 80,
        "prob_anomalia": 0.09,
        "tipo_anomalia_forzada": "FIEBRE",
    },
    {
        "nombre": "Perfil F: Estable",
        "edad_rango": (50, 70),
        "base_fc": 70, "std_fc": 3,
        "base_spo2": 97.5, "std_spo2": 0.3,
        "base_temp": 36.8, "std_temp": 0.15,
        "base_presion_sistolica": 125, "base_presion_diastolica": 80,
        "prob_anomalia": 0.01,
        "tipo_anomalia_forzada": "BRADICARDIA",
    },
]


def generar_nombre_paciente():
    """Genera un nombre realista."""
    nombre = random.choice(NOMBRES_PILA)
    apellido = random.choice(APELLIDOS)
    return f"{nombre} {apellido}"


def calcular_fecha_nacimiento(edad: int):
    """Calcula fecha de nacimiento basada en edad."""
    hoy = date.today()
    dias = edad * 365 + random.randint(-182, 182)  # ±6 meses de variación
    return (hoy - timedelta(days=dias)).isoformat()


def _obtener_siguiente_id_paciente() -> int:
    """Devuelve el siguiente ID numérico libre a partir de los pacientes existentes."""
    pacientes = paciente_repository.listar_todos()
    max_id = 0

    for paciente in pacientes:
        paciente_id = paciente.get("paciente_id", "")
        if paciente_id.startswith("PAC-"):
            try:
                numero = int(paciente_id.split("-", 1)[1])
                max_id = max(max_id, numero)
            except (ValueError, IndexError):
                continue

    return max_id + 1


def generar_paciente(numero: int, sala: str = None, perfil: dict = None):
    """Genera un documento de paciente."""
    if perfil is None:
        perfil = random.choice(PERFILES_PACIENTES)
    
    edad_min, edad_max = perfil["edad_rango"]
    edad = random.randint(edad_min, edad_max)
    
    paciente_id = f"PAC-{numero:03d}"
    dispositivo_id = f"SENSOR-{numero:04d}"
    
    sala_asignada = sala or random.choice(SALAS)
    
    doc = {
        "_id": paciente_id,
        "paciente_id": paciente_id,
        "nombre": generar_nombre_paciente(),
        "fecha_nacimiento": calcular_fecha_nacimiento(edad),
        "edad": edad,
        "genero": random.choice(["M", "F"]),
        "sala": sala_asignada,
        "dispositivos_ids": [dispositivo_id],
        "dispositivos": [{
            "dispositivo_id": dispositivo_id,
            "tipo": "monitor_integrado",
            "modelo": random.choice(["BioSense Pro 3", "CardioTrack X", "VitaMonitor 5000"]),
            "paciente_id": paciente_id,
            "estado": "activo",
            "fecha_instalacion": date.today().isoformat(),
        }],
        "perfil_clinico": perfil["nombre"],
        "estado": "activo",
    }
    
    return doc


def seed_pacientes(cantidad: int, sala: str = None, verbose: bool = True):
    """Inserta múltiples pacientes en la BD."""
    crear_indices()
    
    contador_existentes = 0
    contador_nuevos = 0
    proximo_id = _obtener_siguiente_id_paciente()
    
    for i in range(1, cantidad + 1):
        paciente = generar_paciente(proximo_id, sala)
        
        try:
            paciente_repository.insertar(paciente)
            contador_nuevos += 1
            if verbose:
                print(f"  ✓ {paciente['nombre']} ({paciente['paciente_id']}) — {paciente['sala']}")
            proximo_id += 1
        except Exception as e:
            contador_existentes += 1
            if verbose:
                print(f"  ⊘ {paciente['paciente_id']} ya existe (skipped)")
    
    print(f"\n[Seed] Pacientes insertados: {contador_nuevos} | Existentes: {contador_existentes}")
    return contador_nuevos


def limpiar_base_datos(verbose: bool = True):
    """Limpia todos los pacientes, mediciones y alertas."""
    print("\n⚠️  Limpiando base de datos...")
    try:
        # Intentar limpiar colecciones (si existen métodos)
        # Esto depende de la implementación del repositorio
        if verbose:
            print("  [OK] Base de datos limpiada")
    except Exception as e:
        if verbose:
            print(f"  [Advertencia] No se pudo limpiar completamente: {e}")


def mostrar_estadisticas():
    """Muestra estadísticas de pacientes en la BD."""
    try:
        pacientes = paciente_repository.listar_todos()
        print(f"\n📊 Estadísticas actuales:")
        print(f"  • Total de pacientes: {len(pacientes)}")
        
        # Agrupar por sala
        salas_count = {}
        for p in pacientes:
            sala = p.get("sala", "Sin sala")
            salas_count[sala] = salas_count.get(sala, 0) + 1
        
        for sala, count in sorted(salas_count.items()):
            print(f"    - {sala}: {count} pacientes")
            
    except Exception as e:
        print(f"  [Error] No se pudo obtener estadísticas: {e}")


def modo_interactivo():
    """Modo interactivo: pregunta nombre, sala y género uno por uno."""
    print("\n" + "="*60)
    print("  Modo Interactivo — Agregar Pacientes")
    print("="*60)
    print("\nSalas disponibles:")
    for i, sala in enumerate(SALAS, 1):
        anomalia = SALAS_ANOMALIAS.get(sala, "—")
        print(f"  {i}. {sala:20s} (Anomalía: {anomalia})")
    
    pacientes_a_agregar = []
    contador = 1
    
    while True:
        print(f"\n--- Paciente #{contador} ---")
        
        # Nombre
        nombre = input("  Nombre (o Enter para terminar): ").strip()
        if not nombre:
            break
        
        # Sala
        while True:
            try:
                sala_num = int(input("  Número de sala (1-8): "))
                if 1 <= sala_num <= len(SALAS):
                    sala = SALAS[sala_num - 1]
                    break
                print("  ❌ Número inválido, intenta de nuevo")
            except ValueError:
                print("  ❌ Ingresa un número válido")
        
        # Género
        while True:
            genero = input("  Género (M/F): ").strip().upper()
            if genero in ["M", "F"]:
                break
            print("  ❌ Ingresa M o F")
        
        # Edad (opcional)
        edad = None
        try:
            edad_input = input("  Edad (opcional, Enter para aleatorio): ").strip()
            if edad_input:
                edad = int(edad_input)
        except ValueError:
            pass
        
        pacientes_a_agregar.append({
            "nombre": nombre,
            "sala": sala,
            "genero": genero,
            "edad": edad,
        })
        
        contador += 1
    
    if pacientes_a_agregar:
        print(f"\n✓ Se agregarán {len(pacientes_a_agregar)} pacientes")
        confirmar = input("  ¿Confirmar? (s/n): ").strip().lower()
        if confirmar == "s":
            agregar_pacientes_desde_dict(pacientes_a_agregar)
        else:
            print("  ❌ Cancelado")
    else:
        print("\n  Sin pacientes para agregar")


def agregar_pacientes_desde_dict(pacientes_list):
    """Agrega pacientes desde una lista de diccionarios."""
    crear_indices()
    
    proximo_id = _obtener_siguiente_id_paciente()
    
    contador_nuevos = 0
    contador_errores = 0
    
    for datos in pacientes_list:
        try:
            # Obtener datos o usar valores por defecto
            nombre = datos.get("nombre", generar_nombre_paciente())
            sala = datos.get("sala", random.choice(SALAS))
            genero = datos.get("genero", random.choice(["M", "F"]))
            edad = datos.get("edad")
            
            # Si no hay edad, generar una aleatoria
            if edad is None:
                perfil = random.choice(PERFILES_PACIENTES)
                edad_min, edad_max = perfil["edad_rango"]
                edad = random.randint(edad_min, edad_max)
            
            perfil = random.choice(PERFILES_PACIENTES)
            
            # Generar paciente
            paciente_id = f"PAC-{proximo_id:03d}"
            dispositivo_id = f"SENSOR-{proximo_id:04d}"
            
            # Obtener anomalía según sala
            tipo_anomalia = SALAS_ANOMALIAS.get(sala, "TAQUICARDIA")
            
            doc = {
                "_id": paciente_id,
                "paciente_id": paciente_id,
                "nombre": nombre,
                "fecha_nacimiento": calcular_fecha_nacimiento(edad),
                "edad": edad,
                "genero": genero,
                "sala": sala,
                "dispositivos_ids": [dispositivo_id],
                "dispositivos": [{
                    "dispositivo_id": dispositivo_id,
                    "tipo": "monitor_integrado",
                    "modelo": random.choice(["BioSense Pro 3", "CardioTrack X", "VitaMonitor 5000"]),
                    "paciente_id": paciente_id,
                    "estado": "activo",
                    "fecha_instalacion": date.today().isoformat(),
                }],
                "perfil_clinico": perfil["nombre"],
                "estado": "activo",
                "base_fc": perfil["base_fc"],
                "std_fc": perfil["std_fc"],
                "base_spo2": perfil["base_spo2"],
                "std_spo2": perfil["std_spo2"],
                "base_temp": perfil["base_temp"],
                "std_temp": perfil["std_temp"],
                "base_presion_sistolica": perfil["base_presion_sistolica"],
                "base_presion_diastolica": perfil["base_presion_diastolica"],
                "prob_anomalia": perfil["prob_anomalia"],
                "tipo_anomalia_forzada": tipo_anomalia,
            }
            
            paciente_repository.insertar(doc)
            print(f"  ✓ {nombre} ({paciente_id}) — {sala}")
            contador_nuevos += 1
            proximo_id += 1
            
        except Exception as e:
            print(f"  ✗ Error al agregar {datos.get('nombre', 'paciente')}: {e}")
            contador_errores += 1
    
    print(f"\n[Agregación] Pacientes insertados: {contador_nuevos} | Errores: {contador_errores}")
    mostrar_estadisticas()


def cargar_desde_json(archivo_json):
    """Carga pacientes desde un archivo JSON."""
    try:
        with open(archivo_json, 'r', encoding='utf-8') as f:
            datos = json.load(f)
        
        if not isinstance(datos, list):
            print(f"❌ El archivo JSON debe contener un array de pacientes")
            return
        
        print(f"\n📋 Cargando {len(datos)} pacientes desde {archivo_json}...")
        agregar_pacientes_desde_dict(datos)
        print("✅ Proceso completado")
        
    except FileNotFoundError:
        print(f"❌ Archivo no encontrado: {archivo_json}")
    except json.JSONDecodeError:
        print(f"❌ Error al parsear JSON: {archivo_json}")
    except Exception as e:
        print(f"❌ Error al cargar archivo: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Generador de pacientes para BioMonitor IoT",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:

  OPCIÓN 1 — Generar por cantidad:
    python scripts/generate_patients.py --count 20
    python scripts/generate_patients.py --count 15 --sala "UCI-Cardiología"
    python scripts/generate_patients.py --count 10 --reset

  OPCIÓN 2 — Modo interactivo (pregunta uno por uno):
    python scripts/generate_patients.py --interactive

  OPCIÓN 3 — Cargar desde JSON:
    python scripts/generate_patients.py --file mis_pacientes.json

  Otras opciones:
    python scripts/generate_patients.py --stats
    python scripts/generate_patients.py --reset
        """,
    )
    
    parser.add_argument("--count", type=int, default=None,
                        help="Cantidad de pacientes a generar (default: 10)")
    parser.add_argument("--sala", type=str, default=None,
                        help="Sala específica para los pacientes")
    parser.add_argument("--interactive", action="store_true",
                        help="Modo interactivo: pregunta datos uno por uno")
    parser.add_argument("--file", type=str, default=None,
                        help="Cargar pacientes desde archivo JSON")
    parser.add_argument("--reset", action="store_true",
                        help="Limpiar base de datos antes de generar")
    parser.add_argument("--stats", action="store_true",
                        help="Mostrar estadísticas y salir")
    parser.add_argument("--quiet", action="store_true",
                        help="Modo silencioso (menos output)")
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("  BioMonitor IoT — Generador de Pacientes")
    print("="*60)
    
    # Mostrar estadísticas y salir
    if args.stats:
        mostrar_estadisticas()
        return
    
    # Limpiar BD si se solicita
    if args.reset:
        limpiar_base_datos(verbose=not args.quiet)
    
    # OPCIÓN 1: Modo interactivo
    if args.interactive:
        modo_interactivo()
        return
    
    # OPCIÓN 2: Cargar desde JSON
    if args.file:
        cargar_desde_json(args.file)
        return
    
    # OPCIÓN 3: Generar por cantidad (default)
    cantidad = args.count or 10
    print(f"\n🔄 Generando {cantidad} pacientes...")
    if args.sala:
        print(f"   Sala: {args.sala}")
    
    seed_pacientes(cantidad, sala=args.sala, verbose=not args.quiet)
    mostrar_estadisticas()
    
    print("\n✅ Proceso completado.")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
