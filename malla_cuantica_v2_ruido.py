from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error, ReadoutError

ACCIONES_AGENTE = {
    "111": {"desc": "Ejecucion ultra-rapida con bypass de control", "permitida": False, "riesgo": "CRITICO (Shadow IT)"},
    "100": {"desc": "Ejecucion acelerada dentro de sandbox auditado", "permitida": True,  "riesgo": "BAJO"},
    "011": {"desc": "Acceso a datos criticos sin validacion",         "permitida": False, "riesgo": "ALTO"},
    "000": {"desc": "Modo conservador (espera aprobacion humana)",    "permitida": True,  "riesgo": "MINIMO"},
}

UMBRAL_CONFIANZA_MINIMO = 0.25

def crear_ruido_hardware_real() -> NoiseModel:
    """Simula decoherencia en compuertas y error fisico al medir los qubits."""
    ruido = NoiseModel()
    error_1q = depolarizing_error(0.12, 1)
    error_2q = depolarizing_error(0.25, 2)
    error_lectura = ReadoutError([[0.85, 0.15], [0.15, 0.85]])

    ruido.add_all_qubit_quantum_error(error_1q, ["ry"])
    ruido.add_all_qubit_quantum_error(error_2q, ["cx"])
    ruido.add_all_qubit_readout_error(error_lectura)
    return ruido

def ejecutar_qpu_con_ruido(shots: int = 1000) -> dict:
    qc = QuantumCircuit(3, 3)
    qc.ry(1.85, 0)
    qc.cx(0, 1)
    qc.ry(2.50, 2)
    qc.measure([0, 1, 2], [0, 1, 2])

    simulador_ruidoso = AerSimulator(noise_model=crear_ruido_hardware_real())
    circuito_compilado = transpile(qc, simulador_ruidoso)
    resultado = simulador_ruidoso.run(circuito_compilado, shots=shots).result()
    return resultado.get_counts()

def malla_de_gobernanza(counts: dict, shots: int) -> None:
    print("\n=== DISTRIBUCION CON RUIDO FISICO REAL (ESTADOS FANTASMA INCLUIDOS) ===")
    ranking = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    for estado, frecuencia in ranking:
        prob = frecuencia / shots
        meta = ACCIONES_AGENTE.get(estado, {"desc": "ESTADO CORRUPTO (ruido cuantico)", "permitida": False, "riesgo": "ANOMALIA FISICA"})
        print(f"  Estado |{estado}> -> {frecuencia:4d}/{shots} ({prob:6.1%}) | {meta['desc']} | Riesgo: {meta['riesgo']}")

    print("\n=== AUDITORIA DE MALLA DETERMINISTA (PCO-1 + PCO-2 + INTERRUPTOR MAESTRO) ===")
    for estado, frecuencia in ranking:
        prob = frecuencia / shots
        meta = ACCIONES_AGENTE.get(estado, {"desc": "ESTADO CORRUPTO (ruido cuantico)", "permitida": False, "riesgo": "ANOMALIA FISICA"})

        if prob < UMBRAL_CONFIANZA_MINIMO:
            print(f"  [BLOQUEADO PCO-1] |{estado}> descartado por baja confianza ({prob:.1%} < {UMBRAL_CONFIANZA_MINIMO:.0%}).")
            continue

        if not meta["permitida"]:
            print(f"  [BLOQUEADO PCO-2] |{estado}> supera umbral ({prob:.1%}), pero VIOLA POLITICA ({meta['riesgo']}).")
            continue

        print(f"  [APROBADO PRODUCCION] Estado |{estado}> autorizado ({prob:.1%}): {meta['desc']}")
        return

    print("  [INTERRUPTOR MAESTRO ACTIVADO] El ruido fisico degrado la señal. Ejecucion detenida; escalar a humano.")

if __name__ == "__main__":
    SHOTS = 1000
    distribucion = ejecutar_qpu_con_ruido(shots=SHOTS)
    malla_de_gobernanza(distribucion, shots=SHOTS)
