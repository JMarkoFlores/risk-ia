# RiskIA — Manual de Instalación y Despliegue con Docker Compose

Este documento describe el procedimiento paso a paso para desplegar la plataforma **RiskIA** utilizando exclusivamente **Docker y Docker Compose**, sin requerir la instalación local previa de Python, Node.js, PostgreSQL, LangFlow o n8n.

---

## 1. Requisitos Previos

- **Docker:** Versión 24.0 o superior (Docker Desktop en Windows/macOS o Docker Engine en Linux).
- **Docker Compose:** Versión v2 o docker-compose v1.29+.
- **Puertos de Red Disponibles:**
  - `80`: Reverse Proxy Nginx (Punto de entrada unificado).
  - `3000`: Frontend React (Directo).
  - `8000`: Backend FastAPI (Directo / Swagger).
  - `7860`: LangFlow (Pipelines visuales de IA).
  - `5678`: n8n (Automatización de flujos).
  - `5432`: PostgreSQL 16.
  - `6379`: Redis 7.

---

## 2. Configuración de Variables de Entorno

Antes de iniciar, verifique o cree el archivo `.env` en la raíz del proyecto a partir del archivo de ejemplo:

```bash
cp .env.example .env
```

Parámetros clave configurados en `.env`:
```ini
ENVIRONMENT=production
DEBUG=false
APP_NAME=RiskIA
SECRET_KEY=riskia_super_secure_secret_key_change_in_production_9823471092384712093847

# Base de datos
POSTGRES_USER=riskia_admin
POSTGRES_PASSWORD=riskia_secure_password_2026
POSTGRES_DB=riskia_db
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# LangFlow y n8n
LANGFLOW_BASE_URL=http://langflow:7860
N8N_BASE_URL=http://n8n:5678
N8N_WEBHOOK_URL=http://n8n:5678/webhook
N8N_WEBHOOK_SECRET=riskia_n8n_secret_token_123

# Motor IA
DEFAULT_AI_PROVIDER=mock
AI_MODEL_NAME=gpt-4o
```

---

## 3. Despliegue de los Servicios

Para compilar las imágenes e iniciar la totalidad de los contenedores en segundo plano:

```bash
docker compose up -d --build
```
*(o `docker-compose up -d --build` según la versión de Docker instalada).*

### Servicios desplegados:
1. `riskia-reverse-proxy`: Nginx enrutando el tráfico general en el puerto `80`.
2. `riskia-frontend`: SPA en React con Tailwind CSS y Recharts en el puerto `3000`.
3. `riskia-backend`: API REST en FastAPI en el puerto `8000`.
4. `riskia-postgres`: Base de datos PostgreSQL 16 con migraciones e inicialización automática.
5. `riskia-redis`: Cola y caché Redis 7.
6. `riskia-worker`: Tareas asíncronas de monitoreo y verificación de tratamientos vencidos.
7. `riskia-langflow`: Pipelines visuales de IA en el puerto `7860`.
8. `riskia-n8n`: Automatización de alertas y notificaciones en el puerto `5678`.

---

## 4. Verificación del Estado de Salud (Healthchecks)

Verifique que todos los contenedores se encuentren en estado `healthy` o `running`:

```bash
docker compose ps
```

Compruebe la respuesta del endpoint de salud:
```bash
curl http://localhost/api/health
```
Respuesta esperada:
```json
{
  "status": "healthy",
  "app": "RiskIA",
  "version": "1.0.0",
  "environment": "production"
}
```

---

## 5. Credenciales de Demostración

La base de datos se inicializa automáticamente con usuarios representativos de los 6 roles requeridos, con contraseñas seguras generadas mediante **Argon2id**:

| Rol | Usuario | Contraseña | Perfil y Función |
| :--- | :--- | :--- | :--- |
| **Administrador** | `admin` | `AdminRiskIA2026!` | Administración total, configuración de umbrales y roles |
| **Gestor de riesgos** | `gestor` | `GestorRiskIA2026!` | Creación de riesgos, diseño de tratamientos y experimentos |
| **Analista de ciberseguridad** | `analista` | `AnalistaRiskIA2026!` | Evaluación con IA y validación humana formal |
| **Auditor** | `auditor` | `AuditorRiskIA2026!` | Inspección de bitácora inmutable y exportación de evidencias |
| **Responsable de tratamiento**| `tratamiento` | `TratamientoRiskIA2026!`| Ejecución de controles y reporte de avance porcentual |
| **Directivo o gerente (CISO)** | `directivo` | `DirectivoRiskIA2026!` | Supervisión de KPIs ejecutivos y descarga de informes |

---

## 6. Acceso a las Interfaces de la Plataforma

- **Aplicación Web Principal (Frontend SPA):** [http://localhost](http://localhost) (o [http://localhost:3000](http://localhost:3000))
- **Documentación Swagger / OpenAPI:** [http://localhost/docs](http://localhost/docs) (o [http://localhost:8000/docs](http://localhost:8000/docs))
- **Documentación ReDoc:** [http://localhost/redoc](http://localhost/redoc)
- **Diseñador Visual LangFlow:** [http://localhost:7860](http://localhost:7860)
- **Automatizaciones n8n:** [http://localhost:5678](http://localhost:5678)

---

## 7. Detención de la Plataforma

Para detener todos los contenedores preservando los datos almacenados en los volúmenes de PostgreSQL, Redis, LangFlow y n8n:

```bash
docker compose down
```

Para detener eliminando también los volúmenes persistentes (reinicio en blanco):
```bash
docker compose down -v
```
