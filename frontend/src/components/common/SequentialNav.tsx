import React from 'react';
import { useLocation, useNavigate, Link } from 'react-router-dom';
import { ChevronRight, ArrowLeft, ArrowRight, Home } from 'lucide-react';

export interface ModuleStep {
  path: string;
  name: string;
  stepNumber: number;
}

export const SEQUENTIAL_MODULES: ModuleStep[] = [
  { path: '/', name: 'Dashboard', stepNumber: 1 },
  { path: '/assets', name: 'Activos de Información', stepNumber: 2 },
  { path: '/catalogs', name: 'Amenazas, Vulnerabilidades y Controles', stepNumber: 3 },
  { path: '/risks', name: 'Registro de Riesgos', stepNumber: 4 },
  { path: '/ai-assessments', name: 'Evaluación de Riesgos con IA', stepNumber: 5 },
  { path: '/validations', name: 'Validación Humana', stepNumber: 6 },
  { path: '/treatments', name: 'Tratamiento y Control', stepNumber: 7 },
  { path: '/analytics-tables', name: 'Tablas Analíticas (XAI)', stepNumber: 8 },
  { path: '/reports', name: 'Reportes y Gráficos 600 DPI', stepNumber: 9 },
  { path: '/experiments', name: 'Investigación Científica', stepNumber: 10 },
  { path: '/audit-logs', name: 'Bitácora de Auditoría', stepNumber: 11 },
  { path: '/settings', name: 'Configuración y Rúbricas', stepNumber: 12 },
];

interface SequentialNavProps {
  currentPathOverride?: string;
  extraBreadcrumb?: string;
}

export const SequentialNav: React.FC<SequentialNavProps> = ({ currentPathOverride, extraBreadcrumb }) => {
  const location = useLocation();
  const navigate = useNavigate();

  const currentPath = currentPathOverride || location.pathname;

  // Match current step
  let currentIndex = SEQUENTIAL_MODULES.findIndex((m) => {
    if (m.path === '/') return currentPath === '/';
    return currentPath === m.path || currentPath.startsWith(m.path + '/');
  });

  if (currentIndex === -1) {
    currentIndex = 0;
  }

  const currentModule = SEQUENTIAL_MODULES[currentIndex];
  const prevModule = currentIndex > 0 ? SEQUENTIAL_MODULES[currentIndex - 1] : null;
  const nextModule = currentIndex < SEQUENTIAL_MODULES.length - 1 ? SEQUENTIAL_MODULES[currentIndex + 1] : null;

  return (
    <div className="space-y-3 pb-2 select-none">
      {/* Breadcrumb Bar */}
      <nav aria-label="Breadcrumb" className="flex items-center space-x-2 text-[11px] text-slate-400 font-medium">
        <Link to="/" className="flex items-center hover:text-white transition-colors">
          <Home className="w-3.5 h-3.5 mr-1 text-slate-500" />
          <span>Inicio</span>
        </Link>
        <ChevronRight className="w-3 h-3 text-slate-600" />

        {currentModule.path !== '/' && (
          <>
            <Link
              to={currentModule.path}
              className={`hover:text-white transition-colors ${!extraBreadcrumb ? 'text-emerald-400 font-semibold' : ''}`}
            >
              {currentModule.stepNumber}. {currentModule.name}
            </Link>
          </>
        )}

        {extraBreadcrumb && (
          <>
            <ChevronRight className="w-3 h-3 text-slate-600" />
            <span className="text-emerald-400 font-semibold">{extraBreadcrumb}</span>
          </>
        )}
      </nav>

      {/* Guided Navigation Strip */}
      <div className="bg-slate-900/70 border border-slate-800/80 rounded-xl px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 text-xs shadow-md">
        {/* Previous Button */}
        <div>
          {prevModule ? (
            <button
              type="button"
              onClick={() => navigate(prevModule.path)}
              className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-slate-950/80 hover:bg-slate-800 text-slate-300 hover:text-white border border-slate-800 transition-all text-[11px] font-semibold"
            >
              <ArrowLeft className="w-3.5 h-3.5 text-slate-400" />
              <span>← Módulo anterior: {prevModule.name}</span>
            </button>
          ) : (
            <span className="text-[11px] text-slate-600 italic">Primer módulo del ciclo</span>
          )}
        </div>

        {/* Current Step Indicator */}
        <div className="hidden sm:flex items-center space-x-1.5 font-mono text-[11px] text-slate-400">
          <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-bold">
            Paso {currentModule.stepNumber} de 12
          </span>
          <span className="text-slate-500">•</span>
          <span className="text-slate-300 font-sans font-medium">{currentModule.name}</span>
        </div>

        {/* Next Button */}
        <div>
          {nextModule ? (
            <button
              type="button"
              onClick={() => navigate(nextModule.path)}
              className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-emerald-600/15 hover:bg-emerald-600/25 text-emerald-300 hover:text-white border border-emerald-500/30 transition-all text-[11px] font-bold"
            >
              <span>Siguiente módulo: {nextModule.name} →</span>
              <ArrowRight className="w-3.5 h-3.5 text-emerald-400" />
            </button>
          ) : (
            <span className="text-[11px] text-slate-600 italic">Último módulo del sistema</span>
          )}
        </div>
      </div>
    </div>
  );
};
