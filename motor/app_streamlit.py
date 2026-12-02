# -*- coding: utf-8 -*-
"""
Interfaz Streamlit del Motor ML/DL RiskIA (Flask + Streamlit + TensorFlow .h5).
Implementa el flujo científico completo:
1. ETL y Corpus N=120 (rápido y vectorizado)
2. Optimización Bayesiana de Hiperparámetros (Optuna TPE + Median Pruner)
3. Validación Cruzada Repeated Stratified K-Fold + Pruebas Estadísticas Robustas
   (Friedman, Shapiro-Wilk, t-Student, Nadeau-Bengio, Wilcoxon, Cohen's d, Cliff's δ)
4. Exportación condicional del artefacto .h5 (solo tras aprobar pruebas) y XAI
5. Pruebas en vivo y Sincronización con la App React + Backend
"""
import json
import os
import time
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

from engine.config import (
    ARTIFACTS_SCHEMA_VERSION,
    BACKEND_URL,
    CV_RESULTS_PATH,
    ETL_SUMMARY_PATH,
    H5_MODEL_PATH,
    METADATA_PATH,
    OPTUNA_RESULTS_PATH,
    get_initial_protocol_summary,
)
from engine.etl import load_corpus_dataframe

FLASK_API_URL = os.environ.get("FLASK_API_URL", "http://motor-flask:5000")

st.set_page_config(
    page_title="RiskIA Motor ML/DL (.h5) | Flask + Streamlit",
    page_icon="🛡️",
    layout="wide",
)


def _load_json(path: str):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


def _load_json_with_error(path: str):
    if not os.path.exists(path):
        return None, f"Archivo no encontrado en volumen compartido: `{path}`"
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f), None
    except Exception as exc:
        return None, f"Error leyendo `{path}`: {exc}"


def _api_post(endpoint: str, payload: dict, timeout: int = 120):
    resp = requests.post(f"{FLASK_API_URL}{endpoint}", json=payload, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def _api_get(endpoint: str, timeout: int = 10):
    resp = requests.get(f"{FLASK_API_URL}{endpoint}", timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def _run_async_job(task: str, params: dict):
    """Lanza un job en Flask y muestra progreso en tiempo real sin timeouts HTTP."""
    start_resp = _api_post("/api/motor/jobs/start", {"task": task, "params": params}, timeout=15)
    job_id = start_resp["job_id"]
    prog_bar = st.progress(0, text="En cola de ejecución...")
    status_placeholder = st.empty()

    while True:
        job = _api_get(f"/api/motor/jobs/{job_id}", timeout=10)
        pct = int(job.get("progress", 0))
        msg = job.get("message", "Procesando...")
        elapsed = job.get("duration_seconds", 0.0)
        prog_bar.progress(max(0, min(100, pct)), text=f"[{pct}%] {msg} ({elapsed:.1f}s)")
        status_placeholder.caption(f"Estado del trabajo `{job_id}`: **{job['status']}** | Tiempo: `{elapsed:.1f}s`")

        if job["status"] == "COMPLETED":
            prog_bar.progress(100, text=f"Completado en {elapsed:.1f}s")
            return job.get("result")
        if job["status"] == "FAILED":
            raise RuntimeError(job.get("error") or "Error desconocido en el motor.")
        time.sleep(0.5)


# ---------------------------------------------------------------------------
# Sidebar: Estado del Motor y Sincronización Docker
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("🛡️ RiskIA Motor ML/DL")
    st.caption("Motor en Flask + Streamlit | Exportación HDF5 (.h5)")

    try:
        flask_health = _api_get("/health", timeout=3)
        busy_txt = " (Ocupado)" if flask_health.get("pipeline_busy") else " (Disponible)"
        st.success(f"Flask Motor API: Activo{busy_txt}")
    except Exception as exc:
        flask_health = None
        st.error(f"Flask Motor API inaccesible: {exc}")

    meta = _load_json(METADATA_PATH)
    if os.path.exists(H5_MODEL_PATH) and meta:
        stat_val = meta.get("statistical_validation", {})
        has_gate = bool(stat_val.get("export_gate"))
        gate_ok = bool(stat_val.get("export_gate", {}).get("passed", False))
        gate_label = "APROBADO" if (has_gate and gate_ok) else ("PENDIENTE DE PRUEBAS" if not has_gate else "REVISIÓN REQUERIDA")
        st.info(
            f"**Modelo .h5 Listo**\n\n"
            f"- Versión: `{meta.get('model_version')}`\n"
            f"- Tamaño: `{meta.get('h5_size_kb')} KB`\n"
            f"- κw CV: `{meta.get('cv_metrics', {}).get('kappa_w', 'N/A')}`\n"
            f"- Gate Estadístico: `{gate_label}`\n"
            f"- SHA256: `{meta.get('h5_sha256', '')[:12]}...`"
        )
    else:
        st.warning("Archivo `.h5` pendiente: ejecute la validación y pruebas estadísticas para exportarlo.")

    st.divider()
    st.subheader("Sincronización con App Principal")
    if st.button("🔄 Recargar .h5 en Backend RiskIA", use_container_width=True):
        try:
            r = requests.post(f"{BACKEND_URL}/api/assessments/h5-reload", timeout=35)
            if r.status_code == 200:
                st.success("Backend sincronizado con el último .h5")
            else:
                st.warning(f"Respuesta backend: {r.status_code} - {r.text}")
        except Exception as e:
            st.error(f"No se pudo conectar a {BACKEND_URL}: {e}")

    if st.button("⚡ Ejecutar Pipeline Completo (ETL→Optuna→CV+Stats→.h5)", type="primary", use_container_width=True):
        res = _run_async_job(
            "full_pipeline",
            {
                "n_trials": 15,
                "n_splits": 5,
                "n_repeats": 3,
                "max_epochs": 80,
                "max_epochs_per_trial": 35,
                "require_statistical_gate": True,
            },
        )
        if res and res.get("metadata"):
            try:
                requests.post(f"{BACKEND_URL}/api/assessments/h5-reload", timeout=30)
            except Exception:
                pass
            st.success("Pipeline completo finalizado, pruebas estadísticas aprobadas y .h5 sincronizado.")
        else:
            st.warning("Pipeline finalizado, pero el gate estadístico bloqueó la exportación del .h5. Revise la pestaña 3.")
        st.rerun()

# ---------------------------------------------------------------------------
# Encabezado Principal
# ---------------------------------------------------------------------------
st.title("Motor Científico RiskIA: ETL, Optimización, Pruebas Estadísticas y Exportación `.h5`")
st.markdown(
    "Flujo experimental completo: **ETL** → **Optuna TPE** → **Validación Cruzada 5×3 + Pruebas Estadísticas Robustas** "
    "(t-Student, Nadeau-Bengio, Wilcoxon, Cohen's $d$, Friedman) → **Exportación `.h5`** para **React + Flask**."
)

tab_etl, tab_optuna, tab_cv, tab_xai, tab_test = st.tabs([
    "1️⃣ ETL y Corpus (N=120)",
    "2️⃣ Hiperparámetros (Optuna TPE)",
    "3️⃣ Validación & Pruebas Estadísticas",
    "4️⃣ XAI y Exportación .h5",
    "5️⃣ Pruebas en Vivo y Sincronización",
])

# ---------------------------------------------------------------------------
# TAB 1: ETL
# ---------------------------------------------------------------------------
with tab_etl:
    st.header("Pipeline ETL — Extracción, Transformación y Carga")
    col1, col2 = st.columns([1, 2])
    with col1:
        include_db = st.checkbox("Incluir riesgos validados desde PostgreSQL", value=False)
        seed_val = st.number_input("Semilla determinista (Random Seed)", value=42, step=1)
        if st.button("🚀 Ejecutar ETL", type="primary"):
            etl_res = _api_post("/api/motor/etl", {"include_db": include_db, "seed": int(seed_val)}, timeout=30)
            st.success(
                f"ETL completado en {etl_res.get('duration_ms', 0)} ms: "
                f"{etl_res['total_records']} escenarios procesados (nulos={etl_res['null_values_after_cleaning']})."
            )
            st.rerun()

    etl_summary = _load_json(ETL_SUMMARY_PATH)
    df_corpus = load_corpus_dataframe()

    if etl_summary:
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Escenarios Totales (N)", etl_summary["total_records"])
        m2.metric("ENISA / MITRE ATT&CK", etl_summary["enisa_mitre_records"])
        m3.metric("Sintéticos Balanceados", etl_summary["synthetic_records"])
        m4.metric("Features Totales (Num + SVD)", etl_summary["total_model_features"])
        m5.metric("Tiempo ETL", f"{etl_summary.get('duration_ms', 'N/A')} ms")

    c_left, c_right = st.columns(2)
    with c_left:
        lvl_df = df_corpus["human_level"].value_counts().reset_index()
        lvl_df.columns = ["Nivel de Criticidad", "Frecuencia"]
        fig_lvl = px.bar(
            lvl_df,
            x="Nivel de Criticidad",
            y="Frecuencia",
            color="Nivel de Criticidad",
            color_discrete_map={"Bajo": "#10b981", "Medio": "#f59e0b", "Alto": "#f97316", "Crítico": "#ef4444"},
            title="Distribución Balanceada del Corpus por Criticidad ISO 27005",
        )
        st.plotly_chart(fig_lvl, use_container_width=True)

    with c_right:
        src_df = df_corpus["source_origin"].value_counts().reset_index()
        src_df.columns = ["Origen", "Cantidad"]
        fig_src = px.pie(src_df, names="Origen", values="Cantidad", title="Composición del Corpus Experimental", hole=0.4)
        st.plotly_chart(fig_src, use_container_width=True)

    st.subheader("Muestra del Corpus Procesado")
    st.dataframe(
        df_corpus[[
            "scenario_id", "source_origin", "asset_name", "asset_classification",
            "confidentiality", "integrity", "availability", "vulnerability_severity",
            "human_probability", "human_impact", "human_score", "human_level"
        ]].head(30),
        use_container_width=True,
    )

# ---------------------------------------------------------------------------
# TAB 2: HIPERPARÁMETROS (OPTUNA)
# ---------------------------------------------------------------------------
with tab_optuna:
    st.header("Estimación de Hiperparámetros mediante Optimización Bayesiana (Optuna TPE)")
    protocol = get_initial_protocol_summary()

    p_col1, p_col2 = st.columns(2)
    with p_col1:
        st.subheader("Tabla 1: Parámetros Iniciales de Entrenamiento")
        st.json(protocol["training_params"])
    with p_col2:
        st.subheader("Tabla 3: Espacio de Búsqueda Bayesiana (Optuna)")
        st.json(protocol["hyperparameter_search"])

    st.divider()
    o_c1, o_c2, o_c3 = st.columns([1, 1, 1])
    n_trials = o_c1.slider("Presupuesto de Ensayos (Trials)", min_value=5, max_value=50, value=20, step=5)
    epochs_trial = o_c2.slider("Épocas máx. por Trial", min_value=15, max_value=60, value=35, step=5)
    if o_c3.button("🔍 Ejecutar Optimización Bayesiana (Optuna)", type="primary"):
        opt_res = _run_async_job("optimize", {"n_trials": n_trials, "max_epochs_per_trial": epochs_trial})
        st.success(f"Optimización finalizada en {opt_res.get('duration_seconds', '?')}s. Mejor κw CV = {opt_res['best_cv_kappa_w']}")
        st.rerun()

    opt_data = _load_json(OPTUNA_RESULTS_PATH)
    if opt_data:
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Mejor κw (5-Fold CV)", opt_data["best_cv_kappa_w"])
        k2.metric("Trials Completados", opt_data["n_trials_completed"])
        k3.metric("Trials Podados (MedianPruner)", opt_data["n_trials_pruned"])
        k4.metric("Learning Rate Óptimo", f"{opt_data['best_params'].get('learning_rate', 0):.6f}")
        k5.metric("Duración", f"{opt_data.get('duration_seconds', 'N/A')} s")

        st.subheader("Mejores Hiperparámetros Encontrados")
        st.json(opt_data["best_params"])

        trials_df = pd.DataFrame(opt_data["trials"])
        if not trials_df.empty:
            completed_df = trials_df[trials_df["kappa_w"].notna()]
            fig_opt = px.line(
                completed_df, x="trial", y="kappa_w", markers=True,
                title="Historial de Convergencia Optuna (κw por Ensayo)"
            )
            st.plotly_chart(fig_opt, use_container_width=True)

        if opt_data.get("param_importances"):
            imp_df = pd.DataFrame(
                [{"Hiperparámetro": k, "Importancia": v} for k, v in opt_data["param_importances"].items()]
            )
            fig_imp = px.bar(imp_df, x="Importancia", y="Hiperparámetro", orientation="h", title="Importancia de Hiperparámetros (fANOVA)")
            st.plotly_chart(fig_imp, use_container_width=True)

# ---------------------------------------------------------------------------
# TAB 3: VALIDACIÓN CRUZADA Y PRUEBAS ESTADÍSTICAS ROBUSTAS
# ---------------------------------------------------------------------------
with tab_cv:
    st.header("Validación Cruzada (Repeated Stratified 5-Fold × 3) y Pruebas Estadísticas Robustas")
    st.json(get_initial_protocol_summary()["cv_params"])

    cv_c1, cv_c2, cv_c3, cv_c4 = st.columns(4)
    n_splits = cv_c1.selectbox("Pliegues (K)", [5], index=0)
    n_repeats = cv_c2.slider("Repeticiones", min_value=1, max_value=3, value=3)
    max_epochs = cv_c3.slider("Épocas Máximas (EarlyStopping=10)", min_value=30, max_value=100, value=80, step=10)
    require_gate = cv_c4.checkbox("Exigir aprobación estadística antes de exportar .h5", value=True)

    if st.button("🧠 Ejecutar Validación, Pruebas Estadísticas y Exportar .h5", type="primary"):
        res = _run_async_job("train", {
            "n_splits": n_splits,
            "n_repeats": n_repeats,
            "max_epochs": max_epochs,
            "require_statistical_gate": require_gate,
        })
        if res and res.get("metadata"):
            try:
                requests.post(f"{BACKEND_URL}/api/assessments/h5-reload", timeout=30)
            except Exception:
                pass
            st.success("Validación y pruebas estadísticas aprobadas. Artefacto .h5 exportado y sincronizado.")
        else:
            st.warning("Pruebas estadísticas ejecutadas, pero el gate bloqueó la exportación del modelo .h5.")
        st.rerun()

    cv_data, cv_load_err = _load_json_with_error(CV_RESULTS_PATH)
    meta_data, meta_load_err = _load_json_with_error(METADATA_PATH)
    bootstrap_status = (flask_health or {}).get("bootstrap_status") or {}
    bs_state = bootstrap_status.get("state")
    bs_error = bootstrap_status.get("error")
    is_busy = bool(flask_health and flask_health.get("pipeline_busy")) or (bs_state == "running")

    # Fallback: si el volumen compartido no está montado en Streamlit pero Flask responde
    if not cv_data and flask_health:
        try:
            motor_st = _api_get("/api/motor/status", timeout=5)
            if motor_st.get("cv_summary"):
                cv_data = motor_st["cv_summary"]
                cv_load_err = None
            if not meta_data and motor_st.get("model_metadata"):
                meta_data = motor_st["model_metadata"]
                meta_load_err = None
            bootstrap_status = motor_st.get("bootstrap_status") or bootstrap_status
            bs_state = bootstrap_status.get("state")
            bs_error = bootstrap_status.get("error")
        except Exception as api_exc:
            cv_load_err = f"{cv_load_err or ''} | Error consultando Flask /api/motor/status: {api_exc}".strip(" |")

    cv_outdated = bool(
        cv_data
        and (
            int(cv_data.get("schema_version", 0)) < ARTIFACTS_SCHEMA_VERSION
            or cv_data.get("paper_benchmarks")
            or any(not m.get("categoria") for m in cv_data.get("live_models", []))
        )
    )

    if bs_state == "failed" or bs_error:
        st.error(
            f"❌ Error en el bootstrap automático del motor: {bs_error or bootstrap_status.get('message', 'Error desconocido')}."
        )
    elif is_busy and (
        not cv_data
        or cv_outdated
        or not cv_data.get("statistical_tests", {}).get("best_model_interpretation")
        or not cv_data.get("statistical_tests", {}).get("statistical_tests_interpretation")
    ):
        st.info(
            "⏳ El motor está ejecutando la validación cruzada (Clásico vs IA vs Híbrido) y las 4 pruebas estadísticas "
            "en segundo plano. Presiona «🔄 Actualizar vista» al finalizar."
        )
    elif cv_load_err and not cv_data:
        st.error(
            f"⚠️ No se pudieron cargar los resultados de validación cruzada: {cv_load_err}. "
            "Verifica el volumen compartido de Docker o haz clic en el botón superior para ejecutar el pipeline."
        )
    elif cv_data and (
        cv_outdated
        or not cv_data.get("statistical_tests", {}).get("best_model_interpretation")
        or not cv_data.get("statistical_tests", {}).get("statistical_tests_interpretation")
    ):
        st.warning(
            "⚠️ Se detectaron resultados previos sin el esquema actual de 3 categorías reales e interpretaciones. "
            "Haz clic en «Ejecutar Validación, Pruebas Estadísticas y Exportar .h5» para regenerarlos."
        )

    if st.button("🔄 Actualizar vista", key="refresh_cv_view"):
        st.rerun()

    stats_data = (cv_data or {}).get("statistical_tests") or (meta_data or {}).get("statistical_validation") or {}
    gate = stats_data.get("export_gate", {})

    if cv_data:
        if gate:
            if gate.get("passed"):
                st.success(f"**Dictamen Pre-Exportación (.h5):** {gate.get('verdict')} (Tiempo total: {cv_data.get('duration_seconds', '?')}s)")
            else:
                st.error(f"**Dictamen Pre-Exportación (.h5):** {gate.get('verdict')} (Tiempo total: {cv_data.get('duration_seconds', '?')}s)")

        st.subheader("Tabla Comparativa: Modelos Reales Evaluados (Clásico vs IA vs Híbrido)")
        combined_rows = cv_data.get("live_models", [])
        comp_df = pd.DataFrame(combined_rows)
        if not comp_df.empty:
            cols_order = [
                "categoria", "model", "source", "precision", "recall", "f1_score",
                "concordance_pct", "kappa_w", "kappa_ci", "maes", "latency_ms"
            ]
            comp_df = comp_df[[c for c in cols_order if c in comp_df.columns]]
            st.dataframe(comp_df, use_container_width=True, hide_index=True)

        # Sección dedicada a Pruebas Estadísticas Robustas
        if stats_data:
            st.divider()
            tests_count = stats_data.get("tests_applied_count", len(stats_data.get("statistical_tests_summary", [])))
            st.subheader(f"Pruebas Estadísticas Robustas Aplicadas ({tests_count} Pruebas Formales)")

            tests_summary = stats_data.get("statistical_tests_summary", [])
            if tests_summary:
                summary_df = pd.DataFrame(tests_summary)[[
                    "test_number", "test_name", "purpose", "statistic_summary",
                    "p_value_summary", "supports_winner", "interpretation",
                ]]
                summary_df.columns = [
                    "N°", "Prueba Estadística", "Objetivo", "Estadísticos",
                    "Significancia / Efecto", "Respalda Ganador", "Interpretación",
                ]
                st.dataframe(summary_df, use_container_width=True, hide_index=True)

            friedman = stats_data.get("friedman_omnibus", {})
            f1_col, f2_col, f3_col = st.columns(3)
            for col_obj, metric_key, title in [
                (f1_col, "kappa_w", "Prueba 1: Friedman Ómnibus (κw)"),
                (f2_col, "f1_macro", "Prueba 1: Friedman Ómnibus (Macro F1)"),
                (f3_col, "maes", "Prueba 1: Friedman Ómnibus (MAES)"),
            ]:
                fm = friedman.get(metric_key, {})
                if fm.get("applicable"):
                    col_obj.metric(
                        title,
                        f"χ² = {fm['chi2_friedman']}",
                        f"p = {fm['p_value']:.4g} | Kendall W = {fm['kendalls_w']}",
                    )

            st.markdown("#### Comparaciones Pareadas por Pliegue (t-Student, Nadeau-Bengio, Wilcoxon y Cohen's d en κw)")
            pw_kappa = stats_data.get("pairwise_kappa_w", [])
            if pw_kappa:
                pw_df = pd.DataFrame(pw_kappa)[[
                    "competitor", "candidate_mean", "competitor_mean", "mean_improvement",
                    "diff_ci_95", "shapiro_wilk_p", "normality_assumed",
                    "t_student_stat", "t_student_p_two_sided", "t_student_p_holm",
                    "nadeau_bengio_t", "nadeau_bengio_p_holm",
                    "wilcoxon_w", "wilcoxon_p_two_sided", "wilcoxon_p_holm",
                    "cohen_d", "cohen_d_magnitude", "hedges_g", "cliffs_delta", "cliffs_delta_magnitude",
                ]]
                st.dataframe(pw_df, use_container_width=True)

            pw_oof = stats_data.get("pairwise_oof_sample_errors", [])
            if pw_oof:
                st.markdown("#### Pruebas Pareadas a Nivel de Escenario OOF (N = 120, Error Absoluto |R_true - R_pred|)")
                oof_df = pd.DataFrame(pw_oof)[[
                    "competitor", "candidate_mean", "competitor_mean", "mean_improvement",
                    "t_student_stat", "t_student_p_holm",
                    "wilcoxon_w", "wilcoxon_p_holm",
                    "cohen_d", "cohen_d_magnitude", "cliffs_delta",
                ]]
                st.dataframe(oof_df, use_container_width=True)

            ranking_rows = stats_data.get("model_ranking", [])
            if ranking_rows:
                st.markdown("#### Ranking de Desempeño y Eficiencia Operativa")
                rank_df = pd.DataFrame(ranking_rows)
                st.dataframe(rank_df, use_container_width=True, hide_index=True)

            # Distribución de κw por pliegue (Boxplot)
            per_fold = cv_data.get("per_fold_records", {})
            if per_fold:
                fold_rows = []
                for model_name, m_dict in per_fold.items():
                    for f_idx, kv in enumerate(m_dict.get("kappa_w", []), start=1):
                        fold_rows.append({"Modelo": model_name, "Pliegue": f_idx, "κw": kv})
                if fold_rows:
                    fig_box = px.box(
                        pd.DataFrame(fold_rows),
                        x="Modelo",
                        y="κw",
                        color="Modelo",
                        points="all",
                        title="Distribución de κw en los Pliegues de Validación Cruzada (Estabilidad Estadística)",
                    )
                    fig_box.update_layout(showlegend=False, xaxis_tickangle=-12)
                    st.plotly_chart(fig_box, use_container_width=True)

        g1, g2 = st.columns(2)
        with g1:
            if not comp_df.empty and "kappa_w" in comp_df.columns:
                color_col = "categoria" if "categoria" in comp_df.columns else "source"
                fig_bar = px.bar(
                    comp_df,
                    x="model",
                    y="kappa_w",
                    color=color_col,
                    title="Acuerdo Estadístico κw por Enfoque (Clásico vs IA vs Híbrido)",
                )
                fig_bar.update_layout(xaxis_tickangle=-15)
                st.plotly_chart(fig_bar, use_container_width=True)

        with g2:
            exp_label = cv_data.get("exported_model_label") or stats_data.get("candidate_model") or ""
            nn_entry = next(
                (m for m in cv_data.get("live_models", []) if m.get("model") == exp_label),
                next((m for m in cv_data.get("live_models", []) if ".h5" in m["model"] or "Keras" in m["model"]), None),
            )
            if nn_entry and "confusion_matrix" in nn_entry:
                labels = ["Bajo", "Medio", "Alto", "Crítico"]
                fig_cm = px.imshow(
                    nn_entry["confusion_matrix"],
                    x=labels, y=labels, text_auto=True, color_continuous_scale="Blues",
                    title=f"Matriz de Confusión Out-of-Fold: {nn_entry['model']}",
                    labels=dict(x="Predicción (.h5)", y="Ground Truth"),
                )
                st.plotly_chart(fig_cm, use_container_width=True)

        hist = cv_data.get("training_history", {})
        if hist.get("loss"):
            fig_loss = go.Figure()
            fig_loss.add_trace(go.Scatter(y=hist["loss"], mode="lines", name="Train Loss"))
            fig_loss.add_trace(go.Scatter(y=hist["val_loss"], mode="lines", name="Val Loss"))
            fig_loss.update_layout(title="Curva de Convergencia Entrenamiento Final (.h5)", xaxis_title="Época", yaxis_title="Loss")
            st.plotly_chart(fig_loss, use_container_width=True)

    # Bloques destacados y SIEMPRE VISIBLES al final de la Pestaña 3
    st.divider()
    best_m = stats_data.get("best_overall_model", "Pendiente de validación")
    best_cat = stats_data.get("best_overall_category", "")
    eff_m = stats_data.get("most_efficient_model", best_m)
    eff_cat = stats_data.get("most_efficient_category", best_cat)
    c_res1, c_res2, c_res3 = st.columns(3)
    c_res1.metric("Modelo Ganador (Acuerdo / Precisión)", best_m, delta=best_cat or None)
    c_res2.metric("Modelo Más Eficiente (Rendimiento/Latencia)", eff_m, delta=eff_cat or None)
    c_res3.metric("Estado Exportación .h5", "EXPORTADO" if (cv_data or {}).get("h5_exported") else "PENDIENTE / BLOQUEADO")

    st.subheader("🏆 Interpretación del Mejor Modelo")
    best_interp = stats_data.get("best_model_interpretation")
    if best_interp:
        st.info(best_interp)
    elif is_busy:
        st.info("⏳ Generando `best_model_interpretation` con los 3 modelos reales en segundo plano...")
    else:
        st.error(
            "No está disponible `best_model_interpretation`. "
            f"Detalle: {bs_error or cv_load_err or meta_load_err or bootstrap_status.get('message') or 'Ejecute la validación en el botón superior.'}"
        )

    st.subheader("📊 Interpretación de las Pruebas Estadísticas")
    tests_interp = stats_data.get("statistical_tests_interpretation")
    if tests_interp:
        if gate.get("passed"):
            st.success(tests_interp)
        else:
            st.warning(tests_interp)
    elif is_busy:
        st.info("⏳ Ejecutando pruebas estadísticas sobre Clásico vs IA vs Híbrido en segundo plano...")
    else:
        st.error(
            "No está disponible `statistical_tests_interpretation`. "
            f"Detalle: {bs_error or cv_load_err or meta_load_err or bootstrap_status.get('message') or 'Ejecute la validación en el botón superior.'}"
        )

    final_txt = stats_data.get("final_conclusion") or stats_data.get("scientific_conclusion", "")
    if final_txt:
        st.subheader("🏁 Conclusión Final de las Pruebas Estadísticas")
        if gate.get("passed"):
            st.success(final_txt)
        else:
            st.warning(final_txt)

# ---------------------------------------------------------------------------
# TAB 4: XAI Y EXPORTACIÓN .H5
# ---------------------------------------------------------------------------
with tab_xai:
    st.header("Explicabilidad Técnica (XAI) y Artefacto Exportado `.h5`")
    cv_data = _load_json(CV_RESULTS_PATH)
    meta = _load_json(METADATA_PATH)

    if cv_data and cv_data.get("xai_feature_importance"):
        xai_df = pd.DataFrame(cv_data["xai_feature_importance"])
        fig_xai = px.bar(
            xai_df,
            x="nn_permutation_importance",
            y="feature",
            orientation="h",
            title="Importancia de Variables (XAI — Permutation Importance en Modelo .h5)",
        )
        fig_xai.update_layout(yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_xai, use_container_width=True)

    st.subheader("Artefacto Exportado para Consumo en React + Flask")
    if meta and os.path.exists(H5_MODEL_PATH):
        st.json(meta)
        with open(H5_MODEL_PATH, "rb") as f:
            st.download_button(
                label="⬇️ Descargar riskia_model.h5",
                data=f.read(),
                file_name="riskia_model.h5",
                mime="application/x-hdf5",
                type="primary",
            )
    else:
        st.warning("Aún no se ha generado `riskia_model.h5`. Ejecute la validación y apruebe las pruebas estadísticas en la pestaña 3.")

# ---------------------------------------------------------------------------
# TAB 5: PRUEBAS EN VIVO Y SINCRONIZACIÓN
# ---------------------------------------------------------------------------
with tab_test:
    st.header("Laboratorio de Pruebas de Inferencia (.h5) y Sincronización End-to-End")
    with st.form("test_inference_form"):
        t1, t2, t3 = st.columns(3)
        asset_name = t1.text_input("Nombre del Activo", "Base de datos transaccional")
        asset_class = t2.selectbox("Clasificación", ["Público", "Uso Interno", "Confidencial", "Crítica/Restringida"], index=3)
        vuln_sev = t3.selectbox("Severidad Vulnerabilidad", ["Baja", "Media", "Alta", "Crítica"], index=3)

        c1, c2, c3, c4 = st.columns(4)
        conf = c1.slider("Confidencialidad (C)", 1, 5, 5)
        integ = c2.slider("Integridad (I)", 1, 5, 5)
        avail = c3.slider("Disponibilidad (A)", 1, 5, 4)
        threat_src = c4.selectbox("Origen Amenaza", ["Externa", "Interna", "Ambiental"], index=0)

        threat_name = st.text_input("Amenaza (MITRE ATT&CK)", "T1190 Exploit Public-Facing Application")
        vuln_name = st.text_input("Vulnerabilidad", "Inyección SQL crítica sin parchar")
        controls = st.text_input("Controles Existentes", "Sin WAF activo ni rotación de secretos")
        scenario = st.text_area("Escenario de Riesgo", "Explotación remota de API expuesta a Internet con acceso a datos financieros PII.")
        consequences = st.text_input("Consecuencias", "Fuga masiva de datos confidenciales y parada >24h.")

        submitted = st.form_submit_button("⚡ Probar Inferencia con Modelo .h5", type="primary")
        if submitted:
            pred = _api_post("/api/motor/predict", {
                "asset_name": asset_name,
                "asset_classification": asset_class,
                "confidentiality": conf,
                "integrity": integ,
                "availability": avail,
                "threat_name": threat_name,
                "threat_source": threat_src,
                "vulnerability_name": vuln_name,
                "vulnerability_severity": vuln_sev,
                "existing_controls": controls,
                "scenario": scenario,
                "consequences": consequences,
            })
            r1, r2, r3, r4, r5 = st.columns(5)
            r1.metric("Probabilidad (IA .h5)", f"{pred['estimated_probability']} / 5")
            r2.metric("Impacto (IA .h5)", f"{pred['estimated_impact']} / 5")
            r3.metric("Score Determinista P×I", f"{pred['calculated_score']} / 25")
            r4.metric("Nivel Criticidad", pred["risk_level"])
            r5.metric("Confianza / Latencia", f"{pred['confidence_score']:.2f} ({pred['latency_ms']} ms)")
            st.json(pred)

    st.divider()
    st.subheader("Verificación de Sincronización con Backend RiskIA")
    if st.button("🔎 Verificar Estado .h5 en Backend Principal"):
        try:
            r = requests.get(f"{BACKEND_URL}/api/assessments/h5-status", timeout=15)
            st.json(r.json())
        except Exception as e:
            st.error(f"Error consultando {BACKEND_URL}/api/assessments/h5-status: {e}")
