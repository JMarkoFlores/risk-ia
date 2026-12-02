import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import {
  Brain, ShieldAlert, Cpu, CheckCircle2, AlertTriangle, Clock,
  Search, Filter, Eye, UserCheck, RefreshCw, FileText, Sparkles,
  Info, ExternalLink, HelpCircle, Layers
} from 'lucide-react';
import api from '../api/client';
import {
  AIAssessmentListItem, AIAssessmentDetailedModal, AIStatusInfo,
  H5StatusInfo, RiskAssessmentDetail
} from '../types';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { SequentialNav } from '../components/common/SequentialNav';
import { useLanguage } from '../context/LanguageContext';

export const AiAssessments: React.FC = () => {
  const { t, lang } = useLanguage();
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  // Filters
  const [search, setSearch] = useState('');
  const [levelFilter, setLevelFilter] = useState('');
  const [inferenceFilter, setInferenceFilter] = useState('');
  const [validationFilter, setValidationFilter] = useState('');

  // Modals
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);
  const [detailedAssessment, setDetailedAssessment] = useState<AIAssessmentDetailedModal | null>(null);

  const [isHistoryModalOpen, setIsHistoryModalOpen] = useState(false);
  const [historyRiskCode, setHistoryRiskCode] = useState('');
  const [riskHistory, setRiskHistory] = useState<RiskAssessmentDetail[]>([]);

  // Evaluating state
  const [evaluatingRiskId, setEvaluatingRiskId] = useState<string | null>(null);
  const [toastMessage, setToastMessage] = useState('');

  const triggerToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(''), 4000);
  };

  // Queries
  const { data: assessments = [], isLoading, refetch } = useQuery<AIAssessmentListItem[]>({
    queryKey: ['ai-assessments-list', search, levelFilter, inferenceFilter, validationFilter],
    queryFn: async () => {
      const resp = await api.get('/assessments/ai-list', {
        params: {
          search: search || undefined,
          risk_level: levelFilter || undefined,
          inference_status: inferenceFilter || undefined,
          validation_status: validationFilter || undefined,
        },
      });
      return resp.data;
    },
  });

  const { data: aiStatus, refetch: refetchAiStatus } = useQuery<AIStatusInfo>({
    queryKey: ['ai-system-status'],
    queryFn: async () => (await api.get('/assessments/ai-status')).data,
    refetchInterval: 30000,
  });

  const {
    data: h5Status,
    isLoading: isH5Loading,
    isError: isH5Error,
    error: h5Error,
    refetch: refetchH5Status,
  } = useQuery<H5StatusInfo>({
    queryKey: ['h5-model-status'],
    queryFn: async () => (await api.get('/assessments/h5-status')).data,
    refetchInterval: 15000,
  });

  const reloadH5Mutation = useMutation({
    mutationFn: async () => (await api.post('/assessments/h5-reload')).data,
    onSuccess: (data) => {
      refetchAiStatus();
      refetchH5Status();
      triggerToast(
        data.reloaded
          ? `Modelo .h5 recargado y sincronizado (${data.status?.model_version || 'listo'}).`
          : data.status?.last_error || 'No se encontró archivo .h5 en el volumen compartido.'
      );
    },
    onError: (err: any) =>
      triggerToast(`Error al recargar modelo .h5 desde el Motor: ${err?.response?.data?.detail || err?.message || 'Error desconocido'}`),
  });

  // Evaluate Mutation (shared backend pipeline)
  const evaluateMutation = useMutation({
    mutationFn: async (riskId: string) => {
      setEvaluatingRiskId(riskId);
      const resp = await api.post(`/assessments/evaluate-ai/${riskId}`);
      return resp.data;
    },
    onSuccess: (data, riskId) => {
      setEvaluatingRiskId(null);
      queryClient.invalidateQueries({ queryKey: ['ai-assessments-list'] });
      queryClient.invalidateQueries({ queryKey: ['pending-validation-risks'] });
      queryClient.invalidateQueries({ queryKey: ['risks'] });
      triggerToast(`Evaluación IA completada con éxito. Puntuación: ${data.calculated_score}/25 (${data.risk_level}).`);
    },
    onError: (err: any) => {
      setEvaluatingRiskId(null);
      triggerToast(`Error en la evaluación: ${err.response?.data?.detail || err.message}`);
    },
  });

  // Open Full Detail Modal
  const handleOpenDetail = async (assessmentId: string) => {
    if (!assessmentId) return;
    try {
      const resp = await api.get(`/assessments/${assessmentId}/details`);
      setDetailedAssessment(resp.data);
      setIsDetailModalOpen(true);
    } catch (err: any) {
      triggerToast('No se pudieron obtener los detalles de la evaluación.');
    }
  };

  // Open Risk History Modal
  const handleOpenHistory = async (riskId: string, riskCode: string) => {
    try {
      setHistoryRiskCode(riskCode);
      const resp = await api.get(`/assessments/risk/${riskId}`);
      setRiskHistory(resp.data);
      setIsHistoryModalOpen(true);
    } catch (err: any) {
      triggerToast('Error al cargar historial del riesgo.');
    }
  };

  const formatValidationLabel = (status: string) => {
    switch (status) {
      case 'PENDIENTE':
      case 'Pendiente Validación Humana':
        return { label: 'Pendiente', color: 'bg-amber-500/15 text-amber-400 border-amber-500/30' };
      case 'EN_REVISION':
        return { label: 'En revisión', color: 'bg-sky-500/15 text-sky-400 border-sky-500/30' };
      case 'APROBADA':
      case 'Aprobado':
        return { label: 'Aprobada', color: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30' };
      case 'MODIFICADA_Y_APROBADA':
      case 'Modificado y Aprobado':
        return { label: 'Modificada y aprobada', color: 'bg-purple-500/15 text-purple-400 border-purple-500/30' };
      case 'RECHAZADA':
      case 'Rechazado':
        return { label: 'Rechazada', color: 'bg-rose-500/15 text-rose-400 border-rose-500/30' };
      case 'REEVALUACION_SOLICITADA':
      case 'Re-evaluación Solicitada':
        return { label: 'Reevaluación solicitada', color: 'bg-indigo-500/15 text-indigo-400 border-indigo-500/30' };
      default:
        return { label: status, color: 'bg-slate-800 text-slate-300 border-slate-700' };
    }
  };

  return (
    <div className="space-y-6">
      {/* Sequential Guided Navigation */}
      <SequentialNav />

      {/* Floating Toast Notification */}
      {toastMessage && (
        <div className="fixed top-5 right-5 z-50 flex items-center space-x-2 bg-slate-900 border border-emerald-500 text-emerald-300 px-4 py-3 rounded-xl shadow-2xl font-semibold text-xs animate-in slide-in-from-top-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight flex items-center space-x-2">
            <Brain className="w-7 h-7 text-sky-400" />
            <span>{t('ai.title')}</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            {t('ai.subtitle')}
          </p>
        </div>

        <button
          onClick={() => navigate('/validations')}
          className="inline-flex items-center space-x-2 px-4 py-2 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-400 border border-emerald-500/30 rounded-lg text-xs font-bold transition-all self-start sm:self-auto"
        >
          <UserCheck className="w-4 h-4" />
          <span>{t('ai.goToValidation')}</span>
        </button>
      </div>

      {/* Real AI Provider Verification Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-lg flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-start space-x-3">
          <div className={`p-2.5 rounded-lg border flex-shrink-0 ${
            aiStatus?.is_real_inference
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
              : 'bg-amber-500/10 border-amber-500/30 text-amber-400'
          }`}>
            <Cpu className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="text-xs font-bold text-white uppercase tracking-wider">
                {t('ai.providerBannerTitle')}
              </span>
              <span className={`text-xs px-2.5 py-0.5 rounded-full font-bold border ${
                aiStatus?.is_real_inference
                  ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30'
                  : 'bg-amber-500/20 text-amber-400 border-amber-500/30'
              }`}>
                {aiStatus?.status_label || 'Verificando conectividad...'}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              {aiStatus?.details || 'Cargando información del motor de inferencia...'}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono text-slate-400 self-end md:self-center">
          <span className="p-1.5 bg-slate-950 rounded border border-slate-800">
            Modelo: <b className="text-white">{aiStatus?.model_name || 'gpt-4o'}</b>
          </span>
          <span className="p-1.5 bg-slate-950 rounded border border-slate-800">
            Modo: <b className="text-sky-400">{aiStatus?.mode || 'DEMO_HEURISTIC'}</b>
          </span>
          <span className={`p-1.5 bg-slate-950 rounded border ${h5Status?.h5_loaded ? 'border-emerald-500/40 text-emerald-400' : 'border-slate-800 text-slate-400'}`}>
            .h5: <b>{h5Status?.h5_loaded ? `Cargado (κw=${h5Status?.cv_metrics?.kappa_w ?? 'N/A'}${h5Status?.statistical_validation?.export_gate?.passed ? ' · Stats OK' : ''})` : 'Pendiente'}</b>
          </span>
          <button
            type="button"
            onClick={() => reloadH5Mutation.mutate()}
            disabled={reloadH5Mutation.isPending}
            className="inline-flex items-center space-x-1 px-2.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-sky-400 rounded border border-slate-700 font-sans font-semibold"
          >
            <RefreshCw className={`w-3 h-3 ${reloadH5Mutation.isPending ? 'animate-spin' : ''}`} />
            <span>{t('ai.syncH5')}</span>
          </button>
          <a
            href="/motor/"
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center space-x-1 px-2.5 py-1.5 bg-purple-600/20 hover:bg-purple-600/30 text-purple-300 rounded border border-purple-500/30 font-sans font-semibold"
          >
            <ExternalLink className="w-3 h-3" />
            <span>{t('ai.motorStreamlit')}</span>
          </a>
        </div>
      </div>

      {/* Tarjeta de Validación del Modelo (.h5) e Interpretación Estadística — Siempre visible */}
      {(() => {
        const statVal = h5Status?.statistical_validation;
        const gatePassed = Boolean(statVal?.export_gate?.passed);
        const bootstrapState = h5Status?.bootstrap_status?.state;
        const bootstrapErr = h5Status?.bootstrap_status?.error;
        const runtimeError =
          (isH5Error ? `Error consultando /api/assessments/h5-status: ${(h5Error as any)?.message || 'Error de red'}` : null) ||
          (bootstrapState === 'failed' ? `Bootstrap automático falló: ${bootstrapErr || h5Status?.bootstrap_status?.message}` : null) ||
          h5Status?.motor_error ||
          (!h5Status?.h5_loaded ? h5Status?.last_error : null);

        return (
          <div
            className={`rounded-xl p-4 text-xs space-y-4 border shadow-lg ${
              gatePassed && h5Status?.h5_loaded
                ? 'bg-emerald-950/15 border-emerald-500/30'
                : bootstrapState === 'running' || isH5Loading
                ? 'bg-sky-950/15 border-sky-500/30'
                : 'bg-slate-900 border-amber-500/30'
            }`}
          >
            {/* Cabecera de la tarjeta */}
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
              <div className="flex items-center space-x-2">
                {gatePassed && h5Status?.h5_loaded ? (
                  <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                ) : bootstrapState === 'running' || isH5Loading ? (
                  <Clock className="w-4 h-4 text-sky-400 animate-pulse flex-shrink-0" />
                ) : (
                  <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0" />
                )}
                <span className="font-bold text-white uppercase tracking-wider">
                  Validación del Modelo .h5 e Interpretación Científica ({statVal?.tests_applied_count ?? 4} Pruebas Robustas)
                </span>
              </div>

              <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
                {statVal?.best_overall_model && (
                  <span className="px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-emerald-300">
                    Mejor modelo:{' '}
                    {statVal.best_overall_category && (
                      <span className="text-emerald-400">[{statVal.best_overall_category}] </span>
                    )}
                    <b>{statVal.best_overall_model}</b>
                  </span>
                )}
                {statVal?.most_efficient_model && (
                  <span className="px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-sky-300">
                    Más eficiente:{' '}
                    {statVal.most_efficient_category && (
                      <span className="text-sky-400">[{statVal.most_efficient_category}] </span>
                    )}
                    <b>{statVal.most_efficient_model}</b>
                  </span>
                )}
                {statVal?.export_gate?.verdict && (
                  <span
                    className={`px-2 py-0.5 rounded border font-bold ${
                      gatePassed
                        ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                        : 'bg-amber-500/15 text-amber-300 border-amber-500/30'
                    }`}
                  >
                    {gatePassed ? 'EXPORTACIÓN APROBADA' : 'REVISIÓN / PENDIENTE'}
                  </span>
                )}
              </div>
            </div>

            {/* Banner explícito si el volumen Docker / bootstrap automático falla o tarda */}
            {(isH5Loading || bootstrapState === 'running') && (
              <div className="p-3 rounded-lg bg-sky-950/40 border border-sky-500/30 text-sky-200 flex items-center justify-between gap-2">
                <div className="flex items-center space-x-2">
                  <RefreshCw className="w-4 h-4 animate-spin text-sky-400 flex-shrink-0" />
                  <span>
                    {isH5Loading
                      ? 'Consultando estado del modelo .h5 y validación estadística...'
                      : h5Status?.bootstrap_status?.message ||
                        'El motor está ejecutando el bootstrap automático (ETL → Optuna → Validación Cruzada + 4 Pruebas).'}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => refetchH5Status()}
                  className="px-2.5 py-1 bg-sky-600/30 hover:bg-sky-600/50 text-sky-200 rounded border border-sky-500/40 font-semibold whitespace-nowrap"
                >
                  Actualizar
                </button>
              </div>
            )}

            {runtimeError && (
              <div className="p-3 rounded-lg bg-rose-950/35 border border-rose-500/40 text-rose-200 space-y-1">
                <div className="font-bold flex items-center space-x-1.5 text-rose-300">
                  <AlertTriangle className="w-4 h-4 text-rose-400 flex-shrink-0" />
                  <span>Diagnóstico de volumen / bootstrap del Motor (.h5)</span>
                </div>
                <p className="font-mono text-[11px] text-rose-200 break-words">{runtimeError}</p>
                {h5Status?.h5_path && (
                  <p className="text-[11px] text-slate-400">
                    Ruta esperada en contenedor: <code className="text-slate-200">{h5Status.h5_path}</code> | Motor conectado:{' '}
                    <b>{h5Status.motor_connected ? 'Sí' : 'No'}</b>
                  </p>
                )}
              </div>
            )}

            {/* Bloque 0: Tabla Comparativa de Modelos Reales (Clásico vs IA vs Híbrido) */}
            {((statVal?.model_ranking && statVal.model_ranking.length > 0) ||
              (h5Status?.live_models && h5Status.live_models.length > 0)) && (
              <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-2.5">
                <h3 className="font-bold text-purple-300 text-xs uppercase tracking-wider flex items-center space-x-1.5">
                  <Layers className="w-4 h-4 text-purple-400" />
                  <span>Comparativa de Modelos Reales Evaluados (Clásico vs IA vs Híbrido)</span>
                </h3>
                <div className="overflow-x-auto rounded-lg border border-slate-800">
                  <table className="w-full text-left text-[11px] text-slate-300">
                    <thead className="bg-slate-900 text-slate-400 uppercase text-[10px]">
                      <tr>
                        <th className="py-2 px-3">#</th>
                        <th className="py-2 px-3">Categoría</th>
                        <th className="py-2 px-3">Modelo Real</th>
                        <th className="py-2 px-3 text-center">κw</th>
                        <th className="py-2 px-3 text-center">Macro F1</th>
                        <th className="py-2 px-3 text-center">MAES</th>
                        <th className="py-2 px-3 text-center">Concordancia</th>
                        <th className="py-2 px-3 text-center">Latencia</th>
                        <th className="py-2 px-3 text-center">Eficiencia</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {(statVal?.model_ranking && statVal.model_ranking.length > 0
                        ? statVal.model_ranking
                        : (h5Status?.live_models || []).map((m, i) => ({
                            rank: i + 1,
                            categoria: m.categoria,
                            model: m.model,
                            kappa_w: m.kappa_w,
                            f1_score: m.f1_score,
                            maes: m.maes,
                            concordance_pct: m.concordance_pct,
                            latency_mean_ms: m.latency_mean_ms ?? 0,
                            efficiency_index: 0,
                          }))
                      ).map((row) => {
                        const cat = row.categoria || 'Modelo';
                        const catBadge =
                          cat.includes('Híbrido')
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : cat.includes('Deep Learning') || cat.includes('IA')
                            ? 'bg-sky-500/15 text-sky-300 border-sky-500/30'
                            : 'bg-amber-500/15 text-amber-300 border-amber-500/30';
                        const isWinner = row.model === statVal?.best_overall_model;
                        return (
                          <tr key={row.model} className={`hover:bg-slate-900/50 ${isWinner ? 'bg-emerald-950/15' : ''}`}>
                            <td className="py-2 px-3 font-mono font-bold text-slate-400">#{row.rank}</td>
                            <td className="py-2 px-3 whitespace-nowrap">
                              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${catBadge}`}>
                                {cat}
                              </span>
                            </td>
                            <td className="py-2 px-3 font-semibold text-white">
                              {row.model}
                              {isWinner && (
                                <span className="ml-2 px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-[9px] font-bold uppercase">
                                  Ganador
                                </span>
                              )}
                            </td>
                            <td className="py-2 px-3 text-center font-mono font-bold text-emerald-400">{row.kappa_w}</td>
                            <td className="py-2 px-3 text-center font-mono text-sky-300">{row.f1_score}</td>
                            <td className="py-2 px-3 text-center font-mono text-amber-300">{row.maes}</td>
                            <td className="py-2 px-3 text-center font-mono">{row.concordance_pct}%</td>
                            <td className="py-2 px-3 text-center font-mono">{row.latency_mean_ms} ms</td>
                            <td className="py-2 px-3 text-center font-mono font-bold text-purple-300">
                              {row.efficiency_index || '--'}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Bloque 1: Interpretación del Mejor Modelo */}
            <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-2">
              <h3 className="font-bold text-sky-300 text-xs uppercase tracking-wider flex items-center space-x-1.5">
                <Sparkles className="w-4 h-4 text-sky-400" />
                <span>Interpretación del Mejor Modelo</span>
              </h3>
              {statVal?.best_model_interpretation ? (
                <p className="text-slate-200 leading-relaxed whitespace-pre-line">
                  {statVal.best_model_interpretation}
                </p>
              ) : (
                <p className="text-amber-300 italic">
                  Aún no se ha generado `best_model_interpretation`.{' '}
                  {runtimeError
                    ? `Motivo detectado: ${runtimeError}`
                    : 'Ejecute o sincronice el pipeline en Motor Streamlit (Pestaña 3) y pulse «Sincronizar .h5».'}
                </p>
              )}
            </div>

            {/* Bloque 2: Interpretación de las Pruebas Estadísticas */}
            <div className="p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-3">
              <h3 className="font-bold text-emerald-300 text-xs uppercase tracking-wider flex items-center space-x-1.5">
                <Info className="w-4 h-4 text-emerald-400" />
                <span>Interpretación de las Pruebas Estadísticas</span>
              </h3>

              {statVal?.statistical_tests_summary && statVal.statistical_tests_summary.length > 0 && (
                <div className="overflow-x-auto rounded-lg border border-slate-800">
                  <table className="w-full text-left text-[11px] text-slate-300">
                    <thead className="bg-slate-900 text-slate-400 uppercase text-[10px]">
                      <tr>
                        <th className="py-2 px-3">Prueba</th>
                        <th className="py-2 px-3">Estadísticos</th>
                        <th className="py-2 px-3">Significancia / Efecto</th>
                        <th className="py-2 px-3 text-center">Respalda</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {statVal.statistical_tests_summary.map((t, idx) => (
                        <tr key={idx} className="hover:bg-slate-900/50">
                          <td className="py-2 px-3 font-semibold text-white">
                            <span className="text-sky-400 font-mono mr-1">{t.test_number}:</span>
                            {t.test_name}
                          </td>
                          <td className="py-2 px-3 font-mono text-slate-300">{t.statistic_summary}</td>
                          <td className="py-2 px-3 text-slate-300">{t.p_value_summary}</td>
                          <td className="py-2 px-3 text-center">
                            <span
                              className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                                t.supports_winner
                                  ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30'
                                  : 'bg-amber-500/15 text-amber-400 border-amber-500/30'
                              }`}
                            >
                              {t.supports_winner ? 'Sí' : 'No'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {statVal?.statistical_tests_interpretation ? (
                <p className="text-slate-200 leading-relaxed whitespace-pre-line">
                  {statVal.statistical_tests_interpretation}
                </p>
              ) : statVal?.final_conclusion ? (
                <p className="text-slate-300 leading-relaxed whitespace-pre-line">
                  {statVal.final_conclusion}
                </p>
              ) : (
                <p className="text-amber-300 italic">
                  Aún no se ha generado `statistical_tests_interpretation`.{' '}
                  {runtimeError
                    ? `Motivo detectado: ${runtimeError}`
                    : 'Ejecute las pruebas estadísticas en Motor Streamlit (Pestaña 3) y pulse «Sincronizar .h5».'}
                </p>
              )}
            </div>
          </div>
        );
      })()}

      {/* Filter and Search Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-3 flex flex-col sm:flex-row gap-3">
        <div className="flex-1 relative">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar por código, nombre o área..."
            className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-white focus:outline-none focus:border-sky-500"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          {/* Level Filter */}
          <select
            value={levelFilter}
            onChange={(e) => setLevelFilter(e.target.value)}
            className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-1.5 text-xs focus:outline-none"
          >
            <option value="">Criticidad (Todas)</option>
            <option value="Bajo">Bajo</option>
            <option value="Medio">Medio</option>
            <option value="Alto">Alto</option>
            <option value="Crítico">Crítico</option>
          </select>

          {/* Inference Status Filter */}
          <select
            value={inferenceFilter}
            onChange={(e) => setInferenceFilter(e.target.value)}
            className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-1.5 text-xs focus:outline-none"
          >
            <option value="">Inferencia (Todos)</option>
            <option value="Completado">Completado</option>
            <option value="No evaluado">No evaluado</option>
            <option value="En cola">En cola</option>
            <option value="Procesando">Procesando</option>
            <option value="Error">Error</option>
          </select>

          {/* Human Validation Filter */}
          <select
            value={validationFilter}
            onChange={(e) => setValidationFilter(e.target.value)}
            className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-1.5 text-xs focus:outline-none"
          >
            <option value="">Validación (Todos)</option>
            <option value="PENDIENTE">Pendiente</option>
            <option value="EN_REVISION">En revisión</option>
            <option value="APROBADA">Aprobada</option>
            <option value="MODIFICADA_Y_APROBADA">Modificada</option>
            <option value="RECHAZADA">Rechazada</option>
            <option value="REEVALUACION_SOLICITADA">Reevaluación solicitada</option>
          </select>
        </div>
      </div>

      {/* Main AI Evaluations Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider text-[10px] font-bold border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Código Riesgo</th>
                <th className="py-3 px-4">Escenario</th>
                <th className="py-3 px-4">Activo Afectado</th>
                <th className="py-3 px-4">Fecha Evaluación</th>
                <th className="py-3 px-4">Modelo IA</th>
                <th className="py-3 px-4 text-center">P (1-5)</th>
                <th className="py-3 px-4 text-center">I (1-5)</th>
                <th className="py-3 px-4 text-center">Puntuación</th>
                <th className="py-3 px-4">Nivel</th>
                <th className="py-3 px-4 text-center">Inferencia</th>
                <th className="py-3 px-4 text-center">Validación</th>
                <th className="py-3 px-4 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-sans">
              {isLoading ? (
                <tr>
                  <td colSpan={12} className="py-8 text-center text-slate-500">
                    Cargando evaluaciones de inteligencia artificial...
                  </td>
                </tr>
              ) : assessments.length === 0 ? (
                <tr>
                  <td colSpan={12} className="py-8 text-center text-slate-500">
                    No se encontraron evaluaciones con los filtros seleccionados.
                  </td>
                </tr>
              ) : (
                assessments.map((item) => {
                  const valBadge = formatValidationLabel(item.validation_status);
                  const isEvaluating = evaluatingRiskId === item.risk_id;

                  return (
                    <tr key={item.risk_id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-4 font-mono font-bold text-sky-400 whitespace-nowrap">
                        {item.risk_code}
                      </td>
                      <td className="py-3 px-4 font-semibold text-white max-w-xs truncate" title={item.risk_name}>
                        {item.risk_name}
                      </td>
                      <td className="py-3 px-4 text-slate-300 truncate max-w-[140px]" title={item.asset_name}>
                        {item.asset_name}
                      </td>
                      <td className="py-3 px-4 text-slate-400 whitespace-nowrap font-mono text-[11px]">
                        {item.evaluation_date ? new Date(item.evaluation_date).toLocaleDateString() : '--'}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <span className="font-mono text-[11px] text-slate-300" title={item.model_name}>
                          {item.model_name.length > 20 ? item.model_name.slice(0, 20) + '...' : item.model_name}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-center font-mono font-bold text-sky-400">
                        {item.estimated_probability ?? '--'}
                      </td>
                      <td className="py-3 px-4 text-center font-mono font-bold text-amber-400">
                        {item.estimated_impact ?? '--'}
                      </td>
                      <td className="py-3 px-4 text-center font-mono font-bold text-sm">
                        {item.calculated_score ? `${item.calculated_score}/25` : '--'}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        {item.risk_level ? <Badge level={item.risk_level} /> : <span className="text-slate-600">--</span>}
                      </td>
                      <td className="py-3 px-4 text-center whitespace-nowrap">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                          item.inference_status === 'Completado' ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' :
                          item.inference_status === 'Procesando' ? 'bg-sky-500/20 text-sky-400 border-sky-500/30 animate-pulse' :
                          item.inference_status === 'Error' ? 'bg-rose-500/20 text-rose-400 border-rose-500/30' :
                          'bg-slate-800 text-slate-400 border-slate-700'
                        }`}>
                          {item.inference_status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-center whitespace-nowrap">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${valBadge.color}`}>
                          {valBadge.label}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-right space-x-1 whitespace-nowrap">
                        {/* Run AI Evaluation Button */}
                        <button
                          onClick={() => evaluateMutation.mutate(item.risk_id)}
                          disabled={isEvaluating}
                          title={item.assessment_id ? "Ejecutar reevaluación con IA" : "Evaluar este riesgo con IA"}
                          className="p-1.5 text-sky-400 hover:text-white hover:bg-sky-600/30 rounded border border-sky-500/20 transition-all disabled:opacity-50"
                        >
                          <RefreshCw className={`w-3.5 h-3.5 ${isEvaluating ? 'animate-spin' : ''}`} />
                        </button>

                        {/* View Assessment Detail */}
                        {item.assessment_id && (
                          <button
                            onClick={() => handleOpenDetail(item.assessment_id)}
                            title="Ver evaluación, justificación y explicabilidad"
                            className="p-1.5 text-slate-400 hover:text-sky-400 hover:bg-slate-800 rounded border border-slate-700 transition-all"
                          >
                            <Eye className="w-3.5 h-3.5" />
                          </button>
                        )}

                        {/* View History */}
                        <button
                          onClick={() => handleOpenHistory(item.risk_id, item.risk_code)}
                          title="Ver historial de evaluaciones"
                          className="p-1.5 text-slate-400 hover:text-purple-400 hover:bg-slate-800 rounded border border-slate-700 transition-all"
                        >
                          <Layers className="w-3.5 h-3.5" />
                        </button>

                        {/* Go to Human Validation */}
                        {item.assessment_id && (
                          <button
                            onClick={() => navigate('/validations')}
                            title="Ir a validar esta propuesta"
                            className="p-1.5 text-emerald-400 hover:text-white hover:bg-emerald-600/30 rounded border border-emerald-500/20 transition-all"
                          >
                            <UserCheck className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* MODAL: Full Detailed Assessment & Explainability */}
      <Modal
        isOpen={isDetailModalOpen}
        onClose={() => setIsDetailModalOpen(false)}
        title={detailedAssessment ? `Evaluación IA: ${detailedAssessment.risk_code} (Ciclo ${detailedAssessment.assessment_cycle})` : 'Detalle de Evaluación'}
      >
        {detailedAssessment && (
          <div className="space-y-5 text-xs text-slate-300 max-h-[75vh] overflow-y-auto pr-1">
            {/* Risk Context Card */}
            <div className="p-4 bg-slate-950 rounded-xl border border-slate-800 space-y-2">
              <div className="flex items-center justify-between border-b border-slate-900 pb-2">
                <span className="font-mono text-xs font-bold text-sky-400">{detailedAssessment.risk_code}</span>
                <span className="text-[11px] text-slate-400">Activo: <b className="text-white">{detailedAssessment.asset_name}</b> ({detailedAssessment.asset_classification})</span>
              </div>
              <h3 className="font-bold text-sm text-white">{detailedAssessment.risk_name}</h3>
              <p className="text-slate-400 text-xs">{detailedAssessment.scenario}</p>

              <div className="grid grid-cols-2 gap-2 pt-1 font-mono text-[11px] text-slate-400">
                <div>Amenaza: <span className="text-slate-200">{detailedAssessment.threat_name}</span></div>
                <div>Vulnerabilidad: <span className="text-slate-200">{detailedAssessment.vulnerability_name} ({detailedAssessment.vulnerability_severity})</span></div>
              </div>
            </div>

            {/* AI Scores Summary */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-center">
                <span className="text-[10px] uppercase text-slate-500 font-bold block">Probabilidad IA</span>
                <span className="text-lg font-bold text-sky-400 font-mono">{detailedAssessment.estimated_probability} / 5</span>
              </div>
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-center">
                <span className="text-[10px] uppercase text-slate-500 font-bold block">Impacto IA</span>
                <span className="text-lg font-bold text-amber-400 font-mono">{detailedAssessment.estimated_impact} / 5</span>
              </div>
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-center">
                <span className="text-[10px] uppercase text-slate-500 font-bold block">Puntuación P × I</span>
                <span className="text-lg font-bold text-white font-mono">{detailedAssessment.calculated_score} / 25</span>
              </div>
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-center">
                <span className="text-[10px] uppercase text-slate-500 font-bold block">Criticidad</span>
                <div className="mt-1"><Badge level={detailedAssessment.risk_level} /></div>
              </div>
            </div>

            {/* XAI Justification */}
            <div className="p-4 bg-sky-950/20 border border-sky-500/30 rounded-xl space-y-2">
              <h4 className="font-bold text-sky-300 text-xs flex items-center space-x-1.5">
                <Sparkles className="w-4 h-4 text-sky-400" />
                <span>Explicabilidad y Justificación Estructurada (XAI)</span>
              </h4>
              <p className="text-slate-200 leading-relaxed text-xs">{detailedAssessment.justification}</p>
            </div>

            {/* Factors & Evidences Considered */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-2">
                <span className="font-bold text-[11px] text-slate-300 uppercase block">Factores Evaluados</span>
                <ul className="list-disc list-inside space-y-1 text-slate-400 text-[11px]">
                  {detailedAssessment.factors_considered?.map((f, idx) => (
                    <li key={idx}>{f}</li>
                  ))}
                </ul>
              </div>

              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-2">
                <span className="font-bold text-[11px] text-slate-300 uppercase block">Evidencias Analizadas</span>
                <ul className="list-disc list-inside space-y-1 text-slate-400 text-[11px]">
                  {detailedAssessment.evidences_considered?.map((e, idx) => (
                    <li key={idx}>{e}</li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Suggested Treatment and Controls */}
            <div className="p-4 bg-emerald-950/20 border border-emerald-500/30 rounded-xl space-y-2">
              <div className="flex items-center justify-between">
                <h4 className="font-bold text-emerald-300 text-xs">Estrategia y Controles Sugeridos por la IA</h4>
                <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold text-[10px]">
                  Estrategia: {detailedAssessment.suggested_treatment}
                </span>
              </div>
              <ul className="list-disc list-inside space-y-1 text-slate-300 text-xs">
                {detailedAssessment.recommended_controls?.map((c, idx) => (
                  <li key={idx}>{c}</li>
                ))}
              </ul>
            </div>

            {/* Technical Metadata */}
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-2 text-[11px] font-mono">
              <span className="font-sans font-bold text-slate-400 text-xs block">Metadatos Técnicos de Inferencia</span>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-slate-400">
                <div>Proveedor: <b className="text-white capitalize">{detailedAssessment.provider_type}</b></div>
                <div>Modelo: <b className="text-white">{detailedAssessment.model_name}</b></div>
                <div>Modo: <b className={detailedAssessment.is_demo_mode ? "text-amber-400" : "text-emerald-400"}>
                  {detailedAssessment.is_demo_mode ? "Demostración Heurística" : "Inferencia Real"}
                </b></div>
                <div>Rúbrica: <b className="text-white">{detailedAssessment.rubric_version}</b></div>
                <div>Prompt: <b className="text-white">{detailedAssessment.prompt_version}</b></div>
                <div>Latencia: <b className="text-white">{detailedAssessment.evaluation_duration_ms} ms</b></div>
                <div className="col-span-2 sm:col-span-3 truncate">
                  ID de Ejecución: <b className="text-sky-400">{detailedAssessment.execution_id}</b>
                </div>
              </div>
            </div>

            {/* Modal Actions */}
            <div className="flex justify-between items-center pt-3 border-t border-slate-800">
              <button
                type="button"
                onClick={() => {
                  setIsDetailModalOpen(false);
                  navigate('/validations');
                }}
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold"
              >
                <UserCheck className="w-3.5 h-3.5" />
                <span>Validar en Módulo 6 →</span>
              </button>

              <button
                type="button"
                onClick={() => setIsDetailModalOpen(false)}
                className="px-4 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-semibold"
              >
                Cerrar
              </button>
            </div>
          </div>
        )}
      </Modal>

      {/* MODAL: Historical Cycles for Risk */}
      <Modal
        isOpen={isHistoryModalOpen}
        onClose={() => setIsHistoryModalOpen(false)}
        title={`Historial de Evaluaciones: ${historyRiskCode}`}
      >
        <div className="space-y-4 text-xs text-slate-300 max-h-[70vh] overflow-y-auto">
          {riskHistory.length === 0 ? (
            <p className="py-6 text-center text-slate-500 italic">No existen evaluaciones previas registradas.</p>
          ) : (
            riskHistory.map((item) => (
              <div key={item.id} className="p-4 bg-slate-950 rounded-xl border border-slate-800 space-y-2.5">
                <div className="flex items-center justify-between border-b border-slate-900 pb-2">
                  <div className="flex items-center space-x-2">
                    <span className="px-2 py-0.5 rounded bg-sky-500/20 text-sky-400 font-mono font-bold text-[10px]">
                      Ciclo #{item.assessment_cycle}
                    </span>
                    <span className="text-slate-400 text-[11px] font-mono">
                      {new Date(item.created_at).toLocaleString()}
                    </span>
                  </div>
                  <span className="text-[10px] font-semibold text-slate-300">{item.status}</span>
                </div>

                {item.ai_assessment && (
                  <div className="space-y-1">
                    <div className="flex items-center justify-between text-xs font-bold">
                      <span className="text-sky-300">Propuesta IA:</span>
                      <span className="font-mono text-white">
                        P: {item.ai_assessment.estimated_probability} | I: {item.ai_assessment.estimated_impact} → Score {item.ai_assessment.calculated_score}/25 ({item.ai_assessment.risk_level})
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-400 italic">{item.ai_assessment.justification.slice(0, 160)}...</p>
                  </div>
                )}

                {item.human_validation ? (
                  <div className="pt-2 border-t border-slate-900 space-y-1">
                    <div className="flex items-center justify-between text-xs font-bold text-emerald-400">
                      <span>Decisión Humana ({item.human_validation.decision}):</span>
                      <span className="font-mono">
                        P: {item.human_validation.validated_probability} | I: {item.human_validation.validated_impact} → Score {item.human_validation.validated_score}/25
                      </span>
                    </div>
                    {item.human_validation.modification_reason && (
                      <p className="text-[11px] text-slate-400">
                        <b>Motivo:</b> {item.human_validation.modification_reason}
                      </p>
                    )}
                  </div>
                ) : (
                  <div className="pt-1 text-[11px] text-amber-400 font-medium">
                    ⏳ Pendiente de validación humana
                  </div>
                )}
              </div>
            ))
          )}

          <div className="flex justify-end pt-2">
            <button
              type="button"
              onClick={() => setIsHistoryModalOpen(false)}
              className="px-4 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-semibold"
            >
              Cerrar
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
};
