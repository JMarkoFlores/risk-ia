# RiskIA — Documentación de APIs REST

La plataforma expone una API REST moderna, documentada de forma interactiva con **OpenAPI / Swagger UI** en `/docs` y **ReDoc** en `/redoc`.

Todos los endpoints protegidos requieren el encabezado:
```http
Authorization: Bearer <JWT_ACCESS_TOKEN>
```

---

## 1. Módulo de Autenticación y Sesiones (`/api/auth`)

### `POST /api/auth/login`
Autentica un usuario mediante verificación segura **Argon2id** y genera una sesión activa auditable con token JWT.
- **Request Body:**
  ```json
  {
    "username": "admin",
    "password": "AdminRiskIA2026!"
  }
  ```
- **Response 200 OK:**
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer",
    "expires_in": 28800,
    "user": {
      "id": "uuid",
      "username": "admin",
      "email": "admin@riskia.local",
      "full_name": "Administrador del Sistema",
      "roles": [{ "name": "Administrador" }]
    }
  }
  ```

### `POST /api/auth/logout`
Revoca la sesión activa y registra el evento en la bitácora de auditoría.

### `GET /api/auth/me`
Retorna el perfil y roles del usuario actualmente autenticado.

### `POST /api/auth/heartbeat`
Registra el pulso de la sesión y la transición entre módulos del frontend.
- **Request Body:** `{ "module": "Riesgos" }`

---

## 2. Módulo de Gestión de Activos (`/api/assets`)

### `GET /api/assets`
Retorna la lista de activos de información con filtros opcionales por categoría, área y búsqueda.

### `POST /api/assets`
Registra un nuevo activo con valoración de la tríada de seguridad CID (1 a 5).
- **Request Body:**
  ```json
  {
    "code": "AST-01",
    "name": "Base de Datos Transaccional",
    "category": "Información",
    "owner": "Carlos Mendoza",
    "department": "Tecnología",
    "location": "AWS us-east-1",
    "classification": "Confidencial",
    "confidentiality": 5,
    "integrity": 5,
    "availability": 5
  }
  ```

---

## 3. Módulo de Catálogos (`/api/catalogs`)

- `GET /api/catalogs/threats`: Catálogo de amenazas y vectores.
- `GET /api/catalogs/vulnerabilities`: Catálogo de vulnerabilidades y severidades.
- `GET /api/catalogs/controls`: Catálogo de controles Anexo A de ISO/IEC 27001.
- `GET /api/catalogs/sources`: Fuentes de identificación de riesgos.

---

## 4. Módulo de Registro de Riesgos (`/api/risks`)

### `GET /api/risks`
Lista los riesgos registrados con su puntuación determinista calculada, nivel de criticidad y estado.
- **Query Params:** `department`, `status`, `search`, `skip`, `limit`.

### `POST /api/risks`
Crea un nuevo escenario de riesgo.
- **Request Body:**
  ```json
  {
    "code": "RSK-001",
    "name": "Secuestro de Base de Datos por Ransomware",
    "description": "Explotación de credenciales para cifrado masivo",
    "asset_id": "uuid-asset",
    "threat_id": "uuid-threat",
    "vulnerability_id": "uuid-vuln",
    "scenario": "Cadena de eventos detallada...",
    "consequences": "Pérdida de disponibilidad y multas...",
    "existing_controls": "Antivirus básico sin copias offline",
    "department": "Tecnología"
  }
  ```

### `POST /api/risks/{id}/evidences`
Carga archivos de evidencia documental o reportes técnicos (Pentests, configuraciones).

---

## 5. Módulo de Evaluación IA y Validación Humana (`/api/assessments`)

### `POST /api/assessments/evaluate-ai/{risk_id}`
Ejecuta el pipeline de evaluación en LangFlow / LangChain.
- Produce estimación de probabilidad (1–5) e impacto (1–5).
- Calcula determinísticamente la puntuación en el backend: $Puntuación = P \times I$.
- Asigna nivel según umbrales (Bajo, Medio, Alto, Crítico).
- Marca obligatoriamente `needs_human_review: true`.

### `POST /api/assessments/validate/{assessment_id}`
Firma formal y validación por un especialista humano.
- **Request Body:**
  ```json
  {
    "decision": "Modificada",
    "validated_probability": 3,
    "validated_impact": 4,
    "modification_reason": "Se ajusta impacto debido a nueva regulación de cumplimiento.",
    "duration_seconds": 45
  }
  ```

---

## 6. Módulo de Tratamiento y Riesgo Residual (`/api/treatments`)

### `POST /api/treatments`
Registra un plan de tratamiento (Estrategias: Evitar, Mitigar, Transferir o compartir, Aceptar).

### `POST /api/treatments/{id}/residual-risk`
Registra la valoración del riesgo residual post-implementación de controles.
- **Request Body:**
  ```json
  {
    "residual_probability": 1,
    "residual_impact": 2,
    "residual_justification": "Controles de cifrado y MFA disminuyen la exposición a nivel mínimo."
  }
  ```

---

## 7. Módulo de Analítica y Tablas (`/api/analytics`)

- `GET /api/analytics/kpis`: 10 indicadores estratégicos calculados desde PostgreSQL.
- `GET /api/analytics/figures/1-heatmap`: Matriz 5×5 de calor.
- `GET /api/analytics/figures/2-criticality`: Distribución por criticidad.
- `GET /api/analytics/figures/3-ai-vs-human`: Comparación IA vs Humano.
- `GET /api/analytics/figures/4-inherent-vs-residual`: Variación inherente vs residual.
- `GET /api/analytics/figures/5-evolution`: Evolución temporal de niveles.
- `GET /api/analytics/figures/6-compliance`: Cumplimiento de tratamientos.
- `GET /api/analytics/tables/{1..6}`: Datos completos de las 6 tablas con Cuadros XAI (Explicabilidad e Interpretabilidad).

---

## 8. Módulo de Reportes y Exportación Científica (`/api/reports`)

- `GET /api/reports/pdf`: Descarga informe ejecutivo PDF con portada y tablas.
- `GET /api/reports/word`: Descarga informe editable en Word (.docx).
- `GET /api/reports/excel/{1..6}`: Descarga cualquiera de las 6 tablas analíticas en formato Excel estilizado.
- `GET /api/reports/charts/{1..6}?format=png&dpi=600`: Descarga cualquiera de las 6 figuras a **600 DPI reales** con metadatos físicos de resolución.

---

## 9. Módulo de Investigación Científica (`/api/experiments`)

- `GET /api/experiments`: Lista experimentos científicos registrados.
- `POST /api/experiments/benchmark`: Ejecuta benchmark experimental sobre dataset sintético, calculando Kappa ponderado cuadrático, MAE y concordancia.
- `GET /api/experiments/{id}/export-csv`: Exporta casos individuales a CSV para análisis estadístico en R o SPSS.
