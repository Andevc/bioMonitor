from flask import Blueprint, render_template, jsonify
from application.use_cases.obtener_dashboard import resumen_global, datos_paciente
from infrastructure.mongodb import alerta_repository, paciente_repository
from infrastructure.mongodb import medicion_repository

bp = Blueprint("dashboard", __name__)


# ── Vistas HTML ───────────────────────────────────────────

@bp.route("/")
def index():
    return render_template("dashboard.html")

@bp.route("/pacientes")
def vista_pacientes():
    return render_template("pacientes.html")

@bp.route("/alertas")
def vista_alertas():
    return render_template("alertas.html")

@bp.route("/pacientes/<paciente_id>")
def vista_detalle_paciente(paciente_id: str):
    return render_template("paciente_detalle.html", paciente_id=paciente_id)


# ── API REST ──────────────────────────────────────────────

@bp.route("/api/dashboard")
def api_dashboard():
    return jsonify(resumen_global())

@bp.route("/api/pacientes")
def api_pacientes():
    pacientes = paciente_repository.listar_todos()
    alertas_activas = alerta_repository.listar_activas()
    alertas_por_pac = {}
    for a in alertas_activas:
        alertas_por_pac.setdefault(a["paciente_id"], []).append(a)
    for p in pacientes:
        pid = p["paciente_id"]
        p["alertas_activas"] = alertas_por_pac.get(pid, [])
        p["tiene_alerta"] = pid in alertas_por_pac
    return jsonify(pacientes)

@bp.route("/api/pacientes/<paciente_id>/datos")
def api_datos_paciente(paciente_id: str):
    return jsonify(datos_paciente(paciente_id))

@bp.route("/api/pacientes/<paciente_id>/detalle")
def api_detalle_paciente(paciente_id: str):
    paciente = paciente_repository.obtener(paciente_id)
    if not paciente:
        return jsonify({"ok": False, "mensaje": "Paciente no encontrado."}), 404

    resumen    = medicion_repository.resumen_por_paciente(paciente_id)
    serie      = medicion_repository.serie_tiempo_paciente(paciente_id, ultimos_n=20)
    mediciones = medicion_repository.ultimas_por_paciente(paciente_id, n=12)
    alertas    = [a for a in alerta_repository.listar_todas(limite=200)
                  if a["paciente_id"] == paciente_id]

    timeline = []
    for m in mediciones:
        timeline.append({
            "tipo": "medicion",
            "timestamp": m.get("timestamp"),
            "titulo": "Medicion registrada",
            "detalle": f'FC {m["signos"]["ritmo_cardiaco"]} lpm | SpO2 {m["signos"]["spo2"]}% | Temp {m["signos"]["temperatura"]} C',
        })
    for a in alertas:
        timeline.append({
            "tipo": "alerta",
            "timestamp": a.get("timestamp"),
            "titulo": f'ALERTA {a.get("tipo_anomalia", "")}',
            "detalle": f'{a.get("valor_detectado")} vs umbral {a.get("umbral_esperado")} | {a.get("severidad")}',
            "estado": a.get("estado"),
        })
    timeline.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    alertas_activas = [a for a in alertas if a.get("estado") in ("generada", "notificada")]

    return jsonify({
        "ok": True,
        "paciente": paciente,
        "resumen": resumen,
        "serie": serie,
        "alertas": alertas,
        "alertas_activas": alertas_activas,
        "timeline": timeline[:20],
    })
