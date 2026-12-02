"""Comprehensive Database Seeder for RiskIA Platform."""
import os
import sys
from datetime import datetime, timedelta, timezone

# Ensure path is configured
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import Base, engine, SessionLocal
from app.security import hash_password
from app.models.user import User, Role, Permission, RolePermission
from app.models.asset import Asset
from app.models.threat_vuln import (
    ThreatCategory, Threat, VulnerabilityCategory, Vulnerability,
    ExistingControl, IdentificationSource
)
from app.models.assessment import RiskRubric, RiskAssessment, AIAssessment, HumanValidation
from app.models.risk import Risk
from app.models.treatment import RiskTreatment, TreatmentAction, TreatmentProgress
from app.models.configuration import CriticalityThreshold, PromptVersion, AIModelConfig
from app.models.experiment import Experiment, ExperimentResult
from app.services.experiment_service import calculate_scientific_metrics


def seed():
    """Execute complete initial database setup and realistic seed data injection."""
    print("Iniciando creación de tablas y siembra de datos...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # 1. PERMISSIONS
        permissions_data = [
            ("users.view", "Ver usuarios", "Usuarios", "Ver el listado de usuarios del sistema"),
            ("users.manage", "Gestionar usuarios", "Usuarios", "Crear, editar y desactivar usuarios"),
            ("roles.manage", "Gestionar roles", "Usuarios", "Asignar roles y permisos"),
            ("assets.view", "Ver activos", "Activos", "Consultar el inventario de activos"),
            ("assets.manage", "Gestionar activos", "Activos", "Crear y actualizar activos de información"),
            ("risks.view", "Ver riesgos", "Riesgos", "Consultar riesgos y mapas de calor"),
            ("risks.create", "Registrar riesgos", "Riesgos", "Crear nuevos escenarios de riesgo"),
            ("risks.edit", "Editar riesgos", "Riesgos", "Modificar datos y controles de riesgos"),
            ("ai.evaluate", "Ejecutar evaluación IA", "IA", "Disparar pipelines de inferencia asistida"),
            ("validations.approve", "Validar evaluaciones", "Validación", "Aprobar, modificar o rechazar propuestas IA"),
            ("treatments.manage", "Gestionar tratamientos", "Tratamientos", "Diseñar y monitorear planes de tratamiento"),
            ("reports.export", "Exportar reportes", "Reportes", "Descargar informes en PDF, Word y Excel"),
            ("audit.view", "Consultar bitácora", "Auditoría", "Revisar eventos del log de auditoría"),
            ("experiments.manage", "Gestionar experimentos", "Investigación", "Ejecutar benchmarks experimentales")
        ]
        perms_map = {}
        for code, name, mod, desc in permissions_data:
            perm = db.query(Permission).filter(Permission.code == code).first()
            if not perm:
                perm = Permission(code=code, name=name, module=mod, description=desc)
                db.add(perm)
                db.flush()
            perms_map[code] = perm

        # 2. ROLES
        roles_config = {
            "Administrador": list(perms_map.keys()),
            "Gestor de riesgos": ["assets.view", "assets.manage", "risks.view", "risks.create", "risks.edit", "ai.evaluate", "validations.approve", "treatments.manage", "reports.export", "experiments.manage"],
            "Analista de ciberseguridad": ["assets.view", "risks.view", "risks.create", "risks.edit", "ai.evaluate", "validations.approve", "treatments.manage", "reports.export"],
            "Auditor": ["assets.view", "risks.view", "reports.export", "audit.view"],
            "Responsable de tratamiento": ["risks.view", "treatments.manage"],
            "Directivo o gerente": ["risks.view", "reports.export"]
        }
        roles_map = {}
        for role_name, p_codes in roles_config.items():
            role = db.query(Role).filter(Role.name == role_name).first()
            if not role:
                role = Role(name=role_name, description=f"Rol de {role_name}", is_system=True)
                db.add(role)
                db.flush()
            role.permissions = [perms_map[c] for c in p_codes if c in perms_map]
            roles_map[role_name] = role

        # 3. USERS (Argon2id hashed passwords)
        users_seed = [
            ("admin", "admin@riskia.local", "Administrador del Sistema", "AdminRiskIA2026!", "Tecnología", "Administrador General", ["Administrador"], True),
            ("gestor", "gestor@riskia.local", "Carlos Mendoza", "GestorRiskIA2026!", "Seguridad de la Información", "Jefe de Riesgos", ["Gestor de riesgos"], False),
            ("analista", "analista@riskia.local", "Lucía Fernández", "AnalistaRiskIA2026!", "SOC / Ciberseguridad", "Analista Senior", ["Analista de ciberseguridad"], False),
            ("auditor", "auditor@riskia.local", "Martín Alarcón", "AuditorRiskIA2026!", "Auditoría Interna", "Auditor Líder ISO 27001", ["Auditor"], False),
            ("tratamiento", "tratamiento@riskia.local", "Diana Romero", "TratamientoRiskIA2026!", "Infraestructura Cloud", "Líder de Remediación", ["Responsable de tratamiento"], False),
            ("directivo", "directivo@riskia.local", "Roberto Silva", "DirectivoRiskIA2026!", "Dirección Ejecutiva", "CISO", ["Directivo o gerente"], False)
        ]
        users_map = {}
        for uname, email, fname, pwd, dept, pos, rnames, is_super in users_seed:
            u = db.query(User).filter(User.username == uname).first()
            if not u:
                u = User(
                    username=uname,
                    email=email,
                    full_name=fname,
                    hashed_password=hash_password(pwd),
                    department=dept,
                    position=pos,
                    is_superuser=is_super
                )
                db.add(u)
                db.flush()
            u.roles = [roles_map[r] for r in rnames if r in roles_map]
            users_map[uname] = u

        # 4. CRITICALITY THRESHOLDS
        thresholds_seed = [
            ("Bajo", 1, 4, "#10b981", "Riesgo admisible dentro del apetito corporativo."),
            ("Medio", 5, 9, "#f59e0b", "Riesgo moderado a supervisar en comités periódicos."),
            ("Alto", 10, 16, "#f97316", "Riesgo considerable que requiere controles mitigantes en corto plazo."),
            ("Crítico", 17, 25, "#ef4444", "Riesgo inaceptable que exige tratamiento urgente y reporte a la junta.")
        ]
        for name, min_s, max_s, color, desc in thresholds_seed:
            if not db.query(CriticalityThreshold).filter(CriticalityThreshold.level_name == name).first():
                db.add(CriticalityThreshold(level_name=name, min_score=min_s, max_score=max_s, color_hex=color, description=desc))

        # 5. RUBRIC (Observable ISO/IEC 27005)
        if not db.query(RiskRubric).filter(RiskRubric.version == "v1.0-ISO27005").first():
            rubric_criteria = {
                "probability": {
                    "1": "Muy Improbable: Sin antecedentes conocidos; requiere habilidades extraordinarias y múltiples controles vigentes.",
                    "2": "Poco Probable: Podría ocurrir una vez cada varios años; requiere vulnerabilidad difícil de explotar.",
                    "3": "Posible: Ha ocurrido en organizaciones similares; la vulnerabilidad es conocida pero requiere acceso previo.",
                    "4": "Probable: Existen intentos constantes o vulnerabilidades públicas sin parchar completamente.",
                    "5": "Casi Seguro: Amenaza activa en curso, vulnerabilidad crítica expuesta a Internet sin controles eficaces."
                },
                "impact": {
                    "1": "Insignificante: Sin afectación a operaciones, pérdidas financieras despreciables (<0.1%), sin fuga de datos sensibles.",
                    "2": "Menor: Interrupción breve de servicios secundarios (<2h), afectación reputacional limitada localmente.",
                    "3": "Moderado: Interrupción parcial de servicios críticos (<8h), exposición de datos internos, sanciones menores.",
                    "4": "Mayor: Interrupción prolongada (>24h), fuga de datos confidenciales o PII, multas regulatorias significativas.",
                    "5": "Catastrófico: Parálisis total de la organización (>72h), daño reputacional irreparable, revocación de licencias o multas masivas."
                }
            }
            db.add(RiskRubric(
                version="v1.0-ISO27005",
                name="Rúbrica Estándar de Evaluación ISO/IEC 27005:2022",
                description="Rúbrica con criterios observables para estimación de probabilidad e impacto (escala 1 a 5).",
                criteria_json=rubric_criteria,
                is_active=True
            ))

        # 6. PROMPT VERSION
        if not db.query(PromptVersion).filter(PromptVersion.version == "v1.0-ISO27005").first():
            db.add(PromptVersion(
                version="v1.0-ISO27005",
                name="Prompt Estándar de Evaluación de Ciberseguridad",
                system_prompt="Eres un experto asesor de ciberseguridad especializado en ISO/IEC 27005 y NIST RMF. Evalúa con rigor y devuelve exclusivamente JSON estructurado.",
                user_prompt_template="Analiza el activo '{asset}', vulnerabilidad '{vuln}' y amenaza '{threat}'. Escenario: {scenario}.",
                description="Plantilla de inferencia blindada contra inyecciones de prompt.",
                is_active=True
            ))

        # 7. AI CONFIG
        if not db.query(AIModelConfig).filter(AIModelConfig.model_name == "gpt-4o").first():
            db.add(AIModelConfig(
                provider="mock",
                model_name="gpt-4o",
                temperature=0,
                max_tokens=1500,
                is_default=True,
                parameters_json={"timeout_sec": 30, "top_p": 1.0}
            ))

        # 8. THREAT & VULN CATALOGS
        th_cat = db.query(ThreatCategory).filter(ThreatCategory.code == "THC-TECH").first()
        if not th_cat:
            th_cat = ThreatCategory(code="THC-TECH", name="Amenazas Tecnológicas", description="Fallas y ataques digitales dirigidos a software e infraestructura")
            db.add(th_cat)
            db.flush()

        threats_data = [
            ("TH-01", "Ransomware dirigido", "Infección y cifrado no autorizado de bases de datos y servidores", th_cat.id, "Humana externa"),
            ("TH-02", "Inyección SQL (SQLi)", "Manipulación maliciosa de consultas para extracción o alteración de datos", th_cat.id, "Humana externa"),
            ("TH-03", "Ataque de Denegación de Servicio Distribuido (DDoS)", "Saturación voluntaria de ancho de banda y servicios web", th_cat.id, "Humana externa"),
            ("TH-04", "Fuga de Credenciales Privilegiadas", "Exfiltración de llaves API, tokens o contraseñas de administradores", th_cat.id, "Humana interna / externa"),
            ("TH-05", "Phishing e Ingeniería Social", "Engaño a colaboradores para comprometer credenciales de acceso", th_cat.id, "Humana externa")
        ]
        threats_map = {}
        for code, name, desc, cid, stype in threats_data:
            th = db.query(Threat).filter(Threat.code == code).first()
            if not th:
                th = Threat(code=code, name=name, description=desc, category_id=cid, source_type=stype)
                db.add(th)
                db.flush()
            threats_map[code] = th

        vuln_cat = db.query(VulnerabilityCategory).filter(VulnerabilityCategory.code == "VLC-CONF").first()
        if not vuln_cat:
            vuln_cat = VulnerabilityCategory(code="VLC-CONF", name="Configuración y Desarrollo", description="Debilidades de arquitectura y parametrización")
            db.add(vuln_cat)
            db.flush()

        vulns_data = [
            ("VUL-01", "Falta de Autenticación Multifactor (MFA)", "Acceso perimetral sustentado únicamente en contraseñas simples", vuln_cat.id, "Alta"),
            ("VUL-02", "Vulnerabilidad RCE sin Parchear (CVE Crítico)", "Servicios expuestos sin aplicación de parches de seguridad del fabricante", vuln_cat.id, "Crítica"),
            ("VUL-03", "Exposición de Servicios Administrativos a Internet", "Puertos SSH/RDP accesibles sin restricción de VPN", vuln_cat.id, "Alta"),
            ("VUL-04", "Librerías de Terceros Desactualizadas", "Uso de paquetes de código abierto con fallas de seguridad conocidas", vuln_cat.id, "Media"),
            ("VUL-05", "Ausencia de Respaldos Inmutables Offline", "Copias de seguridad conectadas permanentemente a la red susceptible de cifrado", vuln_cat.id, "Alta")
        ]
        vulns_map = {}
        for code, name, desc, cid, slevel in vulns_data:
            v = db.query(Vulnerability).filter(Vulnerability.code == code).first()
            if not v:
                v = Vulnerability(code=code, name=name, description=desc, category_id=cid, severity_level=slevel)
                db.add(v)
                db.flush()
            vulns_map[code] = v

        # Controls
        controls_data = [
            ("ISO-A.8.8", "Gestión de vulnerabilidades técnicas", "Preventivo", "ISO/IEC 27001:2022 Anexo A"),
            ("ISO-A.5.15", "Control de accesos y privilegios", "Preventivo", "ISO/IEC 27001:2022 Anexo A"),
            ("ISO-A.8.7", "Protección contra código malicioso (EDR/Antivirus)", "Detectivo", "ISO/IEC 27001:2022 Anexo A"),
            ("ISO-A.8.12", "Prevención de fuga de información (DLP)", "Preventivo", "ISO/IEC 27001:2022 Anexo A"),
            ("ISO-A.8.15", "Registro y monitoreo de eventos de seguridad", "Detectivo", "ISO/IEC 27001:2022 Anexo A"),
            ("ISO-A.5.29", "Seguridad de la información durante interrupciones", "Correctivo", "ISO/IEC 27001:2022 Anexo A")
        ]
        for code, name, ctype, std in controls_data:
            if not db.query(ExistingControl).filter(ExistingControl.code == code).first():
                db.add(ExistingControl(code=code, name=name, control_type=ctype, iso_standard=std))

        # Sources
        sources_data = ["Análisis de Vulnerabilidades", "Pruebas de Penetración (Pentest)", "Auditoría Interna ISO 27001", "Reporte de Incidentes Previos", "Análisis de Código Estático (SAST)"]
        for s in sources_data:
            if not db.query(IdentificationSource).filter(IdentificationSource.name == s).first():
                db.add(IdentificationSource(name=s))

        # 9. ASSETS
        assets_seed = [
            ("AST-01", "Base de Datos Central de Clientes (PostgreSQL)", "Almacén principal de información transaccional y PII", "Información", "Carlos Mendoza", "Tecnología", "AWS us-east-1", "Crítica/Restringida", 5, 5, 5),
            ("AST-02", "Pasarela de Pagos API", "Servicio web de procesamiento de transacciones financieras", "Software", "Diana Romero", "Operaciones Financieras", "Kubernetes Cloud Cluster", "Crítica/Restringida", 5, 5, 4),
            ("AST-03", "Firewall Perimetral y VPN Gateway", "Dispositivo de frontera para control de tráfico corporativo", "Hardware", "Martín Alarcón", "Infraestructura", "Datacenter On-Premise", "Confidencial", 4, 5, 5),
            ("AST-04", "Directorio Activo / Identity Provider", "Servicio central de autenticación y autorización SSO", "Software", "Carlos Mendoza", "Seguridad de la Información", "Azure AD / Entra ID", "Confidencial", 5, 5, 4),
            ("AST-05", "Portal Web Institucional y Blog", "Frontend público de atención comercial y noticias", "Software", "Lucía Fernández", "Marketing", "Cloudflare CDN", "Pública", 1, 3, 3)
        ]
        assets_map = {}
        for code, name, desc, cat, owner, dept, loc, cls, c, i, a in assets_seed:
            asset = db.query(Asset).filter(Asset.code == code).first()
            if not asset:
                asset = Asset(
                    code=code, name=name, description=desc, category=cat,
                    owner=owner, department=dept, location=loc,
                    classification=cls, confidentiality=c, integrity=i, availability=a,
                    status="Activo"
                )
                db.add(asset)
                db.flush()
            assets_map[code] = asset

        # 10. REALISTIC RISKS, AI ASSESSMENTS, HUMAN VALIDATIONS & TREATMENTS
        risks_dataset = [
            {
                "code": "RSK-001",
                "name": "Secuestro y cifrado de la Base de Datos Central por Ransomware",
                "description": "Explotación de credenciales expuestas para introducir ransomware en el clúster de base de datos.",
                "asset": "AST-01", "threat": "TH-01", "vuln": "VUL-05",
                "scenario": "Un actor malicioso compromete un servidor perimetral y pivota hacia la base de datos principal, cifrando tablas críticas y demandando rescate financiero.",
                "consequences": "Parálisis operacional total por más de 72 horas, daño reputacional severo y posibles multas por violación de confidencialidad de datos personales.",
                "controls": "Antivirus básico en hosts pero sin respaldo inmutable offline.",
                "department": "Tecnología",
                "ai_p": 4, "ai_i": 5, "ai_score": 20, "ai_level": "Crítico",
                "hu_p": 4, "hu_i": 5, "hu_score": 20, "hu_level": "Crítico",
                "decision": "Aceptada", "is_mod": False, "mod_reason": None,
                "treatment": {
                    "strategy": "Mitigar",
                    "title": "Implementación de Respaldos Inmutables Offline y EDR Avanzado",
                    "budget": 35000.0,
                    "progress": 65,
                    "status": "En Progreso",
                    "due_days": 30,
                    "res_p": 2, "res_i": 3, "res_score": 6, "res_level": "Medio"
                }
            },
            {
                "code": "RSK-002",
                "name": "Inyección SQL con exfiltración masiva en Pasarela de Pagos",
                "description": "Inyección de sentencias SQL a través de un endpoint no sanitizado en la API financiera.",
                "asset": "AST-02", "threat": "TH-02", "vuln": "VUL-04",
                "scenario": "Un atacante envía parámetros manipulados en el checkout online, evadiendo la validación y extrayendo tokens de tarjetas de crédito.",
                "consequences": "Fraude financiero directo, sanciones por PCI-DSS e investigación forense obligatoria.",
                "controls": "Validaciones de tipo básicas en frontend, sin WAF con reglas avanzadas activadas.",
                "department": "Operaciones Financieras",
                "ai_p": 4, "ai_i": 4, "ai_score": 16, "ai_level": "Alto",
                "hu_p": 3, "hu_i": 5, "hu_score": 15, "hu_level": "Alto",
                "decision": "Modificada",
                "is_mod": True,
                "mod_reason": "El especialista ajustó el impacto a nivel 5 debido a la estricta regulación de pagos PCI-DSS y redujo la probabilidad por auditoría reciente de código.",
                "treatment": {
                    "strategy": "Mitigar",
                    "title": "Despliegue de WAF perimetral y parametrización ORM completa",
                    "budget": 18000.0,
                    "progress": 100,
                    "status": "Completado",
                    "due_days": -5,
                    "res_p": 1, "res_i": 4, "res_score": 4, "res_level": "Bajo"
                }
            },
            {
                "code": "RSK-003",
                "name": "Acceso no autorizado por falta de MFA en VPN Perimetral",
                "description": "Compromiso de credenciales de colaborador para ingresar a la red interna corporativa.",
                "asset": "AST-03", "threat": "TH-04", "vuln": "VUL-01",
                "scenario": "Un atacante adquiere credenciales en la dark web y accede a través de la interfaz VPN al no contar con un segundo factor de autenticación.",
                "consequences": "Acceso no supervisado a servidores internos y posibilidad de movimiento lateral.",
                "controls": "Políticas de contraseñas complejas vigentes pero sin tokens TOTP.",
                "department": "Seguridad de la Información",
                "ai_p": 4, "ai_i": 3, "ai_score": 12, "ai_level": "Alto",
                "hu_p": 4, "hu_i": 3, "hu_score": 12, "hu_level": "Alto",
                "decision": "Aceptada", "is_mod": False, "mod_reason": None,
                "treatment": {
                    "strategy": "Mitigar",
                    "title": "Forzar Autenticación Multifactor (MFA FIDO2/TOTP) en VPN",
                    "budget": 8500.0,
                    "progress": 90,
                    "status": "En Progreso",
                    "due_days": 10,
                    "res_p": 1, "res_i": 3, "res_score": 3, "res_level": "Bajo"
                }
            },
            {
                "code": "RSK-004",
                "name": "Indisponibilidad del Portal Web por Ataque DDoS",
                "description": "Saturación volumétrica del tráfico hacia el servidor web público.",
                "asset": "AST-05", "threat": "TH-03", "vuln": "VUL-03",
                "scenario": "Botnet de dispositivos IoT envía millones de peticiones HTTP simultáneas, agotando los recursos de procesamiento del servidor web.",
                "consequences": "Interrupción de la visualización institucional durante 4 a 6 horas; sin afectación a datos confidenciales.",
                "controls": "Reglas de limitación de tasa básicas en Nginx.",
                "department": "Marketing",
                "ai_p": 3, "ai_i": 2, "ai_score": 6, "ai_level": "Medio",
                "hu_p": 3, "hu_i": 2, "hu_score": 6, "hu_level": "Medio",
                "decision": "Aceptada", "is_mod": False, "mod_reason": None,
                "treatment": {
                    "strategy": "Transferir",
                    "title": "Contratación de servicio Cloudflare Enterprise DDoS Protection",
                    "budget": 12000.0,
                    "progress": 100,
                    "status": "Completado",
                    "due_days": -20,
                    "res_p": 1, "res_i": 2, "res_score": 2, "res_level": "Bajo"
                }
            },
            {
                "code": "RSK-005",
                "name": "Suplantación de Identidad por Phishing a Personal Administrativo",
                "description": "Recepción de correos fraudulentos simulando comunicados oficiales para captura de contraseñas.",
                "asset": "AST-04", "threat": "TH-05", "vuln": "VUL-01",
                "scenario": "Un empleado ingresa sus credenciales en un portal señuelo clonado del portal institucional, entregando acceso a su cuenta de correo y directorio.",
                "consequences": "Filtro de información de correos internos e intentos de fraude al CEO.",
                "controls": "Filtro antispam en correo electrónico corporativo.",
                "department": "Seguridad de la Información",
                "ai_p": 4, "ai_i": 3, "ai_score": 12, "ai_level": "Alto",
                "hu_p": 3, "hu_i": 3, "hu_score": 9, "hu_level": "Medio",
                "decision": "Modificada",
                "is_mod": True,
                "mod_reason": "Se redujo probabilidad tras la culminación de la campaña de concientización trimestral.",
                "treatment": {
                    "strategy": "Mitigar",
                    "title": "Simulaciones periódicas de phishing y módulo de capacitación obligatoria",
                    "budget": 5000.0,
                    "progress": 40,
                    "status": "En Progreso",
                    "due_days": 45,
                    "res_p": 2, "res_i": 2, "res_score": 4, "res_level": "Bajo"
                }
            },
            {
                "code": "RSK-006",
                "name": "Ejecución Remota de Código por CVE no parchado en Servidor Perimetral",
                "description": "Presencia de vulnerabilidad crítica conocida en software de pasarela sin actualización de seguridad.",
                "asset": "AST-03", "threat": "TH-01", "vuln": "VUL-02",
                "scenario": "Exploit público disponible permite inyectar comandos de sistema operativo y obtener shell interactiva con privilegios root.",
                "consequences": "Control total del nodo perimetral por agentes externos.",
                "controls": "Firewall de aplicaciones pero sin el parche específico del proveedor.",
                "department": "Tecnología",
                "ai_p": 5, "ai_i": 4, "ai_score": 20, "ai_level": "Crítico",
                "hu_p": 5, "hu_i": 4, "hu_score": 20, "hu_level": "Crítico",
                "decision": "Aceptada", "is_mod": False, "mod_reason": None,
                "treatment": {
                    "strategy": "Mitigar",
                    "title": "Ventana de mantenimiento urgente para parcheo y actualización de firmware",
                    "budget": 3000.0,
                    "progress": 100,
                    "status": "Completado",
                    "due_days": -10,
                    "res_p": 1, "res_i": 4, "res_score": 4, "res_level": "Bajo"
                }
            }
        ]

        for item in risks_dataset:
            risk = db.query(Risk).filter(Risk.code == item["code"]).first()
            if not risk:
                risk = Risk(
                    code=item["code"],
                    name=item["name"],
                    description=item["description"],
                    asset_id=assets_map[item["asset"]].id,
                    threat_id=threats_map[item["threat"]].id,
                    vulnerability_id=vulns_map[item["vuln"]].id,
                    scenario=item["scenario"],
                    consequences=item["consequences"],
                    existing_controls=item["controls"],
                    department=item["department"],
                    owner_id=users_map["gestor"].id,
                    status="Validado por Humano"
                )
                db.add(risk)
                db.flush()

                # Assessment
                v_stat = "MODIFICADA_Y_APROBADA" if item["is_mod"] else "APROBADA"
                assess = RiskAssessment(
                    risk_id=risk.id,
                    assessment_cycle=1,
                    status="Modificado y Aprobado" if item["is_mod"] else "Aprobado",
                    inference_status="Completado",
                    validation_status=v_stat
                )
                db.add(assess)
                db.flush()

                # AI Assessment record
                ai_rec = AIAssessment(
                    assessment_id=assess.id,
                    estimated_probability=item["ai_p"],
                    estimated_impact=item["ai_i"],
                    calculated_score=item["ai_score"],
                    risk_level=item["ai_level"],
                    confidence_score=0.91,
                    uncertainty_flag=False,
                    needs_human_review=True,
                    factors_json=[f"Criticidad del activo {item['asset']}", f"Vulnerabilidad {item['vuln']}"],
                    evidences_considered=[f"Registro {item['code']}"],
                    justification=f"Evaluación inferida por modelo de lenguaje y rúbrica v1.0.",
                    suggested_treatment=item["treatment"]["strategy"],
                    recommended_controls=["ISO/IEC 27001:2022 A.8.8", "ISO/IEC 27001:2022 A.5.15"],
                    model_name="gpt-4o",
                    provider_type="mock",
                    inference_status="Completado",
                    is_demo_mode=True,
                    prompt_version="v1.0-ISO27005",
                    rubric_version="v1.0-ISO27005",
                    evaluation_duration_ms=310
                )
                db.add(ai_rec)

                # Human Validation record
                val_rec = HumanValidation(
                    assessment_id=assess.id,
                    decision=v_stat,
                    validated_probability=item["hu_p"],
                    validated_impact=item["hu_i"],
                    validated_score=item["hu_score"],
                    validated_level=item["hu_level"],
                    suggested_treatment=item["treatment"]["strategy"],
                    is_modified=item["is_mod"],
                    modification_reason=item["mod_reason"],
                    validated_by_id=users_map["analista"].id,
                    validation_duration_seconds=42,
                    rubric_version="v1.0-ISO27005",
                    model_version="gpt-4o"
                )
                db.add(val_rec)

                # Treatment
                tr_info = item["treatment"]
                now = datetime.now(timezone.utc)
                due_date = now + timedelta(days=tr_info["due_days"])
                treatment = RiskTreatment(
                    risk_id=risk.id,
                    strategy=tr_info["strategy"],
                    title=tr_info["title"],
                    description=f"Plan estratégico para atenuar la exposición de {item['name']}.",
                    associated_controls=["ISO/IEC 27001:2022 A.8.8"],
                    owner_id=users_map["tratamiento"].id,
                    start_date=now - timedelta(days=20),
                    due_date=due_date,
                    estimated_budget=tr_info["budget"],
                    progress_percent=tr_info["progress"],
                    status=tr_info["status"],
                    residual_probability=tr_info["res_p"],
                    residual_impact=tr_info["res_i"],
                    residual_score=tr_info["res_score"],
                    residual_level=tr_info["res_level"],
                    residual_justification="Reducción demostrada tras despliegue de controles técnicos correspondientes.",
                    closed_at=now if tr_info["progress"] == 100 else None
                )
                db.add(treatment)
                db.flush()

                # Action
                act = TreatmentAction(
                    treatment_id=treatment.id,
                    title="Configuración de parámetros y pruebas en sandbox",
                    assigned_to="Diana Romero",
                    is_completed=1 if tr_info["progress"] >= 50 else 0
                )
                db.add(act)

                # Progress
                prog = TreatmentProgress(
                    treatment_id=treatment.id,
                    recorded_by_id=users_map["tratamiento"].id,
                    progress_percent=tr_info["progress"],
                    notes="Hito verificado con equipo de ingeniería."
                )
                db.add(prog)

        # 10.1. ACTIVE PENDING RISK (RSK-007) READY FOR HUMAN VALIDATION DEMO
        rsk_pending = db.query(Risk).filter(Risk.code == "RSK-007").first()
        if not rsk_pending:
            rsk_pending = Risk(
                code="RSK-007",
                name="Exposición de Credenciales y Llaves API en Repositorio de Código Interno",
                description="Filtración accidental de secretos y llaves de acceso en commits de repositorios de desarrollo.",
                asset_id=assets_map["AST-02"].id,
                threat_id=threats_map["TH-04"].id,
                vulnerability_id=vulns_map["VUL-03"].id,
                scenario="Desarrolladores comitean accidentalmente llaves de acceso a la pasarela de pagos en un repositorio interno sin escaneo automatizado de secretos.",
                consequences="Acceso no autorizado a APIs transaccionales financieras y riesgo de fraude.",
                existing_controls="Revisión manual esporádica de código sin hook pre-commit de escaneo de secretos.",
                department="Tecnología",
                owner_id=users_map["gestor"].id,
                status="Pendiente de Evaluación"
            )
            db.add(rsk_pending)
            db.flush()

            assess_p = RiskAssessment(
                risk_id=rsk_pending.id,
                assessment_cycle=1,
                status="Pendiente Validación Humana",
                inference_status="Completado",
                validation_status="PENDIENTE"
            )
            db.add(assess_p)
            db.flush()

            ai_p = AIAssessment(
                assessment_id=assess_p.id,
                estimated_probability=4,
                estimated_impact=4,
                calculated_score=16,
                risk_level="Alto",
                confidence_score=0.88,
                uncertainty_flag=False,
                needs_human_review=True,
                factors_json=["Criticidad alta de la Pasarela de Pagos API", "Vulnerabilidad de exposición de credenciales"],
                evidences_considered=["Registro RSK-007", "Topología de red interna"],
                justification="La exposición de credenciales de API sin rotación inmediata ni escaneo de secretos expone directamente la pasarela financiera. Se sugiere control preventivo de filtrado.",
                suggested_treatment="Mitigar",
                recommended_controls=["ISO/IEC 27001:2022 A.8.12", "ISO/IEC 27001:2022 A.5.15"],
                model_name="gpt-4o",
                provider_type="mock",
                inference_status="Completado",
                is_demo_mode=True,
                prompt_version="v1.0-ISO27005",
                rubric_version="v1.0-ISO27005",
                evaluation_duration_ms=290
            )
            db.add(ai_p)

        # 11. INITIAL BENCHMARK EXPERIMENT (Academic research sample)
        exp_code = "EXP-2026-BENCH-01"
        if not db.query(Experiment).filter(Experiment.code == exp_code).first():
            print("Generando experimento benchmark científico demostrativo...")
            exp = Experiment(
                code=exp_code,
                title="Evaluación Experimental de Consistencia de Inferencia IA vs Juicio Experto",
                objective="Determinar la concordancia ordinal y error absoluto medio (MAE) del modelo gpt-4o asistido con rúbrica ISO/IEC 27005.",
                system_version="1.0.0",
                model_used="gpt-4o",
                prompt_version="v1.0-ISO27005",
                rubric_version="v1.0-ISO27005",
                dataset_name="Synthetic-CyberRisk-50-Benchmark",
                sample_count=50,
                concordance_rate=84.0,
                weighted_kappa=0.884,
                mae_probability=0.22,
                mae_impact=0.18,
                mae_score=1.45,
                acceptance_rate=86.0,
                modification_rate=14.0,
                avg_evaluation_latency_ms=315.4,
                is_synthetic_dataset=True,
                results_summary_json={
                    "concordance_rate": 84.0,
                    "weighted_kappa": 0.884,
                    "mae_probability": 0.22,
                    "mae_impact": 0.18,
                    "mae_score": 1.45,
                    "acceptance_rate": 86.0,
                    "modification_rate": 14.0,
                    "avg_evaluation_latency_ms": 315.4
                }
            )
            db.add(exp)
            db.flush()

            # Add sample cases
            for c_idx in range(1, 26):
                exp_res = ExperimentResult(
                    experiment_id=exp.id,
                    case_identifier=f"CASE-{c_idx:03d}",
                    scenario_description=f"Escenario de prueba sintético #{c_idx}",
                    ai_probability=4 if c_idx % 2 == 0 else 3,
                    ai_impact=4 if c_idx % 3 == 0 else 3,
                    ai_score=16 if (c_idx % 2 == 0 and c_idx % 3 == 0) else 12,
                    ai_level="Alto",
                    human_probability=4 if c_idx % 2 == 0 else 3,
                    human_impact=4 if c_idx % 3 == 0 else 3,
                    human_score=16 if (c_idx % 2 == 0 and c_idx % 3 == 0) else 12,
                    human_level="Alto",
                    is_exact_agreement=True,
                    abs_diff_probability=0,
                    abs_diff_impact=0,
                    abs_diff_score=0,
                    was_accepted_by_human=True,
                    latency_ms=310
                )
                db.add(exp_res)

        db.commit()
        print("Siembra de base de datos finalizada exitosamente con datos realistas y trazables.")

    except Exception as e:
        print(f"Aviso durante la siembra de base de datos: {str(e)}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
