import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link, useNavigate } from 'react-router-dom';
import { Plus, Search, Filter, Brain, ArrowUpRight, ShieldAlert, Eye } from 'lucide-react';
import api from '../api/client';
import { Risk } from '../types';
import { Badge } from '../components/common/Badge';
import { SequentialNav } from '../components/common/SequentialNav';
import { useLanguage } from '../context/LanguageContext';

export const RisksList: React.FC = () => {
  const { t, lang } = useLanguage();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [departmentFilter, setDepartmentFilter] = useState('');
  const navigate = useNavigate();

  const { data: risks = [], isLoading, refetch } = useQuery<Risk[]>({
    queryKey: ['risks', search, statusFilter, departmentFilter],
    queryFn: async () => {
      const resp = await api.get('/risks', {
        params: {
          search: search || undefined,
          status: statusFilter || undefined,
          department: departmentFilter || undefined,
        },
      });
      return resp.data;
    },
  });

  return (
    <div className="space-y-6">
      <SequentialNav />

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">{t('risks.title')}</h1>
          <p className="text-xs text-slate-400 mt-1">
            {t('risks.subtitle')}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 self-start sm:self-auto">
          <Link
            to="/ai-assessments"
            className="inline-flex items-center space-x-2 px-3.5 py-2.5 bg-sky-600/20 hover:bg-sky-600/30 text-sky-400 border border-sky-500/30 rounded-lg text-xs font-bold transition-all"
          >
            <Brain className="w-4 h-4" />
            <span>{lang === 'en' ? 'AI Assessment Module →' : 'Módulo de Evaluación IA →'}</span>
          </Link>

          <Link
            to="/risks/new"
            className="inline-flex items-center space-x-2 px-4 py-2.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-emerald-600/20 transition-all"
          >
            <Plus className="w-4 h-4" />
            <span>{t('risks.newButton')}</span>
          </Link>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col md:flex-row gap-3">
        <div className="flex-1 relative">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t('risks.searchPlaceholder')}
            className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-4 py-2 text-xs text-white focus:outline-none focus:border-emerald-500"
          />
        </div>

        <div className="flex gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-2 text-xs focus:outline-none"
          >
            <option value="">Todos los Estados</option>
            <option value="Pendiente de Evaluación">Pendiente de Evaluación</option>
            <option value="Evaluado por IA">Evaluado por IA</option>
            <option value="Validado por Humano">Validado por Humano</option>
            <option value="En Tratamiento">En Tratamiento</option>
            <option value="Cerrado">Cerrado</option>
          </select>

          <select
            value={departmentFilter}
            onChange={(e) => setDepartmentFilter(e.target.value)}
            className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-2 text-xs focus:outline-none"
          >
            <option value="">Todas las Áreas</option>
            <option value="Tecnología">Tecnología</option>
            <option value="Operaciones Financieras">Operaciones Financieras</option>
            <option value="Seguridad de la Información">Seguridad de la Información</option>
            <option value="Marketing">Marketing</option>
          </select>
        </div>
      </div>

      {/* Risks Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950/80 text-slate-400 uppercase tracking-wider text-[10px] font-bold border-b border-slate-800">
              <tr>
                <th className="py-3.5 px-4">Código</th>
                <th className="py-3.5 px-4">Nombre del Riesgo</th>
                <th className="py-3.5 px-4">Activo Afectado</th>
                <th className="py-3.5 px-4">Área</th>
                <th className="py-3.5 px-4">Estado</th>
                <th className="py-3.5 px-4 text-center">Puntuación</th>
                <th className="py-3.5 px-4">Nivel</th>
                <th className="py-3.5 px-4 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-sans">
              {isLoading ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-slate-500">
                    Cargando registro de riesgos...
                  </td>
                </tr>
              ) : risks.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-slate-500">
                    No se encontraron riesgos que coincidan con los criterios.
                  </td>
                </tr>
              ) : (
                risks.map((risk) => (
                  <tr key={risk.id} className="hover:bg-slate-800/40 transition-colors">
                    <td className="py-3 px-4 font-mono font-bold text-sky-400">{risk.code}</td>
                    <td className="py-3 px-4 font-medium text-white max-w-xs truncate" title={risk.name}>
                      {risk.name}
                    </td>
                    <td className="py-3 px-4 text-slate-300 truncate max-w-[160px]">
                      {risk.asset?.name || 'N/A'}
                    </td>
                    <td className="py-3 px-4 text-slate-400">{risk.department}</td>
                    <td className="py-3 px-4">
                      <Badge status={risk.status} />
                    </td>
                    <td className="py-3 px-4 text-center font-mono font-bold text-sm">
                      {risk.current_score ? `${risk.current_score}/25` : '--'}
                    </td>
                    <td className="py-3 px-4">
                      {risk.current_level ? <Badge level={risk.current_level} /> : <span className="text-slate-500">--</span>}
                    </td>
                    <td className="py-3 px-4 text-right space-x-2">
                      <button
                        onClick={() => navigate(`/risks/${risk.id}`)}
                        className="inline-flex items-center px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded text-[11px] font-semibold border border-slate-700"
                      >
                        <Eye className="w-3 h-3 mr-1" /> Ver Detalle
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
