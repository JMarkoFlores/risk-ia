# RiskIA — Plataforma Inteligente para la Evaluación, Tratamiento y Monitoreo de Riesgos de Ciberseguridad

[![Docker Compose](https://img.shields.io/badge/Docker_Compose-v2-blue?logo=docker)](docker-compose.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-1.0.0-009688?logo=fastapi)](backend/)
[![React](https://img.shields.io/badge/React-18_TypeScript-61DAFB?logo=react)](frontend/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16_Alpine-336791?logo=postgresql)](scripts/init_db.sql)
[![ISO 27005](https://img.shields.io/badge/Compliance-ISO%2FIEC_27005_%7C_NIST_RMF-059669)](docs/ARCHITECTURE.md)
[![XAI Framework](https://img.shields.io/badge/XAI-Explainability_%26_Interpretability-7c3aed)](docs/ARCHITECTURE.md)
[![Scientific Charts](https://img.shields.io/badge/Resolution-%E2%89%A5600_DPI_Scientific-ea580c)](docs/EXPERIMENTAL_REPRODUCTION_GUIDE.md)

---

## 1. Presentación y Contexto

**RiskIA** es una solución de grado empresarial y académico desarrollada para el **Caso 19: Registro de riesgos asistido por inteligencia artificial**. 

La plataforma aborda la subjetividad y falta de consistencia en los procesos tradicionales de gestión de riesgos mediante el uso de modelos de lenguaje (LLM), orquestados a través de **LangFlow** y **LangChain**, evaluando los escenarios frente a una **Rúbrica Observable estandarizada (ISO/IEC 27005)** y garantizando en todo momento la **validación humana formal (Human-in-the-Loop)** y el **cálculo determinista de puntuaciones en el backend**.

---

## 2. Arquitectura Tecnológica

| Capa | Tecnologías Implementadas |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, TanStack Query, React Router v6, Axios. |
| **Backend** | Python 3.11, FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic, Argon2id (`argon2-cffi`), JWT (`python-jose`). |
| **Base de Datos** | PostgreSQL 16 Alpine con esquemas normalizados, llaves foráneas, índices y migraciones versionadas. |
| **IA / LLM** | LangFlow 1.0 (pipelines visuales), LangChain Core (estructuración Pydantic, prompts blindados), Adaptador configurable (OpenAI / Groq / Ollama / Heurístico Local). |
| **Automatización** | n8n (6 workflows automatizados en JSON con webhooks autenticados mediante token secreto). |
| **Cache y Tareas** | Redis 7 Alpine y Worker asíncrono en Python para monitoreo y alertas periódicas. |
| **Proxy Inverso** | Nginx 1.25 Alpine como punto de entrada unificado en el puerto `80`. |
| **Generación Científica** | Matplotlib (Modo `Agg` para gráficos de publicación a $\ge 600$ DPI reales con metadatos físicos), ReportLab (PDF), python-docx (Word) y openpyxl (Excel). |

---

## 3. Despliegue Rápido con Docker Compose

> **REQUISITO CUMPLIDO:** La totalidad de los servicios se ejecutan de manera contenerizada e interconectada en redes internas de Docker. No se requiere instalar localmente Python, Node.js, PostgreSQL, LangFlow o n8n.

### 3.1. Iniciar la plataforma
```bash
docker compose up -d --build
```

### 3.2. Detener la plataforma
```bash
docker compose down
```

---

## 4. Credenciales de Demostración (Entorno de Pruebas)

Todas las contraseñas se encuentran cifradas mediante **Argon2id**:

| Rol del Sistema | Usuario | Contraseña | Alcance de Permisos |
| :--- | :--- | :--- | :--- |
| **Administrador** | `admin` | `AdminRiskIA2026!` | Control total, configuración de umbrales y roles |
| **Gestor de riesgos** | `gestor` | `GestorRiskIA2026!` | Registro de riesgos, asignación de responsables y tratamientos |
| **Analista de ciberseguridad** | `analista` | `AnalistaRiskIA2026!` | Inferencia asistida por IA y firma de validación humana |
| **Auditor** | `auditor` | `AuditorRiskIA2026!` | Consulta y exportación de bitácora de auditoría inmutable |
| **Responsable de tratamiento** | `tratamiento` | `TratamientoRiskIA2026!` | Ejecución de controles y reporte de avance de mitigación |
| **Directivo o gerente (CISO)** | `directivo` | `DirectivoRiskIA2026!` | Visualización de KPIs ejecutivos y descarga de reportes |

---

## 5. Puntos de Acceso

- **Aplicación Web:** [http://localhost](http://localhost) (o [http://localhost:3000](http://localhost:3000))
- **Documentación Swagger / OpenAPI:** [http://localhost/docs](http://localhost/docs)
- **Documentación ReDoc:** [http://localhost/redoc](http://localhost/redoc)
- **LangFlow UI:** [http://localhost:7860](http://localhost:7860)
- **n8n Automation:** [http://localhost:5678](http://localhost:5678)

---

## 6. Módulos Funcionales Implementados (16 Módulos)

1. **Módulo 1: Autenticación, Usuarios y RBAC:** Argon2id, JWT, sesiones activas, expiración, heartbeat y 6 roles configurados.
2. **Módulo 2: Activos de Información:** Inventario con valoración de la tríada CID (1 a 5) y clasificación de datos.
3. **Módulo 3: Catálogos de Ciberseguridad:** Amenazas, vulnerabilidades, controles Anexo A ISO/IEC 27001 y fuentes.
4. **Módulo 4: Registro de Riesgos:** Identificación, escenarios operativos, consecuencias, controles existentes y evidencias.
5. **Módulo 5: Evaluación Asistida por IA:** Inferencia con LangFlow/LangChain, rúbrica observable y cálculo determinista en backend.
6. **Módulo 6: Validación Humana (Human-in-the-Loop):** Flujo obligatorio para Aceptar, Modificar (con justificación técnica) o Rechazar.
7. **Módulo 7: Tratamiento de Riesgos:** Estrategias (Evitar, Mitigar, Transferir, Aceptar) y valoración del riesgo residual ($P_{res} \times I_{res}$).
8. **Módulo 8: Monitoreo y Seguimiento:** Alertas de vencimiento, hitos de progreso y trazabilidad histórica.
9. **Módulo 9: Dashboard Operacional y Gerencial:** 10 indicadores estratégicos calculados desde PostgreSQL.
10. **Módulo 10: Visualizaciones Científicas (6 Figuras):** Interactivas en web y exportables en PNG a $\ge 600$ DPI, SVG y PDF.
11. **Módulo 11: Tablas Analíticas (6 Tablas):** Paginadas, con búsqueda, filtros y exportación completa a Excel.
12. **Módulo 12: Explicabilidad e Interpretabilidad (XAI):** Cuadros independientes A y B en cada tabla analítica.
13. **Módulo 13: Reportes Gerenciales y Operacionales:** Generador de PDF con portada (ReportLab), Word (.docx) y Excel (.xlsx).
14. **Módulo 14: Bitácora de Auditoría Centralizada:** Registro persistente de eventos con IPs, sesiones y exportación a Excel.
15. **Módulo 15: Automatización con n8n:** 6 flujos de notificación y alertas en archivos JSON importables.
16. **Módulo 16: Configuración del Sistema:** Administración de umbrales de criticidad, rúbricas y versiones de prompts.

---

## 7. Módulo de Investigación Científica (Sección 6)

Orientado a la publicación en revistas académicas y evaluación experimental reproducible:
- **Métricas Cuantitativas Implementadas:**
  - Coeficiente **Kappa Ponderado Cuadrático de Cohen ($\kappa_w$)** para escalas ordinales discretas.
  - **Error Absoluto Medio (MAE)** para probabilidad, impacto y puntuación.
  - **Tasa de Concordancia Exacta ($C$)** y tasa de aceptación humana.
  - Latencia media de inferencia en milisegundos.
- **Reproducibilidad:** Semilla pseudo-aleatoria fijada (`np.random.seed(42)`).
- **Integridad:** Etiquetado explícito de datasets sintéticos (`is_synthetic_dataset = True`).
- **Exportación:** Descarga de resultados caso por caso en CSV para análisis en R o SPSS.

---

## 8. Documentación Detallada de Entregables

- [Arquitectura de Software](docs/ARCHITECTURE.md)
- [Documentación de APIs REST](docs/API_DOCUMENTATION.md)
- [Manual de Despliegue con Docker](docs/DEPLOYMENT_GUIDE.md)
- [Manual de Usuario](docs/USER_MANUAL.md)
- [Guía de Reproducción de Experimentos Científicos](docs/EXPERIMENTAL_REPRODUCTION_GUIDE.md)
- [Pipeline de LangFlow](langflow/flows/cybersecurity_risk_assessment_flow.json)
- [Flujos de Automatización n8n](n8n/workflows/)
