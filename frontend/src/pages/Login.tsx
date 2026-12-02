import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldAlert, Lock, User as UserIcon, ArrowRight, Sun, Moon, Languages } from 'lucide-react';
import api from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { useLanguage } from '../context/LanguageContext';

export const Login: React.FC = () => {
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('AdminRiskIA2026!');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const { lang, toggleLang, t } = useLanguage();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const resp = await api.post('/auth/login', { username, password });
      login(resp.data.access_token, resp.data.user);
      navigate('/');
    } catch (err: any) {
      setError(err.response?.data?.detail || t('login.errorDefault'));
    } finally {
      setLoading(false);
    }
  };

  const setDemoUser = (user: string, pass: string) => {
    setUsername(user);
    setPassword(pass);
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col justify-center items-center p-6 relative overflow-hidden transition-colors">
      {/* Language & Theme Switchers in Login */}
      <div className="absolute top-5 right-5 z-20 flex items-center space-x-2">
        <button
          type="button"
          onClick={toggleLang}
          title={lang === 'es' ? t('common.switchToEnglish') : t('common.switchToSpanish')}
          className="p-2.5 rounded-xl bg-slate-900 border border-slate-800 text-sky-400 hover:text-white transition-all shadow-md flex items-center space-x-1.5 text-xs font-bold"
        >
          <Languages className="w-4 h-4 text-sky-400" />
          <span className="font-mono text-[11px]">{lang.toUpperCase()}</span>
        </button>
        <button
          type="button"
          onClick={toggleTheme}
          title={isDark ? t('common.activateLight') : t('common.activateDark')}
          className="p-2.5 rounded-xl bg-slate-900 border border-slate-800 text-amber-400 hover:text-white transition-all shadow-md flex items-center space-x-2 text-xs font-semibold"
        >
          {isDark ? <Sun className="w-4 h-4 text-amber-400 animate-spin-slow" /> : <Moon className="w-4 h-4 text-indigo-500" />}
          <span className="text-[11px] text-slate-400">{isDark ? t('common.lightMode') : t('common.darkMode')}</span>
        </button>
      </div>
      {/* Background cyber grid effect */}
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#1e293b_1px,transparent_1px),linear-gradient(to_bottom,#1e293b_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)] opacity-20 pointer-events-none" />

      <div className="w-full max-w-md z-10">
        {/* Logo and Header */}
        <div className="text-center mb-8">
          <div className="inline-flex p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-2xl text-emerald-400 mb-3 shadow-lg shadow-emerald-500/10">
            <ShieldAlert className="w-10 h-10" />
          </div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight">
            Risk<span className="text-emerald-400">IA</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1 uppercase tracking-wider font-mono">
            {t('login.subtitle')}
          </p>
        </div>

        {/* Card */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-2xl backdrop-blur-sm">
          {error && (
            <div className="mb-5 p-3 rounded-lg bg-red-950/40 border border-red-500/30 text-red-400 text-xs flex items-center">
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
                {t('login.username')}
              </label>
              <div className="relative">
                <UserIcon className="w-4 h-4 text-slate-500 absolute left-3.5 top-3.5" />
                <input
                  type="text"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-10 pr-4 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-500 transition-colors"
                  placeholder="admin"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
                {t('login.password')}
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-3.5" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-10 pr-4 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-500 transition-colors"
                  placeholder="••••••••"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 px-4 bg-emerald-600 hover:bg-emerald-500 text-white font-bold rounded-lg text-sm transition-all flex items-center justify-center space-x-2 shadow-lg shadow-emerald-600/20 disabled:opacity-50 mt-6"
            >
              <span>{loading ? t('login.authenticating') : t('login.submit')}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          {/* Quick Demo Credentials */}
          <div className="mt-6 pt-5 border-t border-slate-800 text-center">
            <p className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-2.5">
              {t('login.demoTitle')}
            </p>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <button
                type="button"
                onClick={() => setDemoUser('admin', 'AdminRiskIA2026!')}
                className="p-1.5 bg-slate-950 hover:bg-slate-800 rounded border border-slate-800 text-slate-300 text-[11px]"
              >
                <b>admin</b> ({t('login.roleAdmin')})
              </button>
              <button
                type="button"
                onClick={() => setDemoUser('gestor', 'GestorRiskIA2026!')}
                className="p-1.5 bg-slate-950 hover:bg-slate-800 rounded border border-slate-800 text-slate-300 text-[11px]"
              >
                <b>gestor</b> ({t('login.roleManager')})
              </button>
              <button
                type="button"
                onClick={() => setDemoUser('analista', 'AnalistaRiskIA2026!')}
                className="p-1.5 bg-slate-950 hover:bg-slate-800 rounded border border-slate-800 text-slate-300 text-[11px]"
              >
                <b>analista</b> ({t('login.roleAnalyst')})
              </button>
              <button
                type="button"
                onClick={() => setDemoUser('auditor', 'AuditorRiskIA2026!')}
                className="p-1.5 bg-slate-950 hover:bg-slate-800 rounded border border-slate-800 text-slate-300 text-[11px]"
              >
                <b>auditor</b> ({t('login.roleAuditor')})
              </button>
            </div>
          </div>
        </div>

        <p className="text-center text-xs text-slate-400 mt-6 font-mono">
          ISO/IEC 27001 • ISO/IEC 27005 • NIST RMF • XAI Framework
        </p>
      </div>
    </div>
  );
};
