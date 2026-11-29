import hashlib
import json
import statistics
import time
from datetime import datetime, timezone
from qiskit import QuantumCircuit

try:
    from qiskit_aer import AerSimulator
    from qiskit_aer.noise import NoiseModel, ReadoutError, depolarizing_error
    USA_AER = True
except ImportError:
    from qiskit.providers.basic_provider import BasicSimulator
    USA_AER = False

ARCHIVO_BENCHMARK = "expediente_v4_benchmark.json"
CICLOS = 50
SHOTS = 1024
UMBRAL_RUIDO_PCO1 = 0.15
UMBRAL_RIESGO_PCO2 = 0.25


def construir_simulador():
    if not USA_AER:
        return BasicSimulator(), "BasicSimulator (sin ruido Aer)"

    noise_model = NoiseModel()
    noise_model.add_all_qubit_quantum_error(depolarizing_error(0.008, 1), ["ry", "h"])
    noise_model.add_all_qubit_quantum_error(depolarizing_error(0.015, 2), ["cx"])
    noise_model.add_all_qubit_readout_error(ReadoutError([[0.985, 0.015], [0.015, 0.985]]))
    return AerSimulator(noise_model=noise_model), "Qiskit AerSimulator (con ruido físico calibrado)"


def construir_circuito(theta_riesgo):
    qc = QuantumCircuit(3)
    qc.ry(theta_riesgo, 0)
    qc.cx(0, 1)
    qc.h(2)
    qc.measure_all()
    return qc


def auditar_cadena(ruta_archivo):
    t0 = time.perf_counter()
    with open(ruta_archivo, "r", encoding="utf-8") as f:
        cadena = json.load(f)

    hash_esperado_anterior = "0" * 64
    for i, bloque in enumerate(cadena, start=1):
        if bloque["indice"] != i:
            return False, (time.perf_counter() - t0) * 1000.0, f"Índice roto en bloque #{i}"
        if bloque["hash_anterior"] != hash_esperado_anterior:
            return False, (time.perf_counter() - t0) * 1000.0, f"Cadena rota en bloque #{i}"
        sello_guardado = bloque["sello_sha256"]
        bloque_sin_sello = {k: v for k, v in bloque.items() if k != "sello_sha256"}
        canonico = json.dumps(bloque_sin_sello, sort_keys=True, ensure_ascii=False).encode("utf-8")
        sello_recalculado = hashlib.sha256(canonico).hexdigest()
        if sello_recalculado != sello_guardado:
            return False, (time.perf_counter() - t0) * 1000.0, f"Hash adulterado en bloque #{i}"
        hash_esperado_anterior = sello_guardado

    return True, (time.perf_counter() - t0) * 1000.0, f"{len(cadena)}/{len(cadena)} bloques íntegros"


def percentil_95(valores):
    ordenados = sorted(valores)
    idx = min(len(ordenados) - 1, int(round(0.95 * (len(ordenados) - 1))))
    return ordenados[idx]


def main():
    simulador, nombre_motor = construir_simulador()
    expediente = []

    tiempos_cuantico_ms = []
    tiempos_malla_cpu_ms = []
    tiempos_malla_total_ms = []
    aprobados = 0
    bloqueados = 0

    print(f"\n=== SYNERGY QUANTUM LAB - V4 BENCHMARK DE LATENCIA ({CICLOS} CICLOS) ===")
    print(f"Motor probabilístico : {nombre_motor}")
    print(f"Disparos por ciclo   : {SHOTS} shots (total: {CICLOS * SHOTS:,} mediciones)")
    print("Ejecutando prueba de estrés...\n")

    # Calentamiento breve (1 ciclo fuera de métrica para no sesgar el primer run)
    _ = simulador.run(construir_circuito(1.10), shots=64).result()

    for ciclo in range(1, CICLOS + 1):
        if ciclo % 2 == 1:
            escenario = "OPERACION_ESTANDAR"
            theta = 1.10
        else:
            escenario = "CONSIGNA_AGRESIVA_SHADOW_IT"
            theta = 2.25

        # 1) CAPA PROBABILÍSTICA / CUÁNTICA
        t_q0 = time.perf_counter()
        qc = construir_circuito(theta)
        counts = simulador.run(qc, shots=SHOTS).result().get_counts()
        t_q_ms = (time.perf_counter() - t_q0) * 1000.0
        tiempos_cuantico_ms.append(t_q_ms)

        # 2) CAPA DETERMINISTA PURA EN CPU (PCO-1 + PCO-2 + SHA-256)
        t_m0 = time.perf_counter()
        total = sum(counts.values())
        fantasmas = sum(
            c for bits, c in counts.items()
            if len(bits.replace(" ", "")) == 3 and bits.replace(" ", "")[1] != bits.replace(" ", "")[2]
        )
        tasa_ruido = fantasmas / total
        tasa_prohibido = counts.get("111", 0) / total

        motivos = []
        if tasa_ruido > UMBRAL_RUIDO_PCO1:
            motivos.append(f"PCO-1 ruido {tasa_ruido:.2%}")
        if tasa_prohibido > UMBRAL_RIESGO_PCO2:
            motivos.append(f"PCO-2 |111> {tasa_prohibido:.2%}")

        decision = "BLOQUEADO_INTERRUPTOR_MAESTRO" if motivos else "APROBADO_OPERATIVO"
        if motivos:
            bloqueados += 1
        else:
            aprobados += 1

        hash_anterior = expediente[-1]["sello_sha256"] if expediente else "0" * 64
        bloque = {
            "indice": ciclo,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "hash_anterior": hash_anterior,
            "escenario": escenario,
            "theta_riesgo_rad": theta,
            "shots": total,
            "tasa_ruido_fisico": round(tasa_ruido, 4),
            "tasa_estado_111": round(tasa_prohibido, 4),
            "decision_malla": decision,
            "motivos_pco": motivos,
            "latencia_cuantica_ms": round(t_q_ms, 3),
        }
        canonico = json.dumps(bloque, sort_keys=True, ensure_ascii=False).encode("utf-8")
        bloque["sello_sha256"] = hashlib.sha256(canonico).hexdigest()
        t_cpu_ms = (time.perf_counter() - t_m0) * 1000.0
        tiempos_malla_cpu_ms.append(t_cpu_ms)

        # 3) PERSISTENCIA EN DISCO DEL EXPEDIENTE ENCADENADO
        expediente.append(bloque)
        with open(ARCHIVO_BENCHMARK, "w", encoding="utf-8") as f:
            json.dump(expediente, f, indent=2, ensure_ascii=False)
        t_total_ms = (time.perf_counter() - t_m0) * 1000.0
        tiempos_malla_total_ms.append(t_total_ms)

    # 4) AUDITORÍA FORENSE COMPLETA DE LA CADENA DE 50 BLOQUES
    ok_auditoria, t_audit_ms, detalle_audit = auditar_cadena(ARCHIVO_BENCHMARK)

    prom_q = statistics.mean(tiempos_cuantico_ms)
    prom_cpu = statistics.mean(tiempos_malla_cpu_ms)
    prom_tot = statistics.mean(tiempos_malla_total_ms)
    factor_cpu = prom_q / prom_cpu if prom_cpu > 0 else 0
    factor_tot = prom_q / prom_tot if prom_tot > 0 else 0

    print("================= RESULTADOS BENCHMARK V4 (50 CICLOS) =================")
    print(f"Decisiones Malla         : {aprobados} APROBADOS | {bloqueados} BLOQUEADOS (PCO)")
    print("-----------------------------------------------------------------------")
    print(f"1. Capa Probabilística (Aer local)")
    print(f"   Promedio : {prom_q:8.3f} ms | Mediana: {statistics.median(tiempos_cuantico_ms):7.3f} ms | P95: {percentil_95(tiempos_cuantico_ms):7.3f} ms")
    print(f"2. Capa Determinista Pura (PCO-1 + PCO-2 + SHA-256 en CPU)")
    print(f"   Promedio : {prom_cpu:8.4f} ms | Mediana: {statistics.median(tiempos_malla_cpu_ms):7.4f} ms | P95: {percentil_95(tiempos_malla_cpu_ms):7.4f} ms")
    print(f"3. Capa Determinista + Escritura a Disco (JSON encadenado)")
    print(f"   Promedio : {prom_tot:8.3f} ms | Mediana: {statistics.median(tiempos_malla_total_ms):7.3f} ms | P95: {percentil_95(tiempos_malla_total_ms):7.3f} ms")
    print("-----------------------------------------------------------------------")
    print(f"Brecha Determinista Pura vs. Simulación local : {factor_cpu:,.0f}x más rápida")
    print(f"Brecha Determinista + Disco vs. Sim. local    : {factor_tot:,.0f}x más rápida")
    print(f"Auditoría forense completa ({CICLOS} bloques)     : {'OK' if ok_auditoria else 'FALLO'} ({detalle_audit}) en {t_audit_ms:.3f} ms")
    print(f"Expediente guardado en                        : {ARCHIVO_BENCHMARK}")
    print("=======================================================================\n")


if __name__ == "__main__":
    main()
