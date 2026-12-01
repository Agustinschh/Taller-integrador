import API_BASE_URL from '../config';

// Datos de contacto del usuario autenticado (los que cargó al registrarse).
// El email no se puede cambiar porque es el usuario con el que inicia sesión.

const headers = () => ({
  'Content-Type': 'application/json',
  Authorization: `Bearer ${localStorage.getItem('access_token') || ''}`,
});

export const PROVINCIAS = [
  'Buenos Aires', 'Ciudad Autónoma de Buenos Aires', 'Catamarca', 'Chaco', 'Chubut',
  'Córdoba', 'Corrientes', 'Entre Ríos', 'Formosa', 'Jujuy', 'La Pampa', 'La Rioja',
  'Mendoza', 'Misiones', 'Neuquén', 'Río Negro', 'Salta', 'San Juan', 'San Luis',
  'Santa Cruz', 'Santa Fe', 'Santiago del Estero', 'Tierra del Fuego', 'Tucumán',
];

export const perfilService = {
  obtener: async () => {
    const r = await fetch(`${API_BASE_URL}/usuarios/perfil/`, { headers: headers() });
    if (!r.ok) throw new Error('No se pudieron cargar tus datos');
    return r.json();
  },

  // Devuelve { ok, data } o { ok: false, errores } con los errores por campo
  actualizar: async (datos) => {
    const r = await fetch(`${API_BASE_URL}/usuarios/perfil/`, {
      method: 'PATCH', headers: headers(), body: JSON.stringify(datos),
    });
    const data = await r.json().catch(() => ({}));
    return r.ok ? { ok: true, data } : { ok: false, errores: data };
  },
};
