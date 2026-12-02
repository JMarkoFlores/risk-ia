import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  FolderTree, Shield, AlertCircle, Wrench, Search, Plus, Edit2,
  Power, Eye, CheckCircle2, XCircle, AlertTriangle, Filter, ExternalLink
} from 'lucide-react';
import api from '../api/client';
import {
  Threat, Vulnerability, ExistingControl, ThreatCategory,
  VulnerabilityCategory, Asset
} from '../types';
import { Modal } from '../components/common/Modal';
import { SequentialNav } from '../components/common/SequentialNav';

export const Catalogs: React.FC = () => {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<'threats' | 'vulns' | 'controls'>('threats');

  // Search and Filters
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>(''); // '', 'active', 'inactive'
  const [typeFilter, setTypeFilter] = useState<string>('');

  // Modals state
  const [isThreatModalOpen, setIsThreatModalOpen] = useState(false);
  const [isVulnModalOpen, setIsVulnModalOpen] = useState(false);
  const [isControlModalOpen, setIsControlModalOpen] = useState(false);
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);
  const [detailItem, setDetailItem] = useState<{ type: string; data: any } | null>(null);

  // Editing state
  const [editingThreat, setEditingThreat] = useState<Threat | null>(null);
  const [editingVuln, setEditingVuln] = useState<Vulnerability | null>(null);
  const [editingControl, setEditingControl] = useState<ExistingControl | null>(null);

  // Forms state
  const [threatForm, setThreatForm] = useState({
    code: '',
    name: '',
    description: '',
    category_id: '',
    source_type: 'Humana / Externa',
    identification_source: 'CISA KEV / MITRE ATT&CK',
    is_active: true,
  });

  const [vulnForm, setVulnForm] = useState({
    code: '',
    name: '',
    description: '',
    category_id: '',
    severity_level: 'Media',
    asset_id: '',
    cve_cwe_reference: '',
    identification_source: 'Escaneo de Vulnerabilidades / CISA',
    is_active: true,
  });

  const [controlForm, setControlForm] = useState({
    code: '',
    name: '',
    control_type: 'Preventivo',
    iso_standard: 'Personalizado / Organizacional',
    normative_reference: '',
    objective: '',
    responsible: 'Oficial de Seguridad / CISO',
    description: '',
    is_custom: true,
    is_active: true,
  });

  const [formError, setFormError] = useState('');
  const [successToast, setSuccessToast] = useState('');

  const triggerToast = (msg: string) => {
    setSuccessToast(msg);
    setTimeout(() => setSuccessToast(''), 3500);
  };

  // Queries
  const { data: threats = [], isLoading: loadingThreats } = useQuery<Threat[]>({
    queryKey: ['catalogs-threats', search, statusFilter, typeFilter],
    queryFn: async () => {
      const params: any = {};
      if (search) params.search = search;
      if (statusFilter === 'active') params.is_active = true;
      if (statusFilter === 'inactive') params.is_active = false;
      if (typeFilter) params.source_type = typeFilter;
      const resp = await api.get('/catalogs/threats', { params });
      return resp.data;
    },
  });

  const { data: vulns = [], isLoading: loadingVulns } = useQuery<Vulnerability[]>({
    queryKey: ['catalogs-vulns', search, statusFilter, typeFilter],
    queryFn: async () => {
      const params: any = {};
      if (search) params.search = search;
      if (statusFilter === 'active') params.is_active = true;
      if (statusFilter === 'inactive') params.is_active = false;
      if (typeFilter) params.severity_level = typeFilter;
      const resp = await api.get('/catalogs/vulnerabilities', { params });
      return resp.data;
    },
  });

  const { data: controls = [], isLoading: loadingControls } = useQuery<ExistingControl[]>({
    queryKey: ['catalogs-controls', search, statusFilter, typeFilter],
    queryFn: async () => {
      const params: any = {};
      if (search) params.search = search;
      if (statusFilter === 'active') params.is_active = true;
      if (statusFilter === 'inactive') params.is_active = false;
      if (typeFilter) params.control_type = typeFilter;
      const resp = await api.get('/catalogs/controls', { params });
      return resp.data;
    },
  });

  const { data: threatCategories = [] } = useQuery<ThreatCategory[]>({
    queryKey: ['threat-categories'],
    queryFn: async () => (await api.get('/catalogs/threat-categories')).data,
  });

  const { data: vulnCategories = [] } = useQuery<VulnerabilityCategory[]>({
    queryKey: ['vuln-categories'],
    queryFn: async () => (await api.get('/catalogs/vulnerability-categories')).data,
  });

  const { data: assets = [] } = useQuery<Asset[]>({
    queryKey: ['assets-for-catalogs'],
    queryFn: async () => (await api.get('/assets')).data,
  });

  // MUTATIONS: Threat
  const threatMutation = useMutation({
    mutationFn: async () => {
      if (editingThreat) {
        return (await api.put(`/catalogs/threats/${editingThreat.id}`, threatForm)).data;
      }
      return (await api.post('/catalogs/threats', threatForm)).data;
    },
    onSuccess: (data) => {
      setIsThreatModalOpen(false);
      setEditingThreat(null);
      setFormError('');
      queryClient.invalidateQueries({ queryKey: ['catalogs-threats'] });
      triggerToast(editingThreat ? `Amenaza '${data.code}' actualizada con éxito.` : `Amenaza '${data.code}' creada con éxito.`);
    },
    onError: (err: any) => setFormError(err.response?.data?.detail || 'Error al procesar amenaza.'),
  });

  const toggleThreatMutation = useMutation({
    mutationFn: async (id: string) => (await api.patch(`/catalogs/threats/${id}/toggle-status`)).data,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['catalogs-threats'] });
      triggerToast(`Estado de la amenaza '${data.code}' cambiado a ${data.is_active ? 'Activo' : 'Inactivo'}.`);
    },
  });

  // MUTATIONS: Vulnerability
  const vulnMutation = useMutation({
    mutationFn: async () => {
      if (editingVuln) {
        return (await api.put(`/catalogs/vulnerabilities/${editingVuln.id}`, vulnForm)).data;
      }
      return (await api.post('/catalogs/vulnerabilities', vulnForm)).data;
    },
    onSuccess: (data) => {
      setIsVulnModalOpen(false);
      setEditingVuln(null);
      setFormError('');
      queryClient.invalidateQueries({ queryKey: ['catalogs-vulns'] });
      triggerToast(editingVuln ? `Vulnerabilidad '${data.code}' actualizada.` : `Vulnerabilidad '${data.code}' creada.`);
    },
    onError: (err: any) => setFormError(err.response?.data?.detail || 'Error al procesar vulnerabilidad.'),
  });

  const toggleVulnMutation = useMutation({
    mutationFn: async (id: string) => (await api.patch(`/catalogs/vulnerabilities/${id}/toggle-status`)).data,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['catalogs-vulns'] });
      triggerToast(`Vulnerabilidad '${data.code}' ahora está ${data.is_active ? 'Activa' : 'Inactiva'}.`);
    },
  });

  // MUTATIONS: Control
  const controlMutation = useMutation({
    mutationFn: async () => {
      if (editingControl) {
        return (await api.put(`/catalogs/controls/${editingControl.id}`, controlForm)).data;
      }
      return (await api.post('/catalogs/controls', controlForm)).data;
    },
    onSuccess: (data) => {
      setIsControlModalOpen(false);
      setEditingControl(null);
      setFormError('');
      queryClient.invalidateQueries({ queryKey: ['catalogs-controls'] });
      triggerToast(editingControl ? `Control '${data.code}' actualizado.` : `Control '${data.code}' registrado.`);
    },
    onError: (err: any) => setFormError(err.response?.data?.detail || 'Error al procesar control.'),
  });

  const toggleControlMutation = useMutation({
    mutationFn: async (id: string) => (await api.patch(`/catalogs/controls/${id}/toggle-status`)).data,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['catalogs-controls'] });
      triggerToast(`Control '${data.code}' marcado como ${data.is_active ? 'Activo' : 'Inactivo'}.`);
    },
  });

  // Open Edit Modals
  const handleOpenEditThreat = (t: Threat) => {
    setEditingThreat(t);
    setThreatForm({
      code: t.code,
      name: t.name,
      description: t.description || '',
      category_id: t.category_id || '',
      source_type: t.source_type,
      identification_source: t.identification_source || 'Interna / Identificación Operativa',
      is_active: t.is_active ?? true,
    });
    setFormError('');
    setIsThreatModalOpen(true);
  };

  const handleOpenEditVuln = (v: Vulnerability) => {
    setEditingVuln(v);
    setVulnForm({
      code: v.code,
      name: v.name,
      description: v.description || '',
      category_id: v.category_id || '',
      severity_level: v.severity_level,
      asset_id: v.asset_id || '',
      cve_cwe_reference: v.cve_cwe_reference || '',
      identification_source: v.identification_source || 'Escaneo de Vulnerabilidades / CISA',
      is_active: v.is_active ?? true,
    });
    setFormError('');
    setIsVulnModalOpen(true);
  };

  const handleOpenEditControl = (c: ExistingControl) => {
    setEditingControl(c);
    setControlForm({
      code: c.code,
      name: c.name,
      control_type: c.control_type,
      iso_standard: c.iso_standard || 'ISO/IEC 27001:2022 Anexo A',
      normative_reference: c.normative_reference || '',
      objective: c.objective || '',
      responsible: c.responsible || 'Oficial de Seguridad / CISO',
      description: c.description || '',
      is_custom: c.is_custom ?? false,
      is_active: c.is_active ?? true,
    });
    setFormError('');
    setIsControlModalOpen(true);
  };

  // View Details
  const handleOpenDetail = async (type: 'threat' | 'vuln' | 'control', id: string) => {
    try {
      const endpoint = type === 'threat' ? `/catalogs/threats/${id}` : type === 'vuln' ? `/catalogs/vulnerabilities/${id}` : `/catalogs/controls/${id}`;
      const resp = await api.get(endpoint);
      setDetailItem({ type, data: resp.data });
      setIsDetailModalOpen(true);
    } catch (err: any) {
      triggerToast('Error al cargar detalle del catálogo.');
    }
  };

  return (
    <div className="space-y-6">
      {/* Sequential Guided Navigation */}
      <SequentialNav />

      {/* Toast Alert */}
      {successToast && (
        <div className="fixed top-5 right-5 z-50 flex items-center space-x-2 bg-emerald-600 text-white px-4 py-3 rounded-xl shadow-2xl border border-emerald-400 font-semibold text-xs animate-bounce">
          <CheckCircle2 className="w-4 h-4" />
          <span>{successToast}</span>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight flex items-center space-x-2">
            <span>Amenazas, Vulnerabilidades y Controles</span>
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Módulo 3: Taxonomías CRUD normalizadas vinculadas a ISO/IEC 27001 Anexo A, ISO/IEC 27005 y NIST SP 800-30
          </p>
        </div>

        {/* Action Button depending on Active Tab */}
        <div>
          {activeTab === 'threats' && (
            <button
              onClick={() => {
                setEditingThreat(null);
                setThreatForm({
                  code: `AMN-${Math.floor(100 + Math.random() * 900)}`,
                  name: '',
                  description: '',
                  category_id: '',
                  source_type: 'Humana / Externa',
                  identification_source: 'CISA KEV / MITRE ATT&CK',
                  is_active: true,
                });
                setFormError('');
                setIsThreatModalOpen(true);
              }}
              className="inline-flex items-center space-x-2 px-4 py-2 bg-sky-600 hover:bg-sky-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-sky-600/20 transition-all"
            >
              <Plus className="w-4 h-4" />
              <span>+ Registrar Amenaza</span>
            </button>
          )}

          {activeTab === 'vulns' && (
            <button
              onClick={() => {
                setEditingVuln(null);
                setVulnForm({
                  code: `VULN-${Math.floor(100 + Math.random() * 900)}`,
                  name: '',
                  description: '',
                  category_id: '',
                  severity_level: 'Media',
                  asset_id: '',
                  cve_cwe_reference: '',
                  identification_source: 'Escaneo de Vulnerabilidades / CISA',
                  is_active: true,
                });
                setFormError('');
                setIsVulnModalOpen(true);
              }}
              className="inline-flex items-center space-x-2 px-4 py-2 bg-amber-600 hover:bg-amber-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-amber-600/20 transition-all"
            >
              <Plus className="w-4 h-4" />
              <span>+ Registrar Vulnerabilidad</span>
            </button>
          )}

          {activeTab === 'controls' && (
            <button
              onClick={() => {
                setEditingControl(null);
                setControlForm({
                  code: `CTRL-${Math.floor(100 + Math.random() * 900)}`,
                  name: '',
                  control_type: 'Preventivo',
                  iso_standard: 'Personalizado / Organizacional',
                  normative_reference: '',
                  objective: '',
                  responsible: 'Oficial de Seguridad / CISO',
                  description: '',
                  is_custom: true,
                  is_active: true,
                });
                setFormError('');
                setIsControlModalOpen(true);
              }}
              className="inline-flex items-center space-x-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-emerald-600/20 transition-all"
            >
              <Plus className="w-4 h-4" />
              <span>+ Registrar Control</span>
            </button>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex space-x-2 border-b border-slate-800 pb-3">
        <button
          onClick={() => {
            setActiveTab('threats');
            setTypeFilter('');
          }}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-bold transition-all ${
            activeTab === 'threats'
              ? 'bg-sky-600/20 text-sky-400 border border-sky-500/30'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <Shield className="w-4 h-4" />
          <span>Catálogo de Amenazas ({threats.length})</span>
        </button>

        <button
          onClick={() => {
            setActiveTab('vulns');
            setTypeFilter('');
          }}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-bold transition-all ${
            activeTab === 'vulns'
              ? 'bg-amber-600/20 text-amber-400 border border-amber-500/30'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <AlertCircle className="w-4 h-4" />
          <span>Catálogo de Vulnerabilidades ({vulns.length})</span>
        </button>

        <button
          onClick={() => {
            setActiveTab('controls');
            setTypeFilter('');
          }}
          className={`flex items-center space-x-2 px-4 py-2 rounded-lg text-xs font-bold transition-all ${
            activeTab === 'controls'
              ? 'bg-emerald-600/20 text-emerald-400 border border-emerald-500/30'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <Wrench className="w-4 h-4" />
          <span>Catálogo de Controles ({controls.length})</span>
        </button>
      </div>

      {/* Filters and Search Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-3 flex flex-col sm:flex-row gap-3">
        <div className="flex-1 relative">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={`Buscar por código, nombre o descripción en ${activeTab}...`}
            className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-white focus:outline-none focus:border-emerald-500"
          />
        </div>

        <div className="flex gap-2">
          {/* Status Filter */}
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-1.5 text-xs focus:outline-none"
          >
            <option value="">Todos los Estados</option>
            <option value="active">Solo Activos</option>
            <option value="inactive">Solo Inactivos</option>
          </select>

          {/* Type Filter */}
          {activeTab === 'threats' && (
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-1.5 text-xs focus:outline-none"
            >
              <option value="">Todos los Orígenes</option>
              <option value="Humana / Externa">Humana / Externa</option>
              <option value="Humana / Interna">Humana / Interna</option>
              <option value="Tecnológica">Tecnológica</option>
              <option value="Natural">Natural</option>
            </select>
          )}

          {activeTab === 'vulns' && (
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-1.5 text-xs focus:outline-none"
            >
              <option value="">Todas las Severidades</option>
              <option value="Baja">Baja</option>
              <option value="Media">Media</option>
              <option value="Alta">Alta</option>
              <option value="Crítica">Crítica</option>
            </select>
          )}

          {activeTab === 'controls' && (
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="bg-slate-950 border border-slate-800 text-slate-300 rounded-lg px-3 py-1.5 text-xs focus:outline-none"
            >
              <option value="">Todos los Tipos</option>
              <option value="Preventivo">Preventivo</option>
              <option value="Detectivo">Detectivo</option>
              <option value="Correctivo">Correctivo</option>
            </select>
          )}
        </div>
      </div>

      {/* Tables View */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        {/* Tab 1: Threats */}
        {activeTab === 'threats' && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider text-[10px] font-bold border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Código</th>
                  <th className="py-3 px-4">Amenaza</th>
                  <th className="py-3 px-4">Tipo de Origen</th>
                  <th className="py-3 px-4">Fuente de Identificación</th>
                  <th className="py-3 px-4 text-center">Estado</th>
                  <th className="py-3 px-4 text-center">Riesgos Asociados</th>
                  <th className="py-3 px-4 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-sans">
                {loadingThreats ? (
                  <tr>
                    <td colSpan={7} className="py-8 text-center text-slate-500">Cargando catálogo de amenazas...</td>
                  </tr>
                ) : threats.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="py-8 text-center text-slate-500">No se encontraron amenazas con los filtros aplicados.</td>
                  </tr>
                ) : (
                  threats.map((t) => (
                    <tr key={t.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-4 font-mono font-bold text-sky-400">{t.code}</td>
                      <td className="py-3 px-4 font-semibold text-white max-w-xs truncate" title={t.name}>
                        {t.name}
                      </td>
                      <td className="py-3 px-4">{t.source_type}</td>
                      <td className="py-3 px-4 text-slate-400 truncate max-w-[150px]">{t.identification_source || 'Interna'}</td>
                      <td className="py-3 px-4 text-center">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          t.is_active ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                        }`}>
                          {t.is_active ? 'Activo' : 'Inactivo'}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-center font-mono font-bold text-slate-300">
                        {t.risks_count ?? 0}
                      </td>
                      <td className="py-3 px-4 text-right space-x-1.5 whitespace-nowrap">
                        <button
                          onClick={() => handleOpenDetail('threat', t.id)}
                          title="Ver detalle y riesgos asociados"
                          className="p-1 text-slate-400 hover:text-sky-400 hover:bg-slate-800 rounded transition-colors"
                        >
                          <Eye className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleOpenEditThreat(t)}
                          title="Editar amenaza"
                          className="p-1 text-slate-400 hover:text-amber-400 hover:bg-slate-800 rounded transition-colors"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => toggleThreatMutation.mutate(t.id)}
                          title={t.is_active ? "Desactivar amenaza" : "Activar amenaza"}
                          className={`p-1 rounded transition-colors ${
                            t.is_active ? 'text-slate-400 hover:text-rose-400 hover:bg-slate-800' : 'text-slate-400 hover:text-emerald-400 hover:bg-slate-800'
                          }`}
                        >
                          <Power className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}

        {/* Tab 2: Vulnerabilities */}
        {activeTab === 'vulns' && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider text-[10px] font-bold border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Código</th>
                  <th className="py-3 px-4">Vulnerabilidad</th>
                  <th className="py-3 px-4">Severidad</th>
                  <th className="py-3 px-4">Ref. CVE / CWE</th>
                  <th className="py-3 px-4">Activo Asociado</th>
                  <th className="py-3 px-4 text-center">Estado</th>
                  <th className="py-3 px-4 text-center">Riesgos</th>
                  <th className="py-3 px-4 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-sans">
                {loadingVulns ? (
                  <tr>
                    <td colSpan={8} className="py-8 text-center text-slate-500">Cargando vulnerabilidades...</td>
                  </tr>
                ) : vulns.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="py-8 text-center text-slate-500">No se encontraron vulnerabilidades.</td>
                  </tr>
                ) : (
                  vulns.map((v) => (
                    <tr key={v.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-4 font-mono font-bold text-amber-400">{v.code}</td>
                      <td className="py-3 px-4 font-semibold text-white max-w-xs truncate" title={v.name}>
                        {v.name}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          v.severity_level === 'Crítica' ? 'bg-red-500/20 text-red-400 border border-red-500/30' :
                          v.severity_level === 'Alta' ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30' :
                          v.severity_level === 'Media' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                          'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                        }`}>
                          {v.severity_level}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-mono text-[11px] text-slate-400">
                        {v.cve_cwe_reference || '--'}
                      </td>
                      <td className="py-3 px-4 text-slate-400 truncate max-w-[140px]">
                        {v.asset?.name || 'General / Global'}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          v.is_active ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                        }`}>
                          {v.is_active ? 'Activo' : 'Inactivo'}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-center font-mono font-bold text-slate-300">
                        {v.risks_count ?? 0}
                      </td>
                      <td className="py-3 px-4 text-right space-x-1.5 whitespace-nowrap">
                        <button
                          onClick={() => handleOpenDetail('vuln', v.id)}
                          title="Ver detalle"
                          className="p-1 text-slate-400 hover:text-amber-400 hover:bg-slate-800 rounded transition-colors"
                        >
                          <Eye className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleOpenEditVuln(v)}
                          title="Editar vulnerabilidad"
                          className="p-1 text-slate-400 hover:text-sky-400 hover:bg-slate-800 rounded transition-colors"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => toggleVulnMutation.mutate(v.id)}
                          title={v.is_active ? "Desactivar" : "Activar"}
                          className={`p-1 rounded transition-colors ${
                            v.is_active ? 'text-slate-400 hover:text-rose-400 hover:bg-slate-800' : 'text-slate-400 hover:text-emerald-400 hover:bg-slate-800'
                          }`}
                        >
                          <Power className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}

        {/* Tab 3: Controls */}
        {activeTab === 'controls' && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider text-[10px] font-bold border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Código</th>
                  <th className="py-3 px-4">Nombre del Control</th>
                  <th className="py-3 px-4">Tipo</th>
                  <th className="py-3 px-4">Origen / Estándar</th>
                  <th className="py-3 px-4">Responsable</th>
                  <th className="py-3 px-4 text-center">Estado</th>
                  <th className="py-3 px-4 text-center">Tratamientos</th>
                  <th className="py-3 px-4 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-sans">
                {loadingControls ? (
                  <tr>
                    <td colSpan={8} className="py-8 text-center text-slate-500">Cargando controles...</td>
                  </tr>
                ) : controls.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="py-8 text-center text-slate-500">No se encontraron controles registrados.</td>
                  </tr>
                ) : (
                  controls.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-4 font-mono font-bold text-emerald-400">{c.code}</td>
                      <td className="py-3 px-4 font-semibold text-white max-w-xs truncate" title={c.name}>
                        {c.name}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          c.control_type === 'Preventivo' ? 'bg-sky-500/20 text-sky-400 border border-sky-500/30' :
                          c.control_type === 'Detectivo' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                          'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                        }`}>
                          {c.control_type}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        {c.is_custom ? (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-purple-500/20 text-purple-400 border border-purple-500/30">
                            Personalizado
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300 border border-slate-700">
                            {c.iso_standard || 'ISO/IEC 27001'}
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-slate-400 truncate max-w-[130px]">{c.responsible || 'Seguridad'}</td>
                      <td className="py-3 px-4 text-center">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          c.is_active ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                        }`}>
                          {c.is_active ? 'Activo' : 'Inactivo'}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-center font-mono font-bold text-slate-300">
                        {c.treatments_count ?? 0}
                      </td>
                      <td className="py-3 px-4 text-right space-x-1.5 whitespace-nowrap">
                        <button
                          onClick={() => handleOpenDetail('control', c.id)}
                          title="Ver detalle y tratamientos"
                          className="p-1 text-slate-400 hover:text-emerald-400 hover:bg-slate-800 rounded transition-colors"
                        >
                          <Eye className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleOpenEditControl(c)}
                          title="Editar control"
                          className="p-1 text-slate-400 hover:text-sky-400 hover:bg-slate-800 rounded transition-colors"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => toggleControlMutation.mutate(c.id)}
                          title={c.is_active ? "Desactivar control" : "Activar control"}
                          className={`p-1 rounded transition-colors ${
                            c.is_active ? 'text-slate-400 hover:text-rose-400 hover:bg-slate-800' : 'text-slate-400 hover:text-emerald-400 hover:bg-slate-800'
                          }`}
                        >
                          <Power className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* MODAL 1: Threat Form */}
      <Modal
        isOpen={isThreatModalOpen}
        onClose={() => setIsThreatModalOpen(false)}
        title={editingThreat ? `Editar Amenaza: ${editingThreat.code}` : 'Registrar Nueva Amenaza en el Catálogo'}
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            threatMutation.mutate();
          }}
          className="space-y-4"
        >
          {formError && (
            <div className="p-3 bg-rose-950/40 border border-rose-500/30 rounded-lg text-rose-400 text-xs">
              {formError}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Código Único *</label>
              <input
                type="text"
                required
                value={threatForm.code}
                onChange={(e) => setThreatForm({ ...threatForm, code: e.target.value })}
                placeholder="Ej. AMN-010"
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-sky-400 font-mono font-bold focus:outline-none focus:border-sky-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Tipo de Origen *</label>
              <select
                value={threatForm.source_type}
                onChange={(e) => setThreatForm({ ...threatForm, source_type: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
              >
                <option value="Humana / Externa">Humana / Externa (Cibercriminales, APTs)</option>
                <option value="Humana / Interna">Humana / Interna (Empleados, Contratistas)</option>
                <option value="Tecnológica">Tecnológica (Fallas de hardware, software)</option>
                <option value="Natural">Natural (Inundaciones, sismos)</option>
                <option value="Ambiental">Ambiental (Corte eléctrico, refrigeración)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Nombre de la Amenaza *</label>
            <input
              type="text"
              required
              value={threatForm.name}
              onChange={(e) => setThreatForm({ ...threatForm, name: e.target.value })}
              placeholder="Ej. Ataque de Ransomware con Doble Extorsión"
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-sky-500"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Categoría</label>
              <select
                value={threatForm.category_id}
                onChange={(e) => setThreatForm({ ...threatForm, category_id: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
              >
                <option value="">-- Sin categoría asignada --</option>
                {threatCategories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Fuente de Identificación</label>
              <input
                type="text"
                value={threatForm.identification_source}
                onChange={(e) => setThreatForm({ ...threatForm, identification_source: e.target.value })}
                placeholder="Ej. MITRE ATT&CK T1486 / CISA"
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Descripción Técnica</label>
            <textarea
              rows={3}
              value={threatForm.description}
              onChange={(e) => setThreatForm({ ...threatForm, description: e.target.value })}
              placeholder="Describa el vector de ataque y comportamiento habitual de la amenaza..."
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
            />
          </div>

          <div className="flex items-center space-x-2 pt-1">
            <input
              type="checkbox"
              id="threat_active"
              checked={threatForm.is_active}
              onChange={(e) => setThreatForm({ ...threatForm, is_active: e.target.checked })}
              className="rounded bg-slate-950 border-slate-800 text-sky-500 focus:ring-0"
            />
            <label htmlFor="threat_active" className="text-xs text-slate-300">
              Amenaza activa (disponible para asociar en nuevos riesgos)
            </label>
          </div>

          <div className="flex justify-end space-x-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              onClick={() => setIsThreatModalOpen(false)}
              className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-semibold"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={threatMutation.isPending}
              className="px-4 py-2 bg-sky-600 hover:bg-sky-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-sky-600/20"
            >
              {threatMutation.isPending ? 'Guardando en BD...' : editingThreat ? 'Guardar Cambios' : 'Registrar Amenaza'}
            </button>
          </div>
        </form>
      </Modal>

      {/* MODAL 2: Vulnerability Form */}
      <Modal
        isOpen={isVulnModalOpen}
        onClose={() => setIsVulnModalOpen(false)}
        title={editingVuln ? `Editar Vulnerabilidad: ${editingVuln.code}` : 'Registrar Nueva Vulnerabilidad'}
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            vulnMutation.mutate();
          }}
          className="space-y-4"
        >
          {formError && (
            <div className="p-3 bg-rose-950/40 border border-rose-500/30 rounded-lg text-rose-400 text-xs">
              {formError}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Código Único *</label>
              <input
                type="text"
                required
                value={vulnForm.code}
                onChange={(e) => setVulnForm({ ...vulnForm, code: e.target.value })}
                placeholder="Ej. VULN-050"
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-amber-400 font-mono font-bold focus:outline-none focus:border-amber-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Severidad Intrínseca *</label>
              <select
                value={vulnForm.severity_level}
                onChange={(e) => setVulnForm({ ...vulnForm, severity_level: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
              >
                <option value="Baja">Baja</option>
                <option value="Media">Media</option>
                <option value="Alta">Alta</option>
                <option value="Crítica">Crítica</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Nombre Descriptivo *</label>
            <input
              type="text"
              required
              value={vulnForm.name}
              onChange={(e) => setVulnForm({ ...vulnForm, name: e.target.value })}
              placeholder="Ej. Inyección SQL ciega en endpoint de consulta"
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-amber-500"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Referencia CVE / CWE (Opcional)</label>
              <input
                type="text"
                value={vulnForm.cve_cwe_reference}
                onChange={(e) => setVulnForm({ ...vulnForm, cve_cwe_reference: e.target.value })}
                placeholder="Ej. CVE-2026-12345 o CWE-89"
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 font-mono focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Activo Específico (Opcional)</label>
              <select
                value={vulnForm.asset_id}
                onChange={(e) => setVulnForm({ ...vulnForm, asset_id: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
              >
                <option value="">-- Aplica a nivel general --</option>
                {assets.map((a) => (
                  <option key={a.id} value={a.id}>{a.code} - {a.name}</option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Descripción y Condiciones de Explotación</label>
            <textarea
              rows={3}
              value={vulnForm.description}
              onChange={(e) => setVulnForm({ ...vulnForm, description: e.target.value })}
              placeholder="Detalles sobre vectores de entrada, configuraciones débiles o falta de parches..."
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
            />
          </div>

          <div className="flex items-center space-x-2 pt-1">
            <input
              type="checkbox"
              id="vuln_active"
              checked={vulnForm.is_active}
              onChange={(e) => setVulnForm({ ...vulnForm, is_active: e.target.checked })}
              className="rounded bg-slate-950 border-slate-800 text-amber-500 focus:ring-0"
            />
            <label htmlFor="vuln_active" className="text-xs text-slate-300">
              Vulnerabilidad activa (habilitada para asociar en riesgos)
            </label>
          </div>

          <div className="flex justify-end space-x-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              onClick={() => setIsVulnModalOpen(false)}
              className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-semibold"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={vulnMutation.isPending}
              className="px-4 py-2 bg-amber-600 hover:bg-amber-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-amber-600/20"
            >
              {vulnMutation.isPending ? 'Guardando en BD...' : editingVuln ? 'Guardar Cambios' : 'Registrar Vulnerabilidad'}
            </button>
          </div>
        </form>
      </Modal>

      {/* MODAL 3: Control Form */}
      <Modal
        isOpen={isControlModalOpen}
        onClose={() => setIsControlModalOpen(false)}
        title={editingControl ? `Editar Control: ${editingControl.code}` : 'Registrar Nuevo Control de Seguridad'}
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            controlMutation.mutate();
          }}
          className="space-y-4"
        >
          {formError && (
            <div className="p-3 bg-rose-950/40 border border-rose-500/30 rounded-lg text-rose-400 text-xs">
              {formError}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Identificador / Código *</label>
              <input
                type="text"
                required
                value={controlForm.code}
                onChange={(e) => setControlForm({ ...controlForm, code: e.target.value })}
                placeholder="Ej. A.8.25 o CTRL-EDR-01"
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-emerald-400 font-mono font-bold focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Tipo de Control *</label>
              <select
                value={controlForm.control_type}
                onChange={(e) => setControlForm({ ...controlForm, control_type: e.target.value })}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
              >
                <option value="Preventivo">Preventivo (Evita la ocurrencia)</option>
                <option value="Detectivo">Detectivo (Identifica anomalías en curso)</option>
                <option value="Correctivo">Correctivo (Restaura el estado seguro)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Nombre del Control *</label>
            <input
              type="text"
              required
              value={controlForm.name}
              onChange={(e) => setControlForm({ ...controlForm, name: e.target.value })}
              placeholder="Ej. Aislamiento automático de hosts mediante EDR"
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Estándar / Marco de Referencia</label>
              <input
                type="text"
                value={controlForm.iso_standard}
                onChange={(e) => setControlForm({ ...controlForm, iso_standard: e.target.value })}
                placeholder="Ej. ISO/IEC 27001:2022 Anexo A o NIST SP 800-53"
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Responsable del Control</label>
              <input
                type="text"
                value={controlForm.responsible}
                onChange={(e) => setControlForm({ ...controlForm, responsible: e.target.value })}
                placeholder="Ej. Analista SOC / Administrador de Redes"
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Objetivo del Control</label>
            <textarea
              rows={2}
              value={controlForm.objective}
              onChange={(e) => setControlForm({ ...controlForm, objective: e.target.value })}
              placeholder="Finalidad del control para mitigar la probabilidad o impacto..."
              className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
            />
          </div>

          <div className="flex items-center space-x-6 pt-1">
            <label className="flex items-center space-x-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={controlForm.is_custom}
                onChange={(e) => setControlForm({ ...controlForm, is_custom: e.target.checked })}
                className="rounded bg-slate-950 border-slate-800 text-purple-500 focus:ring-0"
              />
              <span>Control personalizado de la organización</span>
            </label>

            <label className="flex items-center space-x-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={controlForm.is_active}
                onChange={(e) => setControlForm({ ...controlForm, is_active: e.target.checked })}
                className="rounded bg-slate-950 border-slate-800 text-emerald-500 focus:ring-0"
              />
              <span>Control activo</span>
            </label>
          </div>

          <div className="flex justify-end space-x-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              onClick={() => setIsControlModalOpen(false)}
              className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-semibold"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={controlMutation.isPending}
              className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-emerald-600/20"
            >
              {controlMutation.isPending ? 'Guardando en BD...' : editingControl ? 'Guardar Cambios' : 'Registrar Control'}
            </button>
          </div>
        </form>
      </Modal>

      {/* MODAL 4: Detail View */}
      <Modal
        isOpen={isDetailModalOpen}
        onClose={() => setIsDetailModalOpen(false)}
        title={
          detailItem?.type === 'threat' ? `Detalle de Amenaza: ${detailItem?.data.code}` :
          detailItem?.type === 'vuln' ? `Detalle de Vulnerabilidad: ${detailItem?.data.code}` :
          `Detalle de Control: ${detailItem?.data.code}`
        }
      >
        {detailItem && (
          <div className="space-y-4 text-xs text-slate-300">
            <div className="p-4 bg-slate-950 rounded-xl border border-slate-800 space-y-2">
              <div className="flex justify-between items-start">
                <div>
                  <h3 className="font-bold text-sm text-white">{detailItem.data.name}</h3>
                  <p className="text-[11px] text-slate-400 font-mono mt-0.5">{detailItem.data.code}</p>
                </div>
                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                  detailItem.data.is_active ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                }`}>
                  {detailItem.data.is_active ? 'Activo' : 'Inactivo'}
                </span>
              </div>
              <p className="text-slate-300 mt-2 leading-relaxed">{detailItem.data.description || 'Sin descripción adicional.'}</p>
            </div>

            {/* Associated Risks (for Threats & Vulnerabilities) */}
            {detailItem.data.associated_risks && (
              <div className="space-y-2">
                <h4 className="font-bold text-white text-xs flex items-center justify-between">
                  <span>Riesgos Asociados ({detailItem.data.associated_risks.length})</span>
                  <span className="text-[10px] text-slate-500 font-normal">Trazabilidad en tiempo real</span>
                </h4>
                {detailItem.data.associated_risks.length === 0 ? (
                  <p className="p-3 bg-slate-950 rounded-lg text-slate-500 text-center italic">
                    Actualmente ningún escenario de riesgo está vinculado a este elemento.
                  </p>
                ) : (
                  <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
                    {detailItem.data.associated_risks.map((r: any) => (
                      <div key={r.id} className="p-2.5 bg-slate-950 rounded-lg border border-slate-800/80 flex items-center justify-between">
                        <div>
                          <span className="font-mono font-bold text-sky-400 text-[11px] mr-2">{r.code}</span>
                          <span className="text-slate-200">{r.name}</span>
                        </div>
                        <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-medium">{r.status}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Associated Treatments (for Controls) */}
            {detailItem.data.associated_treatments && (
              <div className="space-y-2">
                <h4 className="font-bold text-white text-xs">
                  Planes de Tratamiento Vinculados ({detailItem.data.associated_treatments.length})
                </h4>
                {detailItem.data.associated_treatments.length === 0 ? (
                  <p className="p-3 bg-slate-950 rounded-lg text-slate-500 text-center italic">
                    Este control no está asignado actualmente a ningún plan de tratamiento.
                  </p>
                ) : (
                  <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
                    {detailItem.data.associated_treatments.map((tr: any) => (
                      <div key={tr.id} className="p-2.5 bg-slate-950 rounded-lg border border-slate-800/80 flex items-center justify-between">
                        <div>
                          <span className="text-white font-medium">{tr.title}</span>
                          <p className="text-[10px] text-slate-400 font-mono">Estrategia: {tr.strategy}</p>
                        </div>
                        <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold">{tr.status}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div className="flex justify-end pt-2">
              <button
                type="button"
                onClick={() => setIsDetailModalOpen(false)}
                className="px-4 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-semibold"
              >
                Cerrar
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};
