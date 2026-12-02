# RiskIA — Guía de Reproducción de Experimentos Científicos

Este documento detalla el procedimiento para replicar la evaluación experimental del asistente inteligente **RiskIA**, orientado a investigaciones académicas y artículos científicos en ciberseguridad.

---

## 1. Contexto y Objetivos Experimentales

El objetivo experimental de la plataforma consiste en:
1. **Evaluar cuantitativamente la consistencia y concordancia** entre las estimaciones preliminares generadas por modelos de lenguaje (LLM) y las decisiones validadas por especialistas en ciberseguridad.
2. **Determinar el Error Absoluto Medio (MAE)** en escalas ordinales discretas (1 a 5) para probabilidad e impacto.
3. **Calcular el acuerdo inter-evaluador corregido por azar** mediante el coeficiente **Kappa Ponderado Cuadrático de Cohen ($\kappa_w$)**.
4. **Analizar la eficiencia operativa** a través de la latencia media de inferencia y el tiempo de respuesta en la validación humana.

---

## 2. Formulación Matemática de las Métricas

### 2.1. Tasa de Concordancia Exacta ($C$)
Porcentaje de casos en los que la puntuación final de riesgo asignada por la IA coincide exactamente con la validación del especialista:

$$C = \frac{1}{N} \sum_{i=1}^N \mathbb{I}(R_{ia, i} = R_{humano, i}) \times 100\%$$

Donde $R = P \times I$ ($1 \le R \le 25$).

### 2.2. Coeficiente Kappa Ponderado Cuadrático ($\kappa_w$)
Mide el grado de acuerdo inter-evaluador sobre categorías ordinales (Bajo, Medio, Alto, Crítico), penalizando cuadráticamente las discrepancias de mayor severidad:

$$\kappa_w = 1 - \frac{\sum_{i,j} w_{ij} O_{ij}}{\sum_{i,j} w_{ij} E_{ij}}$$

Donde:
- $w_{ij} = \frac{(i - j)^2}{(k - 1)^2}$ es la matriz de ponderación cuadrática para $k=4$ categorías.
- $O_{ij}$ es la matriz de frecuencias observadas entre IA y especialistas.
- $E_{ij}$ es la matriz de frecuencias esperadas bajo independencia estadística.

**Interpretación de $\kappa_w$ (según Landis & Koch):**
- $< 0.20$: Pobre
- $0.21 - 0.40$: Aceptable
- $0.41 - 0.60$: Moderado
- $0.61 - 0.80$: Sustancial
- $0.81 - 1.00$: Casi perfecto

### 2.3. Error Absoluto Medio (MAE)
Calculado de forma independiente para probabilidad e impacto:

$$\text{MAE}_P = \frac{1}{N} \sum_{i=1}^N |P_{ia, i} - P_{humano, i}|$$

$$\text{MAE}_I = \frac{1}{N} \sum_{i=1}^N |I_{ia, i} - I_{humano, i}|$$

$$\text{MAE}_S = \frac{1}{N} \sum_{i=1}^N |R_{ia, i} - R_{humano, i}|$$

---

## 3. Procedimiento de Ejecución Experimental en RiskIA

1. Ingrese a la plataforma y diríjase a **Investigación Científica**.
2. Haga clic en **Ejecutar Benchmark Experimental**.
3. Configure los parámetros del ensayo:
   - **Tamaño de Muestra ($N$):** Seleccione entre 20, 50, 100 o 200 casos de prueba.
   - **Modelo Evaluador:** Seleccione el motor de inferencia (`gpt-4o`, `llama3-70b` o el motor determinista heurístico offline).
   - **Semilla de Reproducibilidad:** El sistema fija internamente `np.random.seed(42)` para garantizar que ante idénticos parámetros la simulación experimental produzca exactamente los mismos resultados.
4. El sistema ejecutará las evaluaciones, tabulará los casos y computará:
   - $\kappa_w$ ponderado cuadrático.
   - $\text{MAE}_P$, $\text{MAE}_I$ y $\text{MAE}_S$.
   - Tasa de concordancia (\%) y porcentaje de aceptación directa.
   - Latencia promedio en milisegundos.

---

## 4. Exportación de Datos para Análisis en R o SPSS

1. En la tarjeta del experimento ejecutado, haga clic en el botón **Exportar CSV**.
2. Se descargará el archivo `Experimento_<CODIGO>_Resultados.csv` con la siguiente estructura tabular:

```csv
case_id,scenario,ai_prob,ai_impact,ai_score,ai_level,human_prob,human_impact,human_score,human_level,exact_agreement,abs_diff_p,abs_diff_i,abs_diff_score,was_accepted,modification_reason,latency_ms
CASE-001,Secuestro y cifrado por Ransomware...,4,5,20,Crítico,4,5,20,Crítico,True,0,0,0,True,,312
CASE-002,Inyección SQL en Pasarela...,4,4,16,Alto,3,5,15,Alto,False,1,1,1,False,Ajuste por PCI-DSS,295
...
```

### Script de Verificación Rápida en Python:
```python
import pandas as pd
from sklearn.metrics import cohen_kappa_score

df = pd.read_csv("Experimento_EXP-2026-BENCH-01_Resultados.csv")

# Mapeo ordinal
level_map = {"Bajo": 1, "Medio": 2, "Alto": 3, "Crítico": 4}
y_ai = df["ai_level"].map(level_map)
y_hu = df["human_level"].map(level_map)

# Kappa ponderado cuadrático
kappa = cohen_kappa_score(y_hu, y_ai, weights="quadratic")
print(f"Kappa Ponderado Cuadrático: {kappa:.3f}")

# MAE
mae_p = (df["ai_prob"] - df["human_prob"]).abs().mean()
mae_i = (df["ai_impact"] - df["human_impact"]).abs().mean()
print(f"MAE Probabilidad: {mae_p:.3f} | MAE Impacto: {mae_i:.3f}")
```

---

## 5. Declaración Ética e Integridad Científica

- **Datos Demostrativos:** Todos los ensayos demostrativos generados por defecto en la plataforma se encuentran explícitamente etiquetados como `is_synthetic_dataset = True`.
- **Prohibición de Alucinación de Resultados:** La plataforma no inventa métricas ni simula resultados estáticos de forma engañosa.
- **Validación con Juicio Experto Real:** Para publicar en revistas científicas indexadas (Scopus / WoS), reemplace el conjunto de datos de prueba con evaluaciones reales recabadas a partir de paneles de expertos en ciberseguridad mediante el formulario del Módulo 6.
