import { useEffect, useState } from 'react';
import { Plus, Pencil, Trash2, X } from 'lucide-react';
import { panelService } from '../../../services/adminService';
import { Card, CardContent } from '../ui/card';

const fecha = (v) => (v ? new Date(v).toLocaleDateString('es-AR') : '-');
const aInput = (d) => {
  const f = new Date(d);
  f.setMinutes(f.getMinutes() - f.getTimezoneOffset());
  return f.toISOString().slice(0, 16);
};

const estadoCupon = (c) => {
  if (c.usado) return { label: 'Usado', clase: 'bg-slate-200 text-slate-600' };
  if (!c.vigente) return { label: 'Vencido', clase: 'bg-red-100 text-red-700' };
  return { label: 'Disponible', clase: 'bg-emerald-100 text-emerald-800' };
};

export default function AdminCupones({ notificar }) {
  const [cupones, setCupones] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState(null);
  const [editandoId, setEditandoId] = useState(null);
  const [error, setError] = useState('');

  const cargar = async () => {
    setLoading(true);
    try {
      setCupones(await panelService.listarCupones());
    } catch (e) {
      notificar('error', e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    cargar();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const abrirNuevo = () => {
    setForm({ codigo: '', porcentaje_descuento: 10, fecha_fin: aInput(new Date(Date.now() + 30 * 24 * 3600 * 1000)), usado: false });
    setEditandoId(null);
    setError('');
  };

  const abrirEditar = (c) => {
    setForm({ codigo: c.codigo, porcentaje_descuento: c.porcentaje_descuento, fecha_fin: aInput(c.fecha_fin), usado: c.usado });
    setEditandoId(c.id);
    setError('');
  };

  const guardar = async (e) => {
    e.preventDefault();
    setError('');
    try {
      if (editandoId) await panelService.editarCupon(editandoId, form);
      else await panelService.crearCupon(form);
      notificar('success', editandoId ? 'Cupón actualizado' : 'Cupón creado');
      setForm(null);
      cargar();
    } catch (err) {
      setError(err.message);
    }
  };

  const eliminar = async (c) => {
    if (!window.confirm(`¿Eliminar el cupón ${c.codigo}?`)) return;
    try {
      await panelService.eliminarCupon(c.id);
      notificar('success', 'Cupón eliminado');
      cargar();
    } catch (err) {
      notificar('error', err.message);
    }
  };

  return (
    <div className="space-y-4 text-left">
      <Card className="border-slate-100 shadow-sm">
        <CardContent className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <p className="text-sm text-slate-600">
            Cupones de descuento en porcentaje. Cada cupón se puede usar una sola vez.
          </p>
          <button type="button" onClick={abrirNuevo} className="flex items-center justify-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold text-white bg-pink-600 hover:bg-pink-700">
            <Plus className="h-4 w-4" /> Nuevo cupón
          </button>
        </CardContent>
      </Card>

      {loading ? (
        <p className="text-center text-slate-500 py-10">Cargando cupones...</p>
      ) : cupones.length === 0 ? (
        <p className="text-center text-slate-500 py-10">Todavía no hay cupones.</p>
      ) : (
        <Card className="border-slate-100 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
                <tr>
                  <th className="text-left px-4 py-3">Código</th>
                  <th className="text-left px-4 py-3">Descuento</th>
                  <th className="text-left px-4 py-3">Vence</th>
                  <th className="text-left px-4 py-3">Estado</th>
                  <th className="text-right px-4 py-3">Acciones</th>
                </tr>
              </thead>
              <tbody>
                {cupones.map((c) => {
                  const est = estadoCupon(c);
                  return (
                    <tr key={c.id} className="border-t border-slate-100">
                      <td className="px-4 py-3 font-mono font-semibold text-slate-900">{c.codigo}</td>
                      <td className="px-4 py-3 font-bold text-pink-600">{Number(c.porcentaje_descuento)}%</td>
                      <td className="px-4 py-3 text-slate-600">{fecha(c.fecha_fin)}</td>
                      <td className="px-4 py-3"><span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${est.clase}`}>{est.label}</span></td>
                      <td className="px-4 py-3 text-right whitespace-nowrap">
                        <button type="button" onClick={() => abrirEditar(c)} className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg" aria-label="Editar"><Pencil className="h-4 w-4" /></button>
                        <button type="button" onClick={() => eliminar(c)} className="p-2 text-red-600 hover:bg-red-50 rounded-lg" aria-label="Eliminar"><Trash2 className="h-4 w-4" /></button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {form && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40">
          <form onSubmit={guardar} className="bg-white rounded-2xl w-full max-w-md p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">{editandoId ? 'Editar cupón' : 'Nuevo cupón'}</h2>
              <button type="button" onClick={() => setForm(null)} aria-label="Cerrar"><X className="h-5 w-5" /></button>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Código *</label>
              <input
                required maxLength={30} value={form.codigo}
                onChange={(e) => setForm({ ...form, codigo: e.target.value.toUpperCase() })}
                placeholder="Ej: VERANO15"
                className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm font-mono"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Descuento % *</label>
                <input
                  type="number" min="1" max="100" step="0.01" required value={form.porcentaje_descuento}
                  onChange={(e) => setForm({ ...form, porcentaje_descuento: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Vence *</label>
                <input
                  type="datetime-local" required value={form.fecha_fin}
                  onChange={(e) => setForm({ ...form, fecha_fin: e.target.value })}
                  className="w-full px-2 py-2 border border-slate-200 rounded-lg text-sm"
                />
              </div>
            </div>
            {editandoId && (
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input type="checkbox" checked={form.usado} onChange={(e) => setForm({ ...form, usado: e.target.checked })} />
                Marcar como usado
              </label>
            )}
            {error && <p className="text-sm text-red-600">{error}</p>}
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setForm(null)} className="px-4 py-2 rounded-lg text-sm border border-slate-200">Cancelar</button>
              <button type="submit" className="px-4 py-2 rounded-lg text-sm font-semibold text-white bg-pink-600 hover:bg-pink-700">Guardar</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
