import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  UserCheck, Check, Edit3, XCircle, RotateCcw, ShieldAlert,
  Search, Filter, Eye, CheckCircle2, AlertTriangle, Clock,
  FileText, BarChart2, ChevronRight, Sliders, PlayCircle
} from 'lucide-react';
import api from '../api/client';
import {
  ValidationListItem, RubricResponse, ScientificValidationMetrics
} from '../types';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { SequentialNav } from '../components/common/SequentialNav';
import { useLanguage } from '../context/LanguageContext';

export const HumanValidation: React.FC = () => {
  const { t, lang } = useLanguage();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<'pending' | 'history'>('pending');

  // Filters for History
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [levelFilter, setLevelFilter] = useState('');

  // Selected item for action
  const [selectedItem, setSelectedItem] = useState<ValidationListItem | null>(null);

  // Validation Form state
  const [isValidationModalOpen, setIsValidationModalOpen] = useState(false);
  const [decision, setDecision] = useState<'APROBADA' | 'MODIFICADA_Y_APROBADA' | 'RECHAZADA' | 'REEVALUACION_SOLICITADA'>('APROBADA');
  const [prob, setProb] = useState<number>(3);
  const [impact, setImpact] = useState<number>(3);
  const [treatment, setTreatment] = useState<string>('Mitigar');
  const [justification, setJustification] = useState('');
  const [formError, setFormError] = useState('');

  // Detail Modal
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);
  const [detailItem, setDetailItem] = useState<ValidationListItem | null>(null);

  // Toast
  const [toastMessage, setToastMessage] = useState('');
  const triggerToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(''), 4000);
  };

  // Queries
  const { data: pendingList = [], isLoading: loadingPending } = useQuery<ValidationListItem[]>({
    queryKey: ['pending-validations'],
    queryFn: async () => (await api.get('/assessments/validations/pending')).data,
  });

  const { data: historyList = [], isLoading: loadingHistory } = useQuery<ValidationListItem[]>({
    queryKey: ['validations-history', search, statusFilter, levelFilter],
    queryFn: async () => {
      const resp = await api.get('/assessments/validations/history', {
        params: {
          search: search || undefined,
          validation_status: statusFilter || undefined,
          risk_level: levelFilter || undefined,
        },
      });
      return resp.data;
    },
  });

  const { data: metrics } = useQuery<ScientificValidationMetrics>({
    queryKey: ['validation-scientific-metrics'],
    queryFn: async () => (await api.get('/assessments/validations/metrics')).data,
  });

  const { data: rubric } = useQuery<RubricResponse>({
    queryKey: ['active-rubric-validation'],
    queryFn: async () => (await api.get('/assessments/rubric')).data,
  });

  // Start Review Mutation
  const startReviewMutation = useMutation({
    mutationFn: async (assessmentId: string) => {
      const resp = await api.post(`/assessments/start-review/${assessmentId}`);
      return resp.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pending-validations'] });
      queryClient.invalidateQueries({ queryKey: ['validations-history'] });
      triggerToast('Revisión iniciada formalmente (En revisión).');
    },
  });

  // Submit Validation Mutation
  const validationMutation = useMutation({
    mutationFn: async () => {
      if (!selectedItem) return;

      const payload = {
        decision,
        validated_probability: Number(prob),
        validated_impact: Number(impact),
        suggested_treatment: treatment,
        modification_reason: decision === 'MODIFICADA_Y_APROBADA' ? justification : undefined,
        rejection_reason: decision === 'RECHAZADA' || decision === 'REEVALUACION_SOLICITADA' ? justification : undefined,
        duration_seconds: 40,
      };

      const resp = await api.post(`/assessments/validate/${selectedItem.assessment_id}`, payload);
      return resp.data;
    },
    onSuccess: (data) => {
      setIsValidationModalOpen(false);
      setSelectedItem(null);
      setFormError('');
      queryClient.invalidateQueries({ queryKey: ['pending-validations'] });
      queryClient.invalidateQueries({ queryKey: ['validations-history'] });
      queryClient.invalidateQueries({ queryKey: ['validation-scientific-metrics'] });
      queryClient.invalidateQueries({ queryKey: ['ai-assessments-list'] });
      queryClient.invalidateQueries({ queryKey: ['risks'] });
      triggerToast(`Decisión registrada exitosamente: ${data.decision}.`);
    },
    onError: (err: any) => {
      setFormError(err.response?.data?.detail || 'Error al guardar la validación.');
    },
  });

  const openValidationModal = (item: ValidationListItem, initialDecision: 'APROBADA' | 'MODIFICADA_Y_APROBADA' | 'RECHAZADA' | 'REEVALUACION_SOLICITADA') => {
    setSelectedItem(item);
    setDecision(initialDecision);
    setProb(item.ai_probability ?? 3);
    setImpact(item.ai_impact ?? 3);
    setTreatment(item.suggested_treatment || 'Mitigar');
    setJustification('');
    setFormError('');
    setIsValidationModalOpen(true);
  };

  const getStatusBadge = (status: string) => {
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
            <UserCheck className="w-7 h-7 text-emerald-400" />
            <span>{t('val.title')}</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            {t('val.subtitle')}
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-mono text-slate-400 self-start sm:self-auto">
          <span className="px-3 py-1 bg-slate-900 rounded-lg border border-slate-800">
            {lang === 'en' ? 'Pending' : 'Pendientes'}: <b className="text-amber-400">{pendingList.length}</b>
          </span>
          <span className="px-3 py-1 bg-slate-900 rounded-lg border border-slate-800">
            {lang === 'en' ? 'History' : 'Histórico'}: <b className="text-white">{historyList.length}</b>
          </span>
        </div>
      </div>

      {/* Scientific Metrics Summary Cards */}
      {metrics && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl text-center">
            <span className="text-[10px] uppercase text-slate-500 font-bold block">Tasa Aceptación IA</span>
            <span className="text-base font-bold text-emerald-400 font-mono">{metrics.acceptance_rate_percent}%</span>
          </div>
          <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl text-center">
            <span className="text-[10px] uppercase text-slate-500 font-bold block">Tasa Modificación</span>
            <span className="text-base font-bold text-purple-400 font-mono">{metrics.modification_rate_percent}%</span>
          </div>
          <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl text-center">
            <span className="text-[10px] uppercase text-slate-500 font-bold block">Tasa Rechazo</span>
            <span className="text-base font-bold text-rose-400 font-mono">{metrics.rejection_rate_percent}%</span>
          </div>
          <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl text-center">
            <span className="text-[10px] uppercase text-slate-500 font-bold block">MAE Probabilidad</span>
            <span className="text-base font-bold text-sky-400 font-mono">{metrics.mae_probability}</span>
          </div>
          <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl text-center">
            <span className="text-[10px] uppercase text-slate-500 font-bold block">MAE Impacto</span>
            <span className="text-base font-bold text-amber-400 font-mono">{metrics.mae_impact}</span>
          </div>
          <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl text-center">
            <span className="text-[10px] uppercase text-slate-500 font-bold block">Tiempo Medio</span>
            <span className="text-base font-bold text-white font-mono">{metrics.avg_validation_duration_seconds}s</span>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="flex space-x-2 border-b border-slate-800 pb-3">
        <button
          onClick={() => setActiveTab('pending')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-bold transition-all ${
            activeTab === 'pending'
              ? 'bg-amber-600/20 text-amber-400 border border-amber-500/30'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <Clock className="w-4 h-4" />
          <span>Pendientes de Validación ({pendingList.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('history')}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-bold transition-all ${
            activeTab === 'history'
              ? 'bg-emerald-600/20 text-emerald-400 border border-emerald-500/30'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <BarChart2 className="w-4 h-4" />
          <span>Historial de Validaciones ({historyList.length})</span>
        </button>
      </div>

      {/* Tab 2 Filter bar (shown when on history tab) */}
      {activeTab === 'history' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-3 flex flex-col sm:flex-row gap-3">
          <div className="flex-1 relative">
            <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Buscar en el historial por código o nombre de riesgo..."
              className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-white focus:outline-none focus:border-emerald-500"
            />
          </div>

          <div className="flex gap-2">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-1.5 text-xs focus:outline-none"
            >
              <option value="">Todos los Estados</option>
              <option value="APROBADA">Aprobada</option>
              <option value="MODIFICADA_Y_APROBADA">Modificada y aprobada</option>
              <option value="RECHAZADA">Rechazada</option>
              <option value="REEVALUACION_SOLICITADA">Reevaluación solicitada</option>
              <option value="EN_REVISION">En revisión</option>
              <option value="PENDIENTE">Pendiente</option>
            </select>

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
          </div>
        </div>
      )}

      {/* Main Validation Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider text-[10px] font-bold border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Código Riesgo</th>
                <th className="py-3 px-4">Nombre del Riesgo</th>
                <th className="py-3 px-4">Fecha Eval. IA</th>
                <th className="py-3 px-4 text-center">Score IA</th>
                <th className="py-3 px-4">Nivel IA</th>
                <th className="py-3 px-4 text-center">Score Humano</th>
                <th className="py-3 px-4">Nivel Validado</th>
                <th className="py-3 px-4 text-center">Estado Validación</th>
                <th className="py-3 px-4">Validador</th>
                <th className="py-3 px-4">Fecha Decisión</th>
                <th className="py-3 px-4 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-sans">
              {activeTab === 'pending' ? (
                loadingPending ? (
                  <tr>
                    <td colSpan={11} className="py-8 text-center text-slate-500">Cargando cola de evaluaciones pendientes...</td>
                  </tr>
                ) : pendingList.length === 0 ? (
                  <tr>
                    <td colSpan={11} className="py-8 text-center text-slate-500">
                      No hay evaluaciones pendientes en este momento. Todas las propuestas han sido validadas.
                    </td>
                  </tr>
                ) : (
                  pendingList.map((item) => {
                    const badge = getStatusBadge(item.validation_status);
                    return (
                      <tr key={item.assessment_id} className="hover:bg-slate-800/40 transition-colors">
                        <td className="py-3 px-4 font-mono font-bold text-sky-400 whitespace-nowrap">
                          {item.risk_code}
                        </td>
                        <td className="py-3 px-4 font-semibold text-white max-w-xs truncate" title={item.risk_name}>
                          {item.risk_name}
                        </td>
                        <td className="py-3 px-4 text-slate-400 whitespace-nowrap font-mono text-[11px]">
                          {item.ai_evaluation_date ? new Date(item.ai_evaluation_date).toLocaleDateString() : '--'}
                        </td>
                        <td className="py-3 px-4 text-center font-mono font-bold text-sky-400">
                          {item.ai_score ? `${item.ai_score}/25` : '--'}
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          {item.ai_level ? <Badge level={item.ai_level} /> : '--'}
                        </td>
                        <td className="py-3 px-4 text-center font-mono font-bold text-slate-500">
                          {item.human_score ? `${item.human_score}/25` : '--'}
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          {item.human_level ? <Badge level={item.human_level} /> : <span className="text-slate-600 font-mono">Pendiente</span>}
                        </td>
                        <td className="py-3 px-4 text-center whitespace-nowrap">
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${badge.color}`}>
                            {badge.label}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-slate-400 whitespace-nowrap">
                          {item.validator_name || <span className="text-slate-600">--</span>}
                        </td>
                        <td className="py-3 px-4 text-slate-400 whitespace-nowrap font-mono text-[11px]">
                          {item.decision_date ? new Date(item.decision_date).toLocaleDateString() : '--'}
                        </td>
                        <td className="py-3 px-4 text-right space-x-1.5 whitespace-nowrap">
                          {item.validation_status === 'PENDIENTE' && (
                            <button
                              onClick={() => startReviewMutation.mutate(item.assessment_id)}
                              title="Iniciar revisión formal"
                              className="px-2 py-1 bg-sky-600/20 hover:bg-sky-600/30 text-sky-400 border border-sky-500/30 rounded text-[11px] font-bold"
                            >
                              Revisar
                            </button>
                          )}
                          <button
                            onClick={() => openValidationModal(item, 'APROBADA')}
                            title="Aprobar sin cambios"
                            className="px-2 py-1 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-400 border border-emerald-500/30 rounded text-[11px] font-bold"
                          >
                            Aprobar
                          </button>
                          <button
                            onClick={() => openValidationModal(item, 'MODIFICADA_Y_APROBADA')}
                            title="Modificar valores y aprobar"
                            className="px-2 py-1 bg-purple-600/20 hover:bg-purple-600/30 text-purple-400 border border-purple-500/30 rounded text-[11px] font-bold"
                          >
                            Modificar
                          </button>
                          <button
                            onClick={() => openValidationModal(item, 'RECHAZADA')}
                            title="Rechazar evaluación"
                            className="px-2 py-1 bg-rose-600/20 hover:bg-rose-600/30 text-rose-400 border border-rose-500/30 rounded text-[11px] font-bold"
                          >
                            Rechazar
                          </button>
                          <button
                            onClick={() => openValidationModal(item, 'REEVALUACION_SOLICITADA')}
                            title="Solicitar nueva inferencia IA"
                            className="px-2 py-1 bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-400 border border-indigo-500/30 rounded text-[11px] font-bold"
                          >
                            Reevaluar
                          </button>
                        </td>
                      </tr>
                    );
                  })
                )
              ) : (
                /* Tab 2: Full History (NO RECORD EVER DISAPPEARS) */
                loadingHistory ? (
                  <tr>
                    <td colSpan={11} className="py-8 text-center text-slate-500">Cargando historial permanente de validaciones...</td>
                  </tr>
                ) : historyList.length === 0 ? (
                  <tr>
                    <td colSpan={11} className="py-8 text-center text-slate-500">No se encontraron registros en el historial.</td>
                  </tr>
                ) : (
                  historyList.map((item) => {
                    const badge = getStatusBadge(item.validation_status);
                    return (
                      <tr key={item.assessment_id} className="hover:bg-slate-800/40 transition-colors">
                        <td className="py-3 px-4 font-mono font-bold text-sky-400 whitespace-nowrap">
                          {item.risk_code}
                        </td>
                        <td className="py-3 px-4 font-semibold text-white max-w-xs truncate" title={item.risk_name}>
                          {item.risk_name}
                        </td>
                        <td className="py-3 px-4 text-slate-400 whitespace-nowrap font-mono text-[11px]">
                          {item.ai_evaluation_date ? new Date(item.ai_evaluation_date).toLocaleDateString() : '--'}
                        </td>
                        <td className="py-3 px-4 text-center font-mono font-bold text-sky-400">
                          {item.ai_score ? `${item.ai_score}/25` : '--'}
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          {item.ai_level ? <Badge level={item.ai_level} /> : '--'}
                        </td>
                        <td className="py-3 px-4 text-center font-mono font-bold text-white">
                          {item.human_score ? `${item.human_score}/25` : '--'}
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          {item.human_level ? <Badge level={item.human_level} /> : <span className="text-slate-600 font-mono">--</span>}
                        </td>
                        <td className="py-3 px-4 text-center whitespace-nowrap">
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${badge.color}`}>
                            {badge.label}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-slate-300 whitespace-nowrap">
                          {item.validator_name || <span className="text-slate-600">--</span>}
                        </td>
                        <td className="py-3 px-4 text-slate-400 whitespace-nowrap font-mono text-[11px]">
                          {item.decision_date ? new Date(item.decision_date).toLocaleDateString() : '--'}
                        </td>
                        <td className="py-3 px-4 text-right whitespace-nowrap">
                          <button
                            onClick={() => {
                              setDetailItem(item);
                              setIsDetailModalOpen(true);
                            }}
                            className="inline-flex items-center space-x-1 px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white rounded text-[11px] font-semibold border border-slate-700 transition-colors"
                          >
                            <Eye className="w-3 h-3" />
                            <span>Ver Detalle</span>
                          </button>
                        </td>
                      </tr>
                    );
                  })
                )
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* MODAL: Human Validation Decision Form */}
      <Modal
        isOpen={isValidationModalOpen}
        onClose={() => setIsValidationModalOpen(false)}
        title={selectedItem ? `Validación Formal: ${selectedItem.risk_code} (Ciclo ${selectedItem.cycle})` : 'Validación'}
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            validationMutation.mutate();
          }}
          className="space-y-4 text-xs"
        >
          {formError && (
            <div className="p-3 bg-rose-950/40 border border-rose-500/30 rounded-lg text-rose-400 text-xs">
              {formError}
            </div>
          )}

          {/* Context box */}
          {selectedItem && (
            <div className="p-3.5 bg-slate-950 rounded-xl border border-slate-800 space-y-1.5">
              <div className="flex justify-between items-center text-slate-400 font-mono text-[11px]">
                <span>Riesgo: <b className="text-sky-400">{selectedItem.risk_code}</b></span>
                <span>Propuesta IA: <b className="text-white">{selectedItem.ai_score}/25 ({selectedItem.ai_level})</b></span>
              </div>
              <h4 className="font-bold text-sm text-white">{selectedItem.risk_name}</h4>
            </div>
          )}

          {/* Decision Selector */}
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-300 mb-1.5">Decisión del Especialista *</label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setDecision('APROBADA')}
                className={`p-2.5 rounded-lg border text-left flex items-center space-x-2 transition-all ${
                  decision === 'APROBADA'
                    ? 'bg-emerald-500/20 border-emerald-500 text-emerald-300 font-bold'
                    : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white'
                }`}
              >
                <Check className="w-4 h-4 text-emerald-400" />
                <div>
                  <div className="text-xs">Aprobar Propuesta</div>
                  <div className="text-[10px] text-slate-500 font-normal">Acepta valores de la IA</div>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setDecision('MODIFICADA_Y_APROBADA')}
                className={`p-2.5 rounded-lg border text-left flex items-center space-x-2 transition-all ${
                  decision === 'MODIFICADA_Y_APROBADA'
                    ? 'bg-purple-500/20 border-purple-500 text-purple-300 font-bold'
                    : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white'
                }`}
              >
                <Edit3 className="w-4 h-4 text-purple-400" />
                <div>
                  <div className="text-xs">Modificar y Aprobar</div>
                  <div className="text-[10px] text-slate-500 font-normal">Corrige P, I o Tratamiento</div>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setDecision('RECHAZADA')}
                className={`p-2.5 rounded-lg border text-left flex items-center space-x-2 transition-all ${
                  decision === 'RECHAZADA'
                    ? 'bg-rose-500/20 border-rose-500 text-rose-300 font-bold'
                    : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white'
                }`}
              >
                <XCircle className="w-4 h-4 text-rose-400" />
                <div>
                  <div className="text-xs">Rechazar Evaluación</div>
                  <div className="text-[10px] text-slate-500 font-normal">Inadecuada o no aplicable</div>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setDecision('REEVALUACION_SOLICITADA')}
                className={`p-2.5 rounded-lg border text-left flex items-center space-x-2 transition-all ${
                  decision === 'REEVALUACION_SOLICITADA'
                    ? 'bg-indigo-500/20 border-indigo-500 text-indigo-300 font-bold'
                    : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white'
                }`}
              >
                <RotateCcw className="w-4 h-4 text-indigo-400" />
                <div>
                  <div className="text-xs">Solicitar Reevaluación</div>
                  <div className="text-[10px] text-slate-500 font-normal">Requiere nueva inferencia</div>
                </div>
              </button>
            </div>
          </div>

          {/* Conditional Modification Form */}
          {decision === 'MODIFICADA_Y_APROBADA' && (
            <div className="p-3.5 bg-slate-950 rounded-xl border border-slate-800 space-y-3">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-sky-400 mb-1">Probabilidad Validada (1..5)</label>
                  <select
                    value={prob}
                    onChange={(e) => setProb(Number(e.target.value))}
                    className="w-full bg-slate-900 border border-slate-800 rounded-lg p-2 text-xs text-white focus:outline-none"
                  >
                    <option value={1}>1 - Muy Improbable</option>
                    <option value={2}>2 - Poco Probable</option>
                    <option value={3}>3 - Posible</option>
                    <option value={4}>4 - Probable</option>
                    <option value={5}>5 - Casi Seguro</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-amber-400 mb-1">Impacto Validado (1..5)</label>
                  <select
                    value={impact}
                    onChange={(e) => setImpact(Number(e.target.value))}
                    className="w-full bg-slate-900 border border-slate-800 rounded-lg p-2 text-xs text-white focus:outline-none"
                  >
                    <option value={1}>1 - Insignificante</option>
                    <option value={2}>2 - Menor</option>
                    <option value={3}>3 - Moderado</option>
                    <option value={4}>4 - Mayor</option>
                    <option value={5}>5 - Catastrófico</option>
                  </select>
                </div>
              </div>

              <div className="flex items-center justify-between text-xs pt-1 border-t border-slate-900">
                <span className="text-slate-400">Puntuación Recalculada Determinísticamente:</span>
                <span className="font-mono font-bold text-emerald-400 text-sm">{prob * impact} / 25</span>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Estrategia de Tratamiento Aprobada</label>
                <select
                  value={treatment}
                  onChange={(e) => setTreatment(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-800 rounded-lg p-2 text-xs text-white focus:outline-none"
                >
                  <option value="Mitigar">Mitigar (Aplicar controles adicionales)</option>
                  <option value="Evitar">Evitar (Eliminar o modificar el proceso)</option>
                  <option value="Transferir">Transferir (Seguros o terceros)</option>
                  <option value="Aceptar">Aceptar (Asumir formalmente el riesgo)</option>
                </select>
              </div>
            </div>
          )}

          {/* Justification Field (Mandatory for modified, rejected or re-evaluation) */}
          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">
              {decision === 'MODIFICADA_Y_APROBADA'
                ? 'Justificación Obligatoria de la Modificación *'
                : decision === 'RECHAZADA'
                ? 'Motivo Obligatorio del Rechazo *'
                : decision === 'REEVALUACION_SOLICITADA'
                ? 'Motivo Obligatorio para Solicitar Nueva Inferencia *'
                : 'Observaciones de Aprobación (Opcional)'}
            </label>
            <textarea
              rows={3}
              required={decision !== 'APROBADA'}
              value={justification}
              onChange={(e) => setJustification(e.target.value)}
              placeholder={
                decision === 'MODIFICADA_Y_APROBADA'
                  ? 'Explique por qué se ajustan la probabilidad o el impacto según el contexto de seguridad...'
                  : decision === 'RECHAZADA'
                  ? 'Indique las inconsistencias o motivos por los cuales se desestima la evaluación...'
                  : 'Comentarios del especialista para el expediente de auditoría...'
              }
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
            />
          </div>

          <div className="flex justify-end space-x-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              onClick={() => setIsValidationModalOpen(false)}
              className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-semibold"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={validationMutation.isPending}
              className="px-5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-emerald-600/20"
            >
              {validationMutation.isPending ? 'Guardando en BD...' : 'Confirmar Decisión'}
            </button>
          </div>
        </form>
      </Modal>

      {/* MODAL: Full Historical Detail View */}
      <Modal
        isOpen={isDetailModalOpen}
        onClose={() => setIsDetailModalOpen(false)}
        title={detailItem ? `Expediente de Validación: ${detailItem.risk_code}` : 'Detalle'}
      >
        {detailItem && (
          <div className="space-y-4 text-xs text-slate-300 max-h-[70vh] overflow-y-auto pr-1">
            <div className="p-4 bg-slate-950 rounded-xl border border-slate-800 space-y-2">
              <div className="flex justify-between items-center text-[11px] font-mono text-slate-400">
                <span>Riesgo: <b className="text-sky-400">{detailItem.risk_code}</b></span>
                <span>Ciclo: <b>#{detailItem.cycle}</b></span>
              </div>
              <h3 className="font-bold text-sm text-white">{detailItem.risk_name}</h3>
            </div>

            {/* Comparison Grid: AI vs Human */}
            <div className="grid grid-cols-2 gap-4">
              {/* AI Proposal */}
              <div className="p-3.5 bg-slate-950 rounded-xl border border-sky-500/20 space-y-2">
                <span className="font-bold text-sky-400 uppercase text-[10px] block">Propuesta Asistida por IA</span>
                <div className="text-xl font-bold font-mono text-white">{detailItem.ai_score ? `${detailItem.ai_score} / 25` : '--'}</div>
                <div className="text-xs text-slate-400 font-mono">
                  P: {detailItem.ai_probability ?? '--'} | I: {detailItem.ai_impact ?? '--'}
                </div>
                {detailItem.ai_level && <Badge level={detailItem.ai_level} />}
                <p className="text-[10px] text-slate-500 font-mono mt-1">Modelo: {detailItem.model_name || 'IA Experta'}</p>
              </div>

              {/* Human Decision */}
              <div className="p-3.5 bg-slate-950 rounded-xl border border-emerald-500/20 space-y-2">
                <span className="font-bold text-emerald-400 uppercase text-[10px] block">Decisión Humana Formal</span>
                <div className="text-xl font-bold font-mono text-white">{detailItem.human_score ? `${detailItem.human_score} / 25` : '--'}</div>
                <div className="text-xs text-slate-400 font-mono">
                  P: {detailItem.human_probability ?? '--'} | I: {detailItem.human_impact ?? '--'}
                </div>
                {detailItem.human_level ? <Badge level={detailItem.human_level} /> : <span className="text-slate-600">Pendiente</span>}
                <p className="text-[10px] text-slate-500 font-mono mt-1">Validador: {detailItem.validator_name || '--'}</p>
              </div>
            </div>

            {/* Divergence note */}
            {detailItem.human_score && detailItem.ai_score && (
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-center justify-between text-xs">
                <span className="text-slate-400">Divergencia de Puntuación (|Humano - IA|):</span>
                <span className="font-mono font-bold text-white">
                  {Math.abs(detailItem.human_score - detailItem.ai_score)} puntos
                </span>
              </div>
            )}

            {/* Justification / Reason */}
            {(detailItem.modification_reason || detailItem.rejection_reason) && (
              <div className="p-3.5 bg-slate-950 rounded-xl border border-slate-800 space-y-1.5">
                <span className="font-bold text-slate-300 text-xs block">Fundamento Registrado:</span>
                <p className="text-slate-400 leading-relaxed text-xs">
                  {detailItem.modification_reason || detailItem.rejection_reason}
                </p>
              </div>
            )}

            <div className="flex justify-end pt-2">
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
    </div>
  );
};
