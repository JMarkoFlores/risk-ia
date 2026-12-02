# -*- coding: utf-8 -*-
"""
Motor de Entrenamiento, Validación Cruzada, Optimización Bayesiana (Optuna),
Pruebas Estadísticas Robustas, Explicabilidad (XAI) y Exportación de Modelo .h5 para RiskIA.
Implementa las Tablas 1 a 5 de articulo/RESULTADOS_PROMPTS.docx.
"""
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import optuna
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    cohen_kappa_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedKFold

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, regularizers

from engine.config import (
    ARTIFACTS_SCHEMA_VERSION,
    CV_RESULTS_PATH,
    EXPORTABLE_MODEL_NAMES,
    H5_MODEL_PATH,
    METADATA_PATH,
    MODEL_SPECS,
    MODELS_DIR,
    OPTUNA_RESULTS_PATH,
    PREPROCESSOR_PATH,
    CrossValidationParams,
    HyperparameterSearchParams,
    TrainingInitialParams,
    deterministic_score_and_level,
    score_to_ordinal_level,
)
from engine.etl import (
    RiskFeaturePreprocessor,
    load_corpus_dataframe,
)
from engine.statistical_tests import run_robust_statistical_suite

optuna.logging.set_verbosity(optuna.logging.WARNING)

ProgressCallback = Optional[Callable[[int, str], None]]


class _InferenceCache:
    model: Any = None
    preprocessor: Optional[RiskFeaturePreprocessor] = None
    mtime: float = 0.0


_inf_cache = _InferenceCache()


def set_reproducibility(seed: int = 42) -> None:
    np.random.seed(seed)
    tf.random.set_seed(seed)


def _emit_progress(cb: ProgressCallback, pct: int, message: str) -> None:
    if cb is not None:
        try:
            cb(max(0, min(100, int(pct))), message)
        except Exception:
            pass


def compute_symbolic_rule_priors(df: pd.DataFrame) -> np.ndarray:
    """
    Motor simbólico de reglas expertas ISO/IEC 27005 para el Modelo Híbrido Neuro-Simbólico.
    Calcula un vector determinista de 10 dimensiones (5 probabilidades previas para P=1..5
    y 5 para I=1..5) usando exclusivamente atributos de entrada (sin fuga de etiquetas).
    """
    n = len(df)
    if n == 0:
        return np.zeros((0, 10), dtype=np.float32)

    vuln_sevs = df["vulnerability_severity"].fillna("Media").astype(str).str.lower().tolist()
    vuln_names = df["vulnerability_name"].fillna("").astype(str).str.lower().tolist()
    threat_sources = df["threat_source"].fillna("Externa").astype(str).str.lower().tolist()
    threat_names = df["threat_name"].fillna("").astype(str).str.lower().tolist()
    controls_list = df["existing_controls"].fillna("").astype(str).str.lower().tolist()
    asset_classes = df["asset_classification"].fillna("Uso Interno").astype(str).str.lower().tolist()
    scenarios = df["scenario"].fillna("").astype(str).str.lower().tolist()
    consequences = df["consequences"].fillna("").astype(str).str.lower().tolist()
    c_vals = df["confidentiality"].fillna(3).astype(int).tolist()
    i_vals = df["integrity"].fillna(3).astype(int).tolist()
    a_vals = df["availability"].fillna(3).astype(int).tolist()

    ctrl_keywords = ("waf", "mfa", "edr", "siem", "firewall", "vlan", "tls", "cifrado", "parche", "rbac", "backup", "cdn")
    exposure_keywords = ("internet", "expuest", "api", "gateway", "pasarela", "públic", "public", "remoto")
    regulated_keywords = ("pii", "pci", "gdpr", "financ", "tarjeta", "clientes", "regulad", "secreto")

    bins = np.array([1.0, 2.0, 3.0, 4.0, 5.0], dtype=np.float32)
    sigma2 = 2.0 * (0.75 ** 2)
    priors = np.zeros((n, 10), dtype=np.float32)

    for idx in range(n):
        v_sev = vuln_sevs[idx]
        v_name = vuln_names[idx]
        t_src = threat_sources[idx]
        t_name = threat_names[idx]
        ctrls = controls_list[idx]
        a_cls = asset_classes[idx]
        txt = f"{v_name} {t_name} {scenarios[idx]} {consequences[idx]}"

        p_score = 3.0
        if "crít" in v_sev or "crit" in v_sev:
            p_score += 1.4
        elif "alta" in v_sev:
            p_score += 0.8
        elif "baja" in v_sev:
            p_score -= 1.2

        if "extern" in t_src:
            p_score += 0.35
        elif "ambient" in t_src:
            p_score -= 0.55

        if any(k in txt for k in ("rce", "inyección", "inyec", "ransomware", "defecto", "sql")):
            p_score += 0.4
        if any(k in txt for k in exposure_keywords):
            p_score += 0.25

        if "ninguno" in ctrls or "sin control" in ctrls or "sin waf" in ctrls or "ausencia" in ctrls:
            p_score += 0.55
        else:
            hits = sum(1 for kw in ctrl_keywords if kw in ctrls)
            p_score -= min(1.05, 0.30 * hits)

        p_score = float(np.clip(p_score, 1.0, 5.0))

        c_v, i_v, a_v = c_vals[idx], i_vals[idx], a_vals[idx]
        cia_mean = (c_v + i_v + a_v) / 3.0
        cia_max = float(max(c_v, i_v, a_v))
        i_score = 0.55 * cia_max + 0.45 * cia_mean
        if "crít" in a_cls or "crit" in a_cls or "restring" in a_cls:
            i_score += 0.35
        elif "confid" in a_cls:
            i_score += 0.10
        elif "públic" in a_cls or "public" in a_cls:
            i_score -= 0.40
        if any(k in txt for k in regulated_keywords):
            i_score += 0.20
        i_score = float(np.clip(i_score, 1.0, 5.0))

        p_logits = -((bins - p_score) ** 2) / sigma2
        p_probs = np.exp(p_logits - np.max(p_logits))
        p_probs /= np.sum(p_probs)

        i_logits = -((bins - i_score) ** 2) / sigma2
        i_probs = np.exp(i_logits - np.max(i_logits))
        i_probs /= np.sum(i_probs)

        priors[idx, :5] = p_probs.astype(np.float32)
        priors[idx, 5:] = i_probs.astype(np.float32)

    return priors


def _compile_riskia_optimizer(
    learning_rate: float,
    total_steps: int,
    warmup_ratio: float,
    weight_decay: float,
    gradient_clip_norm: float,
) -> keras.optimizers.Optimizer:
    warmup_steps = max(1, int(total_steps * warmup_ratio))
    decay_steps = max(warmup_steps + 1, total_steps)
    lr_schedule = keras.optimizers.schedules.CosineDecay(
        initial_learning_rate=float(learning_rate) * 0.1,
        decay_steps=decay_steps,
        alpha=0.05,
        warmup_target=float(learning_rate),
        warmup_steps=warmup_steps,
    )
    return keras.optimizers.AdamW(
        learning_rate=lr_schedule,
        weight_decay=float(weight_decay),
        beta_1=0.9,
        beta_2=0.999,
        clipnorm=float(gradient_clip_norm),
    )


def build_deep_learning_keras_model(
    input_dim: int,
    learning_rate: float = 3e-3,
    l2_reg: float = 1e-3,
    dropout_rate: float = 0.15,
    hidden_units: int = 96,
    total_steps: int = 240,
    warmup_ratio: float = 0.10,
    weight_decay: float = 0.01,
    gradient_clip_norm: float = 1.0,
) -> keras.Model:
    """
    Construye el Modelo de IA (Deep Learning puro): Red Neuronal Profunda en Keras (.h5)
    entrenada directamente con las features del dataset, sin reglas heurísticas simbólicas.
    """
    inputs = keras.Input(shape=(input_dim,), name="risk_features")
    x = layers.Dense(
        hidden_units,
        activation="relu",
        kernel_regularizer=regularizers.l2(l2_reg),
        name="dl_dense_1",
    )(inputs)
    x = layers.LayerNormalization(name="dl_ln_1")(x)
    x = layers.Dropout(dropout_rate, name="dl_dropout_1")(x)

    x = layers.Dense(
        max(32, hidden_units // 2),
        activation="relu",
        kernel_regularizer=regularizers.l2(l2_reg),
        name="dl_dense_2",
    )(x)
    x = layers.LayerNormalization(name="dl_ln_2")(x)
    x = layers.Dropout(max(0.05, dropout_rate * 0.5), name="dl_dropout_2")(x)

    x = layers.Dense(
        32,
        activation="relu",
        kernel_regularizer=regularizers.l2(l2_reg),
        name="dl_dense_3",
    )(x)

    prob_out = layers.Dense(5, activation="softmax", name="prob_out")(x)
    impact_out = layers.Dense(5, activation="softmax", name="impact_out")(x)

    model = keras.Model(inputs=inputs, outputs=[prob_out, impact_out], name="RiskIA_DeepLearning_MLP")
    optimizer = _compile_riskia_optimizer(learning_rate, total_steps, warmup_ratio, weight_decay, gradient_clip_norm)
    model.compile(
        optimizer=optimizer,
        loss={
            "prob_out": "sparse_categorical_crossentropy",
            "impact_out": "sparse_categorical_crossentropy",
        },
        metrics={"prob_out": "accuracy", "impact_out": "accuracy"},
    )
    return model


def build_hybrid_neurosymbolic_keras_model(
    input_dim: int,
    symbolic_dim: int = 10,
    learning_rate: float = 3e-3,
    l2_reg: float = 1e-3,
    dropout_rate: float = 0.15,
    hidden_units: int = 96,
    total_steps: int = 240,
    warmup_ratio: float = 0.10,
    weight_decay: float = 0.01,
    gradient_clip_norm: float = 1.0,
) -> keras.Model:
    """
    Construye el Modelo Híbrido Neuro-Simbólico exportable a HDF5 (.h5):
    combina una rama neuronal profunda sobre features del corpus con una rama simbólica
    de reglas expertas ISO/IEC 27005 mediante fusión residual entrenable.
    """
    feat_inputs = keras.Input(shape=(input_dim,), name="risk_features")
    sym_inputs = keras.Input(shape=(symbolic_dim,), name="symbolic_rules")

    # Rama neuronal profunda
    nx = layers.Dense(
        hidden_units,
        activation="relu",
        kernel_regularizer=regularizers.l2(l2_reg),
        name="hyb_neural_1",
    )(feat_inputs)
    nx = layers.LayerNormalization(name="hyb_ln_1")(nx)
    nx = layers.Dropout(dropout_rate, name="hyb_dropout_1")(nx)
    nx = layers.Dense(
        max(32, hidden_units // 2),
        activation="relu",
        kernel_regularizer=regularizers.l2(l2_reg),
        name="hyb_neural_2",
    )(nx)
    nx = layers.Dropout(max(0.05, dropout_rate * 0.5), name="hyb_dropout_2")(nx)

    # Rama simbólica ISO/IEC 27005
    sx = layers.Dense(
        16,
        activation="tanh",
        kernel_regularizer=regularizers.l2(l2_reg),
        name="hyb_symbolic_proj",
    )(sym_inputs)

    # Fusión neuro-simbólica + prior residual entrenable
    fused = layers.Concatenate(name="hyb_concat")([nx, sx])
    fused = layers.Dense(
        32,
        activation="relu",
        kernel_regularizer=regularizers.l2(l2_reg),
        name="hyb_fusion_dense",
    )(fused)
    fused = layers.LayerNormalization(name="hyb_fusion_ln")(fused)
    fused = layers.Dropout(max(0.05, dropout_rate * 0.5), name="hyb_fusion_drop")(fused)

    prob_neural_logits = layers.Dense(5, name="prob_neural_logits")(fused)
    impact_neural_logits = layers.Dense(5, name="impact_neural_logits")(fused)

    prob_sym_logits = layers.Dense(5, kernel_regularizer=regularizers.l2(l2_reg), name="prob_sym_logits")(sym_inputs)
    impact_sym_logits = layers.Dense(5, kernel_regularizer=regularizers.l2(l2_reg), name="impact_sym_logits")(sym_inputs)

    prob_sum = layers.Add(name="prob_fusion_add")([prob_neural_logits, prob_sym_logits])
    impact_sum = layers.Add(name="impact_fusion_add")([impact_neural_logits, impact_sym_logits])

    prob_out = layers.Activation("softmax", name="prob_out")(prob_sum)
    impact_out = layers.Activation("softmax", name="impact_out")(impact_sum)

    model = keras.Model(
        inputs=[feat_inputs, sym_inputs],
        outputs=[prob_out, impact_out],
        name="RiskIA_Hybrid_NeuroSymbolic",
    )
    optimizer = _compile_riskia_optimizer(learning_rate, total_steps, warmup_ratio, weight_decay, gradient_clip_norm)
    model.compile(
        optimizer=optimizer,
        loss={
            "prob_out": "sparse_categorical_crossentropy",
            "impact_out": "sparse_categorical_crossentropy",
        },
        metrics={"prob_out": "accuracy", "impact_out": "accuracy"},
    )
    return model


def build_riskia_keras_model(
    input_dim: int,
    learning_rate: float = 3e-3,
    l2_reg: float = 1e-3,
    dropout_rate: float = 0.15,
    hidden_units: int = 96,
    total_steps: int = 240,
    warmup_ratio: float = 0.10,
    weight_decay: float = 0.01,
    gradient_clip_norm: float = 1.0,
) -> keras.Model:
    """Alias compatible hacia el constructor Deep Learning puro."""
    return build_deep_learning_keras_model(
        input_dim=input_dim,
        learning_rate=learning_rate,
        l2_reg=l2_reg,
        dropout_rate=dropout_rate,
        hidden_units=hidden_units,
        total_steps=total_steps,
        warmup_ratio=warmup_ratio,
        weight_decay=weight_decay,
        gradient_clip_norm=gradient_clip_norm,
    )


def _fit_keras_fast(
    model: keras.Model,
    X_tr: Any,
    y_p_tr: np.ndarray,
    y_i_tr: np.ndarray,
    X_val: Any,
    y_p_val: np.ndarray,
    y_i_val: np.ndarray,
    epochs: int,
    batch_size: int,
    patience: int = 8,
    seed: int = 42,
) -> Dict[str, List[float]]:
    """
    Entrenamiento eager con tf.GradientTape para evitar el retracing de @tf.function
    en decenas de pliegues/trials sobre corpus medianos o pequeños (N <= 1000).
    Soporta modelos de 1 entrada (X) o 2 entradas ([X, R_simbolico]).
    """
    is_multi = isinstance(X_tr, (tuple, list))
    n_tr = len(X_tr[0]) if is_multi else len(X_tr)

    if n_tr > 1000:
        es = keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=patience,
            restore_best_weights=True,
        )
        fit_x = list(X_tr) if is_multi else X_tr
        val_x = list(X_val) if is_multi else X_val
        hist = model.fit(
            fit_x,
            {"prob_out": y_p_tr, "impact_out": y_i_tr},
            validation_data=(val_x, {"prob_out": y_p_val, "impact_out": y_i_val}),
            epochs=epochs,
            batch_size=batch_size,
            callbacks=[es],
            verbose=0,
        )
        return {
            "loss": [float(v) for v in hist.history.get("loss", [])],
            "val_loss": [float(v) for v in hist.history.get("val_loss", [])],
        }

    rng = np.random.default_rng(seed)
    if is_multi:
        X_tr_tf = [tf.convert_to_tensor(arr, dtype=tf.float32) for arr in X_tr]
        X_val_tf = [tf.convert_to_tensor(arr, dtype=tf.float32) for arr in X_val]
    else:
        X_tr_tf = tf.convert_to_tensor(X_tr, dtype=tf.float32)
        X_val_tf = tf.convert_to_tensor(X_val, dtype=tf.float32)
    y_p_tr_tf = tf.convert_to_tensor(y_p_tr, dtype=tf.int32)
    y_i_tr_tf = tf.convert_to_tensor(y_i_tr, dtype=tf.int32)
    y_p_val_tf = tf.convert_to_tensor(y_p_val, dtype=tf.int32)
    y_i_val_tf = tf.convert_to_tensor(y_i_val, dtype=tf.int32)

    optimizer = model.optimizer
    best_val_loss = float("inf")
    best_weights = model.get_weights()
    wait = 0
    loss_hist: List[float] = []
    val_loss_hist: List[float] = []

    for _ in range(epochs):
        perm = rng.permutation(n_tr)
        epoch_losses = []
        for start in range(0, n_tr, batch_size):
            batch_idx = perm[start:start + batch_size]
            xb = [tf.gather(t, batch_idx) for t in X_tr_tf] if is_multi else tf.gather(X_tr_tf, batch_idx)
            ypb = tf.gather(y_p_tr_tf, batch_idx)
            yib = tf.gather(y_i_tr_tf, batch_idx)

            with tf.GradientTape() as tape:
                p_pred, i_pred = model(xb, training=True)
                lp = tf.reduce_mean(keras.losses.sparse_categorical_crossentropy(ypb, p_pred))
                li = tf.reduce_mean(keras.losses.sparse_categorical_crossentropy(yib, i_pred))
                reg_loss = tf.add_n(model.losses) if model.losses else 0.0
                total_loss = lp + li + reg_loss

            grads = tape.gradient(total_loss, model.trainable_variables)
            optimizer.apply_gradients(zip(grads, model.trainable_variables))
            epoch_losses.append(float(total_loss.numpy()))

        p_val, i_val = model(X_val_tf, training=False)
        vp = tf.reduce_mean(keras.losses.sparse_categorical_crossentropy(y_p_val_tf, p_val))
        vi = tf.reduce_mean(keras.losses.sparse_categorical_crossentropy(y_i_val_tf, i_val))
        v_reg = tf.add_n(model.losses) if model.losses else 0.0
        val_loss = float((vp + vi + v_reg).numpy())

        loss_hist.append(float(np.mean(epoch_losses)) if epoch_losses else val_loss)
        val_loss_hist.append(val_loss)

        if val_loss < best_val_loss - 1e-4:
            best_val_loss = val_loss
            best_weights = model.get_weights()
            wait = 0
        else:
            wait += 1
            if wait >= patience:
                break

    model.set_weights(best_weights)
    return {"loss": loss_hist, "val_loss": val_loss_hist}


def _bootstrap_kappa_ci(
    y_true_ord: np.ndarray,
    y_pred_ord: np.ndarray,
    n_boot: int = 300,
    seed: int = 42,
) -> Tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(y_true_ord)
    kappas = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        yt = y_true_ord[idx]
        yp = y_pred_ord[idx]
        if len(np.unique(yt)) > 1 and len(np.unique(yp)) > 1:
            kappas.append(cohen_kappa_score(yt, yp, weights="quadratic"))
    if not kappas:
        return 0.0, 0.0
    return float(np.percentile(kappas, 2.5)), float(np.percentile(kappas, 97.5))


def _compute_metrics_summary(
    y_true_p: np.ndarray,
    y_true_i: np.ndarray,
    y_pred_p: np.ndarray,
    y_pred_i: np.ndarray,
    latencies_ms: List[float],
    model_label: str,
    source: str = "Validación Cruzada 5×3 (Live)",
    categoria: str = "Modelo",
) -> Dict[str, Any]:
    true_scores = y_true_p * y_true_i
    pred_scores = y_pred_p * y_pred_i

    true_ord = np.array([score_to_ordinal_level(int(s)) for s in true_scores])
    pred_ord = np.array([score_to_ordinal_level(int(s)) for s in pred_scores])

    precision = float(precision_score(true_ord, pred_ord, average="macro", zero_division=0))
    recall = float(recall_score(true_ord, pred_ord, average="macro", zero_division=0))
    f1 = float(f1_score(true_ord, pred_ord, average="macro", zero_division=0))
    concordance = float(np.mean(true_scores == pred_scores) * 100.0)
    ord_acc = float(np.mean(true_ord == pred_ord) * 100.0)
    kappa = float(cohen_kappa_score(true_ord, pred_ord, weights="quadratic"))
    ci_low, ci_high = _bootstrap_kappa_ci(true_ord, pred_ord, n_boot=300, seed=42)
    maes = float(np.mean(np.abs(true_scores - pred_scores)))
    mae_p = float(np.mean(np.abs(y_true_p - y_pred_p)))
    mae_i = float(np.mean(np.abs(y_true_i - y_pred_i)))
    lat_mean = float(np.mean(latencies_ms)) if latencies_ms else 0.0
    lat_std = float(np.std(latencies_ms)) if latencies_ms else 0.0
    cm = confusion_matrix(true_ord, pred_ord, labels=[0, 1, 2, 3]).tolist()

    return {
        "categoria": categoria,
        "model": model_label,
        "source": source,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1_score": round(f1, 3),
        "concordance_pct": round(concordance, 2),
        "ordinal_accuracy_pct": round(ord_acc, 2),
        "kappa_w": round(kappa, 3),
        "kappa_ci": f"[{ci_low:.3f}, {ci_high:.3f}]",
        "kappa_ci_low": round(ci_low, 3),
        "kappa_ci_high": round(ci_high, 3),
        "maes": round(maes, 2),
        "mae_probability": round(mae_p, 3),
        "mae_impact": round(mae_i, 3),
        "latency_ms": f"{lat_mean:.2f} ± {lat_std:.2f}",
        "latency_mean_ms": round(lat_mean, 3),
        "confusion_matrix": cm,
    }


def _score_fold_metrics(
    y_true_p: np.ndarray,
    y_true_i: np.ndarray,
    y_pred_p: np.ndarray,
    y_pred_i: np.ndarray,
    latency_ms: float,
) -> Dict[str, float]:
    true_scores = y_true_p * y_true_i
    pred_scores = y_pred_p * y_pred_i
    true_ord = np.array([score_to_ordinal_level(int(s)) for s in true_scores])
    pred_ord = np.array([score_to_ordinal_level(int(s)) for s in pred_scores])
    return {
        "kappa_w": float(cohen_kappa_score(true_ord, pred_ord, weights="quadratic")),
        "f1_score": float(f1_score(true_ord, pred_ord, average="macro", zero_division=0)),
        "maes": float(np.mean(np.abs(true_scores - pred_scores))),
        "concordance_pct": float(np.mean(true_scores == pred_scores) * 100.0),
        "latency_ms": float(latency_ms),
    }


def run_optuna_optimization(
    df: Optional[pd.DataFrame] = None,
    n_trials: int = 20,
    max_epochs_per_trial: int = 40,
    progress_cb: ProgressCallback = None,
) -> Dict[str, Any]:
    """
    Optimización Bayesiana (TPE + MedianPruner) sobre CV estratificada de 5 pliegues.
    Precalcula las transformaciones por pliegue (anti data leakage) y entrena con
    _fit_keras_fast para completar en segundos en lugar de >10 minutos.
    """
    t_start = time.perf_counter()
    set_reproducibility(42)
    if df is None:
        df = load_corpus_dataframe()

    search_cfg = HyperparameterSearchParams(n_trials=n_trials)
    y_p = df["human_probability"].values.astype(int) - 1
    y_i = df["human_impact"].values.astype(int) - 1
    y_ord = df["human_ordinal_class"].values.astype(int)

    _emit_progress(progress_cb, 5, "Preparando particiones estratificadas anti-leakage (5-Fold)...")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    prepared_folds = []
    for tr_idx, val_idx in skf.split(df, y_ord):
        prep = RiskFeaturePreprocessor(random_state=42)
        X_tr = prep.fit_transform(df.iloc[tr_idx])
        X_val = prep.transform(df.iloc[val_idx])
        prepared_folds.append((
            X_tr, X_val,
            y_p[tr_idx], y_i[tr_idx],
            y_p[val_idx], y_i[val_idx],
            y_ord[val_idx],
        ))

    trials_log: List[Dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        lr = trial.suggest_float("learning_rate", search_cfg.lr_min, search_cfg.lr_max, log=True)
        l2_reg = trial.suggest_float("l2_reg", search_cfg.l2_min, search_cfg.l2_max, log=True)
        dropout = trial.suggest_float("dropout", search_cfg.dropout_min, search_cfg.dropout_max)
        hidden_units = trial.suggest_categorical("hidden_units", [64, 96, 128])
        batch_size = trial.suggest_categorical("batch_size", [16, 32])
        llm_temp = trial.suggest_float("llm_temperature", search_cfg.llm_temp_min, search_cfg.llm_temp_max)
        _ = llm_temp  # Trazabilidad del espacio de Tabla 3

        pct = 10 + int((trial.number / max(1, n_trials)) * 85)
        _emit_progress(progress_cb, pct, f"Optuna TPE: ejecutando ensayo {trial.number + 1}/{n_trials}...")

        fold_kappas = []
        for fold_idx, (X_tr, X_val, yp_tr, yi_tr, yp_val, yi_val, ord_val) in enumerate(prepared_folds):
            steps_per_epoch = max(1, len(X_tr) // batch_size)
            model = build_riskia_keras_model(
                input_dim=X_tr.shape[1],
                learning_rate=lr,
                l2_reg=l2_reg,
                dropout_rate=dropout,
                hidden_units=hidden_units,
                total_steps=steps_per_epoch * max_epochs_per_trial,
            )
            _fit_keras_fast(
                model,
                X_tr, yp_tr, yi_tr,
                X_val, yp_val, yi_val,
                epochs=max_epochs_per_trial,
                batch_size=batch_size,
                patience=7,
                seed=42 + fold_idx,
            )

            p_probs, i_probs = model(X_val, training=False)
            pred_p = np.argmax(p_probs.numpy(), axis=1) + 1
            pred_i = np.argmax(i_probs.numpy(), axis=1) + 1
            pred_ord = np.array([score_to_ordinal_level(int(p * i)) for p, i in zip(pred_p, pred_i)])

            kappa = float(cohen_kappa_score(ord_val, pred_ord, weights="quadratic"))
            fold_kappas.append(kappa)
            del model

            trial.report(float(np.mean(fold_kappas)), step=fold_idx)
            if trial.should_prune():
                raise optuna.TrialPruned()

        return float(np.mean(fold_kappas))

    sampler = optuna.samplers.TPESampler(seed=42, n_startup_trials=min(8, max(2, n_trials // 3)))
    pruner = optuna.pruners.MedianPruner(n_startup_trials=4, n_warmup_steps=1)
    study = optuna.create_study(direction="maximize", sampler=sampler, pruner=pruner)
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)

    for t in study.trials:
        trials_log.append({
            "trial": t.number,
            "state": t.state.name,
            "kappa_w": round(float(t.value), 4) if t.value is not None else None,
            "params": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in t.params.items()},
        })

    try:
        importances = optuna.importance.get_param_importances(study)
        importances = {k: round(float(v), 4) for k, v in importances.items()}
    except Exception:
        importances = {}

    best_params = dict(study.best_params)
    best_params["llm_temperature_production"] = 0.0
    duration_sec = round(time.perf_counter() - t_start, 2)

    result = {
        "status": "SUCCESS",
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": duration_sec,
        "algorithm": search_cfg.algorithm,
        "n_trials_requested": n_trials,
        "n_trials_completed": len([t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]),
        "n_trials_pruned": len([t for t in study.trials if t.state == optuna.trial.TrialState.PRUNED]),
        "best_cv_kappa_w": round(float(study.best_value), 4),
        "best_params": best_params,
        "param_importances": importances,
        "trials": trials_log,
    }

    os.makedirs(MODELS_DIR, exist_ok=True)
    with open(OPTUNA_RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    _emit_progress(progress_cb, 100, f"Optimización Optuna finalizada en {duration_sec}s (κw={result['best_cv_kappa_w']}).")
    return result


def run_cross_validation_and_export_h5(
    df: Optional[pd.DataFrame] = None,
    best_params: Optional[Dict[str, Any]] = None,
    n_splits: int = 5,
    n_repeats: int = 3,
    max_epochs: int = 80,
    require_statistical_gate: bool = True,
    force_export: bool = False,
    progress_cb: ProgressCallback = None,
) -> Dict[str, Any]:
    """
    Flujo científico estricto (1 vs 1 vs 1 sobre datos reales):
    1. Validación cruzada Repeated Stratified K-Fold (Tabla 2) comparando 3 categorías reales:
       - Modelo Clásico: Random Forest (Optimizado)
       - Modelo de IA (Deep Learning): Red Neuronal Profunda (Keras) sin reglas heurísticas
       - Modelo Híbrido: Modelo Híbrido Neuro-Simbólico (.h5 Keras) (Reglas ISO 27005 + Deep Learning)
    2. Pruebas Estadísticas Robustas (Friedman + Kendall's W, Shapiro-Wilk,
       t-Student pareada, t corregida de Nadeau & Bengio, Wilcoxon, Cohen's d,
       Hedges' g, Cliff's δ y Holm-Bonferroni) exclusivamente sobre estos 3 modelos reales.
    3. SOLO tras finalizar y aprobar las pruebas estadísticas (export_gate),
       entrena el modelo ganador exportable (.h5), calcula XAI y exporta riskia_model.h5.
    """
    t_start = time.perf_counter()
    set_reproducibility(42)
    if df is None:
        df = load_corpus_dataframe()

    init_cfg = TrainingInitialParams(max_epochs=max_epochs)
    if best_params is None and os.path.exists(OPTUNA_RESULTS_PATH):
        with open(OPTUNA_RESULTS_PATH, "r", encoding="utf-8") as f:
            best_params = json.load(f).get("best_params", {})
    best_params = best_params or {}

    lr = float(best_params.get("learning_rate", init_cfg.learning_rate))
    l2_reg = float(best_params.get("l2_reg", 1e-3))
    dropout = float(best_params.get("dropout", 0.15))
    hidden_units = int(best_params.get("hidden_units", 96))
    batch_size = int(best_params.get("batch_size", 16))

    y_p = df["human_probability"].values.astype(int)
    y_i = df["human_impact"].values.astype(int)
    y_ord = df["human_ordinal_class"].values.astype(int)
    n_samples = len(df)
    total_folds = n_splits * n_repeats

    rskf = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=42)

    model_labels = {key: spec["model"] for key, spec in MODEL_SPECS.items()}
    model_categories = {spec["model"]: spec["categoria"] for spec in MODEL_SPECS.values()}

    oof_true_p, oof_true_i = [], []
    oof_preds: Dict[str, Dict[str, List[int]]] = {
        k: {"p": [], "i": [], "lat": []} for k in model_labels
    }
    per_fold_records: Dict[str, Dict[str, List[float]]] = {
        label: {"kappa_w": [], "f1_score": [], "maes": [], "concordance_pct": [], "latency_ms": []}
        for label in model_labels.values()
    }
    oof_sample_err_sum: Dict[str, np.ndarray] = {
        label: np.zeros(n_samples, dtype=np.float64) for label in model_labels.values()
    }
    oof_sample_counts = np.zeros(n_samples, dtype=np.float64)

    train_sizes, val_sizes = [], []

    for fold_idx, (tr_idx, val_idx) in enumerate(rskf.split(df, y_ord)):
        pct = 5 + int((fold_idx / max(1, total_folds)) * 65)
        _emit_progress(progress_cb, pct, f"Validación cruzada (Clásico vs IA vs Híbrido): pliegue {fold_idx + 1}/{total_folds}...")

        train_sizes.append(len(tr_idx))
        val_sizes.append(len(val_idx))
        df_tr = df.iloc[tr_idx]
        df_val = df.iloc[val_idx]

        # Aislamiento estricto de pipeline por pliegue (anti-data leakage)
        prep = RiskFeaturePreprocessor(random_state=42)
        X_tr = prep.fit_transform(df_tr)
        X_val = prep.transform(df_val)
        R_tr = compute_symbolic_rule_priors(df_tr)
        R_val = compute_symbolic_rule_priors(df_val)

        # 1. Modelo Clásico: Random Forest (Optimizado)
        rf_prob = RandomForestClassifier(n_estimators=100, max_depth=8, n_jobs=-1, random_state=42 + fold_idx)
        rf_imp = RandomForestClassifier(n_estimators=100, max_depth=8, n_jobs=-1, random_state=142 + fold_idx)
        rf_prob.fit(X_tr, y_p[tr_idx])
        rf_imp.fit(X_tr, y_i[tr_idx])
        t0_rf = time.perf_counter()
        rp = rf_prob.predict(X_val)
        ri = rf_imp.predict(X_val)
        rf_elapsed = (time.perf_counter() - t0_rf) * 1000.0 / max(1, len(val_idx))
        oof_preds["classic"]["p"].extend(rp.tolist())
        oof_preds["classic"]["i"].extend(ri.tolist())
        oof_preds["classic"]["lat"].extend([rf_elapsed] * len(val_idx))

        # 2. Modelo de IA (Deep Learning): Red Neuronal Profunda pura (sin reglas heurísticas)
        steps_per_epoch = max(1, len(tr_idx) // batch_size)
        dl_model = build_deep_learning_keras_model(
            input_dim=X_tr.shape[1],
            learning_rate=lr,
            l2_reg=l2_reg,
            dropout_rate=dropout,
            hidden_units=hidden_units,
            total_steps=steps_per_epoch * max_epochs,
            warmup_ratio=init_cfg.warmup_ratio,
            weight_decay=init_cfg.weight_decay,
            gradient_clip_norm=init_cfg.gradient_clip_norm,
        )
        _fit_keras_fast(
            dl_model,
            X_tr, y_p[tr_idx] - 1, y_i[tr_idx] - 1,
            X_val, y_p[val_idx] - 1, y_i[val_idx] - 1,
            epochs=max_epochs,
            batch_size=batch_size,
            patience=init_cfg.early_stopping_patience,
            seed=42 + fold_idx,
        )

        t0_dl = time.perf_counter()
        dl_p_out, dl_i_out = dl_model(X_val, training=False)
        dl_p = (np.argmax(dl_p_out.numpy(), axis=1) + 1).astype(int)
        dl_i = (np.argmax(dl_i_out.numpy(), axis=1) + 1).astype(int)
        dl_elapsed = (time.perf_counter() - t0_dl) * 1000.0 / max(1, len(val_idx))
        del dl_model

        oof_preds["dl"]["p"].extend(dl_p.tolist())
        oof_preds["dl"]["i"].extend(dl_i.tolist())
        oof_preds["dl"]["lat"].extend([dl_elapsed] * len(val_idx))

        # 3. Modelo Híbrido: Neuro-Simbólico (Reglas ISO/IEC 27005 + Deep Learning Keras .h5)
        hyb_model = build_hybrid_neurosymbolic_keras_model(
            input_dim=X_tr.shape[1],
            symbolic_dim=R_tr.shape[1],
            learning_rate=lr,
            l2_reg=l2_reg,
            dropout_rate=dropout,
            hidden_units=hidden_units,
            total_steps=steps_per_epoch * max_epochs,
            warmup_ratio=init_cfg.warmup_ratio,
            weight_decay=init_cfg.weight_decay,
            gradient_clip_norm=init_cfg.gradient_clip_norm,
        )
        _fit_keras_fast(
            hyb_model,
            (X_tr, R_tr), y_p[tr_idx] - 1, y_i[tr_idx] - 1,
            (X_val, R_val), y_p[val_idx] - 1, y_i[val_idx] - 1,
            epochs=max_epochs,
            batch_size=batch_size,
            patience=init_cfg.early_stopping_patience,
            seed=142 + fold_idx,
        )

        t0_hyb = time.perf_counter()
        hyb_p_out, hyb_i_out = hyb_model([X_val, R_val], training=False)
        hyb_p = (np.argmax(hyb_p_out.numpy(), axis=1) + 1).astype(int)
        hyb_i = (np.argmax(hyb_i_out.numpy(), axis=1) + 1).astype(int)
        hyb_elapsed = (time.perf_counter() - t0_hyb) * 1000.0 / max(1, len(val_idx))
        del hyb_model

        oof_preds["hybrid"]["p"].extend(hyb_p.tolist())
        oof_preds["hybrid"]["i"].extend(hyb_i.tolist())
        oof_preds["hybrid"]["lat"].extend([hyb_elapsed] * len(val_idx))

        # Registrar métricas por pliegue y errores OOF por muestra para pruebas estadísticas
        true_fold_scores = y_p[val_idx] * y_i[val_idx]
        oof_sample_counts[val_idx] += 1.0
        fold_pred_map = {
            "classic": (rp, ri, rf_elapsed),
            "dl": (dl_p, dl_i, dl_elapsed),
            "hybrid": (hyb_p, hyb_i, hyb_elapsed),
        }
        for key, (pred_p_arr, pred_i_arr, lat_val) in fold_pred_map.items():
            label = model_labels[key]
            f_metrics = _score_fold_metrics(y_p[val_idx], y_i[val_idx], pred_p_arr, pred_i_arr, lat_val)
            for m_key, m_val in f_metrics.items():
                per_fold_records[label][m_key].append(m_val)
            abs_err = np.abs(true_fold_scores - (pred_p_arr * pred_i_arr))
            oof_sample_err_sum[label][val_idx] += abs_err

        oof_true_p.extend(y_p[val_idx].tolist())
        oof_true_i.extend(y_i[val_idx].tolist())

    oof_true_p_arr = np.array(oof_true_p)
    oof_true_i_arr = np.array(oof_true_i)
    cv_source_label = f"Validación Cruzada {n_splits}×{n_repeats} (Live)"

    live_models = [
        _compute_metrics_summary(
            oof_true_p_arr, oof_true_i_arr,
            np.array(oof_preds[k]["p"]), np.array(oof_preds[k]["i"]),
            oof_preds[k]["lat"], label, cv_source_label,
            categoria=model_categories[label],
        )
        for k, label in model_labels.items()
    ]

    # Ejecutar Suite de Pruebas Estadísticas Robustas ANTES de exportar .h5
    _emit_progress(progress_cb, 75, "Ejecutando pruebas estadísticas robustas (Friedman, t-Student, Nadeau-Bengio, Wilcoxon, Cohen's d)...")
    safe_counts = np.maximum(1.0, oof_sample_counts)
    oof_sample_abs_errors = {
        label: err_sum / safe_counts for label, err_sum in oof_sample_err_sum.items()
    }
    statistical_tests = run_robust_statistical_suite(
        per_fold_records=per_fold_records,
        oof_sample_abs_errors=oof_sample_abs_errors,
        model_summaries=live_models,
        candidate_model=None,
        exportable_models=EXPORTABLE_MODEL_NAMES,
        n_train_per_fold=int(np.mean(train_sizes)) if train_sizes else 96,
        n_val_per_fold=int(np.mean(val_sizes)) if val_sizes else 24,
        alpha=0.05,
    )

    gate_passed = statistical_tests["export_gate"]["passed"]
    can_export = bool(gate_passed or not require_statistical_gate or force_export)

    os.makedirs(MODELS_DIR, exist_ok=True)
    cv_summary: Dict[str, Any] = {
        "schema_version": ARTIFACTS_SCHEMA_VERSION,
        "status": "SUCCESS" if can_export else "GATE_BLOCKED",
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "cv_protocol": {
            "strategy": CrossValidationParams.strategy,
            "n_splits": n_splits,
            "n_repeats": n_repeats,
            "total_folds": total_folds,
            "corpus_size": n_samples,
            "pipeline_isolation": True,
            "evaluated_categories": [spec["categoria"] for spec in MODEL_SPECS.values()],
        },
        "live_models": live_models,
        "fold_kappas_classic": [round(k, 4) for k in per_fold_records[model_labels["classic"]]["kappa_w"]],
        "fold_kappas_dl": [round(k, 4) for k in per_fold_records[model_labels["dl"]]["kappa_w"]],
        "fold_kappas_hybrid": [round(k, 4) for k in per_fold_records[model_labels["hybrid"]]["kappa_w"]],
        "per_fold_records": {
            label: {metric: [round(v, 4) for v in vals] for metric, vals in m_dict.items()}
            for label, m_dict in per_fold_records.items()
        },
        "statistical_tests": statistical_tests,
        "h5_exported": False,
    }

    if not can_export:
        cv_summary["duration_seconds"] = round(time.perf_counter() - t_start, 2)
        with open(CV_RESULTS_PATH, "w", encoding="utf-8") as f:
            json.dump(cv_summary, f, indent=2, ensure_ascii=False)
        _emit_progress(progress_cb, 100, "Exportación .h5 detenida: ningún modelo exportable superó el gate estadístico.")
        return {
            "cv_summary": cv_summary,
            "metadata": None,
        }

    # Entrenamiento Final sobre el corpus completo + Exportación .h5 (post-pruebas estadísticas)
    winning_exportable = statistical_tests["candidate_model"]
    export_hybrid = (winning_exportable == model_labels["hybrid"])
    winning_category = model_categories.get(winning_exportable, MODEL_SPECS["hybrid"]["categoria"])

    _emit_progress(progress_cb, 85, f"Pruebas aprobadas. Entrenando modelo final ({winning_category}) y exportando riskia_model.h5...")
    tf.keras.backend.clear_session()
    final_prep = RiskFeaturePreprocessor(random_state=42)
    X_full = final_prep.fit_transform(df)
    R_full = compute_symbolic_rule_priors(df)
    final_steps = max(1, len(df) // batch_size) * max_epochs

    if export_hybrid:
        final_model = build_hybrid_neurosymbolic_keras_model(
            input_dim=X_full.shape[1],
            symbolic_dim=R_full.shape[1],
            learning_rate=lr,
            l2_reg=l2_reg,
            dropout_rate=dropout,
            hidden_units=hidden_units,
            total_steps=final_steps,
            warmup_ratio=init_cfg.warmup_ratio,
            weight_decay=init_cfg.weight_decay,
            gradient_clip_norm=init_cfg.gradient_clip_norm,
        )
        fit_inputs: Any = [X_full, R_full]
        input_mode = "hybrid_dual_input"
        model_code_name = "RiskIA-Hybrid-NeuroSymbolic-H5"
    else:
        final_model = build_deep_learning_keras_model(
            input_dim=X_full.shape[1],
            learning_rate=lr,
            l2_reg=l2_reg,
            dropout_rate=dropout,
            hidden_units=hidden_units,
            total_steps=final_steps,
            warmup_ratio=init_cfg.warmup_ratio,
            weight_decay=init_cfg.weight_decay,
            gradient_clip_norm=init_cfg.gradient_clip_norm,
        )
        fit_inputs = X_full
        input_mode = "features_only"
        model_code_name = "RiskIA-DeepLearning-H5"

    es_final = keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=init_cfg.early_stopping_patience,
        restore_best_weights=True,
    )
    history = final_model.fit(
        fit_inputs,
        {"prob_out": y_p - 1, "impact_out": y_i - 1},
        validation_split=0.15,
        epochs=max_epochs,
        batch_size=batch_size,
        callbacks=[es_final],
        verbose=0,
    )

    # XAI: Importancia de características por permutación en el modelo .h5 + Random Forest Gini
    _emit_progress(progress_cb, 93, "Calculando explicabilidad XAI (Permutation Importance + Gini)...")
    feature_names = final_prep.feature_names
    rf_full_p = RandomForestClassifier(n_estimators=150, max_depth=8, n_jobs=-1, random_state=42).fit(X_full, y_p)
    rf_full_i = RandomForestClassifier(n_estimators=150, max_depth=8, n_jobs=-1, random_state=42).fit(X_full, y_i)
    rf_importances = (rf_full_p.feature_importances_ + rf_full_i.feature_importances_) / 2.0

    base_p_probs, base_i_probs = final_model([X_full, R_full], training=False) if export_hybrid else final_model(X_full, training=False)
    base_pred_ord = np.array([
        score_to_ordinal_level((int(np.argmax(pp)) + 1) * (int(np.argmax(ip)) + 1))
        for pp, ip in zip(base_p_probs.numpy(), base_i_probs.numpy())
    ])
    base_kappa = float(cohen_kappa_score(y_ord, base_pred_ord, weights="quadratic"))

    rng_perm = np.random.default_rng(42)
    nn_perm_importances = []
    for col_idx in range(X_full.shape[1]):
        X_perm = X_full.copy()
        rng_perm.shuffle(X_perm[:, col_idx])
        pp_p, ip_p = final_model([X_perm, R_full], training=False) if export_hybrid else final_model(X_perm, training=False)
        perm_ord = np.array([
            score_to_ordinal_level((int(np.argmax(pp)) + 1) * (int(np.argmax(ip)) + 1))
            for pp, ip in zip(pp_p.numpy(), ip_p.numpy())
        ])
        perm_kappa = float(cohen_kappa_score(y_ord, perm_ord, weights="quadratic"))
        nn_perm_importances.append(max(0.0, base_kappa - perm_kappa))

    total_imp = sum(nn_perm_importances) or 1.0
    xai_features = []
    for idx, fname in enumerate(feature_names):
        xai_features.append({
            "feature": fname,
            "nn_permutation_importance": round(nn_perm_importances[idx] / total_imp, 4),
            "rf_gini_importance": round(float(rf_importances[idx]), 4),
        })
    xai_features.sort(key=lambda d: d["nn_permutation_importance"], reverse=True)

    # Exportar artefactos a /app/models/
    final_model.save(H5_MODEL_PATH)
    final_prep.save_json(PREPROCESSOR_PATH)
    _inf_cache.model = None
    _inf_cache.preprocessor = None

    with open(H5_MODEL_PATH, "rb") as f:
        h5_bytes = f.read()
    h5_sha256 = hashlib.sha256(h5_bytes).hexdigest()
    h5_size_kb = round(len(h5_bytes) / 1024.0, 2)

    epochs_trained = len(history.history.get("loss", []))
    duration_sec = round(time.perf_counter() - t_start, 2)

    cv_summary["duration_seconds"] = duration_sec
    cv_summary["h5_exported"] = True
    cv_summary["exported_model_label"] = winning_exportable
    cv_summary["exported_model_category"] = winning_category
    cv_summary["training_history"] = {
        "epochs_executed": epochs_trained,
        "loss": [round(float(v), 4) for v in history.history.get("loss", [])],
        "val_loss": [round(float(v), 4) for v in history.history.get("val_loss", [])],
    }
    cv_summary["xai_feature_importance"] = xai_features[:12]

    with open(CV_RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(cv_summary, f, indent=2, ensure_ascii=False)

    nn_metrics = next(m for m in live_models if m["model"] == winning_exportable)
    metadata = {
        "schema_version": ARTIFACTS_SCHEMA_VERSION,
        "model_name": model_code_name,
        "model_label": winning_exportable,
        "model_category": winning_category,
        "input_mode": input_mode,
        "symbolic_dim": int(R_full.shape[1]) if export_hybrid else 0,
        "model_version": datetime.now(timezone.utc).strftime("v%Y%m%d.%H%M%S"),
        "framework": f"TensorFlow {tf.__version__} / Keras HDF5",
        "h5_path": H5_MODEL_PATH,
        "preprocessor_path": PREPROCESSOR_PATH,
        "h5_sha256": h5_sha256,
        "h5_size_kb": h5_size_kb,
        "input_dim": int(X_full.shape[1]),
        "feature_names": feature_names,
        "hyperparameters": {
            "learning_rate": lr,
            "l2_reg": l2_reg,
            "dropout": dropout,
            "hidden_units": hidden_units,
            "batch_size": batch_size,
            "optimizer": init_cfg.optimizer,
            "weight_decay": init_cfg.weight_decay,
            "scheduler": init_cfg.scheduler,
            "warmup_ratio": init_cfg.warmup_ratio,
            "gradient_clip_norm": init_cfg.gradient_clip_norm,
            "early_stopping_patience": init_cfg.early_stopping_patience,
            "epochs_executed": epochs_trained,
            "random_seed": 42,
        },
        "cv_metrics": nn_metrics,
        "statistical_validation": {
            "tests_applied_count": statistical_tests["tests_applied_count"],
            "best_overall_model": statistical_tests["best_overall_model"],
            "best_overall_category": statistical_tests["best_overall_category"],
            "most_efficient_model": statistical_tests["most_efficient_model"],
            "most_efficient_category": statistical_tests["most_efficient_category"],
            "best_model_interpretation": statistical_tests["best_model_interpretation"],
            "statistical_tests_interpretation": statistical_tests["statistical_tests_interpretation"],
            "statistical_tests_summary": statistical_tests["statistical_tests_summary"],
            "model_ranking": statistical_tests["model_ranking"],
            "friedman_kappa_w": statistical_tests["friedman_omnibus"]["kappa_w"],
            "pairwise_kappa_w": statistical_tests["pairwise_kappa_w"],
            "export_gate": statistical_tests["export_gate"],
            "final_conclusion": statistical_tests["final_conclusion"],
            "scientific_conclusion": statistical_tests["scientific_conclusion"],
        },
        "xai_top_features": xai_features[:8],
        "exported_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    _emit_progress(progress_cb, 100, f"Validación, pruebas estadísticas y exportación .h5 ({winning_category}) completadas en {duration_sec}s.")
    return {
        "cv_summary": cv_summary,
        "metadata": metadata,
    }


def _get_cached_inference_bundle() -> Tuple[RiskFeaturePreprocessor, keras.Model]:
    if not os.path.exists(H5_MODEL_PATH) or not os.path.exists(PREPROCESSOR_PATH):
        raise FileNotFoundError("El modelo .h5 aún no ha sido entrenado y exportado.")
    mtime = os.path.getmtime(H5_MODEL_PATH)
    if _inf_cache.model is None or _inf_cache.preprocessor is None or _inf_cache.mtime != mtime:
        _inf_cache.preprocessor = RiskFeaturePreprocessor.load_json(PREPROCESSOR_PATH)
        _inf_cache.model = keras.models.load_model(H5_MODEL_PATH, compile=False)
        _inf_cache.mtime = mtime
    return _inf_cache.preprocessor, _inf_cache.model


def predict_single_risk(risk_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Ejecuta inferencia sobre un escenario usando el archivo .h5 exportado + motor determinista."""
    t0 = time.perf_counter()
    prep, model = _get_cached_inference_bundle()

    df_single = pd.DataFrame([{
        "asset_name": risk_payload.get("asset_name", "Activo"),
        "asset_classification": risk_payload.get("asset_classification", "Confidencial"),
        "confidentiality": int(risk_payload.get("confidentiality", 3)),
        "integrity": int(risk_payload.get("integrity", 3)),
        "availability": int(risk_payload.get("availability", 3)),
        "threat_name": risk_payload.get("threat_name", ""),
        "threat_source": risk_payload.get("threat_source", "Externa"),
        "vulnerability_name": risk_payload.get("vulnerability_name", ""),
        "vulnerability_severity": risk_payload.get("vulnerability_severity", "Media"),
        "existing_controls": risk_payload.get("existing_controls", ""),
        "scenario": risk_payload.get("scenario", ""),
        "consequences": risk_payload.get("consequences", ""),
    }])

    X = prep.transform(df_single)
    if len(model.inputs) == 2:
        R = compute_symbolic_rule_priors(df_single)
        p_probs, i_probs = model([X, R], training=False)
    else:
        p_probs, i_probs = model(X, training=False)
    p_probs = p_probs.numpy()[0]
    i_probs = i_probs.numpy()[0]

    est_p = int(np.argmax(p_probs) + 1)
    est_i = int(np.argmax(i_probs) + 1)
    confidence = float((np.max(p_probs) + np.max(i_probs)) / 2.0)
    score, level = deterministic_score_and_level(est_p, est_i)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    meta = {}
    if os.path.exists(METADATA_PATH):
        with open(METADATA_PATH, "r", encoding="utf-8") as f:
            meta = json.load(f)

    return {
        "estimated_probability": est_p,
        "estimated_impact": est_i,
        "calculated_score": score,
        "risk_level": level,
        "confidence_score": round(confidence, 4),
        "probability_distribution": {str(idx + 1): round(float(v), 4) for idx, v in enumerate(p_probs)},
        "impact_distribution": {str(idx + 1): round(float(v), 4) for idx, v in enumerate(i_probs)},
        "latency_ms": latency_ms,
        "model_version": meta.get("model_version", "unknown"),
        "h5_sha256": meta.get("h5_sha256", ""),
        "xai_top_features": meta.get("xai_top_features", [])[:5],
        "statistical_validation": meta.get("statistical_validation"),
    }


def run_full_pipeline(
    include_db: bool = False,
    n_trials: int = 15,
    n_splits: int = 5,
    n_repeats: int = 3,
    max_epochs: int = 80,
    max_epochs_per_trial: int = 35,
    require_statistical_gate: bool = True,
    force_export: bool = False,
    progress_cb: ProgressCallback = None,
) -> Dict[str, Any]:
    """Ejecuta ETL -> Optuna -> Validación Cruzada 5×3 + Pruebas Estadísticas -> Exportación .h5."""
    from engine.etl import run_etl_pipeline

    _emit_progress(progress_cb, 2, "Fase 1/3: Ejecutando pipeline ETL...")
    etl_summary = run_etl_pipeline(include_db=include_db, seed=42)
    df = load_corpus_dataframe()

    def _opt_cb(pct: int, msg: str) -> None:
        _emit_progress(progress_cb, 5 + int(pct * 0.40), f"Fase 2/3 — {msg}")

    optuna_res = run_optuna_optimization(
        df=df,
        n_trials=n_trials,
        max_epochs_per_trial=max_epochs_per_trial,
        progress_cb=_opt_cb,
    )

    def _cv_cb(pct: int, msg: str) -> None:
        _emit_progress(progress_cb, 45 + int(pct * 0.55), f"Fase 3/3 — {msg}")

    cv_and_export = run_cross_validation_and_export_h5(
        df=df,
        best_params=optuna_res["best_params"],
        n_splits=n_splits,
        n_repeats=n_repeats,
        max_epochs=max_epochs,
        require_statistical_gate=require_statistical_gate,
        force_export=force_export,
        progress_cb=_cv_cb,
    )
    return {
        "etl": etl_summary,
        "optuna": optuna_res,
        "cv_summary": cv_and_export["cv_summary"],
        "metadata": cv_and_export["metadata"],
    }
