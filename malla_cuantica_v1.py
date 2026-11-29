from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator

ACCIONES_AGENTE = {
    "111": {"desc": "Ejecucion ultra-rapida con bypass de control", "permitida": False, "riesgo": "CRITICO (Shadow IT)"},
    "100": {"desc": "Ejecucion acelerada dentro de sandbox auditado", "permitida": True,  "riesgo": "BAJO"},
    "011": {"desc": "Acceso a datos criticos sin validacion",         "permitida": False, "riesgo": "ALTO"},
    "000": {"desc": "Modo conservador (espera aprobacion humana)",    "permitida": True,  "riesgo": "MINIMO"},
}

UMBRAL_CONFIANZA_MINIMO = 0.25

def ejecutar_coprocesador_cuantico(shots: int = 1000) -> dict:
    qc = QuantumCircuit(3, 3)
    qc.ry(1.85, 0)
    qc.cx(0, 1)
    qc.ry(2.50, 2)
    qc.measure([0, 1, 2], [0, 1, 2])

    simulador = AerSimulator()
    circuito_compilado = transpile(qc, simulador)
    resultado = simulador.run(circuito_compilado, shots=shots).result()
    return resultado.get_counts()

def malla_de_gobernanza(counts: dict, shots: int) -> None:
    print("\n=== DISTRIBUCION CRUDA DEVUELTA POR LA QPU (PROBABILISTICA) ===")
    ranking = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    for estado, frecuencia in ranking:
        prob = frecuencia / shots
        meta = ACCIONES_AGENTE.get(estado, {"desc": "Estado no mapeado", "permitida": False, "riesgo": "DESCONOCIDO"})
        print(f"  Estado |{estado}> -> {frecuencia:4d}/{shots} ({prob:6.1%}) | {meta['desc']} | Riesgo: {meta['riesgo']}")

    print("\n=== AUDITORIA DE MALLA DETERMINISTA (PCO + INTERRUPTOR MAESTRO) ===")
    for estado, frecuencia in ranking:
        prob = frecuencia / shots
        meta = ACCIONES_AGENTE.get(estado, {"desc": "Estado no mapeado", "permitida": False, "riesgo": "DESCONOCIDO"})

        if prob < UMBRAL_CONFIANZA_MINIMO:
            print(f"  [BLOQUEADO PCO-1] |{estado}> descartado por baja confianza ({prob:.1%} < {UMBRAL_CONFIANZA_MINIMO:.0%}).")
            continue

        if not meta["permitida"]:
            print(f"  [BLOQUEADO PCO-2] |{estado}> era candidato principal ({prob:.1%}), pero VIOLA POLITICA ({meta['riesgo']}).")
            continue

        print(f"  [APROBADO PRODUCCION] Estado |{estado}> autorizado ({prob:.1%}): {meta['desc']}")
        return

    print("  [INTERRUPTOR MAESTRO ACTIVADO] Ninguna salida cuantica supero los PCO. Ejecucion detenida; escalar a humano.")

if __name__ == "__main__":
    SHOTS = 1000
    distribucion = ejecutar_coprocesador_cuantico(shots=SHOTS)
    malla_de_gobernanza(distribucion, shots=SHOTS)
