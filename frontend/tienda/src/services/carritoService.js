import API_BASE_URL from '../config';

const API_URL = API_BASE_URL;

// DEBUG: Verificar conectividad con backend
// Función para verificar si el token está expirado
const isTokenExpired = (token) => {
  if (!token) return true;
  
  try {
    const payload = JSON.parse(atob(token.split('.')[1]));
    const currentTime = Date.now() / 1000;
    return payload.exp < currentTime;
  } catch (error) {
    return true;
  }
};

// Función para renovar el token
const refreshAccessToken = async () => {
  const refreshToken = localStorage.getItem('refresh_token');
  if (!refreshToken) {
    throw new Error('No refresh token available');
  }

  try {
    const response = await fetch(`${API_URL}/auth/token/refresh/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        refresh: refreshToken
      })
    });
    
    if (!response.ok) {
      throw new Error('Failed to refresh token');
    }
    
    const data = await response.json();
    const newAccessToken = data.access;
    localStorage.setItem('access_token', newAccessToken);
    return newAccessToken;
  } catch (error) {
    // Si falla el refresh, limpiar tokens
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    throw error;
  }
};

// Función para obtener headers con token si está autenticado
const getHeaders = async (requireAuth = false) => {
  let token = localStorage.getItem('access_token');
  
  // Verificar si el token está expirado y renovarlo si es necesario
  if (token && isTokenExpired(token)) {
    try {
      token = await refreshAccessToken();
    } catch (error) {
      console.log('Token refresh failed, continuing without auth');
      token = null;
    }
  }
  
  const headers = {
    'Content-Type': 'application/json',
  };
  
  // Solo agregar Authorization si hay token válido o si es requerido
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  } else if (requireAuth) {
    throw new Error('Authentication required but no valid token available');
  }
  
  return headers;
};

// Función para obtener configuración de fetch
const getFetchConfig = async (requireAuth = false) => {
  const config = {
    headers: await getHeaders(requireAuth),
  };
  
  return config;
};

// Función para manejar respuestas y errores 401
const handleResponse = async (response, originalRequest, requireAuth = false) => {
  if (response.status === 401 && requireAuth) {
    // Intentar renovar token y reintentar la petición solo si la autenticación es requerida
    try {
      await refreshAccessToken();
      return await originalRequest();
    } catch (error) {
      throw new Error('Authentication failed');
    }
  }
  
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.error || `HTTP Error: ${response.status}`);
  }
  
  return response;
};

// Función para obtener un token válido (renovándolo si es necesario)
const obtenerTokenValido = async () => {
  let token = localStorage.getItem('access_token');
  
  // Verificar si el token está expirado y renovarlo si es necesario
  if (token && isTokenExpired(token)) {
    try {
      token = await refreshAccessToken();
    } catch (error) {
            throw new Error('No se pudo obtener un token válido');
    }
  }
  
  if (!token) {
    throw new Error('No hay token de autenticación');
  }
  
  return token;
};

export const carritoService = {
  // Obtener el carrito: { items, avisos }. Los avisos informan productos que
  // se quitaron o ajustaron porque cambio el stock.
  obtenerCarrito: async () => {
    const makeRequest = async () => {
      const config = await getFetchConfig(true);
      return await fetch(`${API_URL}/carrito/?con_avisos=true`, config);
    };
    
    try {
      const response = await makeRequest();
      const handledResponse = await handleResponse(response, makeRequest, false);
      return await handledResponse.json();
    } catch (error) {
      throw error;
    }
  },

  // Agregar producto al carrito (no requiere autenticación - permite usuarios anónimos)
  agregarProducto: async (productoId, cantidad = 1) => {
    const makeRequest = async () => {
      const config = await getFetchConfig(false); // No requiere auth
      return await fetch(`${API_URL}/carrito/`, {
        method: 'POST',
        ...config,
        body: JSON.stringify({
          producto: productoId,
          cantidad: cantidad
        })
      });
    };

    try {
      const response = await makeRequest();
      const handledResponse = await handleResponse(response, makeRequest, false);
      return await handledResponse.json();
    } catch (error) {
      throw error;
    }
  },

  // Agregar combo al carrito respetando el precio especial del combo
  agregarCombo: async (payload) => {
    const makeRequest = async () => {
      const config = await getFetchConfig(false);
      return await fetch(`${API_URL}/carrito/agregar_combo/`, {
        method: 'POST',
        ...config,
        body: JSON.stringify(payload)
      });
    };

    try {
      const response = await makeRequest();
      const handledResponse = await handleResponse(response, makeRequest, false);
      return await handledResponse.json();
    } catch (error) {
      throw error;
    }
  },

  // Actualizar cantidad (no requiere autenticación - permite usuarios anónimos)
  actualizarCantidad: async (itemId, cantidad) => {
    const makeRequest = async () => {
      const config = await getFetchConfig(false); // No requiere auth
      return await fetch(`${API_URL}/carrito/${itemId}/`, {
        method: 'PATCH',
        ...config,
        body: JSON.stringify({ cantidad })
      });
    };

    try {
      const response = await makeRequest();
      const handledResponse = await handleResponse(response, makeRequest, false);
      return await handledResponse.json();
    } catch (error) {
      throw error;
    }
  },

  // Eliminar item del carrito (no requiere autenticación - permite usuarios anónimos)
  eliminarItem: async (itemId) => {
    const makeRequest = async () => {
      const config = await getFetchConfig(false); // No requiere auth
      return await fetch(`${API_URL}/carrito/${itemId}/`, {
        method: 'DELETE',
        ...config
      });
    };

    try {
      const response = await makeRequest();
      await handleResponse(response, makeRequest, false);
      return true;
    } catch (error) {
      throw error;
    }
  },

  // Obtener resumen del carrito (no requiere autenticación - permite usuarios anónimos)
  obtenerResumen: async () => {
    const makeRequest = async () => {
      const config = await getFetchConfig(false); // No requiere auth
      return await fetch(`${API_URL}/carrito/resumen/`, config);
    };

    try {
      const response = await makeRequest();
      const handledResponse = await handleResponse(response, makeRequest, false);
      const data = await handledResponse.json();
      return data;
    } catch (error) {
      throw error;
    }
  },

  // Limpiar carrito (no requiere autenticación - permite usuarios anónimos)
  limpiarCarrito: async () => {
    const makeRequest = async () => {
      const config = await getFetchConfig(false); // No requiere auth
      return await fetch(`${API_URL}/carrito/limpiar/`, {
        method: 'DELETE',
        ...config
      });
    };

    try {
      const response = await makeRequest();
      const handledResponse = await handleResponse(response, makeRequest, false);
      return await handledResponse.json();
    } catch (error) {
      throw error;
    }
  },

  // Obtener perfil del usuario autenticado
  obtenerPerfilUsuario: async () => {
    const makeRequest = async () => {
      const token = await obtenerTokenValido();
      
      const config = {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        }
      };

      return await fetch(`${API_URL}/usuarios/perfil/`, config);
    };

    try {
      const response = await makeRequest();
      const handledResponse = await handleResponse(response, makeRequest);
      return await handledResponse.json();
    } catch (error) {
            throw error;
    }
  }
};

// Servicio de compras (solo usuarios autenticados)
export const ordenService = {
  // Crear orden de usuario autenticado - REQUIERE autenticación
  crearOrdenUsuario: async (datos = {}) => {
    const makeRequest = async () => {
      const config = await getFetchConfig(true); // SÍ requiere auth
      return await fetch(`${API_URL}/ordenes/ordenes/crear_orden_usuario/`, {
        method: 'POST',
        ...config,
        body: JSON.stringify(datos) // Enviar datos adicionales como método de entrega
      });
    };

    try {
      const response = await makeRequest();
      const handledResponse = await handleResponse(response, makeRequest, true);
      return await handledResponse.json();
    } catch (error) {
      throw error;
    }
  },

  // Compra del usuario que quedó sin pagar (si hay una)
  compraPendiente: async () => {
    const config = await getFetchConfig(true);
    const response = await fetch(`${API_URL}/ordenes/ordenes/verificar_orden_pendiente/`, config);
    if (!response.ok) return null;
    const data = await response.json();
    return data.tiene_pendiente ? data.orden : null;
  },

  // Cancela una compra sin pagar: vuelven el stock y los productos al carrito
  cancelarCompraPendiente: async (ordenId) => {
    const makeRequest = async () => {
      const config = await getFetchConfig(true);
      return await fetch(`${API_URL}/ordenes/ordenes/cancelar_orden_pendiente/`, {
        method: 'POST',
        ...config,
        body: JSON.stringify({ orden_id: ordenId }),
      });
    };
    const response = await makeRequest();
    const handledResponse = await handleResponse(response, makeRequest, true);
    return await handledResponse.json();
  }
};

// Servicio para MercadoPago siguiendo documentación oficial
export const mercadoPagoService = {
  // Consulta si la compra ya fue pagada (el backend le pregunta a Mercado Pago)
  verificarPago: async (ordenId) => {
    const config = await getFetchConfig(true);
    const response = await fetch(`${API_URL}/pagos/pagos/verificar/`, {
      method: 'POST',
      ...config,
      body: JSON.stringify({ orden_id: ordenId })
    });
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    return await response.json();
  },

  // Crear la preferencia de pago de una compra del usuario autenticado
  crearPreferencia: async (ordenId) => {
    const makeRequest = async () => {
      const config = await getFetchConfig(true);
      return await fetch(`${API_URL}/pagos/pagos/crear-preferencia/`, {
        method: 'POST',
        ...config,
        body: JSON.stringify({ orden_id: ordenId })
      });
    };

    try {
      const response = await makeRequest();
      
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
      }
      
      return await response.json();
    } catch (error) {
      throw error;
    }
  }
};
