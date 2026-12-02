import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { ShieldAlert, ArrowLeft, Save, Sparkles, Brain } from 'lucide-react';
import api from '../api/client';
import { Asset, Threat, Vulnerability, ExistingControl } from '../types';
import { SequentialNav } from '../components/common/SequentialNav';

export const RiskNew: React.FC = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [createdRiskId, setCreatedRiskId] = useState<string | null>(null);

  const [form, setForm] = useState({
    code: `RSK-${Math.floor(100 + Math.random() * 900)}`,
    name: '',
    description: '',
    asset_id: '',
    threat_id: '',
    vulnerability_id: '',
    scenario: '',
    consequences: '',
    existing_controls: '',
    department: 'Tecnología',
  });

  const { data: assets = [] } = useQuery<Asset[]>({
    queryKey: ['assets-select'],
    queryFn: async () => (await api.get('/assets')).data,
  });

  const { data: threats = [] } = useQuery<Threat[]>({
    queryKey: ['threats-select-active'],
    queryFn: async () => (await api.get('/catalogs/threats', { params: { is_active: true } })).data,
  });

  const { data: vulns = [] } = useQuery<Vulnerability[]>({
    queryKey: ['vulns-select-active'],
    queryFn: async () => (await api.get('/catalogs/vulnerabilities', { params: { is_active: true } })).data,
  });

  const { data: controls = [] } = useQuery<ExistingControl[]>({
    queryKey: ['controls-select-active'],
    queryFn: async () => (await api.get('/catalogs/controls', { params: { is_active: true } })).data,
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.asset_id || !form.threat_id || !form.vulnerability_id) {
      setError('Por favor seleccione un activo, una amenaza y una vulnerabilidad asociada.');
      return;
    }

    setLoading(true);
    setError('');
    try {
      const resp = await api.post('/risks', form);
      setCreatedRiskId(resp.data.id);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Error al registrar el escenario de riesgo.');
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <SequentialNav currentPathOverride="/risks" extraBreadcrumb="Registrar Nuevo Riesgo" />

      {/* Success smart contextual prompt */}
      {createdRiskId && (
        <div className="p-6 bg-slate-900 border border-emerald-500/50 rounded-2xl shadow-2xl space-y-4 animate-in fade-in">
          <div className="flex items-center space-x-3 text-emerald-400">
            <Sparkles className="w-6 h-6" />
            <h3 className="text-base font-bold text-white">¡Escenario de Riesgo Registrado Exitosamente!</h3>
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">
            El riesgo ha sido persistido en la base de datos con estado <b>Pendiente de Evaluación</b>.
            De acuerdo con el ciclo ISO 27005 / NIST RMF, el siguiente paso recomendado es ejecutar la evaluación
            asistida mediante Inteligencia Artificial para estimar probabilidad, impacto y controles recomendados.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <button
              onClick={() => navigate(`/risks/${createdRiskId}`)}
              className="px-5 py-2.5 bg-sky-600 hover:bg-sky-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-sky-600/20 flex items-center space-x-2"
            >
              <Brain className="w-4 h-4" />
              <span>Evaluar con IA Ahora →</span>
            </button>
            <button
              onClick={() => navigate('/ai-assessments')}
              className="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-xs font-semibold"
            >
              Ir a Consola de Evaluación IA
            </button>
            <button
              onClick={() => navigate('/risks')}
              className="px-4 py-2.5 bg-slate-950 hover:bg-slate-900 text-slate-400 rounded-lg text-xs font-semibold border border-slate-800"
            >
              Ver Listado de Riesgos
            </button>
          </div>
        </div>
      )}

      {/* Top Header */}
      {!createdRiskId && (
        <>
          <div className="flex items-center justify-between pb-4 border-b border-slate-800">
            <div className="flex items-center space-x-3">
              <button
                onClick={() => navigate('/risks')}
                className="p-2 bg-slate-900 hover:bg-slate-800 rounded-lg text-slate-400 hover:text-white transition-colors border border-slate-800"
              >
                <ArrowLeft className="w-4 h-4" />
              </button>
              <div>
                <h1 className="text-xl font-bold text-white tracking-tight">Registrar Nuevo Escenario de Riesgo</h1>
                <p className="text-xs text-slate-400">Paso 4 del ciclo: Identificación y caracterización del riesgo</p>
              </div>
            </div>
          </div>

          {error && (
            <div className="p-3 bg-red-950/40 border border-red-500/30 rounded-lg text-red-400 text-xs">
              {error}
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl space-y-5">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-300 mb-1">Código del Riesgo</label>
                <input
                  type="text"
                  required
                  value={form.code}
                  onChange={(e) => setForm({ ...form, code: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-sky-400 font-mono font-bold focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div className="md:col-span-2">
                <label className="block text-xs font-semibold uppercase text-slate-300 mb-1">Nombre Descriptivo</label>
                <input
                  type="text"
                  required
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  placeholder="Ej. Fuga de credenciales en servidor perimetral"
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                />
              </div>
            </div>

            {/* Triple Catalog Selection */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-300 mb-1">Activo Afectado</label>
                <select
                  required
                  value={form.asset_id}
                  onChange={(e) => setForm({ ...form, asset_id: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
                >
                  <option value="">-- Seleccionar Activo --</option>
                  {assets.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.code} - {a.name} ({a.classification})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase text-slate-300 mb-1">Amenaza Asociada (Catálogo)</label>
                <select
                  required
                  value={form.threat_id}
                  onChange={(e) => setForm({ ...form, threat_id: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
                >
                  <option value="">-- Seleccionar Amenaza --</option>
                  {threats.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.code} - {t.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase text-slate-300 mb-1">Vulnerabilidad Asociada (Catálogo)</label>
                <select
                  required
                  value={form.vulnerability_id}
                  onChange={(e) => setForm({ ...form, vulnerability_id: e.target.value })}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
                >
                  <option value="">-- Seleccionar Vulnerabilidad --</option>
                  {vulns.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.code} - {v.name} ({v.severity_level})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Scenario and Consequences */}
            <div className="space-y-4 pt-2">
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-300 mb-1">
                  Escenario de Riesgo (¿Cómo ocurriría el evento?)
                </label>
                <textarea
                  required
                  rows={3}
                  value={form.scenario}
                  onChange={(e) => setForm({ ...form, scenario: e.target.value })}
                  placeholder="Describa el vector de ataque, condiciones previas y cadena de eventos..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase text-slate-300 mb-1">
                  Consecuencias Potenciales (Impacto de Negocio y Operativo)
                </label>
                <textarea
                  required
                  rows={2}
                  value={form.consequences}
                  onChange={(e) => setForm({ ...form, consequences: e.target.value })}
                  placeholder="Afectación a la confidencialidad, integridad, disponibilidad o pérdidas financieras..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <div className="flex justify-between items-center mb-1">
                    <label className="block text-xs font-semibold uppercase text-slate-300">Controles Existentes Vigentes</label>
                    {controls.length > 0 && (
                      <select
                        onChange={(e) => {
                          if (e.target.value) {
                            setForm({
                              ...form,
                              existing_controls: form.existing_controls
                                ? `${form.existing_controls}, ${e.target.value}`
                                : e.target.value,
                            });
                          }
                        }}
                        className="text-[10px] bg-slate-950 text-slate-400 border border-slate-800 rounded px-1.5 py-0.5"
                      >
                        <option value="">+ Añadir desde catálogo...</option>
                        {controls.map((c) => (
                          <option key={c.id} value={`${c.code} (${c.name})`}>
                            {c.code} - {c.name}
                          </option>
                        ))}
                      </select>
                    )}
                  </div>
                  <input
                    type="text"
                    value={form.existing_controls}
                    onChange={(e) => setForm({ ...form, existing_controls: e.target.value })}
                    placeholder="Ej. Antivirus en endpoints, autenticación MFA..."
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-300 mb-1">Área Responsable</label>
                  <select
                    value={form.department}
                    onChange={(e) => setForm({ ...form, department: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-xs text-slate-200 focus:outline-none"
                  >
                    <option value="Tecnología">Tecnología</option>
                    <option value="Operaciones Financieras">Operaciones Financieras</option>
                    <option value="Seguridad de la Información">Seguridad de la Información</option>
                    <option value="Marketing">Marketing</option>
                    <option value="Recursos Humanos">Recursos Humanos</option>
                  </select>
                </div>
              </div>
            </div>

            {/* Buttons */}
            <div className="flex justify-end space-x-3 pt-4 border-t border-slate-800">
              <button
                type="button"
                onClick={() => navigate('/risks')}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-semibold"
              >
                Cancelar
              </button>
              <button
                type="submit"
                disabled={loading}
                className="px-5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-emerald-600/20 flex items-center space-x-2"
              >
                <Save className="w-4 h-4" />
                <span>{loading ? 'Guardando...' : 'Guardar y Continuar a Evaluación'}</span>
              </button>
            </div>
          </form>
        </>
      )}
    </div>
  );
};

