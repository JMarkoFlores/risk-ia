import React from 'react';
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend
} from 'recharts';
import { Download } from 'lucide-react';
import { openAuthenticatedUrl } from '../../utils/download';

interface RiskEvolutionProps {
  data: {
    period: string;
    low_count: number;
    medium_count: number;
    high_count: number;
    critical_count: number;
  }[];
}

export const RiskEvolutionChart: React.FC<RiskEvolutionProps> = ({ data }) => {
  const handleDownload = (format: string) => {
    openAuthenticatedUrl(`/api/reports/charts/5?format=${format}&dpi=600`);
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg">
      <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-800">
        <div>
          <h3 className="text-sm font-bold text-white tracking-wide">Figura 5: Evolución Temporal de los Riesgos</h3>
          <p className="text-xs text-slate-400">Tendencia histórica de la exposición al riesgo en los ciclos de revisión</p>
        </div>
        <div className="flex items-center space-x-2">
          <span className="text-[10px] text-slate-400 font-mono">Exportar 600 DPI:</span>
          <button
            onClick={() => handleDownload('png')}
            className="px-2 py-1 text-[11px] font-semibold bg-slate-800 hover:bg-slate-700 text-sky-400 rounded border border-slate-700 flex items-center"
          >
            <Download className="w-3 h-3 mr-1" /> PNG
          </button>
          <button
            onClick={() => handleDownload('svg')}
            className="px-2 py-1 text-[11px] font-semibold bg-slate-800 hover:bg-slate-700 text-emerald-400 rounded border border-slate-700"
          >
            SVG
          </button>
        </div>
      </div>

      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <XAxis dataKey="period" stroke="#94a3b8" fontSize={11} />
            <YAxis stroke="#94a3b8" fontSize={11} />
            <Tooltip
              contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }}
              labelStyle={{ color: '#f8fafc', fontWeight: 'bold' }}
            />
            <Legend verticalAlign="top" wrapperStyle={{ paddingBottom: '10px', fontSize: '12px' }} />
            <Line type="monotone" dataKey="critical_count" name="Crítico" stroke="#ef4444" strokeWidth={2.5} />
            <Line type="monotone" dataKey="high_count" name="Alto" stroke="#f97316" strokeWidth={2.5} />
            <Line type="monotone" dataKey="medium_count" name="Medio" stroke="#f59e0b" strokeWidth={2.5} />
            <Line type="monotone" dataKey="low_count" name="Bajo" stroke="#10b981" strokeWidth={2.5} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
