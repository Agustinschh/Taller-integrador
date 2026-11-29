import { useEffect, useMemo, useState } from 'react';
import { Plus, Pencil, Trash2, Truck, X } from 'lucide-react';
import { panelService } from '../../../services/adminService';
import { Card, CardContent } from '../ui/card';

const precio = (v) => new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS', minimumFractionDigits: 0 }).format(v || 0);
const fecha = (v) => (v ? new Date(v).toLocaleDateString('es-AR') : '-');

// Formato que usa <input type="datetime-local">
const aInput = (d) => {
  const f = new Date(d);
  f.setMinutes(f.getMinutes() - f.getTimezoneOffset());
  return f.toISOString().slice(0, 16);
};

const vacia = () => ({
  producto: '',
  descripcion: '',
  porcentaje_descuento: 10,
  fecha_inicio: aInput(new Date()),
  fecha_fin: aInput(new Date(Date.now() + 30 * 24 * 3600 * 1000)),
  activo: true,
});

function EnvioGratis({ notificar }) {
  const [monto, setMonto] = useState('');
  const [guardando, setGuardando] = useState(false);

  useEffect(() => {
    panelService.obtenerConfiguracionEnvio()
      .then((d) => setMonto(d.monto_envio_gratis))
      .catch(() => {});
  }, []);

  const guardar = async (e) => {
    e.preventDefault();
    setGuardando(true);
    try {
      const d = await panelService.guardarConfiguracionEnvio(monto);
      setMonto(d.monto_envio_gratis);
      notificar('success', `Envío gratis desde ${precio(d.monto_envio_gratis)}`);
    } catch (err) {
      notificar('error', err.message);
    } finally {
      setGuardando(false);
    }
  };

  return (
    <Card className="border-slate-100 shadow-sm">
      <CardContent className="p-4">
        <form onSubmit={guardar} className="flex flex-col sm:flex-row sm:items-center gap-3">
          <div className="flex items-center gap-2 text-slate-800 font-semibold">
            <Truck className="h-5 w-5 text-emerald-600" /> Envío gratis en compras desde
          </div>
          <div className="flex items-center gap-2">
            <span className="text-slate-500">$</span>
            <input
              type="number" min="0" step="1" required value={monto}
              onChange={(e) => setMonto(e.target.value)}
              className="w-36 px-3 py-2 border border-slate-200 rounded-lg text-sm"
            />
            <button type="submit" disabled={guardando} className="px-4 py-2 rounded-lg text-sm font-semibold text-white bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50">
              Guardar
            </button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

export default function AdminPromociones({ notificar }) {
  const [promos, setPromos] = useState([]);
  const [productos, setProductos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtro, setFiltro] = useState('vigentes');
  const [form, setForm] = useState(null); // null = cerrado
  const [editandoId, setEditandoId] = useState(null);
  const [buscarProd, setBuscarProd] = useState('');
  const [error, setError] = useState('');

  const cargar = async () => {
    setLoading(true);
    try {
      setPromos(await panelService.listarPromociones());
    } catch (e) {
      notificar('error', e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    cargar();
    panelService.listarProductos().then(setProductos).catch(() => setProductos([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const visibles = promos.filter((p) =>
    filtro === 'todas' ? true : filtro === 'vigentes' ? p.vigente : !p.vigente
  );

  const productosFiltrados = useMemo(() => {
    const q = buscarProd.toLowerCase();
    return productos
      .filter((p) => !q || p.nombre.toLowerCase().includes(q) || String(p.id) === form?.producto?.toString())
      .sort((a, b) => a.nombre.localeCompare(b.nombre))
      .slice(0, 100);
  }, [productos, buscarProd, form?.producto]);

  const abrirNueva = () => { setForm(vacia()); setEditandoId(null); setError(''); setBuscarProd(''); };
  const abrirEditar = (p) => {
    setForm({
      producto: p.producto, descripcion: p.descripcion, porcentaje_descuento: p.porcentaje_descuento,
      fecha_inicio: aInput(p.fecha_inicio), fecha_fin: aInput(p.fecha_fin), activo: p.activo,
    });
    setEditandoId(p.id);
    setError('');
    setBuscarProd('');
  };

  const guardar = async (e) => {
    e.preventDefault();
    setError('');
    const datos = { ...form, producto: Number(form.producto), porcentaje_descuento: Number(form.porcentaje_descuento) };
    try {
      if (editandoId) await panelService.editarPromocion(editandoId, datos);
      else await panelService.crearPromocion(datos);
      notificar('success', editandoId ? 'Promoción actualizada' : 'Promoción creada');
      setForm(null);
      cargar();
    } catch (err) {
      setError(err.message);
    }
  };

  const eliminar = async (p) => {
    if (!window.confirm(`¿Eliminar la promoción de ${p.producto_nombre}?`)) return;
    try {
      await panelService.eliminarPromocion(p.id);
      notificar('success', 'Promoción eliminada');
      cargar();
    } catch (err) {
      notificar('error', err.message);
    }
  };

  const alternarActivo = async (p) => {
    try {
      await panelService.editarPromocion(p.id, { activo: !p.activo });
      cargar();
    } catch (err) {
      notificar('error', err.message);
    }
  };

  return (
    <div className="space-y-4 text-left">
      <EnvioGratis notificar={notificar} />

      <Card className="border-slate-100 shadow-sm">
        <CardContent className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex gap-2">
            {[['vigentes', 'Vigentes'], ['vencidas', 'Vencidas o pausadas'], ['todas', 'Todas']].map(([k, label]) => (
              <button
                key={k}
                type="button"
                onClick={() => setFiltro(k)}
                className={`px-3 py-1.5 rounded-lg text-sm font-medium ${filtro === k ? 'bg-[#283655] text-white' : 'bg-slate-100 text-slate-700'}`}
              >
                {label}
              </button>
            ))}
          </div>
          <button type="button" onClick={abrirNueva} className="flex items-center justify-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold text-white bg-orange-600 hover:bg-orange-700">
            <Plus className="h-4 w-4" /> Nueva promoción
          </button>
        </CardContent>
      </Card>

      {loading ? (
        <p className="text-center text-slate-500 py-10">Cargando promociones...</p>
      ) : visibles.length === 0 ? (
        <p className="text-center text-slate-500 py-10">No hay promociones en esta vista.</p>
      ) : (
        <Card className="border-slate-100 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
                <tr>
                  <th className="text-left px-4 py-3">Producto</th>
                  <th className="text-left px-4 py-3">Descuento</th>
                  <th className="text-left px-4 py-3">Período</th>
                  <th className="text-left px-4 py-3">Estado</th>
                  <th className="text-right px-4 py-3">Acciones</th>
                </tr>
              </thead>
              <tbody>
                {visibles.map((p) => (
                  <tr key={p.id} className="border-t border-slate-100">
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-900">{p.producto_nombre}</p>
                      <p className="text-xs text-slate-500">{p.descripcion}</p>
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-bold text-orange-600">{p.porcentaje_descuento}%</p>
                      <p className="text-xs text-slate-500">{precio(p.producto_precio)} → {precio(p.precio_con_descuento)}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{fecha(p.fecha_inicio)} al {fecha(p.fecha_fin)}</td>
                    <td className="px-4 py-3">
                      <button type="button" onClick={() => alternarActivo(p)} title="Pausar o reactivar">
                        <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${p.vigente ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-600'}`}>
                          {p.vigente ? 'Vigente' : p.activo ? 'Fuera de período' : 'Pausada'}
                        </span>
                      </button>
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <button type="button" onClick={() => abrirEditar(p)} className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg" aria-label="Editar"><Pencil className="h-4 w-4" /></button>
                      <button type="button" onClick={() => eliminar(p)} className="p-2 text-red-600 hover:bg-red-50 rounded-lg" aria-label="Eliminar"><Trash2 className="h-4 w-4" /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {form && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40">
          <form onSubmit={guardar} className="bg-white rounded-2xl w-full max-w-lg p-6 space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">{editandoId ? 'Editar promoción' : 'Nueva promoción'}</h2>
              <button type="button" onClick={() => setForm(null)} aria-label="Cerrar"><X className="h-5 w-5" /></button>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Producto *</label>
              <input
                value={buscarProd}
                onChange={(e) => setBuscarProd(e.target.value)}
                placeholder="Buscar producto por nombre..."
                className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm mb-2"
              />
              <select
                required size={5} value={form.producto}
                onChange={(e) => setForm({ ...form, producto: e.target.value })}
                className="w-full border border-slate-200 rounded-lg text-sm"
              >
                {productosFiltrados.map((p) => (
                  <option key={p.id} value={p.id}>{p.nombre} - {precio(p.precio)}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Descripción *</label>
              <input
                required maxLength={200} value={form.descripcion}
                onChange={(e) => setForm({ ...form, descripcion: e.target.value })}
                placeholder="Ej: Black Friday"
                className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Descuento %*</label>
                <input
                  type="number" min="1" max="100" required value={form.porcentaje_descuento}
                  onChange={(e) => setForm({ ...form, porcentaje_descuento: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Desde *</label>
                <input
                  type="datetime-local" required value={form.fecha_inicio}
                  onChange={(e) => setForm({ ...form, fecha_inicio: e.target.value })}
                  className="w-full px-2 py-2 border border-slate-200 rounded-lg text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Hasta *</label>
                <input
                  type="datetime-local" required value={form.fecha_fin}
                  onChange={(e) => setForm({ ...form, fecha_fin: e.target.value })}
                  className="w-full px-2 py-2 border border-slate-200 rounded-lg text-sm"
                />
              </div>
            </div>

            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input type="checkbox" checked={form.activo} onChange={(e) => setForm({ ...form, activo: e.target.checked })} />
              Activa
            </label>

            {error && <p className="text-sm text-red-600">{error}</p>}

            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setForm(null)} className="px-4 py-2 rounded-lg text-sm border border-slate-200">Cancelar</button>
              <button type="submit" className="px-4 py-2 rounded-lg text-sm font-semibold text-white bg-orange-600 hover:bg-orange-700">Guardar</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
