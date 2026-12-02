import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Wrench, Plus, CheckCircle, Clock, AlertTriangle, ShieldCheck, ChevronRight } from 'lucide-react';
import api from '../api/client';
import { RiskTreatment, Risk } from '../types';
import { Badge } from '../components/common/Badge';
import { Modal } from '../components/common/Modal';
import { SequentialNav } from '../components/common/SequentialNav';

export const Treatments: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedTreatment, setSelectedTreatment] = useState<RiskTreatment | null>(null);
  const [isResidualModalOpen, setIsResidualModalOpen] = useState(false);
  const [isNewTreatmentModalOpen, setIsNewTreatmentModalOpen] = useState(false);

  // Residual Form
  const [resProb, setResProb] = useState(2);
  const [resImpact, setResImpact] = useState(2);
  const [resJustification, setResJustification] = useState('');

  // New Treatment Form
  const [newTreatForm, setNewTreatForm] = useState({
    risk_id: '',
    strategy: 'Mitigar',
    title: '',
    description: '',
    due_date: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
    estimated_budget: 10000,
  });

  // Fetch treatments
  const { data: treatments = [], isLoading } = useQuery<RiskTreatment[]>({
    queryKey: ['treatments'],
    queryFn: async () => (await api.get('/treatments')).data,
  });

  // Fetch validated risks without treatment
  const { data: validatedRisks = [] } = useQuery<Risk[]>({
    queryKey: ['validated-risks'],
    queryFn: async () => (await api.get('/risks', { params: { status: 'Validado por Humano' } })).data,
  });

  // Evaluate residual risk mutation
  const residualMutation = useMutation({
    mutationFn: async () => {
      if (!selectedTreatment) return;
      const resp = await api.post(`/treatments/${selectedTreatment.id}/residual-risk`, {
        residual_probability: Number(resProb),
        residual_impact: Number(resImpact),
        residual_justification: resJustification,
      });
      return resp.data;
    },
    onSuccess: () => {
      setIsResidualModalOpen(false);
      queryClient.invalidateQueries({ queryKey: ['treatments'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-kpis'] });
    },
  });

  // Create treatment mutation
  const createTreatmentMutation = useMutation({
    mutationFn: async () => {
      const resp = await api.post('/treatments', {
        ...newTreatForm,
        start_date: new Date().toISOString(),
        due_date: new Date(newTreatForm.due_date).toISOString(),
        associated_controls: ['ISO/IEC 27001:2022 A.8.8'],
      });
      return resp.data;
    },
    onSuccess: () => {
      setIsNewTreatmentModalOpen(false);
      queryClient.invalidateQueries({ queryKey: ['treatments'] });
      queryClient.invalidateQueries({ queryKey: ['risks'] });
    },
  });

  return (
    <div className="space-y-6">
      <SequentialNav />

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Módulos 7 & 8: Tratamiento y Monitoreo de Riesgos</h1>
          <p className="text-xs text-slate-400 mt-1">
            Estrategias de control (Evitar, Mitigar, Transferir, Aceptar), avance de tareas y valoración del riesgo residual
          </p>
        </div>

        <button
          onClick={() => setIsNewTreatmentModalOpen(true)}
          className="inline-flex items-center space-x-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-emerald-600/20"
        >
          <Plus className="w-4 h-4" />
          <span>Crear Plan de Tratamiento</span>
        </button>
      </div>

      {/* Treatments Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {treatments.map((t) => (
          <div key={t.id} className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-mono font-bold text-sky-400">{t.risk_code}</span>
                <Badge status={t.status} />
              </div>
              <h3 className="text-sm font-bold text-white mb-1">{t.title}</h3>
              <p className="text-xs text-slate-400 line-clamp-2 mb-3">{t.description}</p>

              {/* Progress Bar */}
              <div className="space-y-1 mb-4">
                <div className="flex justify-between text-[11px] text-slate-300 font-semibold">
                  <span>Avance de Implementación</span>
                  <span className="text-emerald-400 font-bold">{t.progress_percent}%</span>
                </div>
                <div className="w-full bg-slate-950 rounded-full h-2 overflow-hidden border border-slate-800">
                  <div
                    className="bg-emerald-500 h-2 rounded-full transition-all duration-500"
                    style={{ width: `${t.progress_percent}%` }}
                  />
                </div>
              </div>

              {/* Residual Risk Info */}
              <div className="p-3 bg-slate-950/80 rounded-lg border border-slate-800 text-xs flex items-center justify-between">
                <div>
                  <span className="text-[10px] text-slate-400 uppercase font-bold block">Riesgo Residual</span>
                  {t.residual_score ? (
                    <span className="font-mono font-bold text-white">
                      P{t.residual_probability}×I{t.residual_impact} = <span className="text-emerald-400">{t.residual_score}/25</span> ({t.residual_level})
                    </span>
                  ) : (
                    <span className="text-slate-500 italic">Pendiente de evaluación</span>
                  )}
                </div>
                <button
                  onClick={() => {
                    setSelectedTreatment(t);
                    setResProb(t.residual_probability || 2);
                    setResImpact(t.residual_impact || 2);
                    setResJustification(t.residual_justification || '');
                    setIsResidualModalOpen(true);
                  }}
                  className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-sky-400 rounded text-[11px] font-semibold border border-slate-700"
                >
                  Evaluar Residual
                </button>
              </div>
            </div>

            <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-[11px] text-slate-400">
              <span>Estrategia: <b className="text-slate-200">{t.strategy}</b></span>
              <span>Límite: <b className="text-slate-200">{new Date(t.due_date).toLocaleDateString()}</b></span>
            </div>
          </div>
        ))}
      </div>

      {/* Residual Evaluation Modal */}
      {selectedTreatment && (
        <Modal
          isOpen={isResidualModalOpen}
          onClose={() => setIsResidualModalOpen(false)}
          title={`Evaluación del Riesgo Residual: ${selectedTreatment.title}`}
          maxWidth="max-w-lg"
        >
          <div className="space-y-4">
            <p className="text-xs text-slate-300">
              Valore la probabilidad e impacto que permanecerán una vez desplegados y operacionales los controles del plan.
            </p>

            <div className="grid grid-cols-2 gap-4 p-4 bg-slate-950 rounded-lg border border-slate-800">
              <div>
                <label className="block text-xs font-bold text-slate-300 mb-1">Probabilidad Residual (1..5)</label>
                <input
                  type="range"
                  min="1"
                  max="5"
                  value={resProb}
                  onChange={(e) => setResProb(Number(e.target.value))}
                  className="w-full accent-emerald-500"
                />
                <div className="text-center font-bold text-emerald-400 text-sm mt-1">{resProb}</div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-300 mb-1">Impacto Residual (1..5)</label>
                <input
                  type="range"
                  min="1"
                  max="5"
                  value={resImpact}
                  onChange={(e) => setResImpact(Number(e.target.value))}
                  className="w-full accent-emerald-500"
                />
                <div className="text-center font-bold text-emerald-400 text-sm mt-1">{resImpact}</div>
              </div>
            </div>

            <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 flex items-center justify-between text-xs">
              <span className="text-slate-400 font-semibold">Puntuación Residual Determinista:</span>
              <span className="font-mono font-black text-white text-base">
                {resProb} × {resImpact} = <span className="text-emerald-400">{resProb * resImpact} / 25</span>
              </span>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-300 mb-1">Justificación Técnica del Control</label>
              <textarea
                rows={3}
                required
                value={resJustification}
                onChange={(e) => setResJustification(e.target.value)}
                placeholder="Indique las evidencias que acreditan la reducción de probabilidad o impacto..."
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div className="flex justify-end space-x-3 pt-3 border-t border-slate-800">
              <button
                type="button"
                onClick={() => setIsResidualModalOpen(false)}
                className="px-4 py-2 bg-slate-800 text-slate-300 rounded text-xs font-semibold"
              >
                Cancelar
              </button>
              <button
                type="button"
                onClick={() => residualMutation.mutate()}
                disabled={residualMutation.isPending}
                className="px-5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-bold shadow-lg"
              >
                {residualMutation.isPending ? 'Guardando...' : 'Guardar Evaluación Residual'}
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* New Treatment Plan Modal */}
      <Modal
        isOpen={isNewTreatmentModalOpen}
        onClose={() => setIsNewTreatmentModalOpen(false)}
        title="Crear Nuevo Plan de Tratamiento"
        maxWidth="max-w-xl"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Riesgo a Tratar</label>
            <select
              value={newTreatForm.risk_id}
              onChange={(e) => setNewTreatForm({ ...newTreatForm, risk_id: e.target.value })}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200"
            >
              <option value="">-- Seleccionar Riesgo Validado --</option>
              {validatedRisks.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.code} - {r.name} ({r.current_score}/25)
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Estrategia</label>
              <select
                value={newTreatForm.strategy}
                onChange={(e) => setNewTreatForm({ ...newTreatForm, strategy: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200"
              >
                <option value="Mitigar">Mitigar</option>
                <option value="Evitar">Evitar</option>
                <option value="Transferir">Transferir o compartir</option>
                <option value="Aceptar">Aceptar</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Fecha Límite</label>
              <input
                type="date"
                value={newTreatForm.due_date}
                onChange={(e) => setNewTreatForm({ ...newTreatForm, due_date: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-xs text-slate-200"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Título del Plan</label>
            <input
              type="text"
              value={newTreatForm.title}
              onChange={(e) => setNewTreatForm({ ...newTreatForm, title: e.target.value })}
              placeholder="Ej. Despliegue de MFA FIDO2 y segmentación VLAN"
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white"
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Descripción y Controles</label>
            <textarea
              rows={3}
              value={newTreatForm.description}
              onChange={(e) => setNewTreatForm({ ...newTreatForm, description: e.target.value })}
              placeholder="Describa las acciones técnicas y operativas a desplegar..."
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white"
            />
          </div>

          <div className="flex justify-end space-x-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              onClick={() => setIsNewTreatmentModalOpen(false)}
              className="px-4 py-2 bg-slate-800 text-slate-300 rounded text-xs font-semibold"
            >
              Cancelar
            </button>
            <button
              type="button"
              onClick={() => createTreatmentMutation.mutate()}
              disabled={createTreatmentMutation.isPending || !newTreatForm.risk_id}
              className="px-5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-bold shadow-lg disabled:opacity-50"
            >
              {createTreatmentMutation.isPending ? 'Creando...' : 'Crear Plan'}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
};
