import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { FlaskConical, Play, Download, CheckCircle2, BarChart2, Info, AlertTriangle } from 'lucide-react';
import api from '../api/client';
import { openAuthenticatedUrl } from '../utils/download';
import { Experiment } from '../types';
import { Modal } from '../components/common/Modal';
import { useLanguage } from '../context/LanguageContext';

export const ExperimentsPage: React.FC = () => {
  const { t, lang } = useLanguage();
  const queryClient = useQueryClient();
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [sampleCount, setSampleCount] = useState(50);
  const [modelName, setModelName] = useState('Modelo Híbrido Neuro-Simbólico (.h5)');

  const { data: experiments = [], isLoading } = useQuery<Experiment[]>({
    queryKey: ['experiments'],
    queryFn: async () => (await api.get('/experiments')).data,
  });

  const runExperimentMutation = useMutation({
    mutationFn: async () => {
      const payload = {
        code: `EXP-${new Date().getFullYear()}-BENCH-${Math.floor(10 + Math.random() * 90)}`,
        title: 'Evaluación Experimental de Consistencia de Inferencia IA vs Juicio Experto',
        objective: 'Evaluar el grado de acuerdo inter-evaluador (Cohen Kappa cuadrático) y error absoluto medio (MAE)',
        model_used: modelName,
        sample_count: Number(sampleCount),
        dataset_name: `Synthetic-CyberRisk-${sampleCount}-Benchmark`,
        is_synthetic_dataset: true,
      };
      const resp = await api.post('/experiments/benchmark', payload);
      return resp.data;
    },
    onSuccess: () => {
      setIsModalOpen(false);
      queryClient.invalidateQueries({ queryKey: ['experiments'] });
    },
  });

  const handleDownloadCsv = (expId: string) => {
    openAuthenticatedUrl(`/api/experiments/${expId}/export-csv`);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">{t('exp.title')}</h1>
          <p className="text-xs text-slate-400 mt-1">
            {t('exp.subtitle')}
          </p>
        </div>

        <button
          onClick={() => setIsModalOpen(true)}
          className="inline-flex items-center space-x-2 px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-purple-600/20"
        >
          <Play className="w-4 h-4" />
          <span>{lang === 'en' ? 'Run Experimental Benchmark' : 'Ejecutar Benchmark Experimental'}</span>
        </button>
      </div>

      {/* Scientific Notice */}
      <div className="p-4 bg-purple-950/20 border border-purple-500/30 rounded-xl text-xs flex items-start space-x-3">
        <Info className="w-5 h-5 text-purple-400 flex-shrink-0 mt-0.5" />
        <div className="space-y-1 text-slate-300">
          <p className="font-bold text-white">Declaración de Integridad Científica y Reproducibilidad:</p>
          <p className="text-slate-400 leading-relaxed">
            Los experimentos demostrativos en esta sección utilizan conjuntos de datos sintéticos controlados y reproducibles.
            El sistema distingue explícitamente entre métricas experimentales sintéticas y juicios humanos reales.
            El coeficiente Kappa Ponderado Cuadrático mide el acuerdo en la escala ordinal 1..4 (Bajo, Medio, Alto, Crítico)
            penalizando con mayor peso los desacuerdos extremos.
          </p>
        </div>
      </div>

      {/* Experiments List */}
      <div className="space-y-4">
        {experiments.map((exp) => (
          <div key={exp.id} className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-slate-800">
              <div>
                <div className="flex items-center space-x-2">
                  <span className="font-mono text-xs font-bold text-purple-400">{exp.code}</span>
                  {exp.is_synthetic_dataset && (
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 text-amber-400 border border-amber-500/30">
                      Datos Sintéticos Identificados
                    </span>
                  )}
                </div>
                <h3 className="text-sm font-bold text-white mt-1">{exp.title}</h3>
                <p className="text-xs text-slate-400">{exp.objective}</p>
              </div>

              <button
                onClick={() => handleDownloadCsv(exp.id)}
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-sky-400 rounded text-xs font-semibold border border-slate-700 self-start sm:self-auto"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Exportar CSV</span>
              </button>
            </div>

            {/* Scientific Metrics Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 text-center">
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                <span className="text-[10px] uppercase font-bold text-slate-400 block">Muestra (N)</span>
                <span className="text-lg font-bold text-white font-mono">{exp.sample_count} casos</span>
              </div>
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                <span className="text-[10px] uppercase font-bold text-slate-400 block">Kappa Ponderado</span>
                <span className="text-lg font-bold text-emerald-400 font-mono">κ = {exp.weighted_kappa}</span>
              </div>
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                <span className="text-[10px] uppercase font-bold text-slate-400 block">Concordancia</span>
                <span className="text-lg font-bold text-sky-400 font-mono">{exp.concordance_rate}%</span>
              </div>
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                <span className="text-[10px] uppercase font-bold text-slate-400 block">MAE Probabilidad</span>
                <span className="text-lg font-bold text-amber-400 font-mono">{exp.mae_probability}</span>
              </div>
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                <span className="text-[10px] uppercase font-bold text-slate-400 block">MAE Impacto</span>
                <span className="text-lg font-bold text-amber-400 font-mono">{exp.mae_impact}</span>
              </div>
              <div className="p-3 bg-slate-950 rounded-lg border border-slate-800">
                <span className="text-[10px] uppercase font-bold text-slate-400 block">Latencia Media</span>
                <span className="text-lg font-bold text-purple-400 font-mono">{exp.avg_evaluation_latency_ms} ms</span>
              </div>
            </div>

            <div className="flex justify-between items-center text-[11px] text-slate-400 pt-2 border-t border-slate-800/80">
              <span>Modelo: <b className="text-slate-200">{exp.model_used}</b></span>
              <span>Dataset: <b className="text-slate-200">{exp.dataset_name}</b></span>
              <span>Fecha: <b className="text-slate-200">{new Date(exp.created_at).toLocaleDateString()}</b></span>
            </div>
          </div>
        ))}
      </div>

      {/* Benchmark Execution Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Parámetros de Evaluación Experimental"
        maxWidth="max-w-md"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-xs font-bold uppercase text-slate-300 mb-1">
              Tamaño de Muestra de Casos (N)
            </label>
            <input
              type="number"
              min="10"
              max="200"
              value={sampleCount}
              onChange={(e) => setSampleCount(Number(e.target.value))}
              className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-xs font-mono font-bold text-white"
            />
            <p className="text-[10px] text-slate-400 mt-1">Número de escenarios de prueba sintéticos a evaluar</p>
          </div>

          <div>
            <label className="block text-xs font-bold uppercase text-slate-300 mb-1">
              Modelo Evaluador
            </label>
            <select
              value={modelName}
              onChange={(e) => setModelName(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-xs text-slate-200"
            >
              <option value="Modelo Híbrido Neuro-Simbólico (.h5)">Modelo Híbrido Neuro-Simbólico (.h5)</option>
              <option value="Red Neuronal Profunda (Keras)">Modelo de IA — Red Neuronal Profunda (Keras)</option>
              <option value="Random Forest (Optimizado)">Modelo Clásico — Random Forest (Optimizado)</option>
              <option value="heuristic-iso27005">Motor Determinista Heurístico Offline</option>
            </select>
          </div>

          <div className="flex justify-end space-x-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              onClick={() => setIsModalOpen(false)}
              className="px-4 py-2 bg-slate-800 text-slate-300 rounded text-xs font-semibold"
            >
              Cancelar
            </button>
            <button
              type="button"
              onClick={() => runExperimentMutation.mutate()}
              disabled={runExperimentMutation.isPending}
              className="px-5 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded text-xs font-bold shadow-lg"
            >
              {runExperimentMutation.isPending ? 'Ejecutando Inferencia...' : 'Iniciar Experimento'}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
};
