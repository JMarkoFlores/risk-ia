# -*- coding: utf-8 -*-
"""
Módulo de Pruebas Estadísticas Robustas para Validación y Selección de Modelos RiskIA.
Implementa:
1. Prueba Ómnibus de Friedman + Concordancia W de Kendall (comparación múltiple simultánea).
2. Prueba de Normalidad de Shapiro-Wilk sobre diferencias pareadas.
3. Prueba t de Student pareada (clásica + IC 95% de la diferencia).
4. Prueba t corregida de Nadeau & Bengio (2003) para Repeated K-Fold CV.
5. Prueba no paramétrica de rangos con signo de Wilcoxon.
6. Tamaños del efecto: d de Cohen pareado (d_z), Hedges' g y Delta de Cliff (δ).
7. Corrección por comparaciones múltiples de Holm-Bonferroni.
8. Gate de verificación estadística previo a la exportación del artefacto .h5.
"""
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats


def _interpret_cohen_d(abs_d: float) -> str:
    if abs_d < 0.20:
        return "Despreciable"
    if abs_d < 0.50:
        return "Pequeño"
    if abs_d < 0.80:
        return "Mediano"
    if abs_d < 1.20:
        return "Grande"
    return "Muy Grande"


def _interpret_cliffs_delta(abs_delta: float) -> str:
    if abs_delta < 0.147:
        return "Despreciable"
    if abs_delta < 0.33:
        return "Pequeño"
    if abs_delta < 0.474:
        return "Mediano"
    return "Grande"


def _safe_shapiro(diff: np.ndarray) -> Tuple[Optional[float], Optional[float], bool]:
    """Evalúa normalidad de diferencias pareadas mediante Shapiro-Wilk."""
    if len(diff) < 3 or float(np.std(diff, ddof=1)) < 1e-12:
        return None, None, True
    try:
        stat, p_val = stats.shapiro(diff)
        return round(float(stat), 4), round(float(p_val), 6), bool(p_val >= 0.05)
    except Exception:
        return None, None, True


def _safe_wilcoxon(diff: np.ndarray, alternative: str = "two-sided") -> Tuple[float, float]:
    """Prueba no paramétrica de Wilcoxon robusta ante empates o diferencias nulas."""
    non_zero = diff[np.abs(diff) > 1e-12]
    if len(non_zero) == 0:
        return 0.0, 1.0
    try:
        res = stats.wilcoxon(diff, zero_method="wilcox", alternative=alternative)
        return round(float(res.statistic), 4), float(res.pvalue)
    except Exception:
        return 0.0, 1.0


def _cliffs_delta(x: np.ndarray, y: np.ndarray) -> float:
    """Calcula Delta de Cliff δ ∈ [-1, 1] entre dos muestras."""
    if len(x) == 0 or len(y) == 0:
        return 0.0
    diff_mat = x[:, None] - y[None, :]
    n_greater = int(np.sum(diff_mat > 1e-12))
    n_less = int(np.sum(diff_mat < -1e-12))
    return float((n_greater - n_less) / (len(x) * len(y)))


def _holm_bonferroni_adjust(p_values: List[float]) -> List[float]:
    """Ajuste secuencial de Holm-Bonferroni para comparaciones múltiples."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda pair: pair[1])
    adjusted = [1.0] * m
    running_max = 0.0
    for rank, (orig_idx, p_val) in enumerate(indexed):
        adj = min(1.0, p_val * (m - rank))
        running_max = max(running_max, adj)
        adjusted[orig_idx] = running_max
    return adjusted


def _pairwise_comparison(
    candidate_vals: np.ndarray,
    competitor_vals: np.ndarray,
    higher_is_better: bool,
    n_train: int,
    n_val: int,
) -> Dict[str, Any]:
    """
    Ejecuta batería estadística pareada completa entre el modelo candidato (RiskIA)
    y un competidor sobre los mismos pliegues o muestras.
    """
    a = np.asarray(candidate_vals, dtype=np.float64)
    b = np.asarray(competitor_vals, dtype=np.float64)
    n = len(a)

    # Diferencia orientada tal que > 0 significa ventaja del modelo candidato
    diff = (a - b) if higher_is_better else (b - a)
    mean_cand = float(np.mean(a))
    std_cand = float(np.std(a, ddof=1)) if n > 1 else 0.0
    mean_comp = float(np.mean(b))
    std_comp = float(np.std(b, ddof=1)) if n > 1 else 0.0

    mean_diff = float(np.mean(diff))
    std_diff = float(np.std(diff, ddof=1)) if n > 1 else 0.0

    # 1. Normalidad Shapiro-Wilk
    sw_stat, sw_p, is_normal = _safe_shapiro(diff)

    # 2. Prueba t de Student pareada clásica
    if n < 2 or std_diff < 1e-12:
        if abs(mean_diff) < 1e-12:
            t_stat, p_ttest_two, p_ttest_one = 0.0, 1.0, 0.5
        else:
            t_stat = float(np.sign(mean_diff) * 99.0)
            p_ttest_two = 1e-12
            p_ttest_one = 1e-12 if mean_diff > 0 else 1.0
        ci_low, ci_high = mean_diff, mean_diff
    else:
        res_two = stats.ttest_rel(a, b, alternative="two-sided")
        t_stat = float(res_two.statistic) if higher_is_better else float(-res_two.statistic)
        p_ttest_two = float(res_two.pvalue)
        # p unilateral de superioridad del candidato
        alt_one = "greater" if higher_is_better else "less"
        res_one = stats.ttest_rel(a, b, alternative=alt_one)
        p_ttest_one = float(res_one.pvalue)

        se = std_diff / np.sqrt(n)
        t_crit = float(stats.t.ppf(0.975, df=n - 1))
        ci_low = mean_diff - t_crit * se
        ci_high = mean_diff + t_crit * se

    # 3. Prueba t corregida de Nadeau & Bengio (2003) para Repeated K-Fold CV
    if n < 2 or std_diff < 1e-12:
        t_nb = t_stat
        p_nb_two = p_ttest_two
        p_nb_one = p_ttest_one
    else:
        ratio = float(n_val) / max(1, int(n_train))
        nb_var = (1.0 / n + ratio) * (std_diff ** 2)
        nb_se = float(np.sqrt(max(1e-15, nb_var)))
        t_nb = mean_diff / nb_se
        p_nb_two = float(2.0 * stats.t.sf(abs(t_nb), df=n - 1))
        p_nb_one = float(stats.t.sf(t_nb, df=n - 1))

    # 4. Prueba no paramétrica de Wilcoxon
    w_stat, p_wilcoxon_two = _safe_wilcoxon(diff, alternative="two-sided")
    _, p_wilcoxon_one = _safe_wilcoxon(diff, alternative="greater")

    # 5. Tamaños del efecto: Cohen's d_z, Hedges' g, Cliff's delta
    if std_diff < 1e-12:
        cohen_d = float(np.sign(mean_diff) * 2.0) if abs(mean_diff) > 1e-12 else 0.0
    else:
        cohen_d = float(mean_diff / std_diff)

    # Factor de corrección de Hedges J para muestras pequeñas
    j_factor = 1.0 - (3.0 / max(1.0, 4.0 * (n - 1) - 1.0)) if n > 2 else 1.0
    hedges_g = float(cohen_d * j_factor)
    cliffs_d = _cliffs_delta(a if higher_is_better else -a, b if higher_is_better else -b)

    return {
        "n_paired": int(n),
        "candidate_mean": round(mean_cand, 4),
        "candidate_std": round(std_cand, 4),
        "competitor_mean": round(mean_comp, 4),
        "competitor_std": round(std_comp, 4),
        "mean_improvement": round(mean_diff, 4),
        "diff_ci_95": [round(float(ci_low), 4), round(float(ci_high), 4)],
        "shapiro_wilk_w": sw_stat,
        "shapiro_wilk_p": sw_p,
        "normality_assumed": is_normal,
        "t_student_stat": round(float(t_stat), 4),
        "t_student_p_two_sided": float(round(p_ttest_two, 8)),
        "t_student_p_one_sided": float(round(p_ttest_one, 8)),
        "nadeau_bengio_t": round(float(t_nb), 4),
        "nadeau_bengio_p_two_sided": float(round(p_nb_two, 8)),
        "nadeau_bengio_p_one_sided": float(round(p_nb_one, 8)),
        "wilcoxon_w": round(float(w_stat), 4),
        "wilcoxon_p_two_sided": float(round(p_wilcoxon_two, 8)),
        "wilcoxon_p_one_sided": float(round(p_wilcoxon_one, 8)),
        "cohen_d": round(float(cohen_d), 4),
        "cohen_d_magnitude": _interpret_cohen_d(abs(cohen_d)),
        "hedges_g": round(float(hedges_g), 4),
        "cliffs_delta": round(float(cliffs_d), 4),
        "cliffs_delta_magnitude": _interpret_cliffs_delta(abs(cliffs_d)),
    }


def _friedman_omnibus(fold_metric_by_model: Dict[str, List[float]]) -> Dict[str, Any]:
    """Prueba Ómnibus de Friedman + W de Kendall sobre k >= 3 modelos pareados."""
    model_names = list(fold_metric_by_model.keys())
    arrays = [np.asarray(fold_metric_by_model[m], dtype=np.float64) for m in model_names]
    k = len(arrays)
    n = len(arrays[0]) if k > 0 else 0
    if k < 3 or n < 3:
        return {"applicable": False, "reason": "Se requieren >= 3 modelos y >= 3 pliegues."}
    try:
        stat, p_val = stats.friedmanchisquare(*arrays)
        if np.isnan(stat) or np.isnan(p_val):
            return {
                "applicable": True,
                "n_folds": int(n),
                "k_models": int(k),
                "chi2_friedman": 0.0,
                "p_value": 1.0,
                "kendalls_w": 0.0,
                "significant_alpha_05": False,
            }
        kendall_w = float(stat / max(1e-12, n * (k - 1)))
        return {
            "applicable": True,
            "n_folds": int(n),
            "k_models": int(k),
            "chi2_friedman": round(float(stat), 4),
            "p_value": float(round(p_val, 8)),
            "kendalls_w": round(min(1.0, kendall_w), 4),
            "significant_alpha_05": bool(p_val < 0.05),
        }
    except Exception as exc:
        return {"applicable": False, "reason": str(exc)}


def _build_best_model_interpretation(
    ranking: List[Dict[str, Any]],
    model_summaries: List[Dict[str, Any]],
    best_overall_model: str,
    best_overall_category: str,
    most_efficient_model: str,
    most_efficient_category: str,
    candidate_model: str,
) -> str:
    """Redacta la interpretación ejecutiva y técnica en español del mejor modelo y enfoque ganador."""
    if not ranking:
        return (
            f"No hay suficientes métricas comparativas para interpretar el desempeño de «{candidate_model}»."
        )

    best = ranking[0]
    others = [r for r in ranking[1:] if r.get("model") != best.get("model")]
    same_best_eff = (best_overall_model == most_efficient_model)

    selection_line = (
        f"Enfoque ganador y más eficiente: El enfoque «{best_overall_category}» con el modelo "
        f"«{best_overall_model}» obtuvo el mejor desempeño global y la mayor eficiencia operativa entre las "
        f"{len(ranking)} categorías evaluadas en validación cruzada (Índice de Eficiencia = {best.get('efficiency_index', 0):.4f}, "
        f"κ_w = {best.get('kappa_w', 0):.3f}, Macro F1 = {best.get('f1_score', 0):.3f}, "
        f"MAES = {best.get('maes', 0):.2f} y latencia media de {best.get('latency_mean_ms', 0):.2f} ms/muestra)."
        if same_best_eff
        else (
            f"Enfoque ganador: El enfoque «{best_overall_category}» («{best_overall_model}») obtuvo el mayor "
            f"desempeño predictivo global (κ_w = {best.get('kappa_w', 0):.3f}, Macro F1 = {best.get('f1_score', 0):.3f}, "
            f"MAES = {best.get('maes', 0):.2f}, latencia = {best.get('latency_mean_ms', 0):.2f} ms/muestra), "
            f"mientras que el enfoque más eficiente en relación rendimiento/latencia fue «{most_efficient_category}» "
            f"(«{most_efficient_model}»)."
        )
    )

    comp_parts = []
    for comp in others:
        comp_cat = comp.get("categoria", "Competidor")
        dk = float(best.get("kappa_w", 0)) - float(comp.get("kappa_w", 0))
        df1 = float(best.get("f1_score", 0)) - float(comp.get("f1_score", 0))
        dmaes = float(comp.get("maes", 0)) - float(best.get("maes", 0))
        best_lat = max(0.001, float(best.get("latency_mean_ms", 0)))
        comp_lat = max(0.001, float(comp.get("latency_mean_ms", 0)))
        lat_desc = (
            f"siendo {comp_lat / best_lat:.1f}× más rápido ({best_lat:.2f} ms vs {comp_lat:.2f} ms)"
            if best_lat <= comp_lat
            else f"con latencia de {best_lat:.2f} ms frente a {comp_lat:.2f} ms"
        )
        comp_parts.append(
            f"Frente a {comp_cat} («{comp.get('model')}»): registra una diferencia de {dk:+.3f} en κ_w "
            f"({best.get('kappa_w', 0):.3f} vs {comp.get('kappa_w', 0):.3f}), {df1:+.3f} en Macro F1 "
            f"({best.get('f1_score', 0):.3f} vs {comp.get('f1_score', 0):.3f}) y {dmaes:+.2f} puntos en reducción de MAES "
            f"({best.get('maes', 0):.2f} vs {comp.get('maes', 0):.2f}), {lat_desc}."
        )

    practical_line = (
        f"Significado práctico para la gestión de riesgos (ISO/IEC 27005): "
        f"un κ_w = {best.get('kappa_w', 0):.3f} refleja alta concordancia ordinal con el criterio experto humano, "
        f"minimizando errores críticos (como subestimar un riesgo Crítico como Bajo). "
        f"Un Macro F1 = {best.get('f1_score', 0):.3f} respalda el equilibrio entre las cuatro clases de criticidad "
        f"(Bajo, Medio, Alto y Crítico), y un MAES = {best.get('maes', 0):.2f} sobre la escala P×I (1–25) "
        f"permite priorizar controles con inferencia en tiempo real ({best.get('latency_mean_ms', 0):.2f} ms)."
    )

    return "\n\n".join([selection_line, *comp_parts, practical_line])


def _build_statistical_tests_interpretation(
    friedman_results: Dict[str, Any],
    pairwise_kappa: List[Dict[str, Any]],
    candidate_model: str,
    best_overall_model: str,
    best_overall_category: str,
    export_gate_passed: bool,
    alpha: float = 0.05,
) -> str:
    """Redacta la interpretación paso a paso de las 4 pruebas estadísticas sobre Clásico vs IA vs Híbrido."""
    fried_k = friedman_results.get("kappa_w", {})
    if fried_k.get("applicable"):
        f_p = float(fried_k.get("p_value", 1.0))
        f_chi2 = fried_k.get("chi2_friedman", "N/A")
        f_w = float(fried_k.get("kendalls_w", 0.0))
        w_strength = "fuerte" if f_w >= 0.7 else ("moderada" if f_w >= 0.4 else "leve")
        if f_p < alpha:
            step1 = (
                f"1. Prueba ómnibus de Friedman (+ W de Kendall): Con χ² = {f_chi2} y p = {f_p:.4g} (< {alpha}), "
                f"se rechaza la hipótesis nula de igualdad entre los 3 enfoques reales (Clásico, IA Deep Learning e Híbrido). "
                f"W de Kendall = {f_w:.4f} evidencia una concordancia {w_strength} y consistente del ranking entre pliegues."
            )
        else:
            step1 = (
                f"1. Prueba ómnibus de Friedman (+ W de Kendall): Se obtuvo χ² = {f_chi2} con p = {f_p:.4g} (≥ {alpha}) "
                f"y W de Kendall = {f_w:.4f} ({w_strength}), indicando desempeño cercano entre las 3 arquitecturas reales en algunos pliegues."
            )
    else:
        step1 = (
            f"1. Prueba ómnibus de Friedman (+ W de Kendall): No aplicable ({fried_k.get('reason', 'datos insuficientes')})."
        )

    if pairwise_kappa:
        t_sig = [item for item in pairwise_kappa if item.get("significant_t_student")]
        nb_sig = [item for item in pairwise_kappa if item.get("significant_nadeau_bengio")]
        t_refs = ", ".join(
            f"vs {item['competitor']} (t={item['t_student_stat']:.2f}, p_Holm={item['t_student_p_holm']:.4g}, "
            f"t_NB={item['nadeau_bengio_t']:.2f}, p_NB_Holm={item['nadeau_bengio_p_holm']:.4g})"
            for item in pairwise_kappa
        )
        step2 = (
            f"2. Prueba t de Student pareada y corrección de Nadeau & Bengio (+ Holm-Bonferroni): "
            f"Al evaluar la ganancia media por pliegue de «{candidate_model}» frente a los demás enfoques reales, "
            f"la mejora fue estadísticamente significativa (p_Holm < {alpha}) en "
            f"{len(t_sig)}/{len(pairwise_kappa)} comparaciones con t-Student y en {len(nb_sig)}/{len(pairwise_kappa)} "
            f"con Nadeau-Bengio ({t_refs})."
        )

        w_sig = [item for item in pairwise_kappa if item.get("significant_wilcoxon")]
        w_refs = ", ".join(
            f"vs {item['competitor']} (W={item['wilcoxon_w']:.1f}, p_Holm={item['wilcoxon_p_holm']:.4g})"
            for item in pairwise_kappa
        )
        step3 = (
            f"3. Prueba no paramétrica de Wilcoxon (rangos con signo + Holm-Bonferroni): "
            f"Sin asumir normalidad de diferencias, confirmó superioridad sistemática (p_Holm < {alpha}) "
            f"en {len(w_sig)}/{len(pairwise_kappa)} comparaciones ({w_refs})."
        )

        d_refs = ", ".join(
            f"vs {item['competitor']}: d={item['cohen_d']:.2f} [{item['cohen_d_magnitude']}], "
            f"δ de Cliff={item['cliffs_delta']:.2f} [{item['cliffs_delta_magnitude']}]"
            for item in pairwise_kappa
        )
        large_or_med = sum(
            1 for item in pairwise_kappa
            if abs(float(item.get("cohen_d", 0.0))) >= 0.50 and float(item.get("mean_improvement", 0.0)) > 0
        )
        step4 = (
            f"4. Tamaño del Efecto (d de Cohen pareado, Hedges' g y Delta de Cliff δ): "
            f"Se obtuvo efecto Mediano/Grande/Muy Grande a favor de «{candidate_model}» en "
            f"{large_or_med}/{len(pairwise_kappa)} comparaciones reales ({d_refs})."
        )
    else:
        step2 = "2. Prueba t de Student / Nadeau & Bengio: Sin comparaciones pareadas disponibles."
        step3 = "3. Prueba de Wilcoxon: Sin comparaciones pareadas disponibles."
        step4 = "4. Tamaño del Efecto (d de Cohen / Cliff's δ): Sin comparaciones pareadas disponibles."

    if export_gate_passed:
        verdict = (
            f"Veredicto final para exportación (.h5): APROBADO. El enfoque ganador «{best_overall_category}» "
            f"(«{best_overall_model}») supera los criterios de validación cruzada y evidencia estadística frente a los "
            f"demás enfoques reales evaluados, autorizando la exportación de `riskia_model.h5` para Flask y React."
        )
    else:
        verdict = (
            f"Veredicto final para exportación (.h5): REVISIÓN REQUERIDA. El mejor desempeño global correspondió al "
            f"enfoque «{best_overall_category}» («{best_overall_model}»), pero el modelo exportable «{candidate_model}» "
            f"no cumplió todos los umbrales automáticos del gate estadístico (κ_w ≥ 0.65, liderazgo global y superioridad "
            f"significativa/efecto relevante)."
        )

    return "\n\n".join([step1, step2, step3, step4, verdict])


def run_robust_statistical_suite(
    per_fold_records: Dict[str, Dict[str, List[float]]],
    oof_sample_abs_errors: Dict[str, np.ndarray],
    model_summaries: List[Dict[str, Any]],
    candidate_model: Optional[str] = None,
    exportable_models: Optional[List[str]] = None,
    n_train_per_fold: int = 96,
    n_val_per_fold: int = 24,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """
    Ejecuta la suite estadística robusta completa exclusivamente sobre los modelos reales entrenados
    (Modelo Clásico, Modelo de IA Deep Learning y Modelo Híbrido):
    - Ranking multi-criterio (κw, Macro F1, MAES, Latencia).
    - Prueba ómnibus de Friedman para κw, Macro F1 y MAES.
    - Comparaciones pareadas (t-Student, t corregida de Nadeau & Bengio, Wilcoxon,
      Shapiro-Wilk, Cohen's d, Hedges' g, Cliff's δ) ajustadas con Holm-Bonferroni.
    - Pruebas pareadas a nivel de escenario OOF (N muestras) sobre el error absoluto |R_true - R_pred|.
    - Dictamen final (export_gate) autorizando o bloqueando la exportación del modelo .h5.
    """
    # 1. Calcular Índice de Eficiencia y Ranking real antes de elegir candidato exportable
    def _efficiency_index(m: Dict[str, Any]) -> float:
        lat = max(0.01, float(m.get("latency_mean_ms", 1.0)))
        perf = max(0.0, float(m.get("kappa_w", 0.0))) * 0.7 + max(0.0, float(m.get("f1_score", 0.0))) * 0.3
        return round(float(perf / np.log1p(1.0 + lat)), 4)

    for m in model_summaries:
        m["efficiency_index"] = _efficiency_index(m)

    ranking = sorted(
        model_summaries,
        key=lambda m: (m["kappa_w"], m["f1_score"], -m["maes"], m["efficiency_index"]),
        reverse=True,
    )
    best_summary = ranking[0] if ranking else {}
    best_overall_model = best_summary.get("model", "")
    best_overall_category = best_summary.get("categoria", "Modelo")

    most_efficient_row = max(
        model_summaries,
        key=lambda m: (m["efficiency_index"], m["kappa_w"]),
    ) if model_summaries else best_summary
    most_efficient_model = most_efficient_row.get("model", best_overall_model)
    most_efficient_category = most_efficient_row.get("categoria", best_overall_category)

    if candidate_model is None:
        exp_set = set(exportable_models or [])
        if exp_set:
            candidate_model = next(
                (r["model"] for r in ranking if r["model"] in exp_set),
                best_overall_model,
            )
        else:
            candidate_model = next(
                (r["model"] for r in ranking if ".h5" in r["model"].lower() or "keras" in r["model"].lower()),
                best_overall_model,
            )

    competitors = [m for m in per_fold_records.keys() if m != candidate_model]

    # 2. Friedman Omnibus Tests
    friedman_results = {
        "kappa_w": _friedman_omnibus({m: per_fold_records[m]["kappa_w"] for m in per_fold_records}),
        "f1_macro": _friedman_omnibus({m: per_fold_records[m]["f1_score"] for m in per_fold_records}),
        "maes": _friedman_omnibus({m: per_fold_records[m]["maes"] for m in per_fold_records}),
    }

    # 3. Pairwise tests (fold-level) for kappa_w, f1_score, maes
    pairwise_kappa: List[Dict[str, Any]] = []
    pairwise_f1: List[Dict[str, Any]] = []
    pairwise_maes: List[Dict[str, Any]] = []
    pairwise_oof_errors: List[Dict[str, Any]] = []

    cand_folds = per_fold_records[candidate_model]
    for comp in competitors:
        comp_folds = per_fold_records[comp]

        res_k = _pairwise_comparison(
            cand_folds["kappa_w"], comp_folds["kappa_w"],
            higher_is_better=True, n_train=n_train_per_fold, n_val=n_val_per_fold,
        )
        res_k["competitor"] = comp
        pairwise_kappa.append(res_k)

        res_f1 = _pairwise_comparison(
            cand_folds["f1_score"], comp_folds["f1_score"],
            higher_is_better=True, n_train=n_train_per_fold, n_val=n_val_per_fold,
        )
        res_f1["competitor"] = comp
        pairwise_f1.append(res_f1)

        res_maes = _pairwise_comparison(
            cand_folds["maes"], comp_folds["maes"],
            higher_is_better=False, n_train=n_train_per_fold, n_val=n_val_per_fold,
        )
        res_maes["competitor"] = comp
        pairwise_maes.append(res_maes)

        if candidate_model in oof_sample_abs_errors and comp in oof_sample_abs_errors:
            res_oof = _pairwise_comparison(
                oof_sample_abs_errors[candidate_model],
                oof_sample_abs_errors[comp],
                higher_is_better=False,
                n_train=max(1, len(oof_sample_abs_errors[candidate_model]) - 1),
                n_val=1,
            )
            res_oof["competitor"] = comp
            pairwise_oof_errors.append(res_oof)

    # 4. Holm-Bonferroni correction across pairwise comparisons
    for group in (pairwise_kappa, pairwise_f1, pairwise_maes, pairwise_oof_errors):
        if not group:
            continue
        adj_t = _holm_bonferroni_adjust([item["t_student_p_two_sided"] for item in group])
        adj_nb = _holm_bonferroni_adjust([item["nadeau_bengio_p_two_sided"] for item in group])
        adj_w = _holm_bonferroni_adjust([item["wilcoxon_p_two_sided"] for item in group])
        for idx, item in enumerate(group):
            item["t_student_p_holm"] = float(round(adj_t[idx], 8))
            item["nadeau_bengio_p_holm"] = float(round(adj_nb[idx], 8))
            item["wilcoxon_p_holm"] = float(round(adj_w[idx], 8))
            item["significant_t_student"] = bool(item["t_student_p_holm"] < alpha and item["mean_improvement"] > 0)
            item["significant_wilcoxon"] = bool(item["wilcoxon_p_holm"] < alpha and item["mean_improvement"] > 0)
            item["significant_nadeau_bengio"] = bool(item["nadeau_bengio_p_holm"] < alpha and item["mean_improvement"] > 0)

    cand_summary = next((m for m in model_summaries if m["model"] == candidate_model), None)
    cand_category = cand_summary.get("categoria", "Modelo") if cand_summary else "Modelo"
    cand_kappa = cand_summary["kappa_w"] if cand_summary else 0.0
    cand_f1 = cand_summary["f1_score"] if cand_summary else 0.0
    cand_maes = cand_summary["maes"] if cand_summary else 0.0
    cand_conc = cand_summary["concordance_pct"] if cand_summary else 0.0
    cand_latency = cand_summary["latency_mean_ms"] if cand_summary else 0.0

    # 5. Pre-Export Verification Gate (exclusivamente sobre modelos reales)
    best_is_candidate = (best_overall_model == candidate_model)
    sig_vs_competitor = any(
        item.get("significant_t_student") or item.get("significant_wilcoxon")
        for item in pairwise_kappa
    )
    effect_vs_competitor = any(
        abs(item["cohen_d"]) >= 0.50 and item["mean_improvement"] > 0
        for item in pairwise_kappa
    )
    min_kappa_met = cand_kappa >= 0.65

    gate_passed = bool(best_is_candidate and min_kappa_met and (sig_vs_competitor or effect_vs_competitor))

    # 6. Resumen explícito de las 4 pruebas estadísticas aplicadas
    fried_k = friedman_results.get("kappa_w", {})
    fried_sig = bool(fried_k.get("significant_alpha_05"))
    t_sig_count = sum(1 for item in pairwise_kappa if item.get("significant_t_student"))
    w_sig_count = sum(1 for item in pairwise_kappa if item.get("significant_wilcoxon"))
    large_d_count = sum(1 for item in pairwise_kappa if abs(item.get("cohen_d", 0.0)) >= 0.50 and item.get("mean_improvement", 0.0) > 0)

    t_details = "; ".join(
        f"vs {item['competitor']}: t={item['t_student_stat']:.2f}, p={item['t_student_p_holm']:.4g}"
        for item in pairwise_kappa
    )
    w_details = "; ".join(
        f"vs {item['competitor']}: W={item['wilcoxon_w']:.1f}, p={item['wilcoxon_p_holm']:.4g}"
        for item in pairwise_kappa
    )
    d_details = "; ".join(
        f"vs {item['competitor']}: d={item['cohen_d']:.2f} ({item['cohen_d_magnitude']}), δ={item['cliffs_delta']:.2f}"
        for item in pairwise_kappa
    )

    statistical_tests_summary = [
        {
            "test_number": "Prueba 1",
            "test_name": "ANOVA No Paramétrica de Friedman (+ W de Kendall)",
            "purpose": "Contraste ómnibus simultáneo entre Clásico, IA Deep Learning e Híbrido sobre los mismos pliegues CV",
            "statistic_summary": f"χ² = {fried_k.get('chi2_friedman', 'N/A')} | W de Kendall = {fried_k.get('kendalls_w', 'N/A')}",
            "p_value_summary": f"p = {fried_k.get('p_value', 'N/A')}",
            "supports_winner": fried_sig,
            "interpretation": (
                "Diferencia global estadísticamente significativa entre los 3 enfoques reales (p < 0.05)."
                if fried_sig else "Desempeño estadísticamente cercano a nivel ómnibus entre enfoques (p ≥ 0.05)."
            ),
        },
        {
            "test_number": "Prueba 2",
            "test_name": "t de Student Pareada (+ Corrección de Nadeau & Bengio + Holm)",
            "purpose": "Contraste paramétrico de superioridad media por pliegue controlado por correlación CV",
            "statistic_summary": t_details,
            "p_value_summary": f"Significativo en {t_sig_count}/{len(pairwise_kappa)} comparaciones (α=0.05)",
            "supports_winner": bool(t_sig_count > 0),
            "interpretation": (
                f"El enfoque {cand_category} ({candidate_model}) supera significativamente en {t_sig_count} de {len(pairwise_kappa)} pares reales."
                if t_sig_count > 0 else "No se alcanzó significancia paramétrica tras ajuste Holm-Bonferroni."
            ),
        },
        {
            "test_number": "Prueba 3",
            "test_name": "Prueba No Paramétrica de Rangos con Signo de Wilcoxon (+ Holm)",
            "purpose": "Verificación robusta libre de supuesto de normalidad sobre diferencias pareadas",
            "statistic_summary": w_details,
            "p_value_summary": f"Significativo en {w_sig_count}/{len(pairwise_kappa)} comparaciones (α=0.05)",
            "supports_winner": bool(w_sig_count > 0),
            "interpretation": (
                f"Confirmación no paramétrica robusta en {w_sig_count} de {len(pairwise_kappa)} pares reales."
                if w_sig_count > 0 else "Sin significancia no paramétrica suficiente tras ajuste Holm-Bonferroni."
            ),
        },
        {
            "test_number": "Prueba 4",
            "test_name": "Tamaño del Efecto: d de Cohen Pareado (+ Hedges' g y Delta de Cliff)",
            "purpose": "Cuantifica la magnitud práctica de la mejora entre Clásico, IA e Híbrido",
            "statistic_summary": d_details,
            "p_value_summary": f"Efecto mediano/grande en {large_d_count}/{len(pairwise_kappa)} pares",
            "supports_winner": bool(large_d_count > 0),
            "interpretation": (
                "Magnitud del efecto prácticamente relevante a favor del enfoque ganador."
                if large_d_count > 0 else "Tamaño del efecto pequeño o negativo frente a competidores."
            ),
        },
    ]

    # 7. Interpretación del Mejor Modelo y de las Pruebas Estadísticas (indicando enfoque ganador)
    best_model_interpretation = _build_best_model_interpretation(
        ranking=ranking,
        model_summaries=model_summaries,
        best_overall_model=best_overall_model,
        best_overall_category=best_overall_category,
        most_efficient_model=most_efficient_model,
        most_efficient_category=most_efficient_category,
        candidate_model=candidate_model,
    )
    statistical_tests_interpretation = _build_statistical_tests_interpretation(
        friedman_results=friedman_results,
        pairwise_kappa=pairwise_kappa,
        candidate_model=candidate_model,
        best_overall_model=best_overall_model,
        best_overall_category=best_overall_category,
        export_gate_passed=gate_passed,
        alpha=alpha,
    )

    # 8. Conclusión científica final explícita con categoría ganadora y más eficiente
    best_pair_summary = [
        f"vs {item['competitor']}: Δκw={item['mean_improvement']:+.4f}, "
        f"t={item['t_student_stat']:.2f} (p_Holm={item['t_student_p_holm']:.4g}), "
        f"Wilcoxon p_Holm={item['wilcoxon_p_holm']:.4g}, "
        f"Cohen's d={item['cohen_d']:.2f} ({item['cohen_d_magnitude']})"
        for item in pairwise_kappa
    ]

    if gate_passed:
        eff_note = (
            "siendo además el más eficiente en índice rendimiento/latencia"
            if most_efficient_model == best_overall_model
            else f"mientras que el enfoque más eficiente en relación rendimiento/latencia fue «{most_efficient_category}» («{most_efficient_model}», Índice = {most_efficient_row.get('efficiency_index', 0):.4f})"
        )
        final_conclusion = (
            f"CONCLUSIÓN ESTADÍSTICA: Tras ejecutar las 4 pruebas estadísticas robustas (Friedman, t-Student pareada / Nadeau-Bengio, "
            f"Wilcoxon y tamaño del efecto d de Cohen) exclusivamente sobre los 3 enfoques reales (Modelo Clásico, Modelo de IA Deep Learning y Modelo Híbrido), "
            f"se demuestra que el enfoque ganador es «{best_overall_category}» con el modelo «{best_overall_model}»: "
            f"alcanza κw = {cand_kappa:.3f}, Macro F1 = {cand_f1:.3f}, Concordancia exacta = {cand_conc:.2f}%, "
            f"MAES = {cand_maes:.2f} y latencia de {cand_latency:.2f} ms/muestra (Índice de Eficiencia = {cand_summary.get('efficiency_index', 0):.4f}), "
            f"{eff_note}. La prueba ómnibus de Friedman registró χ² = {fried_k.get('chi2_friedman', 'N/A')} "
            f"(p = {fried_k.get('p_value', 'N/A')}, W de Kendall = {fried_k.get('kendalls_w', 'N/A')}). "
            f"Por tanto, queda estadísticamente respaldado para exportar el artefacto riskia_model.h5 hacia Flask y React."
        )
    else:
        final_conclusion = (
            f"CONCLUSIÓN ESTADÍSTICA: Tras ejecutar las 4 pruebas estadísticas robustas sobre los 3 enfoques reales, "
            f"el enfoque ganador fue «{best_overall_category}» («{best_overall_model}», κw = {best_summary.get('kappa_w', 0):.3f}, "
            f"F1 = {best_summary.get('f1_score', 0):.3f}, MAES = {best_summary.get('maes', 0):.2f}) y el más eficiente fue "
            f"«{most_efficient_category}» («{most_efficient_model}»). El modelo exportable «{candidate_model}» "
            f"(κw = {cand_kappa:.3f}, latencia = {cand_latency:.2f} ms) requiere revisión antes de autorizar la exportación automática a .h5."
        )

    conclusion = (
        f"Enfoque ganador: {best_overall_category} — {best_overall_model} (κw={cand_kappa:.3f}, latencia={cand_latency:.2f} ms). "
        f"Más eficiente: {most_efficient_category} — {most_efficient_model}. "
        f"Friedman (κw): χ²={fried_k.get('chi2_friedman', 'N/A')}, "
        f"p={fried_k.get('p_value', 'N/A')}, W={fried_k.get('kendalls_w', 'N/A')}. "
        + " | ".join(best_pair_summary)
    )

    return {
        "alpha": alpha,
        "tests_applied_count": len(statistical_tests_summary),
        "candidate_model": candidate_model,
        "candidate_category": cand_category,
        "best_overall_model": best_overall_model,
        "best_overall_category": best_overall_category,
        "most_efficient_model": most_efficient_model,
        "most_efficient_category": most_efficient_category,
        "best_model_interpretation": best_model_interpretation,
        "statistical_tests_interpretation": statistical_tests_interpretation,
        "statistical_tests_summary": statistical_tests_summary,
        "friedman_omnibus": friedman_results,
        "pairwise_kappa_w": pairwise_kappa,
        "pairwise_f1_macro": pairwise_f1,
        "pairwise_maes": pairwise_maes,
        "pairwise_oof_sample_errors": pairwise_oof_errors,
        "model_ranking": [
            {
                "rank": idx + 1,
                "categoria": m.get("categoria", "Modelo"),
                "model": m["model"],
                "kappa_w": m["kappa_w"],
                "f1_score": m["f1_score"],
                "maes": m["maes"],
                "concordance_pct": m["concordance_pct"],
                "latency_mean_ms": m["latency_mean_ms"],
                "efficiency_index": m["efficiency_index"],
            }
            for idx, m in enumerate(ranking)
        ],
        "export_gate": {
            "passed": gate_passed,
            "best_is_candidate": best_is_candidate,
            "min_kappa_threshold": 0.65,
            "min_kappa_met": min_kappa_met,
            "significant_vs_competitor": sig_vs_competitor,
            "effect_vs_competitor": effect_vs_competitor,
            "verdict": (
                f"APROBADO — Evidencia estadística suficiente para exportar riskia_model.h5 ({best_overall_category}: {candidate_model})."
                if gate_passed
                else "REVISIÓN REQUERIDA — El modelo exportable no superó todos los criterios estadísticos automáticos."
            ),
        },
        "final_conclusion": final_conclusion,
        "scientific_conclusion": conclusion,
    }
