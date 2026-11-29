import { useEffect, useState } from 'react';
import API_BASE_URL from '../config';

// Monto a partir del cual el envio es gratis. Lo configura el administrador
// (tabla configuracion_envio) y se pide una sola vez por carga de la pagina.
let pedido = null;

export function useEnvioGratis() {
  const [monto, setMonto] = useState(50000);

  useEffect(() => {
    if (!pedido) {
      pedido = fetch(`${API_BASE_URL}/envios/configuracion/`)
        .then((r) => (r.ok ? r.json() : null))
        .then((d) => (d ? Number(d.monto_envio_gratis) : 50000))
        .catch(() => 50000);
    }
    pedido.then(setMonto);
  }, []);

  return monto;
}

export const formatearMonto = (v) => `$${Number(v).toLocaleString('es-AR')}`;
