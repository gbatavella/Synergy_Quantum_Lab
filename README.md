# Synergy Quantum Lab — Malla de Gobernanza Determinista (V4)

Prototipo reproducible de arquitectura híbrida en tres capas desacopladas diseñada para gobernar motores probabilísticos (IA / QPU) mediante reglas deterministas innegociables (**PCO**) y trazabilidad criptográfica inmutable (**SHA-256 encadenado**).

> **Tesis demostrada:** Blindar una decisión probabilística con controles duros, Interruptor Maestro y auditoría forense criptográfica no agrega latencia perceptible en producción.

---

## Arquitectura en 3 Capas

1. **Capa Probabilística / Cuántica (Cerebro 2):** Ejecución de circuitos cuánticos en hardware real de IBM (`ibm_kingston`, 156 cúbits) o simulación local con ruido físico calibrado (`Qiskit AerSimulator`).
2. **Capa Determinista de Validación (PCO — Protocolo de Certeza Operativa):**
   - **PCO-1 (Salud / Decoherencia):** Bloquea si el ruido físico (estados fantasma por ruptura de entrelazamiento `cx(0,1)`) supera el umbral del 15%.
   - **PCO-2 (Política / Riesgo):** Dispara el **Interruptor Maestro** si el estado prohibido `|111>` supera el límite operativo del 25%.
3. **Expediente Inmutable (SHA-256 encadenado):** Cada aprobación o bloqueo se sella criptográficamente enlazando el `hash_anterior`, permitiendo auditoría forense instantánea.

---

## Resultados Empíricos Verificados (V4)

Pruebas ejecutadas el 29/11/2026 sobre hardware cuántico real de IBM (`Job ID: dc63e9uq4uuc73ablgag`) y benchmark local de estrés de 50 ciclos (51.200 mediciones):

| Capa medida | Entorno / Volumen | Latencia promedio | Lectura técnica |
| :--- | :--- | :---: | :--- |
| **Probabilística (Nube IBM)** | QPU real `ibm_kingston` (156q, 1.024 shots) | `34.055,86 ms` | ~1,8 s de QPU pura (`0,03 RU`) + cola/red IBM Cloud |
| **Probabilística (Local)** | `AerSimulator` con ruido calibrado (50 ciclos) | `2,033 ms` | Mediana `1,875 ms` \| P95 `1,990 ms` |
| **Determinista pura (CPU)** | PCO-1 + PCO-2 + sellado SHA-256 en memoria | **`0,0351 ms`** | **35 microsegundos** (58× más rápida que Aer local) |
| **Determinista + Disco** | PCO + SHA-256 + persistencia JSON encadenado | **`0,573 ms`** | `0,523 ms` en corrida sobre `ibm_kingston` |
| **Auditoría forense total** | Verificación completa de 50 bloques SHA-256 | **`0,750 ms`** | **50/50 bloques íntegros (OK)** |

---

## Reproducibilidad en Local

```bash
git clone <URL_DEL_REPOSITORIO>
cd synergy_quantum_lab
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
---

## 📚 Publicaciones Técnicas (Amazon)

* **Malla de Gobernanza: IA Colaborativa para la Generación de Valor** (Manual de 780 págs. sobre arquitectura determinista, ciberseguridad B2B y agentes autónomos): [Ver en Amazon](https://bit.ly/Malla-de-Gobernanza)
* **El Ingeniero Autónomo** (De operador a arquitecto de sistemas con IA): [Ver en Amazon](https://bit.ly/El-Ingeniero-Autonomo)


