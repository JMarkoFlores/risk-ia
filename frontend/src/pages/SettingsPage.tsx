import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Settings, Shield, Sliders, Cpu, FileCode, Check, Sun, Moon, Languages } from 'lucide-react';
import api from '../api/client';
import { useTheme } from '../context/ThemeContext';
import { useLanguage } from '../context/LanguageContext';
import { RubricResponse } from '../types';

export const SettingsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { theme, setTheme, isDark } = useTheme();
  const { lang, setLang, t } = useLanguage();

  // Fetch active thresholds
  const { data: thresholds = [] } = useQuery({
    queryKey: ['configs-thresholds'],
    queryFn: async () => (await api.get('/configs/thresholds')).data,
  });

  // Fetch prompts
  const { data: prompts = [] } = useQuery({
    queryKey: ['configs-prompts'],
    queryFn: async () => (await api.get('/configs/prompts')).data,
  });

  // Fetch models
  const { data: models = [] } = useQuery({
    queryKey: ['configs-models'],
    queryFn: async () => (await api.get('/configs/ai-models')).data,
  });

  // Fetch rubric
  const { data: rubric } = useQuery<RubricResponse>({
    queryKey: ['active-rubric-settings'],
    queryFn: async () => (await api.get('/assessments/rubric')).data,
  });

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="pb-4 border-b border-slate-800">
        <h1 className="text-2xl font-black text-white tracking-tight">{t('settings.title')}</h1>
        <p className="text-xs text-slate-400 mt-1">
          {t('settings.subtitle')}
        </p>
      </div>

      {/* Language Preference (ES / EN) */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-slate-800">
          <div className="flex items-center space-x-2">
            <Languages className="w-5 h-5 text-sky-400" />
            <h3 className="text-base font-bold text-white">{t('settings.langTitle')}</h3>
          </div>
          <span className="text-xs text-slate-400 font-mono">{t('settings.themePersistence')}</span>
        </div>
        <p className="text-xs text-slate-400">
          {t('settings.langDesc')}
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-1">
          <button
            type="button"
            onClick={() => setLang('es')}
            className={`p-4 rounded-xl border flex items-center justify-between transition-all ${
              lang === 'es'
                ? 'bg-emerald-500/10 border-emerald-500 text-white shadow-lg shadow-emerald-500/10 ring-1 ring-emerald-500'
                : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white hover:bg-slate-900'
            }`}
          >
            <div className="flex items-center space-x-3">
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 text-sky-400 font-mono font-bold text-xs">
                ES
              </div>
              <div className="text-left">
                <p className="text-sm font-bold text-white">{t('settings.langEsTitle')}</p>
                <p className="text-xs text-slate-400">{t('settings.langEsDesc')}</p>
              </div>
            </div>
            {lang === 'es' && <Check className="w-5 h-5 text-emerald-400 flex-shrink-0" />}
          </button>

          <button
            type="button"
            onClick={() => setLang('en')}
            className={`p-4 rounded-xl border flex items-center justify-between transition-all ${
              lang === 'en'
                ? 'bg-emerald-500/10 border-emerald-500 text-white shadow-lg shadow-emerald-500/10 ring-1 ring-emerald-500'
                : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white hover:bg-slate-900'
            }`}
          >
            <div className="flex items-center space-x-3">
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 text-emerald-400 font-mono font-bold text-xs">
                EN
              </div>
              <div className="text-left">
                <p className="text-sm font-bold text-white">{t('settings.langEnTitle')}</p>
                <p className="text-xs text-slate-400">{t('settings.langEnDesc')}</p>
              </div>
            </div>
            {lang === 'en' && <Check className="w-5 h-5 text-emerald-400 flex-shrink-0" />}
          </button>
        </div>
      </div>

      {/* Theme Preference (Light / Dark Mode) */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-slate-800">
          <div className="flex items-center space-x-2">
            {isDark ? <Moon className="w-5 h-5 text-indigo-400" /> : <Sun className="w-5 h-5 text-amber-500" />}
            <h3 className="text-base font-bold text-white">{t('settings.themeTitle')}</h3>
          </div>
          <span className="text-xs text-slate-400 font-mono">{t('settings.themePersistence')}</span>
        </div>
        <p className="text-xs text-slate-400">
          {t('settings.themeDesc')}
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-1">
          <button
            type="button"
            onClick={() => setTheme('dark')}
            className={`p-4 rounded-xl border flex items-center justify-between transition-all ${
              theme === 'dark'
                ? 'bg-emerald-500/10 border-emerald-500 text-white shadow-lg shadow-emerald-500/10 ring-1 ring-emerald-500'
                : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white hover:bg-slate-900'
            }`}
          >
            <div className="flex items-center space-x-3">
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 text-indigo-400">
                <Moon className="w-5 h-5" />
              </div>
              <div className="text-left">
                <p className="text-sm font-bold text-white">{t('settings.darkTitle')}</p>
                <p className="text-xs text-slate-400">{t('settings.darkDesc')}</p>
              </div>
            </div>
            {theme === 'dark' && <Check className="w-5 h-5 text-emerald-400 flex-shrink-0" />}
          </button>

          <button
            type="button"
            onClick={() => setTheme('light')}
            className={`p-4 rounded-xl border flex items-center justify-between transition-all ${
              theme === 'light'
                ? 'bg-emerald-500/10 border-emerald-500 text-white shadow-lg shadow-emerald-500/10 ring-1 ring-emerald-500'
                : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-white hover:bg-slate-900'
            }`}
          >
            <div className="flex items-center space-x-3">
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 text-amber-500">
                <Sun className="w-5 h-5" />
              </div>
              <div className="text-left">
                <p className="text-sm font-bold text-white">{t('settings.lightTitle')}</p>
                <p className="text-xs text-slate-400">{t('settings.lightDesc')}</p>
              </div>
            </div>
            {theme === 'light' && <Check className="w-5 h-5 text-emerald-400 flex-shrink-0" />}
          </button>
        </div>
      </div>

      {/* Criticality Thresholds Config */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl space-y-4">
        <div className="flex items-center space-x-2 pb-3 border-b border-slate-800">
          <Sliders className="w-5 h-5 text-sky-400" />
          <h3 className="text-base font-bold text-white">{t('settings.thresholdsTitle')}</h3>
        </div>
        <p className="text-xs text-slate-400">
          Los umbrales son configurables en el backend y definen los rangos numéricos de clasificación del riesgo.
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {thresholds.map((th: any) => (
            <div key={th.id} className="p-4 bg-slate-950 rounded-xl border border-slate-800 space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold text-sm text-white">{th.level_name}</span>
                <span
                  className="w-3.5 h-3.5 rounded-full"
                  style={{ backgroundColor: th.color_hex }}
                />
              </div>
              <div className="text-xs text-slate-400">
                Rango: <b className="text-white font-mono">{th.min_score} – {th.max_score} pts</b>
              </div>
              <p className="text-[11px] text-slate-400 leading-tight">{th.description}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Active Evaluation Rubric */}
      {rubric && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-800">
            <div className="flex items-center space-x-2">
              <Shield className="w-5 h-5 text-emerald-400" />
              <h3 className="text-base font-bold text-white">{rubric.name}</h3>
            </div>
            <span className="text-xs font-mono text-emerald-400 font-bold">Versión: {rubric.version}</span>
          </div>
          <p className="text-xs text-slate-400">{rubric.description}</p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            {/* Probability Criteria */}
            <div className="p-4 bg-slate-950 rounded-xl border border-slate-800 space-y-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-sky-400">
                Criterios Observables de Probabilidad (1 a 5)
              </h4>
              <div className="space-y-1.5 text-xs text-slate-300">
                {rubric.criteria_json.probability &&
                  Object.entries(rubric.criteria_json.probability).map(([lvl, desc]: any) => (
                    <div key={lvl} className="p-2 bg-slate-900/60 rounded border border-slate-800/80">
                      <b className="text-sky-300 font-mono">Nivel {lvl}:</b> {desc}
                    </div>
                  ))}
              </div>
            </div>

            {/* Impact Criteria */}
            <div className="p-4 bg-slate-950 rounded-xl border border-slate-800 space-y-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-amber-400">
                Criterios Observables de Impacto (1 a 5)
              </h4>
              <div className="space-y-1.5 text-xs text-slate-300">
                {rubric.criteria_json.impact &&
                  Object.entries(rubric.criteria_json.impact).map(([lvl, desc]: any) => (
                    <div key={lvl} className="p-2 bg-slate-900/60 rounded border border-slate-800/80">
                      <b className="text-amber-300 font-mono">Nivel {lvl}:</b> {desc}
                    </div>
                  ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Prompts and AI Models */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Prompts */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl space-y-3">
          <div className="flex items-center space-x-2 text-white font-bold text-sm pb-2 border-b border-slate-800">
            <FileCode className="w-4 h-4 text-purple-400" />
            <span>Versiones de Prompts de Inferencia</span>
          </div>
          {prompts.map((p: any) => (
            <div key={p.id} className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-xs space-y-1">
              <div className="flex justify-between font-bold text-white">
                <span>{p.name}</span>
                <span className="text-purple-400 font-mono">{p.version}</span>
              </div>
              <p className="text-slate-400">{p.description}</p>
              <div className="text-[10px] text-slate-500 font-mono mt-1 pt-1 border-t border-slate-900">
                System Prompt: {p.system_prompt.slice(0, 75)}...
              </div>
            </div>
          ))}
        </div>

        {/* AI Models */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl space-y-3">
          <div className="flex items-center space-x-2 text-white font-bold text-sm pb-2 border-b border-slate-800">
            <Cpu className="w-4 h-4 text-sky-400" />
            <span>Configuración de Modelos y Proveedores</span>
          </div>
          {models.map((m: any) => (
            <div key={m.id} className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-xs space-y-1">
              <div className="flex justify-between font-bold text-white">
                <span>{m.model_name}</span>
                <span className="text-sky-400 capitalize">{m.provider}</span>
              </div>
              <div className="text-[11px] text-slate-400 font-mono">
                Tokens: {m.max_tokens} | Temp: {m.temperature} | Default: {m.is_default ? 'Sí' : 'No'}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
