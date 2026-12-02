import React, { useState } from 'react';
import { FileText, Download, FileSpreadsheet, Image as ImageIcon, CheckCircle, ExternalLink } from 'lucide-react';
import { openAuthenticatedUrl } from '../utils/download';

export const ReportsPage: React.FC = () => {
  const [department, setDepartment] = useState('');
  const [dpi, setDpi] = useState(600);

  const figures = [
    { id: 1, title: 'Figura 1: Mapa de Calor de Riesgos (5×5)', desc: 'Matriz bidimensional de Probabilidad vs Impacto' },
    { id: 2, title: 'Figura 2: Distribución de Riesgos por Criticidad', desc: 'Gráfico de barras y donas de niveles Bajo, Medio, Alto y Crítico' },
    { id: 3, title: 'Figura 3: Comparación IA vs Validaciones Humanas', desc: 'Análisis de concordancias, variaciones y ajustes de especialistas' },
    { id: 4, title: 'Figura 4: Comparación Riesgo Inherente vs Residual', desc: 'Atenuación de exposición lograda por la aplicación de salvaguardas' },
    { id: 5, title: 'Figura 5: Evolución Temporal de los Riesgos', desc: 'Tendencia histórica y exposición a lo largo de ciclos de análisis' },
    { id: 6, title: 'Figura 6: Estado y Cumplimiento de Tratamientos', desc: 'Avances, cumplimiento de plazos y tareas por responsable' },
  ];

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="pb-4 border-b border-slate-800">
        <h1 className="text-2xl font-black text-white tracking-tight">Módulo 13: Centro de Reportes y Exportaciones Científicas</h1>
        <p className="text-xs text-slate-400 mt-1">
          Generación de informes ejecutivos en PDF y Word, planillas analíticas en Excel y figuras científicas a 600 DPI para publicación
        </p>
      </div>

      {/* Main Reports Section */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* PDF Executive Report Card */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl flex flex-col justify-between">
          <div>
            <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 w-fit mb-3">
              <FileText className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-white mb-1">Informe Ejecutivo en PDF</h3>
            <p className="text-xs text-slate-400 mb-4 leading-relaxed">
              Documento formal con portada, metadatos de auditoría, indicadores clave (KPIs), tablas consolidadas,
              hallazgos estratégicos y conclusiones descriptivas para la junta directiva y auditores ISO/IEC 27001.
            </p>
          </div>
          <button
            onClick={() => openAuthenticatedUrl(`/api/reports/pdf${department ? `?department=${department}` : ''}`)}
            className="w-full py-2.5 bg-red-600 hover:bg-red-500 text-white rounded-lg text-xs font-bold transition-all shadow-lg shadow-red-600/20 flex items-center justify-center space-x-2"
          >
            <Download className="w-4 h-4" />
            <span>Descargar Informe PDF Oficial</span>
          </button>
        </div>

        {/* Word Executive Report Card */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl flex flex-col justify-between">
          <div>
            <div className="p-3 bg-sky-500/10 border border-sky-500/30 rounded-xl text-sky-400 w-fit mb-3">
              <FileText className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-white mb-1">Informe Gerencial en Word (.docx)</h3>
            <p className="text-xs text-slate-400 mb-4 leading-relaxed">
              Documento editable en formato Microsoft Word (.docx) con tipografías corporativas, tablas estandarizadas
              e indicadores para su posterior adaptación en comités internos de ciberseguridad.
            </p>
          </div>
          <button
            onClick={() => openAuthenticatedUrl(`/api/reports/word${department ? `?department=${department}` : ''}`)}
            className="w-full py-2.5 bg-sky-600 hover:bg-sky-500 text-white rounded-lg text-xs font-bold transition-all shadow-lg shadow-sky-600/20 flex items-center justify-center space-x-2"
          >
            <Download className="w-4 h-4" />
            <span>Descargar Documento Word (.docx)</span>
          </button>
        </div>
      </div>

      {/* Scientific Figures Export Section (Module 10) */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-800">
          <div>
            <h3 className="text-base font-bold text-white">Módulo 10: Exportación de Figuras Científicas (≥ 600 DPI)</h3>
            <p className="text-xs text-slate-400">
              Imágenes de alta resolución generadas con Matplotlib con metadatos reales de resolución física, preparadas para artículos científicos
            </p>
          </div>
          <div className="flex items-center space-x-2 text-xs">
            <span className="text-slate-400 font-semibold">Resolución PNG:</span>
            <select
              value={dpi}
              onChange={(e) => setDpi(Number(e.target.value))}
              className="bg-slate-950 border border-slate-800 text-white rounded px-2.5 py-1 font-mono font-bold"
            >
              <option value="600">600 DPI (Requerido IEEE/Springer)</option>
              <option value="800">800 DPI (Ultra Alta Resolución)</option>
              <option value="1200">1200 DPI (Máxima Calidad Vector/Raster)</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {figures.map((fig) => (
            <div key={fig.id} className="p-4 bg-slate-950/70 border border-slate-800 rounded-xl flex flex-col justify-between">
              <div>
                <span className="text-[10px] font-mono font-bold text-emerald-400 block mb-1">
                  FIGURA {fig.id}
                </span>
                <h4 className="text-xs font-bold text-white mb-1">{fig.title}</h4>
                <p className="text-[11px] text-slate-400 mb-3">{fig.desc}</p>
              </div>

              <div className="flex items-center space-x-1.5 pt-2 border-t border-slate-800/80">
                <button
                  onClick={() => openAuthenticatedUrl(`/api/reports/charts/${fig.id}?format=png&dpi=${dpi}`)}
                  className="flex-1 py-1.5 bg-slate-800 hover:bg-slate-700 text-sky-400 rounded text-[11px] font-semibold border border-slate-700 text-center"
                >
                  PNG ({dpi} DPI)
                </button>
                <button
                  onClick={() => openAuthenticatedUrl(`/api/reports/charts/${fig.id}?format=svg`)}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-emerald-400 rounded text-[11px] font-semibold border border-slate-700 text-center"
                >
                  SVG
                </button>
                <button
                  onClick={() => openAuthenticatedUrl(`/api/reports/charts/${fig.id}?format=pdf`)}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-purple-400 rounded text-[11px] font-semibold border border-slate-700 text-center"
                >
                  PDF
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
