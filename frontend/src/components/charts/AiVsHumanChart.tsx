import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend
} from 'recharts';
import { Download } from 'lucide-react';
import { AiVsHumanItem } from '../../types';
import { openAuthenticatedUrl } from '../../utils/download';

interface AiVsHumanChartProps {
  data: AiVsHumanItem[];
}

export const AiVsHumanChart: React.FC<AiVsHumanChartProps> = ({ data }) => {
  const handleDownload = (format: string) => {
    openAuthenticatedUrl(`/api/reports/charts/3?format=${format}&dpi=600`);
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg">
      <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-800">
        <div>
          <h3 className="text-sm font-bold text-white tracking-wide">Figura 3: Comparación entre Evaluaciones de IA y Validaciones Humanas</h3>
          <p className="text-xs text-slate-400">Puntuaciones comparadas (P×I) para análisis de concordancias y discrepancias</p>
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
          <BarChart data={data}>
            <XAxis dataKey="risk_code" stroke="#94a3b8" fontSize={11} />
            <YAxis stroke="#94a3b8" fontSize={11} domain={[0, 25]} />
            <Tooltip
              contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }}
              labelStyle={{ color: '#f8fafc', fontWeight: 'bold' }}
            />
            <Legend verticalAlign="top" wrapperStyle={{ paddingBottom: '10px', fontSize: '12px' }} />
            <Bar dataKey="ai_score" name="Puntuación IA (Modelo LLM)" fill="#38bdf8" radius={[4, 4, 0, 0]} />
            <Bar dataKey="human_score" name="Puntuación Humana Validada" fill="#10b981" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
