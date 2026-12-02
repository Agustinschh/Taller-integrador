import React, { createContext, useContext, useState, useEffect } from 'react';
import { carritoService } from '../services/carritoService';

const CarritoContext = createContext();

export const useCarrito = () => {
  const context = useContext(CarritoContext);
  if (!context) {
    throw new Error('useCarrito debe usarse dentro de CarritoProvider');
  }
  return context;
};

export const CarritoProvider = ({ children }) => {
  const [items, setItems] = useState([]);
  const [resumen, setResumen] = useState({
    total_items: 0,
    total_precio: 0,
    items_count: 0
  });
  const [isLoading, setIsLoading] = useState(false);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  // Avisos de productos quitados o ajustados por falta de stock
  const [avisos, setAvisos] = useState([]);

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

  // Función para validar y limpiar token expirado
  const validateToken = () => {
    const token = localStorage.getItem('access_token');
    if (token && isTokenExpired(token)) {
      // Token expirado, limpiar almacenamiento
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      return false;
    }
    return !!token;
  };

  // Verificar autenticación
  useEffect(() => {
    const isValidAuth = validateToken();
    setIsAuthenticated(isValidAuth);
    
    // Escuchar cambios en localStorage
    const handleStorageChange = () => {
      const newIsValidAuth = validateToken();
      const wasAuthenticated = isAuthenticated;
      
      setIsAuthenticated(newIsValidAuth);
      if (wasAuthenticated !== newIsValidAuth) {
        cargarCarrito();
      }
    };

    window.addEventListener('storage', handleStorageChange);
    return () => window.removeEventListener('storage', handleStorageChange);
  }, [isAuthenticated]);

  // Cargar carrito al iniciar
  useEffect(() => {
    cargarCarrito();
  }, []);

  const cargarCarrito = async () => {
    setIsLoading(true);
    try {
      // Verificar autenticación pero NO bloquear la carga
      const isValidAuth = validateToken();
      setIsAuthenticated(isValidAuth);

      // El carrito es solo para usuarios autenticados
      if (!isValidAuth) {
        setItems([]);
        setResumen({ total_items: 0, total_precio: 0, items_count: 0 });
        return;
      }

      // El resumen se calcula con los mismos items para que los avisos de
      // stock no se pierdan entre dos pedidos al backend.
      const { items: itemsData = [], avisos: avisosData = [] } = await carritoService.obtenerCarrito();
      setItems(itemsData);
      // Los productos sin stock quedan en el carrito pero no suman al total
      const disponibles = itemsData.filter((i) => !i.sin_stock);
      setResumen({
        total_items: disponibles.reduce((t, i) => t + i.cantidad, 0),
        total_precio: disponibles.reduce((t, i) => t + i.subtotal, 0),
        items_count: disponibles.length,
      });
      if (avisosData.length > 0) setAvisos(avisosData);
      
    } catch (error) {
      console.error('Error cargando carrito:', error);
      // Inicializar vacío en caso de error
      setItems([]);
      setResumen({ total_items: 0, total_precio: 0, items_count: 0 });
    } finally {
      setIsLoading(false);
    }
  };

  // Solo los usuarios autenticados pueden comprar: si no inició sesión se lo
  // lleva al login.
  const requiereLogin = () => {
    if (validateToken()) return false;
    window.location.href = '/login';
    return true;
  };

  const agregarProducto = async (productoId, cantidad = 1) => {
    if (requiereLogin()) {
      return { success: false, requiresLogin: true, error: 'Iniciá sesión para agregar productos al carrito' };
    }
    try {
      await carritoService.agregarProducto(productoId, cantidad);
      await cargarCarrito(); // Recargar para obtener datos actualizados
      
      return { success: true };
    } catch (error) {
      console.error('Error agregando producto al carrito:', error);
      return { success: false, error: error.message };
    }
  };

  const agregarCombo = async (combo) => {
    if (requiereLogin()) {
      return { success: false, requiresLogin: true, error: 'Iniciá sesión para agregar combos al carrito' };
    }
    try {
      await carritoService.agregarCombo({ combo_id: combo.dbId });
      await cargarCarrito();
      return { success: true };
    } catch (error) {
      console.error('Error agregando combo al carrito:', error);
      return { success: false, error: error.message };
    }
  };

  const actualizarCantidad = async (itemId, cantidad) => {
    try {
      await carritoService.actualizarCantidad(itemId, cantidad);
      await cargarCarrito();
      return { success: true };
    } catch (error) {
      console.error('Error actualizando cantidad:', error);
      return { success: false, error: error.message };
    }
  };

  const eliminarItem = async (itemId) => {
    try {
      await carritoService.eliminarItem(itemId);
      await cargarCarrito();
      return { success: true };
    } catch (error) {
      console.error('Error eliminando item:', error);
      return { success: false, error: error.message };
    }
  };

  const limpiarCarrito = async () => {
    try {
      await carritoService.limpiarCarrito();
      setItems([]);
      setResumen({ total_items: 0, total_precio: 0, items_count: 0 });
      return { success: true };
    } catch (error) {
      console.error('Error limpiando carrito:', error);
      return { success: false, error: error.message };
    }
  };

  const value = {
    items,
    resumen,
    isLoading,
    isAuthenticated,
    avisos,
    descartarAvisos: () => setAvisos([]),
    cargarCarrito,
    agregarProducto,
    agregarCombo,
    actualizarCantidad,
    eliminarItem,
    limpiarCarrito
  };

  return (
    <CarritoContext.Provider value={value}>
      {children}
    </CarritoContext.Provider>
  );
};