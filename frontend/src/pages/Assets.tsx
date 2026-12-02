import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Server, Plus, Search, Shield, MapPin, Database, Cpu, Globe } from 'lucide-react';
import api from '../api/client';
import { Asset } from '../types';
import { Modal } from '../components/common/Modal';
import { SequentialNav } from '../components/common/SequentialNav';
import { useLanguage } from '../context/LanguageContext';

export const Assets: React.FC = () => {
  const { t, lang } = useLanguage();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [error, setError] = useState('');

  const [form, setForm] = useState({
    code: `AST-${Math.floor(10 + Math.random() * 90)}`,
    name: '',
    description: '',
    category: 'Software',
    owner: 'Carlos Mendoza',
    department: 'Tecnología',
    location: 'Cloud AWS',
    classification: 'Confidencial',
    confidentiality: 4,
    integrity: 4,
    availability: 4,
  });

  const { data: assets = [], isLoading } = useQuery<Asset[]>({
    queryKey: ['assets', search, categoryFilter],
    queryFn: async () => {
      const resp = await api.get('/assets', {
        params: { search: search || undefined, category: categoryFilter || undefined },
      });
      return resp.data;
    },
  });

  const createAssetMutation = useMutation({
    mutationFn: async () => {
      const resp = await api.post('/assets', form);
      return resp.data;
    },
    onSuccess: () => {
      setIsModalOpen(false);
      queryClient.invalidateQueries({ queryKey: ['assets'] });
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || 'Error al registrar el activo.');
    },
  });

  return (
    <div className="space-y-6">
      <SequentialNav />

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">{t('assets.title')}</h1>
          <p className="text-xs text-slate-400 mt-1">
            {t('assets.subtitle')}
          </p>
        </div>

        <button
          onClick={() => {
            setError('');
            setIsModalOpen(true);
          }}
          className="inline-flex items-center space-x-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-emerald-600/20"
        >
          <Plus className="w-4 h-4" />
          <span>{lang === 'en' ? 'Register Asset' : 'Registrar Activo'}</span>
        </button>
      </div>

      {/* Filter and Search */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col md:flex-row gap-3">
        <div className="flex-1 relative">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar por código, nombre o ubicación..."
            className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-4 py-2 text-xs text-white focus:outline-none focus:border-emerald-500"
          />
        </div>

        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-2 text-xs focus:outline-none"
        >
          <option value="">Todas las Categorías</option>
          <option value="Información">Información</option>
          <option value="Software">Software</option>
          <option value="Hardware">Hardware</option>
          <option value="Servicios">Servicios</option>
          <option value="Personas">Personas</option>
        </select>
      </div>

      {/* Assets Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {assets.map((asset) => (
          <div key={asset.id} className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg flex flex-col justify-between hover:border-slate-700 transition-all">
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="font-mono text-xs font-bold text-sky-400">{asset.code}</span>
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300 border border-slate-700">
                  {asset.category}
                </span>
              </div>
              <h3 className="text-sm font-bold text-white mb-1">{asset.name}</h3>
              <p className="text-xs text-slate-400 line-clamp-2 mb-3">{asset.description || 'Sin descripción detallada.'}</p>

              <div className="space-y-1.5 text-xs text-slate-300 mb-4">
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Propietario:</span>
                  <span className="font-medium text-white">{asset.owner}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Área:</span>
                  <span className="font-medium">{asset.department}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Ubicación:</span>
                  <span className="font-mono text-[11px] text-slate-300">{asset.location}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Clasificación:</span>
                  <span className="font-bold text-amber-400">{asset.classification}</span>
                </div>
              </div>
            </div>

            {/* CIA Triad Badges */}
            <div className="pt-3 border-t border-slate-800 flex justify-between items-center text-center font-mono">
              <div className="bg-slate-950 px-2 py-1 rounded border border-slate-800/80 flex-1 mx-0.5">
                <span className="block text-[9px] text-slate-400 uppercase font-bold">Confidencialidad</span>
                <span className="text-xs font-bold text-sky-400">{asset.confidentiality}/5</span>
              </div>
              <div className="bg-slate-950 px-2 py-1 rounded border border-slate-800/80 flex-1 mx-0.5">
                <span className="block text-[9px] text-slate-400 uppercase font-bold">Integridad</span>
                <span className="text-xs font-bold text-emerald-400">{asset.integrity}/5</span>
              </div>
              <div className="bg-slate-950 px-2 py-1 rounded border border-slate-800/80 flex-1 mx-0.5">
                <span className="block text-[9px] text-slate-400 uppercase font-bold">Disponibilidad</span>
                <span className="text-xs font-bold text-amber-400">{asset.availability}/5</span>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* New Asset Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Registrar Nuevo Activo de Información"
        maxWidth="max-w-lg"
      >
        <div className="space-y-4">
          {error && (
            <div className="p-2.5 bg-red-950/40 border border-red-500/30 text-red-400 text-xs rounded">
              {error}
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Código</label>
              <input
                type="text"
                value={form.code}
                onChange={(e) => setForm({ ...form, code: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-xs font-mono font-bold text-sky-400"
              />
            </div>
            <div>
              <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Categoría</label>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-xs text-slate-200"
              >
                <option value="Información">Información</option>
                <option value="Software">Software</option>
                <option value="Hardware">Hardware</option>
                <option value="Servicios">Servicios</option>
                <option value="Personas">Personas</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Nombre del Activo</label>
            <input
              type="text"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="Ej. Servidor de Identidad SSO"
              className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-xs text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Propietario</label>
              <input
                type="text"
                value={form.owner}
                onChange={(e) => setForm({ ...form, owner: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Área Responsable</label>
              <input
                type="text"
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-xs text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Ubicación</label>
              <input
                type="text"
                value={form.location}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-bold uppercase text-slate-300 mb-1">Clasificación</label>
              <select
                value={form.classification}
                onChange={(e) => setForm({ ...form, classification: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-xs text-slate-200"
              >
                <option value="Pública">Pública</option>
                <option value="Interna">Interna</option>
                <option value="Confidencial">Confidencial</option>
                <option value="Crítica/Restringida">Crítica/Restringida</option>
              </select>
            </div>
          </div>

          {/* CIA Sliders */}
          <div className="p-3 bg-slate-950 rounded-lg border border-slate-800 space-y-2">
            <span className="text-[10px] uppercase font-bold text-slate-400 block">Valoración de Tríada de Seguridad (1 a 5)</span>
            <div className="grid grid-cols-3 gap-3 text-center text-xs">
              <div>
                <span className="block text-[10px] text-slate-400">Confidencialidad: <b>{form.confidentiality}</b></span>
                <input
                  type="range"
                  min="1"
                  max="5"
                  value={form.confidentiality}
                  onChange={(e) => setForm({ ...form, confidentiality: Number(e.target.value) })}
                  className="w-full accent-sky-400"
                />
              </div>
              <div>
                <span className="block text-[10px] text-slate-400">Integridad: <b>{form.integrity}</b></span>
                <input
                  type="range"
                  min="1"
                  max="5"
                  value={form.integrity}
                  onChange={(e) => setForm({ ...form, integrity: Number(e.target.value) })}
                  className="w-full accent-emerald-400"
                />
              </div>
              <div>
                <span className="block text-[10px] text-slate-400">Disponibilidad: <b>{form.availability}</b></span>
                <input
                  type="range"
                  min="1"
                  max="5"
                  value={form.availability}
                  onChange={(e) => setForm({ ...form, availability: Number(e.target.value) })}
                  className="w-full accent-amber-400"
                />
              </div>
            </div>
          </div>

          <div className="flex justify-end space-x-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              onClick={() => setIsModalOpen(false)}
              className="px-4 py-2 bg-slate-800 text-slate-300 rounded text-xs font-semibold"
            >
              Cancelar
            </button>
            <button
              type="button"
              onClick={() => createAssetMutation.mutate()}
              disabled={createAssetMutation.isPending || !form.name}
              className="px-5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-bold shadow-lg disabled:opacity-50"
            >
              {createAssetMutation.isPending ? 'Guardando...' : 'Guardar Activo'}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
};
