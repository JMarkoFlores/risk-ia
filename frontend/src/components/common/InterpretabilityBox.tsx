import React from 'react';
import { Compass, BookOpen, Target, Info } from 'lucide-react';

interface InterpretabilityProps {
  title?: string;
  question?: string;
  definitions?: string[];
  implications?: string;
  comparabilityNotes?: string;
}

export const InterpretabilityBox: React.FC<InterpretabilityProps> = ({
  title = 'Cuadro B: Interpretabilidad en la Gestión de Riesgos',
  question = '¿Qué significa el resultado y cómo debe entenderse dentro de la gestión de riesgos?',
  definitions = [],
  implications,
  comparabilityNotes,
}) => {
  return (
    <div className="bg-emerald-950/20 border border-emerald-500/30 rounded-xl p-5 my-4">
      <div className="flex items-center space-x-2 text-emerald-400 mb-2">
        <Compass className="w-5 h-5 flex-shrink-0" />
        <h4 className="font-bold text-sm tracking-wide uppercase">{title}</h4>
      </div>
      <p className="text-sm font-semibold text-emerald-200 mb-3 italic">"{question}"</p>

      {definitions.length > 0 && (
        <div className="mb-3">
          <p className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-1.5 flex items-center">
            <BookOpen className="w-3.5 h-3.5 mr-1 text-emerald-400" /> Significado de las escalas y niveles:
          </p>
          <ul className="space-y-1 text-xs text-slate-300 pl-4 list-disc marker:text-emerald-400">
            {definitions.map((d, i) => (
              <li key={i}>{d}</li>
            ))}
          </ul>
        </div>
      )}

      {implications && (
        <div className="mb-2">
          <p className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-1 flex items-center">
            <Target className="w-3.5 h-3.5 mr-1 text-emerald-400" /> Implicaciones para la toma de decisiones:
          </p>
          <p className="text-xs text-slate-300 pl-4">{implications}</p>
        </div>
      )}

      {comparabilityNotes && (
        <div className="mt-2 pt-2 border-t border-emerald-900/40 flex items-start text-xs text-emerald-300/80">
          <Info className="w-4 h-4 mr-1.5 flex-shrink-0 text-emerald-400" />
          <span><b>Comparabilidad:</b> {comparabilityNotes}</span>
        </div>
      )}
    </div>
  );
};
