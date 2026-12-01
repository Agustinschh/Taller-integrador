// Dirección de envío a domicilio: se carga en el carrito (donde se cotiza el
// envío con su código postal) y se confirma en el checkout. Se guarda en
// el navegador hasta que el cliente cierra sesión.

export const PROVINCIAS = [
  'Buenos Aires', 'Ciudad Autónoma de Buenos Aires', 'Catamarca', 'Chaco', 'Chubut',
  'Córdoba', 'Corrientes', 'Entre Ríos', 'Formosa', 'Jujuy', 'La Pampa', 'La Rioja',
  'Mendoza', 'Misiones', 'Neuquén', 'Río Negro', 'Salta', 'San Juan', 'San Luis',
  'Santa Cruz', 'Santa Fe', 'Santiago del Estero', 'Tierra del Fuego', 'Tucumán',
];

const CLAVE = 'direccion_envio';
export const DIRECCION_VACIA = { direccion: '', departamento: '', localidad: '', provincia: '', codigo_postal: '' };

export function leerDireccion() {
  try {
    const guardada = JSON.parse(localStorage.getItem(CLAVE) || 'null');
    if (guardada) return { ...DIRECCION_VACIA, ...guardada };
  } catch { /* dato viejo o dañado: se ignora */ }
  return null;
}

export function guardarDireccion(direccion) {
  localStorage.setItem(CLAVE, JSON.stringify(direccion));
  localStorage.setItem('codigo_postal', direccion.codigo_postal.trim());
}

// Devuelve los errores por campo (objeto vacío si la dirección está completa)
export function validarDireccion(d) {
  const errores = {};
  if (!d.direccion?.trim()) errores.direccion = 'Ingresá la calle y el número';
  if (!d.localidad?.trim()) errores.localidad = 'Ingresá la localidad';
  if (!d.provincia) errores.provincia = 'Elegí la provincia';
  const cp = d.codigo_postal?.trim() || '';
  if (!cp) errores.codigo_postal = 'Ingresá el código postal';
  else if (!/^\d{4}$|^[A-Za-z]\d{4}[A-Za-z]{3}$/.test(cp)) errores.codigo_postal = 'Código postal inválido (ej: 3260)';
  return errores;
}

export const textoDireccion = (d) =>
  `${d.direccion}${d.departamento ? `, ${d.departamento}` : ''}, ${d.localidad}, ${d.provincia} (CP ${d.codigo_postal})`;
