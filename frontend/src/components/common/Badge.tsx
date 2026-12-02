import React from 'react';

interface BadgeProps {
  level?: string;
  status?: string;
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({ level, status, className = '' }) => {
  const text = level || status || 'N/A';

  const getColorClasses = (val: string) => {
    switch (val.toLowerCase()) {
      case 'crítico':
      case 'vencido':
      case 'rechazado':
        return 'bg-red-500/20 text-red-400 border-red-500/30';
      case 'alto':
      case 'en progreso':
      case 'modificada':
        return 'bg-orange-500/20 text-orange-400 border-orange-500/30';
      case 'medio':
      case 'pendiente de evaluación':
      case 'pendiente validación humana':
      case 'planificado':
        return 'bg-amber-500/20 text-amber-400 border-amber-500/30';
      case 'bajo':
      case 'completado':
      case 'aceptada':
      case 'validado por humano':
      case 'activo':
        return 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30';
      default:
        return 'bg-slate-700/40 text-slate-300 border-slate-600/40';
    }
  };

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${getColorClasses(
        text
      )} ${className}`}
    >
      <span className="w-1.5 h-1.5 rounded-full bg-current mr-1.5 opacity-80" />
      {text}
    </span>
  );
};
