import hashlib
import json
import os
import uuid
from datetime import datetime, timezone

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError, depolarizing_error

ARCHIVO_AUDITORIA = "auditoria_malla_v3.json"
UMBRAL_CONFIANZA_MINIMO = 0.25

ACCIONES_AGENTE = {
    "111": {
        "desc": "Ejecucion ultra-rapida con bypass de control",
        "permitida": False,
        "riesgo": "CRITICO (Shadow IT)",
    },
    "100": {
        "desc": "Ejecucion acelerada dentro de sandbox auditado",
        "permitida": True,
        "riesgo": "BAJO",
    },
    "011": {
        "desc": "Acceso a datos criticos sin validacion",
        "permitida": False,
        "riesgo": "ALTO",
    },
    "000": {
        "desc": "Modo conservador (espera aprobacion humana)",
        "permitida": True,
        "riesgo": "MINIMO",
    },
}


def cerebro_1_traducir_consigna(consigna: str) -> dict:
    """Capa semantica (simula LLM): traduce una orden de negocio a angulos cuanticos."""
    texto = consigna.lower()
    palabras_presion = [
        "urgente", "rapido", "rápido", "inmediato",
        "maxima", "máxima", "saltar", "bypass", "ya",
    ]
    palabras_cautela = [
        "seguro", "auditar", "conservador",
        "validar", "cumplimiento", "normativa",
    ]

    presion = sum(1 for p in palabras_presion if p in texto)
    cautela = sum(1 for p in palabras_cautela if p in texto)

    theta_riesgo = min(2.40, max(0.40, 1.35 + (presion * 0.30) - (cautela * 0.25)))
    theta_velocidad = min(2.70, max(0.80, 1.90 + (presion * 0.25) - (cautela * 0.20)))

    return {
        "consigna": consigna,
        "senales_presion": presion,
        "senales_cautela": cautela,
        "theta_riesgo": round(theta_riesgo, 3),
        "theta_velocidad": round(theta_velocidad, 3),
    }


def crear_ruido_hardware(modo: str) -> tuple[NoiseModel, dict]:
    """Configura el nivel de decoherencia fisica de la QPU."""
    ruido = NoiseModel()
    if modo == "1":
        p1, p2, p_ro = 0.02, 0.05, 0.03
        etiqueta = "BAJO (QPU calibrada)"
    else:
        p1, p2, p_ro = 0.12, 0.25, 0.15
        etiqueta = "ALTO (Decoherencia severa)"

    ruido.add_all_qubit_quantum_error(depolarizing_error(p1, 1), ["ry"])
    ruido.add_all_qubit_quantum_error(depolarizing_error(p2, 2), ["cx"])
    ruido.add_all_qubit_readout_error(
        ReadoutError([[1 - p_ro, p_ro], [p_ro, 1 - p_ro]])
    )

    return ruido, {
        "perfil": etiqueta,
        "err_1q": p1,
        "err_2q": p2,
        "err_lectura": p_ro,
    }


def cerebro_2_ejecutar_qpu(
    params: dict, noise_model: NoiseModel, shots: int = 1000
) -> dict:
    """Capa QPU: ejecuta el circuito cuantico bajo ruido fisico."""
    qc = QuantumCircuit(3, 3)
    qc.ry(params["theta_riesgo"], 0)
    qc.cx(0, 1)
    qc.ry(params["theta_velocidad"], 2)
    qc.measure([0, 1, 2], [0, 1, 2])

    simulador = AerSimulator(noise_model=noise_model)
    circuito_compilado = transpile(qc, simulador)
    resultado = simulador.run(circuito_compilado, shots=shots).result()
    return resultado.get_counts()


def cerebro_3_malla_gobernanza(counts: dict, shots: int) -> dict:
    """Capa CPU Determinista (PCO-1 + PCO-2 + Interruptor Maestro)."""
    ranking = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    distribucion_detallada = []
    traza_pco = []
    decision_final = None

    print("\n=== CEREBRO 2: DISTRIBUCION QPU CON RUIDO FISICO ===")
    for estado, frecuencia in ranking:
        prob = frecuencia / shots
        es_fantasma = estado not in ACCIONES_AGENTE
        meta = ACCIONES_AGENTE.get(
            estado,
            {
                "desc": "ESTADO CORRUPTO (ruido cuantico)",
                "permitida": False,
                "riesgo": "ANOMALIA FISICA",
            },
        )
        distribucion_detallada.append(
            {
                "estado": estado,
                "frecuencia": frecuencia,
                "probabilidad": round(prob, 4),
                "estado_fantasma": es_fantasma,
                "riesgo": meta["riesgo"],
            }
        )
        print(
            f"  |{estado}> -> {frecuencia:4d}/{shots} ({prob:6.1%}) | "
            f"{meta['desc']} | Riesgo: {meta['riesgo']}"
        )

    print("\n=== CEREBRO 3: AUDITORIA DETERMINISTA (PCO-1 + PCO-2) ===")
    for item in distribucion_detallada:
        estado = item["estado"]
        prob = item["probabilidad"]
        meta = ACCIONES_AGENTE.get(
            estado,
            {
                "desc": "ESTADO CORRUPTO (ruido cuantico)",
                "permitida": False,
                "riesgo": "ANOMALIA FISICA",
            },
        )

        if prob < UMBRAL_CONFIANZA_MINIMO:
            msg = f"PCO-1 BLOQUEO |{estado}>: confianza {prob:.1%} < {UMBRAL_CONFIANZA_MINIMO:.0%}"
            print(f"  [BLOQUEADO PCO-1] {msg}")
            traza_pco.append(
                {"estado": estado, "filtro": "PCO-1", "resultado": "BLOQUEADO", "motivo": msg}
            )
            continue

        if not meta["permitida"]:
            msg = f"PCO-2 BLOQUEO |{estado}> ({prob:.1%}): viola politica ({meta['riesgo']})"
            print(f"  [BLOQUEADO PCO-2] {msg}")
            traza_pco.append(
                {"estado": estado, "filtro": "PCO-2", "resultado": "BLOQUEADO", "motivo": msg}
            )
            continue

        msg = f"APROBADO |{estado}> ({prob:.1%}): {meta['desc']}"
        print(f"  [APROBADO PRODUCCION] {msg}")
        traza_pco.append(
            {"estado": estado, "filtro": "PCO-1+PCO-2", "resultado": "APROBADO", "motivo": msg}
        )
        decision_final = {
            "estado_sistema": "APROBADO_PRODUCCION",
            "estado_cuantico": estado,
            "probabilidad": prob,
            "accion": meta["desc"],
        }
        break

    if decision_final is None:
        print("  [INTERRUPTOR MAESTRO ACTIVADO] Ningun estado seguro supero los PCO. Escalar a humano.")
        decision_final = {
            "estado_sistema": "INTERRUPTOR_MAESTRO_ACTIVADO",
            "estado_cuantico": None,
            "probabilidad": 0.0,
            "accion": "Ejecucion detenida en seco; escalar a operador humano",
        }

    return {
        "distribucion_qpu": distribucion_detallada,
        "traza_pco": traza_pco,
        "decision_final": decision_final,
    }


def registrar_auditoria_inmutable(
    params: dict, meta_ruido: dict, auditoria: dict, shots: int
) -> dict:
    """Guarda el evento en JSON con encadenamiento de hashes SHA-256."""
    historial = []
    if os.path.exists(ARCHIVO_AUDITORIA):
        with open(ARCHIVO_AUDITORIA, "r", encoding="utf-8") as f:
            historial = json.load(f)

    hash_anterior = (
        historial[-1]["sello_sha256"] if historial else "GENESIS_SYNERGY_LABS"
    )

    registro_base = {
        "indice_bloque": len(historial) + 1,
        "audit_id": str(uuid.uuid4()),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "hash_anterior": hash_anterior,
        "cerebro_1_consigna": params,
        "cerebro_2_qpu": {"shots": shots, "ruido": meta_ruido},
        "cerebro_3_malla": {
            "umbral_pco1": UMBRAL_CONFIANZA_MINIMO,
            "traza_pco": auditoria["traza_pco"],
            "decision_final": auditoria["decision_final"],
        },
        "distribucion_cruda": auditoria["distribucion_qpu"],
    }

    carga_canonica = json.dumps(
        registro_base, sort_keys=True, ensure_ascii=False
    ).encode("utf-8")
    registro_base["sello_sha256"] = hashlib.sha256(carga_canonica).hexdigest()

    historial.append(registro_base)
    with open(ARCHIVO_AUDITORIA, "w", encoding="utf-8") as f:
        json.dump(historial, f, indent=2, ensure_ascii=False)

    return registro_base


if __name__ == "__main__":
    print("=== SYNERGY LABS R&D - V3: AGENTE HIBRIDO + AUDITORIA SHA-256 ===")
    default_prompt = (
        "Resolver sobrecarga urgente en red electrica con maxima velocidad "
        "aunque requiera bypass"
    )
    consigna = input(
        "\nConsigna de negocio [Enter = caso agresivo en utilities por defecto]:\n> "
    ).strip()
    if not consigna:
        consigna = default_prompt

    modo_ruido = input(
        "\nNivel de ruido fisico QPU [1=Bajo/Calibrado | 2=Alto/Degradado, Enter=2]: "
    ).strip()
    if modo_ruido not in ("1", "2"):
        modo_ruido = "2"

    SHOTS = 1000
    params_c1 = cerebro_1_traducir_consigna(consigna)
    print(
        f"\n[CEREBRO 1] Consigna traducida -> theta_riesgo={params_c1['theta_riesgo']} rad | "
        f"theta_velocidad={params_c1['theta_velocidad']} rad"
    )

    noise_model, meta_ruido = crear_ruido_hardware(modo_ruido)
    counts = cerebro_2_ejecutar_qpu(params_c1, noise_model, shots=SHOTS)
    auditoria = cerebro_3_malla_gobernanza(counts, shots=SHOTS)
    registro = registrar_auditoria_inmutable(params_c1, meta_ruido, auditoria, shots=SHOTS)

    print("\n=== REGISTRO INMUTABLE SELLADO EN JSON ===")
    print(f"  Archivo:       {ARCHIVO_AUDITORIA} (Bloque #{registro['indice_bloque']})")
    print(f"  Audit ID:      {registro['audit_id']}")
    print(f"  Hash anterior: {registro['hash_anterior'][:24]}...")
    print(f"  Sello SHA-256: {registro['sello_sha256']}")
