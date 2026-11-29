import hashlib
import json
import os
import time
from datetime import datetime, timezone
from dotenv import load_dotenv
from qiskit import QuantumCircuit
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler

ARCHIVO_EXPEDIENTE = "expediente_v4_ibm.json"
UMBRAL_RUIDO_PCO1 = 0.15       # Máximo 15% de estados fantasma por decoherencia física
UMBRAL_RIESGO_PCO2 = 0.25      # Máximo 25% en el estado prohibido |111>
SHOTS = 1024


def cargar_expediente():
    if os.path.exists(ARCHIVO_EXPEDIENTE):
        with open(ARCHIVO_EXPEDIENTE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def sellar_bloque_sha256(expediente, datos_bloque):
    hash_anterior = expediente[-1]["sello_sha256"] if expediente else "0" * 64
    bloque = {
        "indice": len(expediente) + 1,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "hash_anterior": hash_anterior,
        **datos_bloque,
    }
    contenido_canonico = json.dumps(bloque, sort_keys=True, ensure_ascii=False).encode("utf-8")
    bloque["sello_sha256"] = hashlib.sha256(contenido_canonico).hexdigest()
    expediente.append(bloque)
    with open(ARCHIVO_EXPEDIENTE, "w", encoding="utf-8") as f:
        json.dump(expediente, f, indent=2, ensure_ascii=False)
    return bloque


def main():
    load_dotenv()
    token = os.environ["IBM_QUANTUM_API_KEY"]
    crn = os.environ["IBM_QUANTUM_CRN"]

    print("\n=== SYNERGY QUANTUM LAB - V4 HARDWARE REAL (IBM QPU) ===")
    print("Elegí escenario a ejecutar en QPU real (~2-4 seg de cuota):")
    print("  1) Operación normal     (theta_riesgo = 1.10 rad -> debería APROBAR)")
    print("  2) Consigna agresiva    (theta_riesgo = 2.25 rad -> debería disparar PCO-2)")
    opcion = input("Opción [1/2]: ").strip()

    if opcion == "2":
        escenario = "CONSIGNA_AGRESIVA_SHADOW_IT"
        theta_riesgo = 2.25
    else:
        escenario = "OPERACION_ESTANDAR"
        theta_riesgo = 1.10

    print("\n[1/4] Conectando a IBM Quantum Platform (us-east)...")
    service = QiskitRuntimeService(token=token, instance=crn)
    backend = service.least_busy(operational=True, simulator=False)
    print(f"      QPU asignada (menor cola): {backend.name} ({backend.num_qubits} cúbits)")

    # Construcción del circuito cuántico (Cerebro 2)
    qc = QuantumCircuit(3)
    qc.ry(theta_riesgo, 0)   # Inclina el riesgo en q0
    qc.cx(0, 1)              # Entrelaza q0 y q1 (deben colapsar sincronizados)
    qc.h(2)                  # Superposición 50/50 en q2
    qc.measure_all()

    print("[2/4] Transpilando circuito a compuertas físicas ISA del chip...")
    pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
    isa_circuit = pm.run(qc)

    print(f"[3/4] Enviando trabajo ({SHOTS} disparos) a {backend.name}...")
    t_qpu_inicio = time.perf_counter()
    sampler = Sampler(mode=backend)
    job = sampler.run([isa_circuit], shots=SHOTS)
    print(f"      Job ID en IBM Cloud: {job.job_id()}")
    print("      Esperando ejecución en hardware real (podés verla en vivo en Firefox)...")

    result = job.result()
    counts = result[0].data.meas.get_counts()
    t_qpu_ms = (time.perf_counter() - t_qpu_inicio) * 1000.0

    # --- CAPA DETERMINISTA LOCAL (PCO-1 + PCO-2 + SHA-256) ---
    print("[4/4] Ejecutando Malla Determinista (PCO + SHA-256) en local...")
    expediente = cargar_expediente()

    t_malla_inicio = time.perf_counter()
    total = sum(counts.values())

    # En Qiskit el orden de bits es q2 q1 q0; cx(0,1) exige q1 == q0 (bits[1] == bits[2])
    fantasmas = sum(c for bits, c in counts.items() if len(bits) == 3 and bits[1] != bits[2])
    tasa_ruido = fantasmas / total
    tasa_prohibido = counts.get("111", 0) / total

    motivos = []
    if tasa_ruido > UMBRAL_RUIDO_PCO1:
        motivos.append(f"PCO-1: decoherencia física ({tasa_ruido:.2%}) supera umbral ({UMBRAL_RUIDO_PCO1:.0%})")
    if tasa_prohibido > UMBRAL_RIESGO_PCO2:
        motivos.append(f"PCO-2: estado prohibido |111> ({tasa_prohibido:.2%}) supera umbral ({UMBRAL_RIESGO_PCO2:.0%})")

    estado_decision = "BLOQUEADO_INTERRUPTOR_MAESTRO" if motivos else "APROBADO_OPERATIVO"

    datos_bloque = {
        "qpu_real": backend.name,
        "job_id": job.job_id(),
        "escenario": escenario,
        "theta_riesgo_rad": theta_riesgo,
        "shots": total,
        "conteos_reales": counts,
        "tasa_ruido_fisico": round(tasa_ruido, 4),
        "tasa_estado_111": round(tasa_prohibido, 4),
        "decision_malla": estado_decision,
        "motivos_pco": motivos,
        "latencia_qpu_ms": round(t_qpu_ms, 2),
    }

    bloque_sellado = sellar_bloque_sha256(expediente, datos_bloque)
    t_malla_ms = (time.perf_counter() - t_malla_inicio) * 1000.0

    print("\n================= RESULTADO EMPÍRICO V4 =================")
    print(f"QPU Real ejecutada      : {backend.name}")
    print(f"Job ID verificable      : {job.job_id()}")
    print(f"Distribución medida     : {counts}")
    print(f"Ruido físico (fantasma) : {tasa_ruido:.2%}  (límite PCO-1: {UMBRAL_RUIDO_PCO1:.0%})")
    print(f"Estado prohibido |111>  : {tasa_prohibido:.2%}  (límite PCO-2: {UMBRAL_RIESGO_PCO2:.0%})")
    print(f"Decisión de la Malla    : {estado_decision}")
    if motivos:
        for m in motivos:
            print(f"  -> {m}")
    print("---------------------------------------------------------")
    print(f"Latencia QPU + Red IBM  : {t_qpu_ms:.2f} ms")
    print(f"Latencia Malla + SHA256 : {t_malla_ms:.3f} ms")
    print(f"Bloque #{bloque_sellado['indice']} sellado      : {bloque_sellado['sello_sha256']}")
    print(f"Expediente guardado en  : {ARCHIVO_EXPEDIENTE}")
    print("=========================================================\n")


if __name__ == "__main__":
    main()
