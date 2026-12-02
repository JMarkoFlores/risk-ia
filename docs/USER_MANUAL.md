# RiskIA — Manual de Usuario

Bienvenido al **Manual de Usuario de RiskIA**, la plataforma inteligente para la evaluación, tratamiento y monitoreo de riesgos de ciberseguridad.

---

## 1. Roles y Responsabilidades en el Sistema

La plataforma implementa un control de acceso basado en roles (**RBAC**):

1. **Administrador (`admin`):**
   - Configuración de parámetros globales, umbrales de criticidad y versiones de prompts.
   - Administración de usuarios y asignación de roles.
2. **Gestor de riesgos (`gestor`):**
   - Mantenimiento del catálogo de activos, amenazas y vulnerabilidades.
   - Registro de escenarios de riesgo y asignación de responsables.
3. **Analista de ciberseguridad (`analista`):**
   - Ejecución de la inferencia asistida por IA mediante LangFlow.
   - **Validación humana obligatoria:** Aprobación, modificación justificada o rechazo.
4. **Auditor (`auditor`):**
   - Consulta de la bitácora centralizada inmutable.
   - Exportación de evidencias y registros de auditoría a Excel.
5. **Responsable de tratamiento (`tratamiento`):**
   - Implementación de controles de seguridad (Anexo A ISO/IEC 27001).
   - Reporte de avances porcentuales y estimación del riesgo residual.
6. **Directivo o gerente / CISO (`directivo`):**
   - Supervisión de los 10 KPIs estratégicos en el Dashboard.
   - Descarga de informes ejecutivos en PDF y Word.

---

## 2. Flujo Metodológico Integral

El sistema opera según el ciclo de vida continuo:

```
[1. Registro del Riesgo]
          ↓
[2. Evaluación Asistida por IA (LangFlow/LangChain)]
          ↓
[3. Estimación y Justificación con Rúbrica Observable]
          ↓
[4. Validación Humana Formal (Firma Especialista)]
          ↓
[5. Persistencia y Actualización del Mapa de Calor 5×5]
          ↓
[6. Plan de Tratamiento (Evitar, Mitigar, Transferir, Aceptar)]
          ↓
[7. Valoración del Riesgo Residual Post-Control]
          ↓
[8. Auditoría Continua y Generación de Reportes a 600 DPI]
```

---

## 3. Guía Paso a Paso

### Paso 1: Registro de un Escenario de Riesgo
1. Diríjase al menú lateral y seleccione **Registro de Riesgos**.
2. Haga clic en **Registrar Nuevo Riesgo**.
3. Complete los campos requeridos:
   - **Código:** Identificador único (ej. `RSK-105`).
   - **Activo Afectado:** Seleccione el activo de la lista (ej. Base de Datos PostgreSQL con clasificación Confidencial).
   - **Amenaza Asociada:** Seleccione el vector de ataque (ej. Inyección SQL o Ransomware).
   - **Vulnerabilidad Asociada:** Seleccione la debilidad identificada (ej. Falta de MFA o CVE sin parchear).
   - **Escenario:** Redacte cómo se desencadenaría el evento.
   - **Consecuencias:** Describa el impacto esperado en confidencialidad, integridad o disponibilidad.
   - **Controles Existentes:** Liste las medidas vigentes.
4. Haga clic en **Guardar y Continuar a Evaluación**.

---

### Paso 2: Evaluación Inteligente con IA
1. En la vista de detalle del riesgo, haga clic en el botón azul **Evaluar con IA**.
2. El sistema enviará el contexto a la cadena de **LangChain / LangFlow**.
3. El modelo de lenguaje contrastará el escenario con la **Rúbrica Observable ISO/IEC 27005** y devolverá:
   - Estimación de probabilidad (1 a 5).
   - Estimación de impacto (1 a 5).
   - Grado de certeza (*Confidence Score*).
   - Bandera de incertidumbre y solicitud de revisión humana.
   - Factores considerados y justificación estructurada.
   - Tratamiento sugerido y controles recomendados.
4. **Cálculo Determinista:** El backend calculará determinísticamente:
   $$\text{Puntuación} = \text{Probabilidad} \times \text{Impacto}$$
   Asignando el nivel correspondiente: Bajo (1–4), Medio (5–9), Alto (10–16) o Crítico (17–25).
5. El estado del riesgo cambiará a **Evaluado por IA** (aún NO aprobado).

---

### Paso 3: Validación Humana Formal (Human-in-the-Loop)
1. Ingrese a la sección **Validación Humana** desde el menú lateral.
2. Identifique el riesgo en la lista de espera y haga clic en **Revisar y Validar**.
3. En el modal interactivo:
   - Revise la propuesta de la IA y consulte los criterios observables de la rúbrica.
   - **Aceptar IA:** Si coincide plenamente con la estimación.
   - **Modificar:** Si considera que los valores de probabilidad o impacto deben ajustarse.
     > **REGLA OBLIGATORIA:** Si modifica cualquier valor, el campo **Justificación Técnica** se vuelve estrictamente obligatorio para registrar el motivo del cambio en la bitácora.
   - **Rechazar:** Si el escenario es inválido o duplicado.
4. Haga clic en **Firmar Validación**. El riesgo pasará al estado **Validado por Humano** y actualizará el Mapa de Calor 5×5.

---

### Paso 4: Plan de Tratamiento y Riesgo Residual
1. Diríjase a **Tratamiento y Control**.
2. Seleccione un riesgo validado y cree su plan de tratamiento seleccionando una estrategia:
   - **Mitigar:** Implementación de controles técnicos y organizacionales.
   - **Evitar:** Descontinuar la actividad de riesgo.
   - **Transferir o compartir:** Pólizas de ciberseguro o servicios cloud gestionados.
   - **Aceptar:** Para riesgos bajos dentro del apetito corporativo.
3. Actualice el porcentaje de avance conforme se implementen las tareas.
4. Una vez aplicados los controles, haga clic en **Evaluar Residual** para registrar la probabilidad e impacto post-control y certificar la eficacia de mitigación.

---

### Paso 5: Consulta de Tablas Analíticas y Marco XAI
1. Diríjase a **Tablas Analíticas (XAI)**.
2. Navegue entre las 6 tablas analíticas obligatorias:
   - *Tabla 1:* Inventario y Clasificación.
   - *Tabla 2:* Evaluaciones generadas por IA.
   - *Tabla 3:* Comparación IA vs Humano.
   - *Tabla 4:* Planes de Tratamiento y Cumplimiento.
   - *Tabla 5:* Comparativa Inherente vs Residual.
   - *Tabla 6:* Indicadores de Desempeño y Gobernanza.
3. Debajo de cada tabla encontrará de forma diferenciada:
   - **Cuadro A (Explicabilidad):** Responde *¿Por qué el sistema generó este resultado?* (factores, reglas deterministas y limitaciones).
   - **Cuadro B (Interpretabilidad):** Responde *¿Qué significa el resultado en la gestión?* (significado de escalas, implicaciones y gobernanza).
4. Haga clic en **Exportar Tabla a Excel** para descargar los registros en formato `.xlsx`.

---

### Paso 6: Exportación de Reportes y Figuras a 600 DPI
1. Ingrese a **Reportes y Gráficos 600 DPI**.
2. Para reportes ejecutivos:
   - Descargue el **Informe Ejecutivo en PDF** con portada y conclusiones.
   - Descargue el **Informe Gerencial en Word (.docx)** para edición en comités.
3. Para publicación científica o tesis:
   - Seleccione la resolución deseada (**600 DPI**, 800 DPI o 1200 DPI).
   - Descargue cualquiera de las 6 figuras en formato **PNG de alta resolución** (con metadatos reales de resolución física incrustados), **SVG vectorial** o **PDF vectorial**.
