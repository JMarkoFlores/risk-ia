import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { TableProperties, Download, Search, HelpCircle, Compass } from 'lucide-react';
import api from '../api/client';
import { openAuthenticatedUrl } from '../utils/download';
import { ExplainabilityBox } from '../components/common/ExplainabilityBox';
import { InterpretabilityBox } from '../components/common/InterpretabilityBox';
import { Badge } from '../components/common/Badge';
import { useLanguage } from '../context/LanguageContext';

export const AnalyticsTables: React.FC = () => {
  const { t, lang } = useLanguage();
  const [activeTable, setActiveTable] = useState<number>(1);
  const [search, setSearch] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: ['analytics-table', activeTable],
    queryFn: async () => {
      const resp = await api.get(`/analytics/tables/${activeTable}`);
      return resp.data;
    },
  });

  const handleExportExcel = () => {
    openAuthenticatedUrl(`/api/reports/excel/${activeTable}`);
  };

  const tableTabs = [
    { id: 1, label: 'Tabla 1: Inventario' },
    { id: 2, label: 'Tabla 2: Inferencia IA' },
    { id: 3, label: 'Tabla 3: IA vs Humano' },
    { id: 4, label: 'Tabla 4: Tratamientos' },
    { id: 5, label: 'Tabla 5: Inherente vs Residual' },
    { id: 6, label: 'Tabla 6: Desempeño y KPIs' },
  ];

  const rows = data?.rows || [];
  const filteredRows = rows.filter((r: any) =>
    JSON.stringify(r).toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">{t('analytics.title')}</h1>
          <p className="text-xs text-slate-400 mt-1">
            {t('analytics.subtitle')}
          </p>
        </div>

        <button
          onClick={handleExportExcel}
          className="inline-flex items-center space-x-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-emerald-600/20"
        >
          <Download className="w-4 h-4" />
          <span>{lang === 'en' ? `Export Table ${activeTable} to Excel` : `Exportar Tabla ${activeTable} a Excel`}</span>
        </button>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {tableTabs.map((t) => (
          <button
            key={t.id}
            onClick={() => {
              setActiveTable(t.id);
              setSearch('');
            }}
            className={`px-3 py-2 rounded-lg text-xs font-bold transition-all ${
              activeTable === t.id
                ? 'bg-emerald-600/20 text-emerald-400 border border-emerald-500/30'
                : 'text-slate-400 hover:text-white hover:bg-slate-900 border border-transparent'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Search Bar */}
      <div className="relative">
        <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder={`Buscar en ${data?.title || 'la tabla'}...`}
          className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-10 pr-4 py-2 text-xs text-white focus:outline-none focus:border-emerald-500"
        />
      </div>

      {/* Table Title and Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="p-4 bg-slate-950/60 border-b border-slate-800 flex justify-between items-center">
          <span className="font-bold text-sm text-white">{data?.title}</span>
          <span className="text-xs font-mono text-slate-400">{filteredRows.length} registros</span>
        </div>

        <div className="overflow-x-auto">
          {isLoading ? (
            <div className="py-12 text-center text-slate-500">Cargando datos analíticos...</div>
          ) : (
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider text-[10px] font-bold border-b border-slate-800">
                <tr>
                  {filteredRows.length > 0 &&
                    Object.keys(filteredRows[0]).map((key) => (
                      <th key={key} className="py-3 px-4">
                        {key.replace(/_/g, ' ')}
                      </th>
                    ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {filteredRows.map((row: any, idx: number) => (
                  <tr key={idx} className="hover:bg-slate-800/40">
                    {Object.entries(row).map(([k, val]: any, vIdx: number) => (
                      <td key={vIdx} className="py-3 px-4">
                        {typeof val === 'string' && (val.includes('Crítico') || val.includes('Alto') || val.includes('Medio') || val.includes('Bajo')) ? (
                          <Badge level={val} />
                        ) : typeof val === 'boolean' ? (
                          val ? 'Sí' : 'No'
                        ) : (
                          String(val)
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Cuadros XAI Obligatorios (Explicabilidad e Interpretabilidad) */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {data?.explainability && (
          <ExplainabilityBox
            title={data.explainability.title}
            question={data.explainability.question}
            factors={data.explainability.factors}
            limitations={data.explainability.limitations}
          />
        )}

        {data?.interpretability && (
          <InterpretabilityBox
            title={data.interpretability.title}
            question={data.interpretability.question}
            definitions={data.interpretability.definitions}
            implications={data.interpretability.implications}
          />
        )}
      </div>
    </div>
  );
};
