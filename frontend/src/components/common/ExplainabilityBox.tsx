import React from 'react';
import { HelpCircle, Layers, CheckCircle2, AlertTriangle } from 'lucide-react';

interface ExplainabilityProps {
  title?: string;
  question?: string;
  factors?: string[];
  rulesApplied?: string[];
  limitations?: string;
}

export const ExplainabilityBox: React.FC<ExplainabilityProps> = ({
  title = 'Cuadro A: Explicabilidad del Sistema',
  question = '¿Por qué el sistema generó este resultado o recomendación?',
  factors = [],
  rulesApplied = [],
  limitations,
}) => {
  return (
    <div className="bg-sky-950/20 border border-sky-500/30 rounded-xl p-5 my-4">
      <div className="flex items-center space-x-2 text-sky-400 mb-2">
        <HelpCircle className="w-5 h-5 flex-shrink-0" />
        <h4 className="font-bold text-sm tracking-wide uppercase">{title}</h4>
      </div>
      <p className="text-sm font-semibold text-sky-200 mb-3 italic">"{question}"</p>

      {factors.length > 0 && (
        <div className="mb-3">
          <p className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-1.5 flex items-center">
            <Layers className="w-3.5 h-3.5 mr-1 text-sky-400" /> Factores determinantes y evidencias:
          </p>
          <ul className="space-y-1 text-xs text-slate-300 pl-4 list-disc marker:text-sky-400">
            {factors.map((f, i) => (
              <li key={i}>{f}</li>
            ))}
          </ul>
        </div>
      )}

      {rulesApplied.length > 0 && (
        <div className="mb-3">
          <p className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-1.5 flex items-center">
            <CheckCircle2 className="w-3.5 h-3.5 mr-1 text-sky-400" /> Reglas deterministas y rúbrica aplicada:
          </p>
          <ul className="space-y-1 text-xs text-slate-300 pl-4 list-disc marker:text-sky-400">
            {rulesApplied.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </div>
      )}

      {limitations && (
        <div className="mt-2 pt-2 border-t border-sky-900/40 flex items-start text-xs text-sky-300/80">
          <AlertTriangle className="w-4 h-4 mr-1.5 flex-shrink-0 text-amber-400" />
          <span><b>Límite e incertidumbre:</b> {limitations}</span>
        </div>
      )}
    </div>
  );
};
