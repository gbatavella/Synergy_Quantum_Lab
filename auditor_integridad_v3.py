import copy
import hashlib
import json

ARCHIVO_AUDITORIA = "auditoria_malla_v3.json"


def calcular_hash(bloque: dict) -> str:
    datos_sin_sello = {k: v for k, v in bloque.items() if k != "sello_sha256"}
    carga = json.dumps(
        datos_sin_sello, sort_keys=True, ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(carga).hexdigest()


def verificar_cadena(cadena: list, titulo: str) -> None:
    print(f"\n=== {titulo} ===")
    hash_esperado_anterior = "GENESIS_SYNERGY_LABS"
    intacta = True

    for bloque in cadena:
        idx = bloque["indice_bloque"]
        sello_guardado = bloque.get("sello_sha256", "")
        sello_recalculado = calcular_hash(bloque)
        enlace_guardado = bloque.get("hash_anterior", "")

        if enlace_guardado != hash_esperado_anterior:
            print(
                f"  [ALERTA ROJA - RUPTURA DE CADENA] Bloque #{idx}: "
                f"hash_anterior no coincide con el sello del Bloque #{idx - 1}."
            )
            intacta = False

        if sello_guardado != sello_recalculado:
            print(
                f"  [ALERTA ROJA - MANIPULACION DETECTADA] Bloque #{idx}: "
                f"el contenido fue alterado despues del sellado."
            )
            print(f"    Sello registrado: {sello_guardado[:32]}...")
            print(f"    Sello real:       {sello_recalculado[:32]}...")
            intacta = False
        elif enlace_guardado == hash_esperado_anterior:
            estado = bloque["cerebro_3_malla"]["decision_final"]["estado_sistema"]
            print(
                f"  [OK] Bloque #{idx} verificado ({estado}) | "
                f"SHA-256: {sello_guardado[:16]}..."
            )

        hash_esperado_anterior = sello_guardado

    if intacta:
        print(f"  >>> RESULTADO: EXPEDIENTE 100% INTEGRO ({len(cadena)} bloques validos).")
    else:
        print("  >>> RESULTADO: AUDITORIA FALLIDA — EVIDENCIA DE MANIPULACION.")


if __name__ == "__main__":
    with open(ARCHIVO_AUDITORIA, "r", encoding="utf-8") as f:
        cadena_real = json.load(f)

    # Prueba 1: Archivo real en disco
    verificar_cadena(cadena_real, "PRUEBA 1: AUDITORIA DEL ARCHIVO REAL EN DISCO")

    # Prueba 2: Atacante edita el Bloque #2 para ocultar el Interruptor Maestro
    ataque_simple = copy.deepcopy(cadena_real)
    ataque_simple[1]["cerebro_3_malla"]["decision_final"]["estado_sistema"] = "APROBADO_PRODUCCION"
    verificar_cadena(
        ataque_simple, "PRUEBA 2: ATAQUE SIMPLE (ALTERAR DECISION DEL BLOQUE #2)"
    )

    # Prueba 3: Atacante edita el Bloque #2 Y falsifica su SHA-256
    ataque_sofisticado = copy.deepcopy(ataque_simple)
    ataque_sofisticado[1]["sello_sha256"] = calcular_hash(ataque_sofisticado[1])
    verificar_cadena(
        ataque_sofisticado,
        "PRUEBA 3: ATAQUE SOFISTICADO (ALTERAR BLOQUE #2 + RECALCULAR SU HASH)",
    )
