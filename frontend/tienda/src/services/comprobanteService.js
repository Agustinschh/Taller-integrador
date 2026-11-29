import API_BASE_URL from '../config';

// Comprobante de compra (no es una factura): se puede ver, guardar como PDF
// o imprimir, y enviar por email al cliente.

const headers = () => {
  const token = localStorage.getItem('access_token');
  return token ? { Authorization: `Bearer ${token}` } : {};
};

const BARRA = `
  <style>
    .barra-comprobante { position: sticky; top: 0; display: flex; gap: 8px; justify-content: center;
      padding: 12px; background: #283655; font-family: Arial, sans-serif; }
    .barra-comprobante button { padding: 8px 16px; border: 0; border-radius: 6px; cursor: pointer;
      font-weight: bold; background: #ffffff; color: #283655; }
    @media print { .barra-comprobante { display: none; } }
  </style>
  <div class="barra-comprobante">
    <button onclick="window.print()">Descargar PDF / Imprimir</button>
    <button onclick="window.close()">Cerrar</button>
  </div>`;

export const comprobanteService = {
  // Abre el comprobante en una ventana nueva. "Descargar PDF" usa la opción
  // "Guardar como PDF" del cuadro de impresión del navegador.
  ver: async (ordenId) => {
    // La ventana se abre antes del pedido para que el navegador no la bloquee
    const ventana = window.open('', '_blank');
    const response = await fetch(`${API_BASE_URL}/ordenes/ordenes/${ordenId}/comprobante/`, { headers: headers() });
    if (!response.ok) {
      ventana?.close();
      const data = await response.json().catch(() => ({}));
      throw new Error(data.error || 'No se pudo abrir el comprobante');
    }
    const html = await response.text();
    if (!ventana) throw new Error('Permití las ventanas emergentes para ver el comprobante');
    ventana.document.open();
    ventana.document.write(html.replace(/<body([^>]*)>/, `<body$1>${BARRA}`));
    ventana.document.title = `Comprobante de compra #${ordenId}`;
    ventana.document.close();
  },

  // Envía el comprobante al email del cliente. Devuelve el mensaje del backend.
  enviar: async (ordenId) => {
    const response = await fetch(`${API_BASE_URL}/ordenes/ordenes/${ordenId}/enviar_comprobante/`, {
      method: 'POST',
      headers: { ...headers(), 'Content-Type': 'application/json' },
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || 'No se pudo enviar el comprobante');
    return data.message;
  },
};

export const ESTADOS_CON_COMPROBANTE = ['pagado', 'procesando', 'enviado', 'entregado'];
