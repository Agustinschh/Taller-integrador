import { useEffect, useState } from 'react';
import { Search, ChevronDown, ChevronUp } from 'lucide-react';
import { panelService } from '../../../services/adminService';
import { Card, CardContent } from '../ui/card';
import BotonesComprobante from '../BotonesComprobante';

export const ESTADOS_COMPRA = {
  pendiente: { label: 'Pendiente de pago', clase: 'bg-amber-100 text-amber-800' },
  pagado: { label: 'Pagado', clase: 'bg-emerald-100 text-emerald-800' },
  procesando: { label: 'Procesando', clase: 'bg-blue-100 text-blue-800' },
  enviado: { label: 'Enviado', clase: 'bg-purple-100 text-purple-800' },
  entregado: { label: 'Entregado', clase: 'bg-teal-100 text-teal-800' },
  cancelado: { label: 'Cancelado', clase: 'bg-red-100 text-red-700' },
};

// Acciones posibles segun el estado actual de la compra
const SIGUIENTES = {
  pendiente: [{ estado: 'cancelado', label: 'Cancelar compra', peligro: true }],
  pagado: [{ estado: 'procesando', label: 'Marcar procesando' }, { estado: 'enviado', label: 'Marcar enviado' }],
  procesando: [{ estado: 'enviado', label: 'Marcar enviado' }],
  enviado: [{ estado: 'entregado', label: 'Marcar entregado' }],
  entregado: [],
  cancelado: [],
};

const precio = (v) => new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS', minimumFractionDigits: 0 }).format(v || 0);

export default function AdminCompras({ notificar }) {
  const [compras, setCompras] = useState([]);
  const [loading, setLoading] = useState(true);
  const [estado, setEstado] = useState('');
  const [buscar, setBuscar] = useState('');
  const [abierta, setAbierta] = useState(null);
  const [procesando, setProcesando] = useState(null);

  const cargar = async () => {
    setLoading(true);
    try {
      setCompras(await panelService.listarCompras(estado, buscar));
    } catch (e) {
      notificar('error', e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    cargar();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [estado]);

  const cambiarEstado = async (compra, nuevo) => {
    if (nuevo === 'cancelado' && !window.confirm(`¿Cancelar la compra #${compra.id}? Se repone el stock.`)) return;
    setProcesando(compra.id);
    try {
      const actualizada = await panelService.cambiarEstadoCompra(compra.id, nuevo);
      setCompras((prev) => prev.map((c) => (c.id === compra.id ? actualizada : c)));
      notificar('success', `Compra #${compra.id}: ${ESTADOS_COMPRA[nuevo].label}`);
    } catch (e) {
      notificar('error', e.message);
    } finally {
      setProcesando(null);
    }
  };

  return (
    <div className="space-y-4 text-left">
      <Card className="border-slate-100 shadow-sm">
        <CardContent className="p-4 flex flex-col md:flex-row gap-3">
          <form
            className="relative flex-1"
            onSubmit={(e) => { e.preventDefault(); cargar(); }}
          >
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <input
              value={buscar}
              onChange={(e) => setBuscar(e.target.value)}
              placeholder="Buscar por número de compra, nombre o email del cliente y presionar Enter"
              className="w-full pl-9 pr-3 py-2.5 border border-slate-200 rounded-xl text-sm"
            />
          </form>
          <select
            value={estado}
            onChange={(e) => setEstado(e.target.value)}
            className="px-3 py-2.5 border border-slate-200 rounded-xl text-sm bg-white"
          >
            <option value="">Todos los estados</option>
            {Object.entries(ESTADOS_COMPRA).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
          </select>
        </CardContent>
      </Card>

      {loading ? (
        <p className="text-center text-slate-500 py-10">Cargando compras...</p>
      ) : compras.length === 0 ? (
        <p className="text-center text-slate-500 py-10">No hay compras para mostrar.</p>
      ) : (
        <div className="space-y-3">
          {compras.map((c) => (
            <Card key={c.id} className="border-slate-100 shadow-sm">
              <CardContent className="p-4">
                <div className="flex flex-col lg:flex-row lg:items-center gap-3 justify-between">
                  <div className="flex items-start gap-4">
                    <div>
                      <p className="font-bold text-slate-900">Compra #{c.id}</p>
                      <p className="text-xs text-slate-500">{c.fecha_formateada}</p>
                    </div>
                    <div>
                      <p className="text-sm font-medium text-slate-800">{c.nombre_completo}</p>
                      <p className="text-xs text-slate-500">{c.email_contacto}</p>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="font-bold text-slate-900">{precio(c.total)}</span>
                    <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${ESTADOS_COMPRA[c.estado]?.clase}`}>
                      {ESTADOS_COMPRA[c.estado]?.label}
                    </span>
                    {SIGUIENTES[c.estado]?.map((s) => (
                      <button
                        key={s.estado}
                        type="button"
                        disabled={procesando === c.id}
                        onClick={() => cambiarEstado(c, s.estado)}
                        className={`px-3 py-1.5 rounded-lg text-xs font-semibold text-white disabled:opacity-50 ${s.peligro ? 'bg-red-600 hover:bg-red-700' : 'bg-[#283655] hover:bg-[#1e2940]'}`}
                      >
                        {s.label}
                      </button>
                    ))}
                    <button
                      type="button"
                      onClick={() => setAbierta(abierta === c.id ? null : c.id)}
                      className="flex items-center gap-1 text-xs text-slate-600 hover:text-slate-900"
                    >
                      Detalle {abierta === c.id ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                    </button>
                  </div>
                </div>

                {abierta === c.id && (
                  <div className="mt-4 pt-4 border-t border-slate-100 grid md:grid-cols-2 gap-4 text-sm">
                    <div>
                      <p className="font-semibold text-slate-700 mb-2">Productos</p>
                      {c.productos.map((p) => (
                        <p key={p.id} className="text-slate-600">{p.cantidad} x {p.nombre_producto} - {precio(p.subtotal)}</p>
                      ))}
                    </div>
                    <div className="space-y-1 text-slate-600">
                      <p><span className="font-semibold text-slate-700">Entrega:</span> {c.metodo_entrega_display}</p>
                      <p><span className="font-semibold text-slate-700">Dirección:</span> {c.direccion_envio}</p>
                      <p><span className="font-semibold text-slate-700">Estado del envío:</span> {c.estado_envio || '-'}</p>
                      <p><span className="font-semibold text-slate-700">Pago (Mercado Pago):</span> {c.estado_pago || '-'}</p>
                      <p>Subtotal {precio(c.subtotal)} · Descuento {precio(c.descuento)} · Envío {precio(c.costo_envio)}</p>
                      <div className="pt-2">
                        <BotonesComprobante ordenId={c.id} estado={c.estado} />
                      </div>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
