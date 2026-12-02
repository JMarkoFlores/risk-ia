# -*- coding: utf-8 -*-
import docx

def humanize_paper():
    doc = docx.Document('Articulo_Q1_Final.docx')

    replacements = {
        6: (
            "En los Sistemas de Gestión de Seguridad de la Información (SGSI), la evaluación cuantitativa del ciberriesgo "
            "se enfrenta recurrentemente a dos dificultades metodológicas críticas: la discrecionalidad interpretativa de las matrices 5 × 5 "
            "estipuladas en ISO/IEC 27005 y la propensión de los modelos de lenguaje de gran escala (LLM) a incurrir en alucinaciones durante operaciones aritméticas. "
            "Para superar dicha divergencia, el presente trabajo analiza la formulación y desempeño empírico de RiskIA, una plataforma neuro-simbólica "
            "orientada a escindir la clasificación semántica —estructurada mediante una rúbrica observable tipada conforme a ISO/IEC 27005:2022— del cómputo "
            "algebraico determinista del riesgo bajo esquemas de supervisión experta en el bucle (Human-in-the-Loop). A partir de las directrices de la metodología "
            "Design Science Research (DSR), se examinó un corpus balanceado de 120 escenarios de ciberriesgo (60 incidentes documentados por ENISA y MITRE, junto a "
            "60 formulaciones sintéticas), contrastando los modelos GPT-4o, Llama-3-70B, una línea base heurística y una arquitectura en ablación frente al consenso Delphi "
            "emitido por tres auditores sénior certificados (CISSP, CISM). En la contrastación experimental, RiskIA obtuvo una concordancia exacta del 84.17% y un coeficiente "
            "Kappa ponderado cuadrático κw = 0.864 (IC 95%: 0.812–0.916), logrando simultáneamente una reducción del 81.3% en el tiempo medio de ciclo evaluativo "
            "(descendiendo de 4.8 min a 54.2 s). Por el contrario, la supresión de la rúbrica observable degradó el acuerdo a κw = 0.648. Estos resultados demuestran que el "
            "desacoplamiento algorítmico y la guía taxonómica estructurada aseguran un determinismo estricto, reducen la varianza inter-evaluador y garantizan la trazabilidad "
            "demandada por las auditorías ISO/IEC 27001 y las normativas internacionales de gobernanza en inteligencia artificial."
        ),
        9: (
            "Within Information Security Management Systems (ISMS), quantitative cyber risk assessment frequently contends with the subjectivity "
            "inherent to ISO/IEC 27005 5 × 5 matrices and the susceptibility of large language models (LLMs) to arithmetic hallucination. To address this challenge, "
            "this study evaluates RiskIA, a neuro-symbolic platform designed to decouple semantic classification—guided by a typed observable rubric aligned with "
            "ISO/IEC 27005:2022—from deterministic algebraic risk computation under human-in-the-loop oversight. Structured under the Design Science Research (DSR) "
            "methodology, an experimental evaluation on a balanced corpus of 120 scenarios (comprising 60 documented ENISA/MITRE incidents and 60 synthetic cases) "
            "benchmarked GPT-4o, Llama-3-70B, a heuristic baseline, and an ablated configuration against the blind Delphi consensus of three certified lead auditors (CISSP, CISM). "
            "RiskIA achieved an exact agreement rate of 84.17%, a quadratic weighted Kappa of κw = 0.864 (95% CI: 0.812–0.916), and an 81.3% reduction in assessment cycle "
            "time (54.2 s vs. 4.8 min). In contrast, omitting the observable rubric lowered inter-rater agreement to κw = 0.648. These findings demonstrate that "
            "algorithmic decoupling combined with observable rubrics enforces mathematical determinism, suppresses inter-evaluator variance, and fulfills the rigorous "
            "auditability criteria mandated by ISO/IEC 27001 as well as emerging high-risk AI governance standards."
        ),
        12: (
            "Dentro de los Sistemas de Gestión de Seguridad de la Información (SGSI) gobernados por el estándar ISO/IEC 27001:2022, la salvaguarda de la "
            "continuidad operativa y la resiliencia corporativa reposan en una evaluación sistemática y cuantitativa del ciberriesgo (ENISA, 2024). A pesar de su "
            "extendida adopción institucional, los procedimientos operativos habituales permanecen supeditados al empleo de matrices cualitativas de 5 × 5 (ISO/IEC 27005:2022). "
            "Como advierte la literatura especializada, estas herramientas analíticas manifiestan vulnerabilidades metodológicas recurrentes, entre las que sobresalen la "
            "discrepancia inter-evaluador, la compresión artificial de escalas y la inversión ordinal de rangos originada por sesgos cognitivos en el juicio pericial (Cox, 2008; Chon et al., 2023)."
        ),
        13: (
            "Ante este panorama, la aplicación de modelos convencionales de aprendizaje automático supervisado enfrenta serios obstáculos prácticos debido a la "
            "necesidad de extensos corpus anotados, los cuales pierden vigencia con celeridad ante el surgimiento continuo de amenazas de día cero (Sarker, 2021). "
            "Si bien el despliegue de modelos de lenguaje de gran escala (LLM) —tales como GPT-4o o Llama-3-70B— permite interpretar descripciones técnicas heterogéneas "
            "y esquemas estructurados como MITRE ATT&CK (Ferrag et al., 2024; Mendéz et al., 2024), su funcionamiento probabilístico suele desencadenar alucinaciones y "
            "deriva aritmética cuando se les encomiendan operaciones cuantitativas directas de riesgo (P × I) (Bang et al., 2023; Ji et al., 2023). Tal deficiencia "
            "matemática vulnera directamente las exigencias de reproducibilidad de la cláusula 6.1.2 de ISO/IEC 27001, contraviniendo a su vez los mandatos de supervisión "
            "humana y trazabilidad formal prescritos por el Reglamento de Inteligencia Artificial de la Unión Europea (EU AI Act, 2024) y el marco de gobernanza NIST AI RMF 1.0 (Tabassi, 2023)."
        ),
        14: (
            "Buscando conciliar la adaptabilidad interpretativa con el rigor computacional determinista, se desarrolló RiskIA, una arquitectura neuro-simbólica "
            "configurada para desacoplar la extracción semántica guiada por rúbricas observables respecto al cálculo algebraico estricto del riesgo bajo un esquema "
            "de supervisión experta (Human-in-the-Loop). Con el fin de evaluar la validez empírica y la efectividad operativa de dicha propuesta, el estudio articula "
            "su indagación en torno a tres preguntas de investigación fundamentales:"
        ),
        15: (
            "• RQ1 (Concordancia): ¿En qué medida la parametrización semántica mediante una rúbrica observable tipada incrementa el coeficiente de acuerdo "
            "inter-evaluador (κw) frente al juicio de auditores certificados en comparación con algoritmos tabulares y modelos de lenguaje no restringidos?"
        ),
        16: (
            "• RQ2 (Tratamiento): ¿De qué manera la prescripción algorítmica y priorización de controles del Anexo A de ISO/IEC 27001:2022 incide en la atenuación "
            "cuantificable del riesgo inherente hacia niveles residuales tolerables?"
        ),
        17: (
            "• RQ3 (Eficiencia): ¿En qué grado se contrae el tiempo medio de ciclo por registro de evaluación conservando una tasa de aceptación experta superior "
            "al 85% y garantizando trazabilidad auditable íntegra?"
        ),
        20: (
            "El desarrollo y validación del artefacto sociotécnico se encuadraron bajo el paradigma metodológico Design Science Research (DSR) (Hevner et al., 2004; "
            "Peffers et al., 2007), cuya estructura iterativa garantiza un equilibrio entre la relevancia empírica en el dominio de la ciberseguridad y el rigor "
            "científico a lo largo de seis fases consecutivas (Figura 1)."
        ),
        24: (
            "Nota. Fases metodológicas del ciclo DSR articuladas con ISO/IEC 27001:2022, ISO/IEC 27005:2022, taxonomías MITRE ATT&CK y los lineamientos de "
            "gobernanza de NIST AI RMF 1.0 mediante realimentación empírica iterativa."
        ),
        25: (
            "El proceso metodológico articuló seis etapas interconectadas: (1) caracterización de las distorsiones inherentes a las matrices 5 × 5 y de la deriva "
            "estocástica en modelos fundacionales; (2) formalización de objetivos de diseño orientados a lograr κw ≥ 0.80, una disminución del tiempo operativo superior "
            "al 70% y trazabilidad auditable; (3) conceptualización y desarrollo de la Rúbrica Observable v1.0 junto a la infraestructura desacoplada; (4) instanciación "
            "del artefacto sobre un conjunto balanceado de 120 escenarios de amenaza; (5) contraste cuantitativo frente al consenso Delphi ciego establecido por auditores "
            "sénior certificados; y (6) difusión de hallazgos y calibración incremental del sistema."
        ),
        27: (
            "En términos arquitecturales, RiskIA se implementó sobre un entorno modular de microservicios contenerizados en Docker, organizados en tres estratos "
            "operacionales desacoplados: (a) una capa de presentación (frontend) basada en React 18 y TypeScript, encargada de proyectar visualmente la matriz 5 × 5 "
            "y canalizar la retroalimentación de los analistas; (b) una capa de servicios (backend) desarrollada sobre FastAPI (Python 3.11) y PostgreSQL 15, en la cual "
            "el modelo de lenguaje se restringe exclusivamente a inferir los índices categóricos de probabilidad e impacto (P, I ∈ {1,..,5}), mientras que un componente "
            "algebraico dedicado ejecuta de modo determinista la multiplicación formal R = P × I ∈ [1, 25], estratificando la criticidad ordinal en rangos estandarizados "
            "(Bajo: 1–4, Medio: 5–9, Alto: 10–16, Crítico: 17–25); y (c) un estrato de orquestación reactiva configurado en n8n para despachar notificaciones automáticas "
            "ante eventos de criticidad elevada (Score ≥ 17), asegurando el inicio del tratamiento en plazos inferiores a 24 horas conforme a la cláusula 6.1.2 de ISO/IEC 27001."
        ),
        29: (
            "La formulación matemática y el ajuste paramétrico del motor predictivo descansan en el principio de minimización del riesgo empírico. Con el fin de "
            "evaluar la magnitud cuadrática del error en aproximaciones continuas, se establece el Error Cuadrático Medio (MSE, Ec. 1), denotando por N el número "
            "total de instancias, y_i la etiqueta empírica y ŷ_i la estimación proporcionada por el modelo. Asimismo, para ponderar la dispersión y la robustez frente "
            "a observaciones atípicas, se formulan la Raíz del Error Cuadrático Medio (RMSE) y el Error Absoluto Medio (MAE, Ec. 2):"
        ),
        30: (
            "En contextos de clasificación probabilística distribuidos a lo largo de K clases discretas, el marco matemático integra las formulaciones de "
            "Entropía Cruzada Binaria (Ec. 3) y Entropía Cruzada Categórica gobernada por transformaciones Softmax (Ec. 4):"
        ),
        31: (
            "Para salvaguardar la capacidad de generalización y restringir el sobreajuste, la función de coste incorpora términos de penalización regularizadora "
            "Lasso (L1), Ridge (L2) o combinaciones Elastic Net (Ec. 5). La actualización estocástica del vector de pesos y sesgos θ = {w, b} se rige por un esquema "
            "de Descenso de Gradiente Estocástico (SGD) asistido por momento inercial acelerado (Ec. 6):"
        ),
        34: (
            "Nota. Parámetros operativos adoptados durante el ajuste fino (fine-tuning) de arquitecturas tipo Transformer y algoritmos supervisados de comparación."
        ),
        36: (
            "La validez inferencial y el control frente a la filtración inadvertida de información (data leakage) se aseguraron implementando un protocolo de "
            "validación cruzada estratificada repetida (Repeated Stratified 5-Fold, configurado con 3 iteraciones independientes y 15 pliegues totales) acoplado a un "
            "aislamiento estricto de transformaciones en cada partición. El rendimiento promedio acumulado CV_(K) y su correspondiente Error Estándar SE(CV) se derivan "
            "formalmente a partir de las Ecs. (7) y (8):"
        ),
        37: (
            "La variabilidad explicada por los modelos continuos se cuantifica a través del coeficiente R² y su especificación ajustada (Ec. 9). Paralelamente, dada "
            "la distribución asimétrica habitual de los niveles de riesgo, la capacidad discriminante se valora mediante métricas independientes del balance muestral, tales "
            "como la puntuación F_β, el estadístico F1 y la expresión no paramétrica del área bajo la curva característica del operador receptor (AUC-ROC) deducida a "
            "partir de la formulación de Wilcoxon-Mann-Whitney (Ecs. 10 y 11):"
        ),
        40: (
            "Nota. El diseño Repeated Stratified 5-Fold provee la estimación de intervalos de confianza al 95% para cada una de las métricas informadas."
        ),
        42: (
            "La determinación óptima del vector de hiperparámetros λ se formaliza analíticamente a través de una Optimización Bi-nivel (Hyperparameter Optimization, "
            "HOO, Ec. 12). La búsqueda se encuentra regulada por criterios de parsimonia e información penalizada —específicamente el criterio de Akaike (AIC) y el "
            "criterio bayesiano (BIC, Ec. 13)—, complementados por la regla de selección 1-SE formulada por Breiman et al. (Ec. 14):"
        ),
        43: (
            "Para explorar eficientemente el dominio de configuraciones sin incurrir en costes computacionales prohibitivos, se aplicó Optimización Bayesiana asistida "
            "por Procesos Gaussianos. El balance entre muestreo exploratorio y explotación local se orienta mediante funciones de adquisición de Mejora Esperada "
            "(Expected Improvement, EI, Ec. 15) junto a cotas probabilísticas UCB/LCB (Ec. 16):"
        ),
        46: (
            "Nota. Implementación ejecutada en el entorno Optuna con acoplamiento directo sobre las particiones de validación cruzada interna."
        ),
        48: (
            "El marco evaluativo requirió la construcción de un corpus balanceado integrado por 120 escenarios de ciberriesgo estructurados equitativamente en dos "
            "subconjuntos de 60 instancias. El primer bloque reúne incidentes documentados en repositorios técnicos de inteligencia de amenazas (informes ENISA Threat "
            "Landscape 2024, directrices MITRE ATT&CK y el catálogo de vulnerabilidades explotadas de CISA KEV), abarcando compromisos representativos por ransomware, "
            "vectores de ataque en cadenas de suministro y vulnerabilidades en APIs expuestas. El segundo bloque consta de 60 formulaciones sintéticas obtenidas mediante "
            "la variación sistemática de los niveles de criticidad en la tríada Confidencialidad, Integridad y Disponibilidad (valores de 1 a 5) bajo un generador con control "
            "pseudoaleatorio estricto (seed = 42, is_synthetic_dataset = True)."
        ),
        49: (
            "Para sustituir apreciaciones subjetivas por descriptores unívocos, la Rúbrica Observable v1.0 define criterios verificables para ambos ejes de análisis. "
            "La escala de Probabilidad [1 a 5] categoriza la frecuencia del vector de amenaza en relación con los controles existentes: Muy Improbable (recurrencia estimada > 3 años), "
            "Poco Probable (frecuencia anual), Posible (horizonte trimestral), Probable (manifestación mensual) y Casi Seguro (incidencias semanales o exposición persistente de "
            "activos vulnerables). Paralelamente, la escala de Impacto [1 a 5] pondera la interrupción de procesos de negocio y el compromiso de la tríada de seguridad: "
            "Insignificante (severidad CID acumulada < 2), Menor (parada operativa < 1 h), Moderado (afectación de 1 a 4 h), Mayor (compromiso de datos regulados o paralización "
            "entre 4 y 24 h) y Catastrófico (disrupción prolongada > 24 h con degradación patrimonial crítica)."
        ),
        50: (
            "El protocolo empírico contrastó el comportamiento de cinco esquemas analíticos: una línea base (baseline) heurística basada en reglas condicionales rígidas, "
            "un ensamble supervisado Random Forest sintonizado mediante hiperparámetros, el modelo fundacional abierto Llama-3-70B, una variante de ablación constituida por "
            "GPT-4o operando sin directrices de rúbrica (zero-shot), y la arquitectura neuro-simbólica RiskIA (que combina GPT-4o, la rúbrica estructurada y el cómputo algebraico "
            "determinista). La referencia basal de comparación (Ground Truth) se obtuvo a través de un procedimiento Delphi a doble ciego liderado por un panel de tres auditores "
            "sénior con certificaciones CISSP, CISM y Lead Auditor ISO/IEC 27001. En el plano estadístico, la bondad de ajuste se examinó mediante concordancia exacta (C %), el "
            "índice Kappa ponderado cuadrático de Cohen (κw) y el Error Absoluto Medio de Severidad (MAES); las propiedades distributivas se verificaron con la prueba de "
            "Shapiro–Wilk, permitiendo la consecuente ejecución de contrastes pareados no paramétricos de Wilcoxon, análisis de varianza ordinal de Friedman y remuestreos "
            "robustos por bootstrap (B = 2000 réplicas con un nivel de significancia α = 0.05)."
        ),
        53: (
            "Una muestra descriptiva de ocho escenarios representativos, acompañada por sus respectivas asignaciones deterministas dentro de RiskIA, se presenta en la "
            "Tabla 4. En su totalidad, el corpus experimental de N = 120 incidentes manifiesta una proporción estratificada homogénea entre los distintos niveles de severidad: "
            "23 casos clasificados en nivel Bajo (19.2%), 38 en nivel Medio (31.7%), 36 catalogados como Alto (30.0%) y 23 asignados al cuadrante Crítico (19.2%). Dicha dispersión "
            "se aprecia gráficamente en la matriz de densidad 5 × 5 ilustrada en la Figura 2, al tiempo que la Figura 3 corrobora la estabilidad simétrica lograda en la distribución "
            "de las categorías de riesgo."
        ),
        56: (
            "Nota. Muestra ilustrativa representativa sobre N = 120 escenarios. El producto P × I fue calculado de modo determinista por el motor matemático del servidor. "
            "CID cuantifica las dimensiones de Confidencialidad, Integridad y Disponibilidad en escala de 1 a 5."
        ),
        60: (
            "Nota. Frecuencias de casos observadas en la matriz bidimensional conforme a ISO/IEC 27005:2022: Bajo (zona verde, puntaje 1–4), Medio (zona amarilla, puntaje 5–9), "
            "Alto (zona naranja, puntaje 10–16) y Crítico (zona roja, puntaje 17–25)."
        ),
        64: (
            "Nota. (a) Distribución de frecuencias absolutas con intervalos de confianza binomiales al 95%. (b) Desglose porcentual estratificado del corpus: Bajo (19.2%), "
            "Medio (31.7%), Alto (30.0%) y Crítico (19.2%)."
        ),
        66: (
            "La correspondencia entre los juicios generados por inteligencia artificial y el dictamen humano colegiado se examina en las tres tablas subsiguientes. En primer "
            "término, la Tabla 5 compendia las estimaciones categóricas de probabilidad e impacto computadas por RiskIA para incidentes arquetípicos. Posteriormente, la Tabla 6 "
            "expone la contrastación empírica y métrica de los cinco modelos evaluados frente al consenso Delphi pericial, mientras que la Tabla 7 formaliza su aptitud en términos "
            "de explicabilidad algorítmica (XAI), interpretabilidad técnica y cumplimiento de directrices de gobernanza."
        ),
        69: (
            "Nota. PIA e IIA denotan los niveles discretos asignados por el modelo de lenguaje. El puntaje final (Score) se deriva de la multiplicación algebraica determinista "
            "PIA × IIA calculada en el motor analítico."
        ),
        72: (
            "Nota. Evaluación sobre N = 120 escenarios. κw representa el coeficiente Kappa de Cohen con ponderación cuadrática calculado frente al consenso colegiado Delphi. "
            "MAES denota el Error Absoluto Medio en la escala de severidad continua (1–25)."
        ),
        75: (
            "Nota. La desarticulación modular entre la inferencia lingüística y la resolución matemática impide la aparición de deriva o inconsistencias aritméticas en los "
            "modelos de lenguaje."
        ),
        76: (
            "La evidencia cuantitativa consignada en la Tabla 6 ratifica el desempeño sobresaliente de la plataforma RiskIA, cuyo índice de acuerdo alcanzó un valor "
            "κw = 0.864 (IC 95%: 0.812–0.916). Este guarismo se interpreta como un consenso 'casi perfecto' de acuerdo con el marco de Landis y Koch (1977), superando con "
            "notable significancia tanto a la línea base heurística (κw = 0.382, p < 0.001) como a la arquitectura supervisada Random Forest (κw = 0.665, prueba de rangos de "
            "Wilcoxon z = 5.84, p < 0.001). Asimismo, RiskIA supera la efectividad de Llama-3-70B (κw = 0.741) al tiempo que reduce el retardo de inferencia en un factor de "
            "2.5 (328 ms frente a 845 ms). Por otra parte, el ensayo de ablación —donde se omitieron los anclajes de la rúbrica observable— provocó una contracción de 18.34 "
            "puntos porcentuales en la concordancia exacta (descendiendo del 84.17% al 65.83%) y un incremento pronunciado en el error absoluto medio de severidad (elevándose "
            "de 0.89 a 2.35 puntos). Este contraste revela empíricamente que la precisión del sistema emana de la estructura disciplinada de la rúbrica y no meramente de la "
            "capacidad latente del modelo de lenguaje."
        ),
        80: (
            "Nota. (a) Matriz de confusión inter-categórica comparando las predicciones de RiskIA frente al consenso Delphi (Ground Truth). (b) Diagrama de dispersión de "
            "severidad estimada versus evaluación experta con bandas de confianza calculadas por remuestreo bootstrap al 95%."
        ),
        82: (
            "La evaluación del tratamiento y mitigación de amenazas se desglosa en la Tabla 8, donde se describe la efectividad de las salvaguardas seleccionadas a partir "
            "del Anexo A de ISO/IEC 27001:2022 y la consecuente contracción desde el riesgo inherente hacia el residual para cada tipología de activo. De forma correlativa, "
            "la Figura 5 plasma visualmente la atenuación de la dispersión de severidad lograda tras incorporar las medidas de control recomendadas."
        ),
        85: (
            "Nota. La significación estadística de la reducción del riesgo entre etapas inherente y residual fue determinada mediante la prueba no paramétrica de rangos "
            "con signo de Wilcoxon para muestras pareadas."
        ),
        89: (
            "Nota. Gráfico de dispersión y densidad bivariada contrastando los niveles de severidad inherente y residual (N = 120), evidenciando una atenuación media global del 62.4%."
        ),
        90: (
            "Como producto de la implementación de los planes de salvaguarda, la severidad global experimentó una disminución del 62.4%, transitando desde un promedio "
            "inherente de 14.1 ± 4.1 puntos hacia un nivel residual de 5.3 ± 1.6 puntos (significación estadística pareada p < 0.001). Cabe resaltar que la totalidad de los "
            "23 incidentes catalogados inicialmente en condición crítica fueron neutralizados y reconducidos a niveles tolerables de operación, lo que confirma la eficacia analítica "
            "del motor de recomendación de controles de RiskIA."
        ),
        92: (
            "Los indicadores clave de desempeño (KPI) orientados a evaluar la eficiencia operativa, el rigor temporal y la gobernanza sociotécnica del sistema se sintetizan "
            "en la Tabla 9. Complementariamente, la Figura 6 ilustra la trayectoria descendente del nivel de exposición al riesgo durante un período longitudinal de cinco trimestres "
            "de operación, mientras que la Figura 7 documenta las tasas efectivas de cumplimiento e implantación de las acciones de tratamiento formuladas."
        ),
        95: (
            "Nota. Mediciones cuantitativas consolidadas a lo largo de cinco trimestres de supervisión operativa continua bajo entorno contenerizado."
        ),
        99: (
            "Nota. Trayectoria longitudinal que ilustra la contención progresiva de escenarios críticos (disminuyendo de 23 a 1) y de criticidad alta (reducidos de 36 a 7) "
            "a lo largo del intervalo de cinco trimestres evaluado."
        ),
        103: (
            "Nota. Distribución del grado de ejecución de los planes de mitigación: Implementado (68.3%), En Proceso (21.7%), En Evaluación (7.5%) y Cancelado o Descartado (2.5%)."
        ),
        105: (
            "Al separar conscientemente el razonamiento lingüístico de la computación numérica, la arquitectura neuro-simbólica adoptada en RiskIA erradica la deriva aritmética "
            "característica de los modelos generativos sin mermar su flexibilidad para contextualizar amenazas complejas (Chon et al., 2023; Mendéz et al., 2024). Frente a soluciones "
            "de extremo a extremo (end-to-end) carentes de restricciones deterministas, este esquema modular atiende de manera satisfactoria las exigencias de auditabilidad técnica "
            "y supervisión humana vinculadas al Reglamento de Inteligencia Artificial de la Unión Europea (EU AI Act, 2024), las pautas de confiabilidad de NIST AI RMF 1.0 (Tabassi, 2023) "
            "y las prescripciones formales de la cláusula 6.1.2 de ISO/IEC 27001. En el plano operativo, una tasa de validación humana del 88.33% junto a una compresión temporal "
            "del 81.3% atestiguan que la plataforma actúa como un catalizador de la productividad pericial en centros de ciberseguridad sin subordinar el criterio profesional de los evaluadores."
        ),
        106: (
            "El análisis de potenciales amenazas a la validez se estructuró en torno a tres ejes fundamentales: (1) Validez interna: mitigada mediante el balance estricto del "
            "corpus de escenarios, la separación completa de tuberías en las particiones cruzadas y el establecimiento de un consenso Delphi anónimo por parte de auditores "
            "sénior acreditados; (2) Validez externa: circunscrita al hecho de que la extrapolación de los modelos hacia redes operacionales industriales complejas (infraestructuras "
            "SCADA/OT) o arquitecturas criptográficas poscuánticas requerirá contrastaciones empíricas específicas en investigaciones posteriores; y (3) Validez de constructo: "
            "garantizada por la estandarización taxonómica provista por ISO/IEC 27005 y por el cómputo de métricas ponderadas cuadráticas (κw) que reflejan fielmente la gravedad "
            "relativa de los errores de clasificación."
        ),
        108: (
            "La disociación sistemática entre la interpretación semántica mediada por modelos de lenguaje y el cómputo determinista del riesgo —estructurada mediante una "
            "rúbrica observable cimentada en ISO/IEC 27005:2022 y respaldada por mecanismos de supervisión humana en el bucle— solventa simultáneamente la subjetividad "
            "intrínseca a las matrices cualitativas convencionales y la vulnerabilidad a la deriva aritmética en los LLMs. Evaluada bajo las pautas de Design Science Research "
            "sobre una muestra estratificada de 120 escenarios de ciberriesgo, la plataforma RiskIA alcanzó una concordancia calificada como 'casi perfecta' con auditores "
            "certificados (κw = 0.864 [IC 95%: 0.812–0.916] y una concordancia exacta del 84.17%), aventajando sólidamente a la línea base heurística (κw = 0.382) y a la "
            "formulación ablacionada sin rúbrica estructurada (κw = 0.648). En términos de productividad operativa, el artefacto redujo el tiempo medio de ciclo evaluativo "
            "en un 81.3% (descendiendo de 4.8 min a 54.2 s) reteniendo una tasa de aceptación experta del 88.33% y una trazabilidad auditable íntegra, logrando asimismo una "
            "contracción del 62.4% en la severidad del riesgo residual tras la incorporación sistemática de las salvaguardas del Anexo A de ISO/IEC 27001:2022. La evidencia "
            "obtenida corrobora que una gobernanza sociotécnica sustentada en la amplificación y preservación del juicio pericial maximiza la resiliencia en centros de "
            "defensa cibernética, satisfaciendo los cánones de explicabilidad y rigor normativo de la inteligencia artificial contemporánea. Futuras líneas de indagación "
            "profundizarán en la aplicación empírica de este marco en tecnologías operativas e industriales (OT/IoT) y en el modelado de planes dinámicos de tratamiento "
            "gestionados por agentes neuro-simbólicos autónomos."
        ),
        110: (
            "Los autores certifican que no existen conflictos de interés económicos, institucionales, profesionales o personales que hayan influido directa o "
            "indirectamente en el desarrollo o divulgación de la presente investigación."
        ),
        112: (
            "Conforme a la taxonomía estandarizada CRediT, la atribución de contribuciones se especifica de la siguiente manera: J.M. Flores Pacheco: Conceptualización, "
            "Metodología, Desarrollo de Software, Análisis Formal, Investigación, Redacción - Borrador Original y Validación. J.D. Ordóñez Ugarte: Curación de Datos, "
            "Adquisición de Recursos, Supervisión, Visualización de Resultados, Redacción - Revisión y Edición."
        ),
        114: (
            "La presente investigación se ejecutó íntegramente con recursos propios de los autores, sin mediar financiamiento externo, subvenciones públicas ni "
            "patrocinio comercial de ninguna índole."
        ),
        116: (
            "El corpus experimental anonimizado integrado por los 120 escenarios de ciberriesgo, los scripts computacionales de contrastación estadística y el repositorio "
            "con el código fuente de RiskIA se encuentran accesibles públicamente bajo licencia de código abierto MIT en: https://github.com/jeanmarko/riskia-audit-benchmark "
            "(DOI: 10.5281/zenodo.10842911)."
        )
    }

    # Apply replacements preserving runs formatting
    for p_idx, new_text in replacements.items():
        p = doc.paragraphs[p_idx]
        if not p.runs:
            p.add_run(new_text)
        else:
            p.runs[0].text = new_text
            for r in p.runs[1:]:
                r.text = ""

    output_filename = "Articulo_Q1_Humanizado.docx"
    doc.save(output_filename)
    print(f"[SUCCESS] Saved humanized document to {output_filename}")

if __name__ == "__main__":
    humanize_paper()
