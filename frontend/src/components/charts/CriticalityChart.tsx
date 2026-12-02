import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend
} from 'recharts';
import { Download } from 'lucide-react';
import { openAuthenticatedUrl } from '../../utils/download';

interface CriticalityChartProps {
  data: { level: string; count: number; percentage: number; color: string }[];
}

export const CriticalityChart: React.FC<CriticalityChartProps> = ({ data }) => {
  const handleDownload = (format: string) => {
    openAuthenticatedUrl(`/api/reports/charts/2?format=${format}&dpi=600`);
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg">
      <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-800">
        <div>
          <h3 className="text-sm font-bold text-white tracking-wide">Figura 2: Distribución de Riesgos por Nivel de Criticidad</h3>
          <p className="text-xs text-slate-400">Proporción de riesgos clasificados según la rúbrica vigente</p>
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
          <button
            onClick={() => handleDownload('pdf')}
            className="px-2 py-1 text-[11px] font-semibold bg-slate-800 hover:bg-slate-700 text-purple-400 rounded border border-slate-700"
          >
            PDF
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 h-64">
        {/* Bar chart */}
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <XAxis dataKey="level" stroke="#94a3b8" fontSize={11} />
            <YAxis stroke="#94a3b8" fontSize={11} />
            <Tooltip
              contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }}
              labelStyle={{ color: '#f8fafc', fontWeight: 'bold' }}
            />
            <Bar dataKey="count" radius={[4, 4, 0, 0]}>
              {data.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>

        {/* Pie donut */}
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="count"
              nameKey="level"
              cx="50%"
              cy="50%"
              innerRadius={50}
              outerRadius={75}
              paddingAngle={4}
            >
              {data.map((entry, index) => (
                <Cell key={`pie-cell-${index}`} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }}
            />
            <Legend verticalAlign="bottom" height={36} wrapperStyle={{ fontSize: '11px', color: '#94a3b8' }} />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
