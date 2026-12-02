import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  ShieldAlert,
  AlertTriangle,
  UserCheck,
  CheckCircle2,
  Clock,
  TrendingDown,
  Brain,
  Filter,
  RefreshCw,
} from 'lucide-react';
import api from '../api/client';
import { DashboardKPIs, HeatmapCell } from '../types';
import { StatCard } from '../components/common/StatCard';
import { HeatmapMatrix } from '../components/common/HeatmapMatrix';
import { CriticalityChart } from '../components/charts/CriticalityChart';
import { AiVsHumanChart } from '../components/charts/AiVsHumanChart';
import { InherentVsResidualChart } from '../components/charts/InherentVsResidualChart';
import { RiskEvolutionChart } from '../components/charts/RiskEvolutionChart';
import { TreatmentComplianceChart } from '../components/charts/TreatmentComplianceChart';
import { openAuthenticatedUrl } from '../utils/download';

export const Dashboard: React.FC = () => {
  const [department, setDepartment] = useState('');

  // 1. Fetch Dashboard KPIs
  const { data: kpis, isLoading: loadingKpis, refetch: refetchKpis } = useQuery<DashboardKPIs>({
    queryKey: ['dashboard-kpis', department],
    queryFn: async () => {
      const resp = await api.get('/analytics/kpis', { params: { department: department || undefined } });
      return resp.data;
    },
  });

  // 2. Fetch Heatmap
  const { data: heatmapCells = [] } = useQuery<HeatmapCell[]>({
    queryKey: ['figures-heatmap'],
    queryFn: async () => {
      const resp = await api.get('/analytics/figures/1-heatmap');
      return resp.data;
    },
  });

  // 3. Fetch Criticality Distribution
  const { data: critData = [] } = useQuery({
    queryKey: ['figures-criticality'],
    queryFn: async () => {
      const resp = await api.get('/analytics/figures/2-criticality');
      return resp.data;
    },
  });

  // 4. Fetch AI vs Human
  const { data: aiHumanData = [] } = useQuery({
    queryKey: ['figures-ai-human'],
    queryFn: async () => {
      const resp = await api.get('/analytics/figures/3-ai-vs-human');
      return resp.data;
    },
  });

  // 5. Fetch Inherent vs Residual
  const { data: inhResData = [] } = useQuery({
    queryKey: ['figures-inh-res'],
    queryFn: async () => {
      const resp = await api.get('/analytics/figures/4-inherent-vs-residual');
      return resp.data;
    },
  });

  // 6. Fetch Evolution
  const { data: evoData = [] } = useQuery({
    queryKey: ['figures-evolution'],
    queryFn: async () => {
      const resp = await api.get('/analytics/figures/5-evolution');
      return resp.data;
    },
  });

  // 7. Fetch Compliance
  const { data: compData = [] } = useQuery({
    queryKey: ['figures-compliance'],
    queryFn: async () => {
      const resp = await api.get('/analytics/figures/6-compliance');
      return resp.data;
    },
  });

  return (
    <div className="space-y-8">
      {/* Top Banner and Filter */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Dashboard Operacional y Gerencial</h1>
          <p className="text-xs text-slate-400 mt-1">
            Supervisión inteligente de riesgos de seguridad de la información (ISO/IEC 27005 & NIST RMF)
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg text-xs">
            <Filter className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="bg-transparent text-slate-200 focus:outline-none"
            >
              <option value="">Todas las Áreas</option>
              <option value="Tecnología">Tecnología</option>
              <option value="Operaciones Financieras">Operaciones Financieras</option>
              <option value="Seguridad de la Información">Seguridad de la Información</option>
              <option value="Marketing">Marketing</option>
            </select>
          </div>

          <button
            onClick={() => refetchKpis()}
            className="p-2 bg-slate-900 border border-slate-800 rounded-lg text-slate-400 hover:text-white hover:border-slate-700 transition-colors"
            title="Refrescar datos"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* KPI Cards Grid (10 Indicators from PostgreSQL) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard
          title="Total Riesgos"
          value={kpis?.total_risks ?? '--'}
          subtitle="Inventario persistido"
          icon={ShieldAlert}
          variant="blue"
        />
        <StatCard
          title="Riesgos Críticos"
          value={kpis?.active_critical_risks ?? '--'}
          subtitle="Atención prioritaria"
          icon={AlertTriangle}
          variant="red"
        />
        <StatCard
          title="Pendientes Validación"
          value={kpis?.risks_pending_validation ?? '--'}
          subtitle="Revisión humana requerida"
          icon={UserCheck}
          variant="amber"
        />
        <StatCard
          title="Aceptación IA"
          value={kpis ? `${kpis.ai_acceptance_rate}%` : '--'}
          subtitle="Concordancia especialista"
          icon={Brain}
          variant="purple"
        />
        <StatCard
          title="Reducción Residual"
          value={kpis ? `-${kpis.avg_residual_reduction}%` : '--'}
          subtitle="Eficacia de controles"
          icon={TrendingDown}
          variant="emerald"
        />
      </div>

      {/* Secondary KPI bar */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 bg-slate-900/40 border border-slate-800 rounded-xl text-xs">
        <div>
          <span className="text-slate-400 block font-medium">Tratamientos Pendientes:</span>
          <span className="text-base font-bold text-white">{kpis?.pending_treatments ?? 0}</span>
        </div>
        <div>
          <span className="text-slate-400 block font-medium">Tratamientos Vencidos:</span>
          <span className="text-base font-bold text-red-400">{kpis?.overdue_treatments ?? 0}</span>
        </div>
        <div>
          <span className="text-slate-400 block font-medium">Tratamientos Completados:</span>
          <span className="text-base font-bold text-emerald-400">{kpis?.completed_treatment_rate ?? 0}%</span>
        </div>
        <div>
          <span className="text-slate-400 block font-medium">Tiempo Promedio Validación:</span>
          <span className="text-base font-bold text-sky-400">{kpis?.avg_validation_duration_seconds ?? 0} seg</span>
        </div>
      </div>

      {/* Figura 1: Heatmap 5x5 */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl">
        <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-800">
          <div>
            <h2 className="text-base font-bold text-white tracking-wide">Figura 1: Mapa de Calor de Riesgos (Matriz 5×5)</h2>
            <p className="text-xs text-slate-400">
              Evaluación bidimensional de Probabilidad (1–5) e Impacto (1–5) basada en la rúbrica observable
            </p>
          </div>
          <button
            onClick={() => openAuthenticatedUrl('/api/reports/charts/1?format=png&dpi=600')}
            className="px-3 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-sky-400 rounded-lg border border-slate-700"
          >
            Descargar 600 DPI
          </button>
        </div>
        <HeatmapMatrix cells={heatmapCells} />
      </div>

      {/* Figuras 2 y 3 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <CriticalityChart data={critData} />
        <AiVsHumanChart data={aiHumanData} />
      </div>

      {/* Figuras 4 y 5 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <InherentVsResidualChart data={inhResData} />
        <RiskEvolutionChart data={evoData} />
      </div>

      {/* Figura 6 */}
      <TreatmentComplianceChart data={compData} />
    </div>
  );
};
