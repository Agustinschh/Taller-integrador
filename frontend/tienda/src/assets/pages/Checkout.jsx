import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useEnvioGratis, formatearMonto } from '../../hooks/useEnvioGratis';
import { useCarrito } from '../../context/CarritoContext';
import { ordenService, carritoService, mercadoPagoService } from '../../services/carritoService';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { ArrowLeft, CreditCard, User, Mail, MapPin, ShoppingBag, Check, Truck, Store, Building2, CheckCircle2, Loader2 } from 'lucide-react';
import { envioService } from '../../services/envioService';
import { PROVINCIAS } from '../../services/perfilService';
import API_BASE_URL from '../../config';

const Checkout = () => {
  const { items, resumen, isAuthenticated, isLoading } = useCarrito();
  const montoEnvioGratis = useEnvioGratis();
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [processing, setProcessing] = useState(false);
  const [ordenCreada, setOrdenCreada] = useState(null);
  const [userProfile, setUserProfile] = useState(null);
  const [redirigiendoMP, setRedirigiendoMP] = useState(false);
  // Ventana emergente de Mercado Pago (se cierra sola cuando se aprueba el pago)
  const ventanaMP = useRef(null);
  
  const [formData, setFormData] = useState({
    codigo_postal: localStorage.getItem('codigo_postal') || '',
    metodo_entrega: localStorage.getItem('metodo_entrega') || 'delivery' 
  });
  
  const [cotizacionEnvio, setCotizacionEnvio] = useState(null);
  const [cotizandoEnvio, setCotizandoEnvio] = useState(false);
  const [opcionEnvioSeleccionada, setOpcionEnvioSeleccionada] = useState(() => localStorage.getItem('tipo_envio') || 'correo_domicilio');
  const [nombreEnvioSeleccionado, setNombreEnvioSeleccionado] = useState(() => localStorage.getItem('nombre_envio') || 'Correo Argentino - Envío a Domicilio');
  
  const [cuponCodigo, setCuponCodigo] = useState('');
  const [cuponAplicado, setCuponAplicado] = useState(null);
  const [cuponError, setCuponError] = useState('');
  const [validandoCupon, setValidandoCupon] = useState(false);
  
  const [errors, setErrors] = useState({});

  // Dirección de envío a domicilio. Se completa con la última usada en este
  // navegador o, si no hay, con la dirección del registro.
  const [direccionEnvio, setDireccionEnvio] = useState(() => {
    try {
      const guardada = JSON.parse(localStorage.getItem('direccion_envio') || 'null');
      if (guardada) return guardada;
    } catch { /* dato viejo o dañado: se ignora */ }
    return { direccion: '', departamento: '', localidad: '', provincia: '', codigo_postal: localStorage.getItem('codigo_postal') || '' };
  });
  const [erroresDireccion, setErroresDireccion] = useState({});
  const [costoEnvioCP, setCostoEnvioCP] = useState(null);
  const esDelivery = formData.metodo_entrega !== 'retiro';

  
  useEffect(() => {
    const metodoEntregaGuardado = localStorage.getItem('metodo_entrega');
    if (metodoEntregaGuardado) {
      setFormData(prev => ({
        ...prev,
        metodo_entrega: metodoEntregaGuardado
      }));
    }
  }, []);

  // Solo los usuarios autenticados pueden comprar
  useEffect(() => {
    if (!localStorage.getItem('access_token')) {
      window.location.href = '/login';
    }
  }, []);

  useEffect(() => {
    
    const timer = setTimeout(() => {
      
      if (!isLoading && items.length === 0) {
        window.location.href = '/carrito';
      }
    }, 1000); 

    return () => clearTimeout(timer);
  }, [items, isLoading]);

  
  useEffect(() => {
    const cargarPerfilUsuario = async () => {
      if (isAuthenticated && !userProfile) {
        try {
          const perfil = await carritoService.obtenerPerfilUsuario();
          setUserProfile(perfil);
          setDireccionEnvio(prev => ({
            ...prev,
            direccion: prev.direccion || perfil.direccion || '',
            codigo_postal: prev.codigo_postal || perfil.codigo_postal || '',
          }));
        } catch (error) {
          console.error('Error al cargar perfil:', error);
        }
      }
    };

    cargarPerfilUsuario();
  }, [isAuthenticated, userProfile]);

  
  useEffect(() => {
    
    const ordenPendiente = localStorage.getItem('orden_pendiente');
    if (ordenPendiente) {
      localStorage.removeItem('orden_pendiente');
    }
    
   
    setOrdenCreada(null);
    setProcessing(false);
    setErrors({});
  }, []); 

  const formatPrice = (price) => {
    return new Intl.NumberFormat('es-AR', {
      style: 'currency',
      currency: 'ARS',
      minimumFractionDigits: 0,
    }).format(price);
  };


  const calcularCostoEnvio = () => {
    if (ordenCreada?.costo_envio !== undefined) return ordenCreada.costo_envio;
    const totalProductos = resumen.total_precio || 0;
    const envioGratisDesbloqueado = totalProductos >= montoEnvioGratis;
    
    if (formData.metodo_entrega === 'retiro' || opcionEnvioSeleccionada === 'retiro_tienda') return 0;
    if (envioGratisDesbloqueado) return 0;
    
    if (costoEnvioCP !== null) return costoEnvioCP;
    const costoGuardado = localStorage.getItem('costo_envio');
    if (costoGuardado) {
      return parseInt(costoGuardado);
    }
    return 3500;
  };

  const estaEnvioGratis = () => {
    const totalProductos = resumen.total_precio || 0;
    return totalProductos >= montoEnvioGratis && formData.metodo_entrega !== 'retiro';
  };


  const calcularTotal = () => {
    // Una vez creada la compra se muestra el total calculado por el backend
    if (ordenCreada?.total !== undefined) return ordenCreada.total;
    let total = resumen.total_precio + calcularCostoEnvio();
    if (cuponAplicado) {
        total -= (resumen.total_precio * cuponAplicado.porcentaje_descuento) / 100;
    }
    return Math.max(0, total);
  };

  const handleAplicarCupon = async () => {
    if (!cuponCodigo.trim()) return;
    
    setValidandoCupon(true);
    setCuponError('');
    
    try {
        const response = await fetch(`${API_BASE_URL}/cupones/validar/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ codigo: cuponCodigo })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            setCuponAplicado(data);
            setCuponError('');
        } else {
            setCuponError(data.error || 'Cupón inválido');
            setCuponAplicado(null);
        }
    } catch (error) {
        setCuponError('Error al validar el cupón');
        setCuponAplicado(null);
    } finally {
        setValidandoCupon(false);
    }
  };

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
    

    if (errors[name]) {
      setErrors(prev => ({
        ...prev,
        [name]: ''
      }));
    }
  };

  const cambiarDireccion = (e) => {
    const { name, value } = e.target;
    setDireccionEnvio(prev => ({ ...prev, [name]: value }));
    setErroresDireccion(prev => ({ ...prev, [name]: '' }));
  };

  // Recotiza el envío con el CP de la dirección elegida (puede no ser el del carrito)
  const cpEnvio = direccionEnvio.codigo_postal.trim();
  useEffect(() => {
    if (!esDelivery || cpEnvio.length < 4) return undefined;
    const t = setTimeout(async () => {
      try {
        const data = await envioService.cotizarEnvio(cpEnvio, resumen.total_precio || 0);
        const domicilio = (data?.opciones || []).find(o => o.tipo === 'delivery');
        if (domicilio) setCostoEnvioCP(domicilio.costo);
      } catch { /* se mantiene el costo cotizado en el carrito */ }
    }, 400);
    return () => clearTimeout(t);
  }, [cpEnvio, esDelivery, resumen.total_precio]);

  const validarDireccion = () => {
    const obligatorios = { direccion: 'Ingresá la calle y el número', localidad: 'Ingresá la localidad', provincia: 'Elegí la provincia', codigo_postal: 'Ingresá el código postal' };
    const faltan = {};
    Object.entries(obligatorios).forEach(([campo, mensaje]) => {
      if (!String(direccionEnvio[campo] || '').trim()) faltan[campo] = mensaje;
    });
    if (!faltan.codigo_postal && !/^\d{4}$|^[A-Za-z]\d{4}[A-Za-z]{3}$/.test(cpEnvio)) {
      faltan.codigo_postal = 'Código postal inválido (ej: 3260)';
    }
    setErroresDireccion(faltan);
    return Object.keys(faltan).length === 0;
  };

  const handleNextStep = () => {
    if (step === 1 && esDelivery && !validarDireccion()) return;

    if (step === 1) {
      if (esDelivery) localStorage.setItem('direccion_envio', JSON.stringify(direccionEnvio));
      setStep(2);
     
      setTimeout(() => {
        handleFinalizarCompra();
      }, 100);
    } else {
      setStep(prev => prev + 1);
    }
  };

  const handlePreviousStep = () => {
    setStep(prev => prev - 1);
  };


  // El pago se abre en una ventana emergente y la tienda queda esperando la
  // confirmación. Cuando Mercado Pago aprueba el pago, la tienda cierra esa
  // ventana sola y redirige al inicio, sin que el cliente tenga que volver.
  const abrirVentanaMP = (url) => {
    const ancho = 520;
    const alto = 760;
    const izquierda = window.screenX + Math.max(0, (window.outerWidth - ancho) / 2);
    const arriba = window.screenY + Math.max(0, (window.outerHeight - alto) / 2);
    return window.open(url, 'mercadopago', `width=${ancho},height=${alto},left=${izquierda},top=${arriba}`);
  };

  const irAMercadoPago = () => {
    const initPoint = ordenCreada?.init_point || ordenCreada?.sandbox_init_point;
    if (!initPoint) {
      setErrors({ general: 'No se encontró el enlace de pago de MercadoPago' });
      return;
    }
    setRedirigiendoMP(true);
    ventanaMP.current = abrirVentanaMP(initPoint);
    if (!ventanaMP.current) {
      // Si el navegador bloquea la ventana emergente, se paga en esta misma pestaña
      window.location.href = initPoint;
    }
  };

  useEffect(() => {
    if (!redirigiendoMP || !ordenCreada?.id) return undefined;
    const intervalo = setInterval(async () => {
      try {
        const r = await mercadoPagoService.verificarPago(ordenCreada.id);
        if (r.estado_orden && r.estado_orden !== 'pendiente') {
          clearInterval(intervalo);
          // Se cierra la ventana de Mercado Pago y se vuelve a la tienda
          try { ventanaMP.current?.close(); } catch { /* la ventana ya estaba cerrada */ }
          window.focus();
          // Se pasa el resultado ya verificado para que la pantalla del pago no
          // vuelva a cargar ni muestre "Verificando pago..." por un instante
          const aprobado = r.estado_orden !== 'cancelado';
          navigate(`/pago/${aprobado ? 'exitoso' : 'fallido'}?external_reference=${ordenCreada.id}`, {
            state: { estadoVerificado: aprobado ? 'exitoso' : 'rechazado' },
          });
        }
      } catch (e) {
        console.warn('No se pudo verificar el pago todavía', e);
      }
    }, 4000);
    return () => clearInterval(intervalo);
  }, [redirigiendoMP, ordenCreada?.id, navigate]);

  const handleFinalizarCompra = async () => {
    if (processing || (ordenCreada && ordenCreada.mercadopago_ready)) return;
    setProcessing(true);
    setErrors({});
    
    try {
      const metodoEntregaGuardado = localStorage.getItem('metodo_entrega') || 'delivery';

      // El costo de envio y el total los calcula el backend
      const result = await ordenService.crearOrdenUsuario({
        metodo_entrega: metodoEntregaGuardado,
        ...(metodoEntregaGuardado === 'retiro' ? {} : direccionEnvio),
        cupon_codigo: cuponAplicado?.codigo
      });
      if (result.error) {
        throw new Error(result.error);
      }

      const ordenId = result.orden_id;
      const preferenciaResponse = await mercadoPagoService.crearPreferencia(ordenId);
      if (!preferenciaResponse.preference_id) {
        throw new Error('No se recibió el preference_id de MercadoPago');
      }

      setOrdenCreada({
        ...result,
        id: ordenId,
        preference_id: preferenciaResponse.preference_id,
        init_point: preferenciaResponse.init_point,
        sandbox_init_point: preferenciaResponse.sandbox_init_point,
        mercadopago_ready: true,
      });

    } catch (error) {
      
      
     
      let errorMessage = 'Error al procesar la orden';
      if (error.response?.data?.error) {
        errorMessage = error.response.data.error;
      } else if (error.message) {
        errorMessage = error.message;
      }
      
      setErrors({ general: errorMessage });
    } finally {
      setProcessing(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 mx-auto mb-4" style={{ borderColor: '#283655' }}></div>
          <p style={{ color: '#283655' }}>Cargando checkout...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="display min-h-screen bg-gray-50">
 
      <div className="bg-white shadow-sm border-b">
        <div className="max-w-4xl mx-auto px-4 py-6">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              onClick={() => window.location.href = '/carrito'}
              className="flex items-center gap-2"
              style={{ color: '#283655' }}
            >
              <ArrowLeft className="h-4 w-4" />
              Volver al Carrito
            </Button>
            <div>
              <h1 className="text-3xl font-bold" style={{ color: '#283655' }}>
                Finalizar Compra
              </h1>
              <p className="text-gray-600 mt-1">
                Checkout
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-4 py-8">
    
        <div className="flex items-center justify-center mb-8">
          <div className="flex items-center space-x-4">
    
            <div className={`flex items-center ${step >= 1 ? 'text-[#283655]' : 'text-gray-400'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                step >= 1 ? 'bg-[#283655] text-white' : 'bg-gray-200'
              }`}>
                {step > 1 ? <Check className="h-4 w-4" /> : '1'}
              </div>
              <span className="ml-2 hidden sm:inline">
                Información
              </span>
            </div>
            
            <div className="w-12 h-px bg-gray-300"></div>
            
    
            <div className={`flex items-center ${step >= 2 ? 'text-red-600' : 'text-gray-400'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                step >= 2 ? 'bg-red-600 text-white' : 'bg-gray-200'
              }`}>
                {step > 2 ? <Check className="h-4 w-4" /> : '2'}
              </div>
              <span className="ml-2 hidden sm:inline">Resumen</span>
            </div>
            
            <div className="w-12 h-px bg-gray-300"></div>
            

            <div className={`flex items-center ${step >= 3 ? 'text-red-600' : 'text-gray-400'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                step >= 3 ? 'bg-red-600 text-white' : 'bg-gray-200'
              }`}>
                3
              </div>
              <span className="ml-2 hidden sm:inline">Confirmación</span>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
  
          <div className="lg:col-span-2">
            {step === 1 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2" style={{ color: '#283655' }}>
                    <User className="h-5 w-5" />
                    Confirmar Información
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {isAuthenticated && (
                    <>
                      <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                        <div className="flex items-center gap-2 mb-3">
                          <Check className="h-4 w-4 text-green-600" />
                          <span className="text-sm font-medium text-green-800">
                            Datos para la compra
                          </span>
                        </div>
                        
                        {userProfile ? (
                          <div className="space-y-2">
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
                              <div className="flex items-center gap-2">
                                <User className="h-4 w-4 text-green-600" />
                                <span className="text-green-700">
                                  <strong>Nombre:</strong> {userProfile.first_name} {userProfile.last_name}
                                </span>
                              </div>
                              <div className="flex items-center gap-2">
                                <Mail className="h-4 w-4 text-green-600" />
                                <span className="text-green-700">
                                  <strong>Email:</strong> {userProfile.email}
                                </span>
                              </div>
                            </div>
                            <p className="text-xs text-green-600 mt-2">
                              Para cambiar estos datos, entrá a <a href="/mi-cuenta" className="underline">Mi cuenta</a>.
                            </p>
                          </div>
                        ) : (
                          <p className="text-sm text-green-700">
                            Cargando información del usuario...
                          </p>
                        )}
                      </div>
                    </>
                  )}

                  {esDelivery ? (
                    <div className="border rounded-lg p-4 space-y-3">
                      <div className="flex items-center gap-2 font-medium" style={{ color: '#283655' }}>
                        <MapPin className="h-4 w-4" />
                        Dirección de envío
                      </div>
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                        <div className="sm:col-span-2">
                          <label htmlFor="direccion" className="block text-sm font-medium text-gray-700 mb-1">Calle y número</label>
                          <Input id="direccion" name="direccion" value={direccionEnvio.direccion} onChange={cambiarDireccion} placeholder="Ej: San Martín 123" maxLength={150} className={erroresDireccion.direccion ? 'border-red-500' : ''} />
                          {erroresDireccion.direccion && <p className="text-red-600 text-xs mt-1">{erroresDireccion.direccion}</p>}
                        </div>
                        <div>
                          <label htmlFor="departamento" className="block text-sm font-medium text-gray-700 mb-1">Piso / Depto. <span className="text-gray-400 font-normal">(opcional)</span></label>
                          <Input id="departamento" name="departamento" value={direccionEnvio.departamento} onChange={cambiarDireccion} placeholder="Ej: 2B" maxLength={30} />
                        </div>
                        <div>
                          <label htmlFor="localidad" className="block text-sm font-medium text-gray-700 mb-1">Localidad</label>
                          <Input id="localidad" name="localidad" value={direccionEnvio.localidad} onChange={cambiarDireccion} placeholder="Ej: Concepción del Uruguay" maxLength={80} className={erroresDireccion.localidad ? 'border-red-500' : ''} />
                          {erroresDireccion.localidad && <p className="text-red-600 text-xs mt-1">{erroresDireccion.localidad}</p>}
                        </div>
                        <div>
                          <label htmlFor="provincia" className="block text-sm font-medium text-gray-700 mb-1">Provincia</label>
                          <select id="provincia" name="provincia" value={direccionEnvio.provincia} onChange={cambiarDireccion} className={`w-full h-10 rounded-md border px-3 text-sm bg-white ${erroresDireccion.provincia ? 'border-red-500' : 'border-input'}`}>
                            <option value="">Elegí una provincia</option>
                            {PROVINCIAS.map((p) => <option key={p} value={p}>{p}</option>)}
                          </select>
                          {erroresDireccion.provincia && <p className="text-red-600 text-xs mt-1">{erroresDireccion.provincia}</p>}
                        </div>
                        <div>
                          <label htmlFor="codigo_postal" className="block text-sm font-medium text-gray-700 mb-1">Código postal</label>
                          <Input id="codigo_postal" name="codigo_postal" value={direccionEnvio.codigo_postal} onChange={cambiarDireccion} placeholder="Ej: 3260" maxLength={10} className={erroresDireccion.codigo_postal ? 'border-red-500' : ''} />
                          {erroresDireccion.codigo_postal && <p className="text-red-600 text-xs mt-1">{erroresDireccion.codigo_postal}</p>}
                        </div>
                      </div>
                      <p className="text-xs text-gray-500">El costo del envío se calcula con este código postal.</p>
                    </div>
                  ) : (
                    <div className="border rounded-lg p-4 flex items-center gap-2 text-sm text-gray-700">
                      <Store className="h-4 w-4" />
                      Elegiste retirar la compra en el local. Para recibirla en tu casa, cambiá la forma de entrega en el carrito.
                    </div>
                  )}

                  <div className="flex justify-end pt-4">
                    <Button
                      onClick={handleNextStep}
                      className="px-6 py-2 text-white"
                      style={{ backgroundColor: '#4D648D' }}
                    >
                      Continuar
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )}

            {step === 2 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2" style={{ color: '#283655' }}>
                    <ShoppingBag className="h-5 w-5" />
                    Resumen del Pedido
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {esDelivery && (
                    <div className="mb-2 p-3 rounded-lg bg-gray-50 text-sm text-gray-700 flex items-start gap-2">
                      <MapPin className="h-4 w-4 mt-0.5 flex-shrink-0" />
                      <span>
                        <strong>Envío a:</strong> {direccionEnvio.direccion}
                        {direccionEnvio.departamento ? `, ${direccionEnvio.departamento}` : ''}, {direccionEnvio.localidad}, {direccionEnvio.provincia} (CP {direccionEnvio.codigo_postal})
                      </span>
                    </div>
                  )}
                  <div className="space-y-4">
                    {items.map((item) => (
                      <div key={item.id} className="flex items-center space-x-4 py-4 border-b">
                        <div className="w-16 h-16 rounded-lg overflow-hidden bg-white p-1 border flex items-center justify-center flex-shrink-0">
                          {item.producto.imagen ? (
                            <img 
                              src={item.producto.imagen} 
                              alt={item.producto.nombre} 
                              className="w-full h-full object-contain"
                            />
                          ) : (
                            <div className="w-full h-full bg-gray-200 flex items-center justify-center">
                              <ShoppingBag className="h-6 w-6 text-gray-400" />
                            </div>
                          )}
                        </div>
                        <div className="flex-1">
                          <h4 className="font-medium">{item.producto.nombre}</h4>
                          <p className="text-sm text-gray-500">
                            Cantidad: {item.cantidad}
                          </p>
                          <p className="text-sm font-medium" style={{ color: '#8c000f' }}>
                            {formatPrice(item.subtotal)}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="pt-6">

                    {ordenCreada?.init_point ? (
                      <div className="space-y-4">
                        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 text-center">
                          <p className="text-sm font-semibold text-blue-900 mb-1">
                            Tu orden está lista para el pago
                          </p>
                          <p className="text-xs text-blue-700">
                            Se abre la pasarela segura de Mercado Pago en una ventana para pagar con tarjeta, débito o dinero en cuenta.
                          </p>
                        </div>

                        <Button
                          onClick={irAMercadoPago}
                          disabled={redirigiendoMP}
                          className="w-full py-4 text-base font-bold text-white shadow-md hover:opacity-95 transition-all flex items-center justify-center gap-2"
                          style={{ backgroundColor: '#009ee3' }}
                        >
                          <CreditCard className="h-5 w-5" />
                          {redirigiendoMP ? 'Esperando la confirmación del pago...' : 'Pagar con Mercado Pago'}
                        </Button>

                        {redirigiendoMP && (
                          <div className="text-center text-sm text-gray-600 space-y-2">
                            <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600 mx-auto"></div>
                            <p>Completá el pago en la ventana de Mercado Pago. Cuando se apruebe, se cierra sola y volvés a la tienda.</p>
                            <button
                              type="button"
                              onClick={() => { ventanaMP.current = abrirVentanaMP(ordenCreada.init_point || ordenCreada.sandbox_init_point); }}
                              className="text-blue-700 underline"
                            >
                              Volver a abrir Mercado Pago
                            </button>
                          </div>
                        )}
                        
                        <div className="text-center pt-2">
                          <Button
                            variant="outline"
                            onClick={handlePreviousStep}
                            className="w-full"
                          >
                            ← Volver a Datos
                          </Button>
                        </div>
                      </div>
                    ) : (
                      <div className="text-center py-6">
                        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600 mx-auto mb-4"></div>
                        <p className="text-gray-700 font-medium">Generando orden de pago...</p>
                        <p className="text-sm text-gray-500 mt-1">Por favor espera un momento</p>
                        <div className="mt-4">
                          <Button
                            variant="outline"
                            onClick={handlePreviousStep}
                          >
                            ← Volver
                          </Button>
                        </div>
                      </div>
                    )}
                    

                    {errors.general && (
                      <div className="mt-4 bg-red-50 border border-red-200 rounded-lg p-3">
                        <p className="text-red-700 text-sm">{errors.general}</p>
                        <div className="mt-3 flex justify-center">
                          <Button
                            onClick={() => {
                              setErrors({});
                              handleFinalizarCompra();
                            }}
                            className="px-4 py-2 text-white text-sm"
                            style={{ backgroundColor: '#f83258' }}
                          >
                            Reintentar
                          </Button>
                        </div>
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            )}

            {step === 3 && ordenCreada && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-green-600">
                    <Check className="h-6 w-6" />
                    ¡Pago Completado!
                  </CardTitle>
                </CardHeader>
                <CardContent className="text-center">
                  <div className="mb-6">
                    <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
                      <Check className="h-8 w-8 text-green-600" />
                    </div>
                    <h3 className="text-xl font-bold mb-2">
                      ¡Gracias por tu compra!
                    </h3>
                    <p className="text-gray-600 mb-4">
                      Tu pago ha sido procesado exitosamente.
                    </p>
                    <div className="bg-gray-50 rounded-lg p-4 mb-4">
                      <p className="text-sm text-gray-600">Número de Orden:</p>
                      <p className="text-xl font-bold" style={{ color: '#8c000f' }}>
                        #{ordenCreada.id || ordenCreada.orden_id}
                      </p>
                      <p className="text-sm text-gray-600 mt-2">Total:</p>
                      <p className="text-xl font-bold" style={{ color: '#8c000f' }}>
                        {formatPrice(calcularTotal())}
                      </p>
                    </div>
                  </div>

                  <div className="space-y-3">
                    <Button
                      onClick={() => window.location.href = '/'}
                      className="w-full py-2 text-white"
                      style={{ backgroundColor: '#f83258' }}
                    >
                      Continuar Comprando
                    </Button>
                    <Button
                      variant="outline"
                      onClick={() => window.print()}
                      className="w-full"
                    >
                      Imprimir Confirmación
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>


          <div className="lg:col-span-1">
            <Card className="sticky top-4">
              <CardContent className="p-6">
                <h3 className="text-lg font-bold mb-4" style={{ color: '#4D648D' }}>
                  Resumen
                </h3>


                {estaEnvioGratis() && (
                  <div className="mb-6 p-4 bg-gradient-to-r from-green-50 to-green-100 border-2 border-green-200 rounded-lg">
                    <div className="flex items-center gap-2 mb-2">
                      <Truck className="h-5 w-5 text-green-600" />
                      <span className="text-green-800 font-bold text-sm">
                        ¡FELICITACIONES!
                      </span>
                    </div>
                    <p className="text-green-700 text-sm font-medium">
                      HAS DESBLOQUEADO EL ENVÍO GRATIS
                    </p>
                    <p className="text-green-600 text-xs mt-1">
                      Compras sobre {formatearMonto(montoEnvioGratis)} tienen envío gratuito
                    </p>
                  </div>
                )}

                <div className="mb-6">
                  <h4 className="text-sm font-medium text-gray-700 mb-2">¿Tienes un código de descuento?</h4>
                  <div className="flex gap-2">
                    <Input 
                      placeholder="Ingresa tu cupón" 
                      value={cuponCodigo}
                      onChange={(e) => setCuponCodigo(e.target.value)}
                      disabled={cuponAplicado || validandoCupon || step > 1}
                    />
                    <Button 
                      onClick={handleAplicarCupon}
                      disabled={!cuponCodigo.trim() || cuponAplicado || validandoCupon || step > 1}
                      style={{ backgroundColor: '#4D648D' }}
                    >
                      {validandoCupon ? '...' : cuponAplicado ? 'Aplicado' : 'Aplicar'}
                    </Button>
                  </div>
                  {cuponError && <p className="text-red-500 text-xs mt-1">{cuponError}</p>}
                  {cuponAplicado && (
                    <div className="mt-2 text-sm text-green-600 flex justify-between items-center bg-green-50 p-2 rounded">
                      <span>Cupón aplicado: {cuponAplicado.codigo}</span>
                      <button onClick={() => { setCuponAplicado(null); setCuponCodigo(''); }} disabled={step > 1} className="text-red-500 hover:text-red-700 text-xs px-2">
                        Quitar
                      </button>
                    </div>
                  )}
                </div>

                <div className="space-y-3 mb-6">
                  <div className="flex justify-between">
                    <span className="text-gray-600">Productos ({resumen.total_items}):</span>
                    <span className="font-medium">{formatPrice(resumen.total_precio)}</span>
                  </div>
                  
                  <div className="flex justify-between">
                    <span className="text-gray-600">
                      Envío ({formData.metodo_entrega === 'delivery' ? 'Delivery' : 'Retiro en tienda'}):
                    </span>
                    <span className={`font-medium ${calcularCostoEnvio() === 0 ? 'text-green-600' : 'text-gray-900'}`}>
                      {calcularCostoEnvio() === 0 ? 'Gratis' : formatPrice(calcularCostoEnvio())}
                    </span>
                  </div>
                  
                  {cuponAplicado && (
                    <div className="flex justify-between text-green-600">
                      <span>Descuento ({cuponAplicado.porcentaje_descuento}%):</span>
                      <span>-{formatPrice((resumen.total_precio * cuponAplicado.porcentaje_descuento) / 100)}</span>
                    </div>
                  )}
                  
                  <hr className="my-4" />
                  
                  <div className="flex justify-between text-lg font-bold">
                    <span style={{ color: '#4D648D' }}>Total:</span>
                    <span style={{ color: '#4D648D' }}>
                      {formatPrice(calcularTotal())}
                    </span>
                  </div>
                </div>

                <div className="text-xs text-gray-500 space-y-1">
                  <p>• Delivery disponible Lunes a Viernes ($3.500)</p>
                  <p>• Retiro en tienda Lunes a Sábado (Gratis)</p>
                  <p>• Los precios incluyen IVA</p>
                  <p>• Tiempo de entrega: 2-5 días hábiles</p>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Checkout;