import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  ShieldAlert,
  LayoutDashboard,
  Server,
  FolderTree,
  AlertTriangle,
  Brain,
  UserCheck,
  Wrench,
  TableProperties,
  FileText,
  History,
  FlaskConical,
  Settings,
  Cpu,
  LogOut,
  Sun,
  Moon,
  Languages,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import { useLanguage } from '../../context/LanguageContext';

export const Sidebar: React.FC = () => {
  const { user, logout, hasRole, trackModule } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const { lang, toggleLang, t } = useLanguage();

  // Exactly ordered sequential navigation matching ISO 27005 / NIST RMF lifecycle
  const navItems = [
    { to: '/', label: t('nav.dashboard'), icon: LayoutDashboard, module: 'Dashboard' },
    { to: '/assets', label: t('nav.assets'), icon: Server, module: 'Activos' },
    { to: '/catalogs', label: t('nav.catalogs'), icon: FolderTree, module: 'Catálogos' },
    { to: '/risks', label: t('nav.risks'), icon: AlertTriangle, module: 'Riesgos' },
    { to: '/ai-assessments', label: t('nav.aiAssessments'), icon: Brain, module: 'Evaluación IA' },
    { to: '/validations', label: t('nav.validations'), icon: UserCheck, module: 'Validación' },
    { to: '/treatments', label: t('nav.treatments'), icon: Wrench, module: 'Tratamientos' },
    { to: '/analytics-tables', label: t('nav.analyticsTables'), icon: TableProperties, module: 'Tablas Analíticas' },
    { to: '/reports', label: t('nav.reports'), icon: FileText, module: 'Reportes' },
    { to: '/experiments', label: t('nav.experiments'), icon: FlaskConical, module: 'Investigación' },
    { to: '/audit-logs', label: t('nav.auditLogs'), icon: History, module: 'Auditoría', adminOnly: true },
    { to: '/settings', label: t('nav.settings'), icon: Settings, module: 'Configuración', adminOnly: true },
  ];

  return (
    <aside className="w-64 bg-slate-900 border-r border-slate-800 flex flex-col h-screen fixed left-0 top-0 z-30 select-none">
      {/* Brand Header */}
      <div className="h-16 flex items-center px-6 border-b border-slate-800 space-x-3 bg-slate-900/50">
        <div className="p-2 bg-emerald-500/10 border border-emerald-500/30 rounded-lg text-emerald-400">
          <ShieldAlert className="w-6 h-6" />
        </div>
        <div>
          <span className="font-bold text-lg text-white tracking-wider">Risk<span className="text-emerald-400">IA</span></span>
          <span className="block text-[10px] text-slate-400 tracking-tight font-mono">ISO 27005 & NIST RMF</span>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-1">
        {navItems.map((item) => {
          if (item.adminOnly && !hasRole('Administrador') && !hasRole('Auditor')) {
            return null;
          }

          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => trackModule(item.module)}
              className={({ isActive }) =>
                `flex items-center space-x-3 px-3 py-2 rounded-lg text-xs font-semibold transition-all ${
                  isActive
                    ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 font-bold shadow-sm'
                    : 'text-slate-400 hover:text-white hover:bg-slate-800/60'
                }`
              }
            >
              <item.icon className="w-4 h-4 flex-shrink-0" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          );
        })}

        <a
          href="/motor/"
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center space-x-3 px-3 py-2 rounded-lg text-xs font-semibold text-purple-300 hover:text-white hover:bg-purple-600/20 border border-purple-500/20 mt-2 transition-all"
        >
          <Cpu className="w-4 h-4 flex-shrink-0 text-purple-400" />
          <span className="truncate">{t('nav.motorLink')}</span>
        </a>
      </nav>

      {/* Footer User Info */}
      <div className="p-4 border-t border-slate-800 bg-slate-900/50">
        <div className="flex items-center justify-between">
          <div className="truncate pr-2">
            <p className="text-xs font-bold text-white truncate">{user?.full_name}</p>
            <p className="text-[10px] text-slate-400 truncate">{user?.roles?.[0]?.name || t('common.analyst')}</p>
          </div>
          <div className="flex items-center space-x-1">
            <button
              type="button"
              onClick={toggleLang}
              title={lang === 'es' ? t('common.switchToEnglish') : t('common.switchToSpanish')}
              className="p-1.5 text-sky-400 hover:text-white hover:bg-slate-800 rounded-lg transition-colors text-[10px] font-mono font-bold flex items-center space-x-0.5"
            >
              <Languages className="w-3.5 h-3.5" />
              <span>{lang.toUpperCase()}</span>
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              title={isDark ? t('common.activateLight') : t('common.activateDark')}
              className="p-1.5 text-slate-400 hover:text-amber-400 hover:bg-slate-800 rounded-lg transition-colors"
            >
              {isDark ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-indigo-500" />}
            </button>
            <button
              onClick={logout}
              title={t('common.logout')}
              className="p-1.5 text-slate-400 hover:text-red-400 hover:bg-slate-800 rounded-lg transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </aside>
  );
};
