import React, { useState } from 'react';
import { HeatmapCell } from '../../types';

interface HeatmapMatrixProps {
  cells: HeatmapCell[];
  onCellClick?: (cell: HeatmapCell) => void;
}

export const HeatmapMatrix: React.FC<HeatmapMatrixProps> = ({ cells, onCellClick }) => {
  const [selectedCell, setSelectedCell] = useState<HeatmapCell | null>(null);

  // Group cells by (p, i)
  const cellMap = new Map<string, HeatmapCell>();
  cells.forEach((c) => {
    cellMap.set(`${c.probability}-${c.impact}`, c);
  });

  const getCellBgColor = (level: string, count: number) => {
    switch (level.toLowerCase()) {
      case 'crítico':
        return count > 0 ? 'bg-red-600/90 hover:bg-red-500' : 'bg-red-950/40 hover:bg-red-900/40';
      case 'alto':
        return count > 0 ? 'bg-orange-600/90 hover:bg-orange-500' : 'bg-orange-950/40 hover:bg-orange-900/40';
      case 'medio':
        return count > 0 ? 'bg-amber-600/90 hover:bg-amber-500' : 'bg-amber-950/40 hover:bg-amber-900/40';
      case 'bajo':
        return count > 0 ? 'bg-emerald-600/90 hover:bg-emerald-500' : 'bg-emerald-950/40 hover:bg-emerald-900/40';
      default:
        return 'bg-slate-800';
    }
  };

  const probLabels = [
    '5 - Casi Seguro',
    '4 - Probable',
    '3 - Posible',
    '2 - Poco Probable',
    '1 - Muy Improbable',
  ];

  const impactLabels = [
    '1: Insignificante',
    '2: Menor',
    '3: Moderado',
    '4: Mayor',
    '5: Catastrófico',
  ];

  const handleCellSelect = (cell?: HeatmapCell) => {
    if (!cell) return;
    setSelectedCell(cell);
    if (onCellClick) onCellClick(cell);
  };

  return (
    <div className="w-full overflow-x-auto">
      <div className="min-w-[650px] p-2">
        {/* Y-axis label */}
        <div className="text-center font-bold text-xs uppercase tracking-wider text-slate-400 mb-2">
          Probabilidad de Ocurrencia (1–5)
        </div>

        <div className="grid grid-cols-[140px_repeat(5,1fr)] gap-2 items-center">
          {/* Rows 5 to 1 */}
          {[5, 4, 3, 2, 1].map((p, pIdx) => (
            <React.Fragment key={`row-${p}`}>
              {/* Y Axis Label */}
              <div className="text-right pr-3 text-xs font-semibold text-slate-300">
                {probLabels[pIdx]}
              </div>

              {/* Cells 1 to 5 */}
              {[1, 2, 3, 4, 5].map((i) => {
                const cell = cellMap.get(`${p}-${i}`) || {
                  probability: p,
                  impact: i,
                  score: p * i,
                  level: p * i <= 4 ? 'Bajo' : p * i <= 9 ? 'Medio' : p * i <= 16 ? 'Alto' : 'Crítico',
                  count: 0,
                  risk_ids: [],
                  risk_codes: [],
                };

                const isSelected = selectedCell?.probability === p && selectedCell?.impact === i;

                return (
                  <button
                    key={`cell-${p}-${i}`}
                    onClick={() => handleCellSelect(cell)}
                    className={`h-20 rounded-lg p-2 flex flex-col justify-between text-left transition-all border ${getCellBgColor(
                      cell.level,
                      cell.count
                    )} ${
                      isSelected
                        ? 'ring-2 ring-white border-white scale-105 z-10 shadow-xl'
                        : 'border-slate-800/80 hover:scale-102'
                    }`}
                  >
                    <div className="flex items-center justify-between w-full">
                      <span className="text-[10px] font-mono text-white/80 font-bold">
                        P{p}×I{i}={cell.score}
                      </span>
                      <span className="text-[10px] uppercase font-bold text-white/90">
                        {cell.level}
                      </span>
                    </div>

                    <div className="flex items-baseline justify-between mt-auto">
                      <span className="text-2xl font-black text-white">{cell.count}</span>
                      <span className="text-[10px] text-white/80 font-medium">riesgos</span>
                    </div>
                  </button>
                );
              })}
            </React.Fragment>
          ))}

          {/* Empty spacer for bottom corner */}
          <div />

          {/* X Axis Labels */}
          {impactLabels.map((lbl, idx) => (
            <div key={`impact-${idx}`} className="text-center pt-2 text-xs font-semibold text-slate-300">
              {lbl}
            </div>
          ))}
        </div>

        {/* X-axis title */}
        <div className="text-center font-bold text-xs uppercase tracking-wider text-slate-400 mt-3">
          Impacto en el Negocio (1–5)
        </div>

        {/* Selected cell details banner */}
        {selectedCell && (
          <div className="mt-4 p-3 bg-slate-900 border border-slate-800 rounded-lg flex items-center justify-between text-xs">
            <div>
              <span className="font-bold text-white">
                Celda Seleccionada: Probabilidad {selectedCell.probability} × Impacto {selectedCell.impact} (Puntuación {selectedCell.score})
              </span>
              <span className="ml-2 text-slate-400">Nivel: <b>{selectedCell.level}</b></span>
            </div>
            <div className="text-slate-300">
              Riesgos vinculados: <b>{selectedCell.count}</b> {selectedCell.risk_codes.length > 0 && `(${selectedCell.risk_codes.join(', ')})`}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
