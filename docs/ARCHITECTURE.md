# RiskIA — Documento de Arquitectura de Software

## 1. Visión General del Sistema

**RiskIA** es una plataforma inteligente para la evaluación, tratamiento y monitoreo de riesgos de ciberseguridad, diseñada conforme a los estándares internacionales **ISO/IEC 27001**, **ISO/IEC 27005**, **ISO 31000** y el **NIST Risk Management Framework (RMF)**.

El sistema resuelve la subjetividad en la estimación de probabilidad e impacto mediante el uso de modelos de lenguaje (LLM), orquestados con **LangFlow** y **LangChain**, aplicando una **rúbrica observable estandarizada** y garantizando en todo momento la **gobernanza humana (Human-in-the-Loop)** y el cálculo **determinista** de puntuaciones en el backend.

---

## 2. Diagrama de Arquitectura Global

```mermaid
flowchart TD
    Client["Navegador Web / Analistas de Ciberseguridad"]
    Nginx["Reverse Proxy (Nginx :80)"]
    
    subgraph FrontendApp["Frontend Container (:3000)"]
        SPA["React 18 + TypeScript + Vite + Tailwind CSS"]
        Recharts["Recharts + TanStack Query"]
    end
    
    subgraph BackendApp["Backend Container (:8000)"]
        FastAPI["FastAPI REST API"]
        AuthRBAC["Seguridad Argon2id + JWT + RBAC"]
        DeterministicEngine["Motor Determinista (P × I)"]
        AuditService["Bitácora Inmutable de Auditoría"]
        ScientificExport["Exportador Científico Matplotlib (≥600 DPI)"]
        ReportEngine["ReportLab (PDF) + python-docx + openpyxl"]
    end
    
    subgraph AIOrchestration["AI Subsystem"]
        LangFlow["LangFlow Container (:7860)"]
        LangChainCore["LangChain Core & Structured Pydantic Parser"]
        LLMProvider["Proveedor LLM (OpenAI / Ollama / Heurística Local)"]
    end
    
    subgraph AutomationSubsystem["Automation Subsystem"]
        n8n["n8n Automation Container (:5678)"]
        Webhooks["Webhooks Autenticados (X-RiskIA-Secret)"]
    end
    
    subgraph DataStorage["Persistencia y Mensajería"]
        Postgres[("PostgreSQL 16 (riskia_db)")]
        Redis[("Redis 7 Cache / Broker")]
        Worker["Background Monitoring Worker"]
    end

    Client --> Nginx
    Nginx --> SPA
    Nginx --> FastAPI
    Nginx --> LangFlow
    Nginx --> n8n

    SPA --> FastAPI
    FastAPI --> DeterministicEngine
    FastAPI --> AuthRBAC
    FastAPI --> AuditService
    FastAPI --> Postgres
    FastAPI --> Redis
    FastAPI --> LangFlow
    FastAPI --> LangChainCore
    LangChainCore --> LLMProvider
    FastAPI --> Webhooks --> n8n
    Worker --> Postgres
    Worker --> Redis
    Worker --> n8n
```

---

## 3. Componentes y Tecnologías

### 3.1. Frontend
- **Framework:** React 18 con TypeScript y Vite.
- **Estilos:** Tailwind CSS con tema oscuro de ciberseguridad empresarial.
- **Gráficos interactivos:** Recharts para visualización en tiempo real.
- **Gestión de estado remoto:** TanStack Query (React Query) v5.
- **Navegación:** React Router v6.
- **Formularios y validación:** React Hook Form y Zod.
- **Cliente HTTP:** Axios con interceptores JWT y heartbeat de sesiones.

### 3.2. Backend
- **Framework:** Python 3.11 con FastAPI.
- **ORM & BD:** SQLAlchemy 2.0 y PostgreSQL 16.
- **Migraciones:** Alembic versionado.
- **Validación de esquemas:** Pydantic v2.
- **Seguridad:** Argon2id (`argon2-cffi`) para hash de contraseñas y JWT (`python-jose`).
- **Control de Acceso:** RBAC con verificación granular de permisos en endpoints.
- **Exportación científica:** Matplotlib (configurado en modo `Agg` para exportar a $\ge 600$ DPI reales con metadatos físicos).
- **Motores de reportes:** ReportLab (PDF), python-docx (Word .docx) y openpyxl (Excel .xlsx).

### 3.3. Inteligencia Artificial y Pipelines
- **LangChain:** Definición de cadenas de inferencia, esquemas estructurados Pydantic y sanitización de entradas contra *prompt injection*.
- **LangFlow:** Diseñador y orquestador visual de pipelines de inferencia.
- **Rúbrica Observable:** Rúbrica ISO/IEC 27005 (escalas de 1 a 5 para probabilidad e impacto).
- **Cálculo Determinista:** La puntuación $R = P \times I$ se computa obligatoriamente en el backend, asignando los umbrales configurados:
  - Bajo: 1–4
  - Medio: 5–9
  - Alto: 10–16
  - Crítico: 17–25

### 3.4. Automatización con n8n
- Workflows exportables en JSON listos para importar.
- Webhooks protegidos por token secreto (`X-RiskIA-Secret`).
- 6 flujos de automatización:
  1. Notificación de asignación de responsables.
  2. Alerta inmediata ante detección de riesgos críticos.
  3. Recordatorios automáticos de tratamientos próximos a vencer.
  4. Alerta de auditoría ante tratamientos vencidos.
  5. Notificación de tareas de validación humana pendientes.
  6. Resúmenes periódicos ejecutivos hacia comités y CISO.

---

## 4. Marco de Inteligencia Artificial Explicable (XAI)

La plataforma separa rigurosamente los conceptos de **Explicabilidad** e **Interpretabilidad**:

```mermaid
graph LR
    subgraph XAI_Framework["Marco XAI de RiskIA"]
        direction TB
        subgraph BoxA["Cuadro A: Explicabilidad"]
            QA["¿Por qué el sistema generó este resultado?"]
            FA["Factores determinantes analizados"]
            RA["Reglas deterministas aplicadas"]
            EV["Evidencias consideradas"]
            LIM["Limitaciones e incertidumbre declarada"]
        end
        subgraph BoxB["Cuadro B: Interpretabilidad"]
            QB["¿Qué significa el resultado en la gestión?"]
            DEF["Definición de escalas y niveles"]
            IMP["Implicaciones para la toma de decisiones"]
            AUD["Trazabilidad para comités y auditores"]
        end
    end
```

---

## 5. Modelo Relacional de Base de Datos

El diseño relacional normalizado en PostgreSQL abarca:
- `users`, `roles`, `permissions`, `user_roles`, `role_permissions`, `sessions`
- `assets`, `threat_categories`, `threats`, `vulnerability_categories`, `vulnerabilities`, `existing_controls`, `identification_sources`
- `risks`, `risk_evidences`
- `risk_assessments`, `ai_assessments`, `human_validations`, `risk_rubrics`
- `risk_treatments`, `treatment_actions`, `treatment_progress`, `risk_reviews`
- `audit_logs`, `report_history`, `criticality_thresholds`, `prompt_versions`, `ai_model_configs`
- `experiments`, `experiment_results`
