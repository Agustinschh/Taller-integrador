import { useState } from 'react';
import { FileText, Mail } from 'lucide-react';
import { comprobanteService, ESTADOS_CON_COMPROBANTE } from '../../services/comprobanteService';

// Botones "Ver comprobante" y "Enviar por email" de una compra pagada.
// Los usan el cliente (detalle de la compra) y el administrador (panel).
export default function BotonesComprobante({ ordenId, estado, claro = false }) {
  const [enviando, setEnviando] = useState(false);
  const [mensaje, setMensaje] = useState(null);

  if (!ESTADOS_CON_COMPROBANTE.includes(estado)) return null;

  const mostrar = (tipo, texto) => {
    setMensaje({ tipo, texto });
    setTimeout(() => setMensaje(null), 4000);
  };

  const ver = async () => {
    try {
      await comprobanteService.ver(ordenId);
    } catch (e) {
      mostrar('error', e.message);
    }
  };

  const enviar = async () => {
    setEnviando(true);
    try {
      mostrar('ok', await comprobanteService.enviar(ordenId));
    } catch (e) {
      mostrar('error', e.message);
    } finally {
      setEnviando(false);
    }
  };

  // claro = botones sobre fondo oscuro (encabezado del detalle de la compra)
  const colorMensaje = mensaje?.tipo === 'error'
    ? (claro ? 'text-red-200' : 'text-red-600')
    : (claro ? 'text-emerald-200' : 'text-emerald-700');

  const estilo = claro
    ? 'bg-white text-[#283655] hover:bg-[#D0E1F9]'
    : 'bg-[#283655] text-white hover:bg-[#1e2940]';

  return (
    <div className="flex flex-col gap-1">
      <div className="flex flex-wrap gap-2">
        <button type="button" onClick={ver} className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold ${estilo}`}>
          <FileText className="h-4 w-4" /> Ver comprobante
        </button>
        <button type="button" onClick={enviar} disabled={enviando} className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold disabled:opacity-50 ${estilo}`}>
          <Mail className="h-4 w-4" /> {enviando ? 'Enviando...' : 'Enviar por email'}
        </button>
      </div>
      {mensaje && (
        <p className={`text-xs ${colorMensaje}`}>
          {mensaje.texto}
        </p>
      )}
    </div>
  );
}
