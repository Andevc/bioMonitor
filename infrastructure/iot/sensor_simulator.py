"""
Simulador de sensores IoT médicos.
Genera 1 lectura/segundo/paciente y la publica en Redis Stream.
"""
import time
import uuid
import random
from infrastructure.iot.patient_profiles import PERFILES
from infrastructure.iot.data_generator import generar_lectura
from infrastructure.redis.stream_publisher import publicar_medicion, crear_consumer_group
from infrastructure.mongodb.paciente_repository import listar_todos
from config.settings import settings


def _perfil_desde_paciente(paciente: dict) -> dict:
    """Construye un perfil de simulación a partir de un documento de paciente."""
    dispositivo = None
    if paciente.get("dispositivos") and len(paciente.get("dispositivos")) > 0:
        dispositivo = paciente["dispositivos"][0].get("dispositivo_id")
    else:
        dispositivo = paciente.get("dispositivos_ids", [None])[0] or f"SENSOR-{paciente.get('paciente_id', '000')}"

    return {
        "paciente_id": paciente.get("paciente_id"),
        "nombre": paciente.get("nombre", ""),
        "sala": paciente.get("sala", ""),
        "dispositivo_id": dispositivo,
        "base_fc": paciente.get("base_fc", random.randint(65, 90)),
        "std_fc": paciente.get("std_fc", 5),
        "base_spo2": paciente.get("base_spo2", round(random.uniform(94.0, 98.0), 1)),
        "std_spo2": paciente.get("std_spo2", 0.6),
        "base_temp": paciente.get("base_temp", round(random.uniform(36.5, 37.3), 1)),
        "std_temp": paciente.get("std_temp", 0.3),
        "base_presion_sistolica": paciente.get("base_presion_sistolica", random.randint(110, 140)),
        "base_presion_diastolica": paciente.get("base_presion_diastolica", random.randint(70, 90)),
        "prob_anomalia": paciente.get("prob_anomalia", 0.03),
        "tipo_anomalia_forzada": paciente.get("tipo_anomalia_forzada", "TAQUICARDIA"),
    }


def _cargar_perfiles_activos() -> list[dict]:
    """Carga pacientes reales desde MongoDB; si no hay, usa perfiles estáticos."""
    db_pacientes = listar_todos()
    if db_pacientes:
        return [_perfil_desde_paciente(p) for p in db_pacientes]
    return PERFILES[:settings.SIMULATION_PATIENTS]


def iniciar_simulacion() -> None:
    crear_consumer_group()
    hz = settings.SIMULATION_HZ
    intervalo = 1.0 / hz
    perfiles_activos = _cargar_perfiles_activos()
    firmas_pacientes = tuple(p["paciente_id"] for p in perfiles_activos)

    print(f"[Simulador] Iniciando con {len(perfiles_activos)} pacientes a {hz} Hz ...")
    print(f"[Simulador] Ctrl+C para detener.\n")

    try:
        while True:
            inicio = time.time()
            perfiles_actuales = _cargar_perfiles_activos()
            firmas_actuales = tuple(p["paciente_id"] for p in perfiles_actuales)
            if firmas_actuales != firmas_pacientes:
                perfiles_activos = perfiles_actuales
                firmas_pacientes = firmas_actuales
                print(f"[Simulador] Pacientes actualizados: {len(perfiles_activos)} activos")

            for perfil in perfiles_activos:
                lectura = generar_lectura(perfil)
                lectura["medicion_id"] = str(uuid.uuid4())
                stream_id = publicar_medicion(lectura)
                print(
                    f"  [{lectura['paciente_id']}] "
                    f"FC={lectura['ritmo_cardiaco']} "
                    f"SpO2={lectura['spo2']}% "
                    f"T={lectura['temperatura']}°C  → {stream_id}"
                )
            elapsed = time.time() - inicio
            sleep_time = max(0, intervalo - elapsed)
            time.sleep(sleep_time)
    except KeyboardInterrupt:
        print("\n[Simulador] Detenido.")
