import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell
} from 'recharts';
import { Download } from 'lucide-react';
import { openAuthenticatedUrl } from '../../utils/download';

interface ComplianceProps {
  data: {
    status: string;
    count: number;
    percentage: number;
  }[];
}

export const TreatmentComplianceChart: React.FC<ComplianceProps> = ({ data }) => {
  const handleDownload = (format: string) => {
    openAuthenticatedUrl(`/api/reports/charts/6?format=${format}&dpi=600`);
  };

  const getBarColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'completado': return '#10b981';
      case 'en progreso': return '#38bdf8';
      case 'planificado': return '#f59e0b';
      case 'vencido': return '#ef4444';
      default: return '#64748b';
    }
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg">
      <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-800">
        <div>
          <h3 className="text-sm font-bold text-white tracking-wide">Figura 6: Estado y Cumplimiento de los Planes de Tratamiento</h3>
          <p className="text-xs text-slate-400">Distribución de planes completados, en ejecución y vencidos</p>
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

      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical">
            <XAxis type="number" stroke="#94a3b8" fontSize={11} />
            <YAxis type="category" dataKey="status" stroke="#94a3b8" fontSize={11} width={90} />
            <Tooltip
              contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }}
              labelStyle={{ color: '#f8fafc', fontWeight: 'bold' }}
            />
            <Bar dataKey="count" name="Cantidad de Planes" radius={[0, 4, 4, 0]}>
              {data.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={getBarColor(entry.status)} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
