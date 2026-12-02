import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { History, Download, Search, ShieldCheck, ShieldAlert, Filter } from 'lucide-react';
import api from '../api/client';
import { openAuthenticatedUrl } from '../utils/download';
import { AuditLog } from '../types';
import { useLanguage } from '../context/LanguageContext';

export const AuditLogs: React.FC = () => {
  const { t, lang } = useLanguage();
  const [moduleFilter, setModuleFilter] = useState('');
  const [usernameFilter, setUsernameFilter] = useState('');
  const [search, setSearch] = useState('');

  const { data: logs = [], isLoading } = useQuery<AuditLog[]>({
    queryKey: ['audit-logs', moduleFilter, usernameFilter],
    queryFn: async () => {
      const resp = await api.get('/audit/logs', {
        params: {
          module: moduleFilter || undefined,
          username: usernameFilter || undefined,
          limit: 100,
        },
      });
      return resp.data;
    },
  });

  const handleExport = () => {
    openAuthenticatedUrl('/api/audit/export');
  };

  const filteredLogs = logs.filter((l) =>
    (l.action + l.module + l.username + (l.ip_address || '')).toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">{t('audit.title')}</h1>
          <p className="text-xs text-slate-400 mt-1">
            {t('audit.subtitle')}
          </p>
        </div>

        <button
          onClick={handleExport}
          className="inline-flex items-center space-x-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-emerald-600/20"
        >
          <Download className="w-4 h-4" />
          <span>{lang === 'en' ? 'Export Audit Trail to Excel' : 'Exportar Bitácora a Excel'}</span>
        </button>
      </div>

      {/* Filters */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col md:flex-row gap-3">
        <div className="flex-1 relative">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar por acción, usuario o IP..."
            className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-4 py-2 text-xs text-white focus:outline-none focus:border-emerald-500"
          />
        </div>

        <select
          value={moduleFilter}
          onChange={(e) => setModuleFilter(e.target.value)}
          className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-2 text-xs focus:outline-none"
        >
          <option value="">Todos los Módulos</option>
          <option value="Autenticación">Autenticación</option>
          <option value="Riesgos">Riesgos</option>
          <option value="Evaluación IA">Evaluación IA</option>
          <option value="Validación Humana">Validación Humana</option>
          <option value="Tratamientos">Tratamientos</option>
          <option value="Reportes">Reportes</option>
        </select>
      </div>

      {/* Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider text-[10px] font-bold border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Fecha y Hora (UTC)</th>
                <th className="py-3 px-4">Usuario</th>
                <th className="py-3 px-4">Módulo</th>
                <th className="py-3 px-4">Acción Registrada</th>
                <th className="py-3 px-4">Resultado</th>
                <th className="py-3 px-4 font-mono">Dirección IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-sans">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-slate-500">Cargando eventos de auditoría...</td>
                </tr>
              ) : filteredLogs.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-slate-500">No se encontraron eventos coincidentes.</td>
                </tr>
              ) : (
                filteredLogs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-800/40">
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-400">
                      {new Date(log.timestamp).toISOString().replace('T', ' ').slice(0, 19)}
                    </td>
                    <td className="py-3 px-4 font-bold text-white">{log.username}</td>
                    <td className="py-3 px-4 text-sky-400">{log.module}</td>
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-300">{log.action}</td>
                    <td className="py-3 px-4">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          log.operation_result === 'SUCCESS'
                            ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                            : log.operation_result === 'BLOCKED'
                            ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                            : 'bg-red-500/20 text-red-400 border border-red-500/30'
                        }`}
                      >
                        {log.operation_result}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-400">{log.ip_address || '127.0.0.1'}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
