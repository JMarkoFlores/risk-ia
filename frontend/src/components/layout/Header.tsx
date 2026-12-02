import React from 'react';
import { ShieldCheck, Bell, Activity, Sun, Moon } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import { Badge } from '../common/Badge';

export const Header: React.FC = () => {
  const { user } = useAuth();
  const { isDark, toggleTheme } = useTheme();

  return (
    <header className="h-16 bg-slate-900/80 backdrop-blur border-b border-slate-800 px-8 flex items-center justify-between sticky top-0 z-20 transition-colors">
      <div className="flex items-center space-x-3">
        <span className="flex h-2.5 w-2.5 relative">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
          <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
        </span>
        <span className="text-xs font-semibold text-slate-300">
          Entorno Empresarial Protegido
        </span>
        <span className="text-xs text-slate-400 font-mono">
          | LangFlow + n8n + PostgreSQL Conectados
        </span>
      </div>

      <div className="flex items-center space-x-4">
        {/* Dark / Light Mode Switcher */}
        <button
          type="button"
          onClick={toggleTheme}
          title={isDark ? "Activar Modo Claro" : "Activar Modo Oscuro"}
          className="p-2 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-amber-400 dark:text-amber-300 hover:text-white transition-all border border-slate-700/60 flex items-center space-x-2 text-xs font-semibold shadow-sm"
        >
          {isDark ? (
            <>
              <Sun className="w-4 h-4 text-amber-400 animate-spin-slow" />
              <span className="hidden md:inline text-[11px] text-slate-300">Modo Claro</span>
            </>
          ) : (
            <>
              <Moon className="w-4 h-4 text-indigo-500" />
              <span className="hidden md:inline text-[11px] text-slate-700">Modo Oscuro</span>
            </>
          )}
        </button>

        {user?.roles?.map((r) => (
          <Badge key={r.name} status={r.name} className="capitalize text-[11px]" />
        ))}
        <div className="h-5 w-px bg-slate-800" />
        <div className="flex items-center space-x-2 text-xs text-slate-300 font-semibold">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          <span>{user?.username}</span>
        </div>
      </div>
    </header>
  );
};
