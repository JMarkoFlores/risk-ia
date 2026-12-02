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
import { useLanguage } from '../context/LanguageContext';

export const Dashboard: React.FC = () => {
  const [department, setDepartment] = useState('');
  const { t, lang } = useLanguage();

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
          <h1 className="text-2xl font-black text-white tracking-tight">{t('dash.title')}</h1>
          <p className="text-xs text-slate-400 mt-1">
            {t('dash.subtitle')}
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
              <option value="">{t('dash.allDepartments')}</option>
              <option value="Tecnología">{t('dash.deptTech')}</option>
              <option value="Operaciones Financieras">{t('dash.deptFinance')}</option>
              <option value="Seguridad de la Información">{t('dash.deptSecurity')}</option>
              <option value="Marketing">{t('dash.deptMarketing')}</option>
            </select>
          </div>

          <button
            onClick={() => refetchKpis()}
            className="p-2 bg-slate-900 border border-slate-800 rounded-lg text-slate-400 hover:text-white hover:border-slate-700 transition-colors"
            title={t('common.refresh')}
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* KPI Cards Grid (10 Indicators from PostgreSQL) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard
          title={t('dash.kpiTotalRisks')}
          value={kpis?.total_risks ?? '--'}
          subtitle={t('dash.kpiTotalRisksSub')}
          icon={ShieldAlert}
          variant="blue"
        />
        <StatCard
          title={t('dash.kpiCritical')}
          value={kpis?.active_critical_risks ?? '--'}
          subtitle={t('dash.kpiCriticalSub')}
          icon={AlertTriangle}
          variant="red"
        />
        <StatCard
          title={t('dash.kpiPendingVal')}
          value={kpis?.risks_pending_validation ?? '--'}
          subtitle={t('dash.kpiPendingValSub')}
          icon={UserCheck}
          variant="amber"
        />
        <StatCard
          title={t('dash.kpiAiAccept')}
          value={kpis ? `${kpis.ai_acceptance_rate}%` : '--'}
          subtitle={t('dash.kpiAiAcceptSub')}
          icon={Brain}
          variant="purple"
        />
        <StatCard
          title={t('dash.kpiResidualRed')}
          value={kpis ? `-${kpis.avg_residual_reduction}%` : '--'}
          subtitle={t('dash.kpiResidualRedSub')}
          icon={TrendingDown}
          variant="emerald"
        />
      </div>

      {/* Secondary KPI bar */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 bg-slate-900/40 border border-slate-800 rounded-xl text-xs">
        <div>
          <span className="text-slate-400 block font-medium">{t('dash.kpiPendingTreat')}:</span>
          <span className="text-base font-bold text-white">{kpis?.pending_treatments ?? 0}</span>
        </div>
        <div>
          <span className="text-slate-400 block font-medium">{t('dash.kpiOverdue')}:</span>
          <span className="text-base font-bold text-red-400">{kpis?.overdue_treatments ?? 0}</span>
        </div>
        <div>
          <span className="text-slate-400 block font-medium">{t('dash.kpiCompletedTreat')}:</span>
          <span className="text-base font-bold text-emerald-400">{kpis?.completed_treatment_rate ?? 0}%</span>
        </div>
        <div>
          <span className="text-slate-400 block font-medium">{t('dash.kpiValTime')}:</span>
          <span className="text-base font-bold text-sky-400">{kpis?.avg_validation_duration_seconds ?? 0} {lang === 'en' ? 'sec' : 'seg'}</span>
        </div>
      </div>

      {/* Figura 1: Heatmap 5x5 */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl">
        <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-800">
          <div>
            <h2 className="text-base font-bold text-white tracking-wide">
              {lang === 'en' ? 'Figure 1: Risk Heatmap (5×5 Matrix)' : 'Figura 1: Mapa de Calor de Riesgos (Matriz 5×5)'}
            </h2>
            <p className="text-xs text-slate-400">
              {lang === 'en'
                ? 'Two-dimensional evaluation of Probability (1–5) and Impact (1–5) based on observable rubric'
                : 'Evaluación bidimensional de Probabilidad (1–5) e Impacto (1–5) basada en la rúbrica observable'}
            </p>
          </div>
          <button
            onClick={() => openAuthenticatedUrl('/api/reports/charts/1?format=png&dpi=600')}
            className="px-3 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-sky-400 rounded-lg border border-slate-700"
          >
            {lang === 'en' ? 'Download 600 DPI' : 'Descargar 600 DPI'}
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
