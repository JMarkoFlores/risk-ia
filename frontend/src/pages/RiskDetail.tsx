import React, { useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft, Brain, UserCheck, Wrench, Shield, AlertTriangle,
  Upload, FileText, CheckCircle2, HelpCircle
} from 'lucide-react';
import api from '../api/client';
import { Risk, RiskAssessmentDetail } from '../types';
import { Badge } from '../components/common/Badge';
import { ExplainabilityBox } from '../components/common/ExplainabilityBox';
import { SequentialNav } from '../components/common/SequentialNav';

export const RiskDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [evaluating, setEvaluating] = useState(false);
  const [evalError, setEvalError] = useState('');

  // Fetch Risk
  const { data: risk, isLoading } = useQuery<Risk>({
    queryKey: ['risk', id],
    queryFn: async () => (await api.get(`/risks/${id}`)).data,
  });

  // Fetch Assessments history
  const { data: assessments = [] } = useQuery<RiskAssessmentDetail[]>({
    queryKey: ['assessments', id],
    queryFn: async () => (await api.get(`/assessments/risk/${id}`)).data,
  });

  const latestAssessment = assessments[0];
  const aiEval = latestAssessment?.ai_assessment;
  const humanVal = latestAssessment?.human_validation;

  // Trigger AI Evaluation mutation
  const runAiMutation = useMutation({
    mutationFn: async () => {
      setEvaluating(true);
      setEvalError('');
      const resp = await api.post(`/assessments/evaluate-ai/${id}`);
      return resp.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['risk', id] });
      queryClient.invalidateQueries({ queryKey: ['assessments', id] });
      setEvaluating(false);
    },
    onError: (err: any) => {
      setEvalError(err.response?.data?.detail || 'Error al ejecutar evaluación IA.');
      setEvaluating(false);
    },
  });

  if (isLoading || !risk) {
    return <div className="text-center py-12 text-slate-400">Cargando detalles del riesgo...</div>;
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <SequentialNav currentPathOverride="/risks" extraBreadcrumb={`Detalle: ${risk.code}`} />

      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div className="flex items-center space-x-3">
          <button
            onClick={() => navigate('/risks')}
            className="p-2 bg-slate-900 hover:bg-slate-800 rounded-lg text-slate-400 hover:text-white transition-colors border border-slate-800"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <div className="flex items-center space-x-2">
              <span className="font-mono font-bold text-sky-400 text-sm">{risk.code}</span>
              <Badge status={risk.status} />
              {risk.current_level && <Badge level={risk.current_level} />}
            </div>
            <h1 className="text-xl font-bold text-white tracking-tight mt-1">{risk.name}</h1>
          </div>
        </div>

        <div className="flex items-center space-x-2">
          {/* AI Evaluation Button */}
          <button
            onClick={() => runAiMutation.mutate()}
            disabled={evaluating}
            className="px-4 py-2 bg-sky-600 hover:bg-sky-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-sky-600/20 flex items-center space-x-2 disabled:opacity-50"
          >
            <Brain className="w-4 h-4" />
            <span>{evaluating ? 'Procesando en LangFlow...' : 'Evaluar con IA'}</span>
          </button>

          {/* Human Validation Button */}
          {latestAssessment && !humanVal && (
            <button
              onClick={() => navigate('/validations')}
              className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-emerald-600/20 flex items-center space-x-2"
            >
              <UserCheck className="w-4 h-4" />
              <span>Validar Propuesta</span>
            </button>
          )}
        </div>
      </div>

      {evalError && (
        <div className="p-3 bg-red-950/40 border border-red-500/30 rounded-lg text-red-400 text-xs">
          {evalError}
        </div>
      )}

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Asset Details */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Activo Afectado</p>
          <p className="text-sm font-bold text-white">{risk.asset?.name}</p>
          <p className="text-xs text-slate-400 mt-1">Clasificación: <b className="text-slate-200">{risk.asset?.classification}</b></p>
          <div className="mt-2 pt-2 border-t border-slate-800 text-[11px] text-slate-400 flex justify-between font-mono">
            <span>C: <b>{risk.asset?.confidentiality}/5</b></span>
            <span>I: <b>{risk.asset?.integrity}/5</b></span>
            <span>D: <b>{risk.asset?.availability}/5</b></span>
          </div>
        </div>

        {/* Threat & Vuln */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Amenaza y Vector</p>
          <p className="text-sm font-bold text-white">{risk.threat?.name}</p>
          <p className="text-xs text-slate-400 mt-1">Tipo: <b className="text-slate-200">{risk.threat?.source_type}</b></p>
          <div className="mt-2 pt-2 border-t border-slate-800 text-[11px] text-slate-400">
            Vulnerabilidad: <b className="text-amber-400">{risk.vulnerability?.name}</b>
          </div>
        </div>

        {/* Current Assessment Summary */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Estado de Evaluación</p>
          <div className="flex items-baseline space-x-2 mt-1">
            <span className="text-2xl font-black text-white">{risk.current_score ? `${risk.current_score}/25` : '--'}</span>
            <span className="text-xs text-slate-400 font-bold">{risk.current_level || 'Sin Evaluar'}</span>
          </div>
          <p className="text-[11px] text-slate-400 mt-2">
            {humanVal ? 'Validación humana completada' : aiEval ? 'Pendiente de aprobación humana' : 'Esperando corrida de IA'}
          </p>
        </div>
      </div>

      {/* Scenario & Consequences */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-1">Escenario Operativo de Riesgo</h3>
          <p className="text-sm text-slate-200 leading-relaxed bg-slate-950/60 p-3 rounded-lg border border-slate-800">
            {risk.scenario}
          </p>
        </div>

        <div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-1">Consecuencias e Impacto Potencial</h3>
          <p className="text-sm text-slate-200 leading-relaxed bg-slate-950/60 p-3 rounded-lg border border-slate-800">
            {risk.consequences}
          </p>
        </div>

        <div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-1">Controles Existentes</h3>
          <p className="text-xs text-slate-300 font-mono bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
            {risk.existing_controls || 'Ninguno reportado.'}
          </p>
        </div>
      </div>

      {/* AI Assessment Result & Explainability */}
      {aiEval && (
        <div className="bg-slate-900 border border-sky-500/30 rounded-xl p-6 shadow-xl space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div className="flex items-center space-x-2 text-sky-400 font-bold">
              <Brain className="w-5 h-5" />
              <span>Evaluación Asistida por Inteligencia Artificial</span>
            </div>
            <span className="text-xs font-mono text-slate-400">Modelo: {aiEval.model_name} ({aiEval.prompt_version})</span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
              <span className="text-[10px] uppercase text-slate-400 block font-bold">Probabilidad IA</span>
              <span className="text-xl font-bold text-sky-400">{aiEval.estimated_probability}/5</span>
            </div>
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
              <span className="text-[10px] uppercase text-slate-400 block font-bold">Impacto IA</span>
              <span className="text-xl font-bold text-sky-400">{aiEval.estimated_impact}/5</span>
            </div>
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
              <span className="text-[10px] uppercase text-slate-400 block font-bold">Puntuación Determinista</span>
              <span className="text-xl font-bold text-white">{aiEval.calculated_score}/25</span>
            </div>
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
              <span className="text-[10px] uppercase text-slate-400 block font-bold">Certeza / Incertidumbre</span>
              <span className="text-xl font-bold text-emerald-400">{Math.round(aiEval.confidence_score * 100)}%</span>
            </div>
          </div>

          {/* Explainability component */}
          <ExplainabilityBox
            title="Cuadro A: Explicabilidad de la Recomendación IA"
            question="¿Por qué el modelo estimó esta probabilidad e impacto?"
            factors={aiEval.factors_json || []}
            rulesApplied={[
              "Cálculo estricto: Puntuación = Probabilidad × Impacto en backend determinista.",
              `Estrategia sugerida por rúbrica: ${aiEval.suggested_treatment}.`,
              `Rúbrica observable aplicada: ${aiEval.rubric_version}.`
            ]}
            limitations="La estimación no sustituye la aprobación humana y debe verificarse contra incidentes no documentados."
          />

          <div className="p-3 bg-slate-950/80 rounded-lg border border-slate-800 text-xs">
            <p className="font-bold text-slate-300 mb-1">Justificación del Modelo:</p>
            <p className="text-slate-400 leading-relaxed">{aiEval.justification}</p>
          </div>
        </div>
      )}

      {/* Human Validation Record */}
      {humanVal && (
        <div className="bg-slate-900 border border-emerald-500/30 rounded-xl p-6 shadow-xl space-y-3">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div className="flex items-center space-x-2 text-emerald-400 font-bold">
              <CheckCircle2 className="w-5 h-5" />
              <span>Validación Humana Formal Registrada</span>
            </div>
            <span className="text-xs text-slate-400">Por: {humanVal.validator_name || 'Especialista'}</span>
          </div>

          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
              <span className="text-[10px] uppercase text-slate-400 block font-bold">Decisión</span>
              <Badge status={humanVal.decision} />
            </div>
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
              <span className="text-[10px] uppercase text-slate-400 block font-bold">Puntuación Final</span>
              <span className="text-xl font-bold text-emerald-400">{humanVal.validated_score}/25</span>
            </div>
            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
              <span className="text-[10px] uppercase text-slate-400 block font-bold">Nivel Validado</span>
              <Badge level={humanVal.validated_level} />
            </div>
          </div>

          {humanVal.is_modified && (
            <div className="p-3 bg-amber-950/20 border border-amber-500/30 rounded-lg text-xs">
              <p className="font-bold text-amber-300 mb-1">Motivo de Modificación Declarado:</p>
              <p className="text-slate-300 italic">"{humanVal.modification_reason}"</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
