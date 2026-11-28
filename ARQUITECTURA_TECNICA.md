# Arquitectura técnica de Bloque Mundo

Documentación para desarrolladores: cómo está armado el sistema, qué hace cada módulo y qué endpoints ofrece la API. La instalación está en el [README](README.md) y la base de datos en [database/README.md](database/README.md).

## 1. Arquitectura general

El sistema tiene tres partes que se comunican por HTTP, más el servicio externo de pagos:

```mermaid
graph LR
    Cliente[Navegador] --> Front[Frontend React + Vite]
    Front -->|API REST, JSON, token JWT| Back[Backend Django REST Framework]
    Back -->|SQL, triggers y procedimientos| DB[(PostgreSQL)]
    Back -->|SDK, Access Token| MP[Mercado Pago]
    MP -->|Webhook, solo con URL pública HTTPS| Back
    Back -->|SMTP| Mail[Servidor de email]
```

| Capa | Tecnología | Responsabilidad |
|---|---|---|
| Frontend | React, Vite, Tailwind CSS, React Router | Pantallas de la tienda y del panel de administración |
| Backend | Python 3.12, Django 4.2, Django REST Framework, Simple JWT | Reglas de negocio, autenticación, API REST e integración con Mercado Pago |
| Base de datos | PostgreSQL 17 o superior | Datos y reglas de integridad: restricciones, triggers, vistas y procedimientos almacenados |
| Pagos | Mercado Pago Checkout Pro | Cobro: el cliente paga en la página de Mercado Pago |

En desarrollo, Vite (puerto 5173) redirige las llamadas a `/api` y `/media` al backend (puerto 8000).

## 2. Estructura de carpetas

```
Taller-integrador/
├── README.md                    Instalación y puesta en marcha
├── ARQUITECTURA_TECNICA.md      Este documento
├── EXPLICATIVO_SISTEMA.md       Explicación funcional del sistema
├── database/                    Scripts SQL (tablas, triggers, vistas, procedimientos, catálogo)
├── backend/ecommerce/
│   ├── ecommerce/               Configuración (settings.py, urls.py, test_runner.py)
│   ├── usuarios/                Registro, inicio de sesión y perfil
│   ├── categorias/              Categorías (líneas de producto)
│   ├── productos/               Productos, edades, películas y movimientos de stock
│   ├── carrito/                 Carrito del usuario
│   ├── ordenes/                 Compras, cambios de estado y comprobante de compra
│   ├── pagos/                   Integración con Mercado Pago
│   ├── envios/                  Envíos, cotización por código postal y envío gratis
│   ├── ofertas/                 Promociones y combos
│   ├── cupones/                 Cupones de descuento
│   ├── deseos/                  Favoritos
│   ├── reseñas/                 Comentarios de productos
│   └── tests/                   Pruebas automáticas
└── frontend/tienda/src/
    ├── assets/pages/            Pantallas (Inicio, Catalogo, Carrito, Checkout, AdminDashboard, ...)
    ├── assets/components/       Componentes reutilizables (Header, MenuPrincipal, ProductCard, ...)
    ├── assets/components/admin/ Pestañas del panel: Compras, Promociones y Cupones
    ├── context/                 Estado global del carrito y de los favoritos
    ├── services/                Llamadas a la API
    ├── hooks/                   useEnvioGratis (monto de envío gratis configurado)
    └── routes.jsx               Rutas de la aplicación
```

## 3. Backend

### 3.1 Relación con la base de datos

Las tablas del negocio las crean los scripts de `database/`, no Django. Cada modelo indica la tabla y las columnas que usa (`db_table`, `db_column`) y tiene `managed = False`, así que `python manage.py migrate` solo crea las tablas internas de Django (sesiones, administración y permisos).

Las tablas con clave primaria compuesta (`linea_carrito` y `linea_compra`) no tienen modelo: se leen y escriben con SQL desde las vistas.

### 3.2 Módulos

| Módulo | Tablas | Qué hace |
|---|---|---|
| `usuarios` | usuario | Registro con nombre, apellido, email, dirección y código postal. Inicio de sesión con email y contraseña (token JWT). `es_admin` da permisos completos de administrador. |
| `categorias` | categoria | Categorías activas, con la cantidad de productos de cada una. |
| `productos` | producto, edad, pelicula, movimiento_stock | Catálogo con filtros por categoría, edad, película, precio y stock. Alta, edición y baja de productos (solo administradores). Reposición de stock con `pr_gestion_stock` y destacados con `pr_destacar_producto`. |
| `carrito` | carrito, linea_carrito | Carrito del usuario autenticado. Agrega productos con `pr_agregar_al_carrito` y aplica el precio de la promoción vigente. El trigger 5 mantiene `carrito.total`. Al cargarlo, quita los productos sin stock y avisa al cliente. |
| `ordenes` | compra, linea_compra | Crea la compra con `pr_concretar_compra`, aplica el envío gratis o el retiro en el local, permite cancelar compras pendientes y cambiar el estado desde el panel. Genera el comprobante de la compra pagada y lo envía por email cuando se pide. |
| `pagos` | pago | Crea la preferencia de Mercado Pago y confirma el pago consultando a Mercado Pago. |
| `envios` | envio, configuracion_envio | Cotiza el envío con `calcular_costo_envio` y guarda el monto a partir del cual el envío es gratis. |
| `ofertas` | promocion, combo, linea_combo | Promociones por período en porcentaje y combos con precio especial. |
| `cupones` | cupon | Cupones en porcentaje de un solo uso. |
| `deseos` | favorito | Productos favoritos de cada usuario. |
| `reseñas` | comentario | Comentarios y calificación. Solo puede comentar quien compró y pagó el producto. |

### 3.3 Uso de la lógica de la base de datos

| Elemento de la base | Dónde se usa |
|---|---|
| `pr_agregar_al_carrito` | `carrito/views.py`, al agregar un producto |
| `pr_concretar_compra` | `ordenes/views.py`, al confirmar la compra (valida stock, aplica el cupón y calcula el envío) |
| `pr_gestion_stock` | `productos/views.py`, reposición de stock |
| `pr_destacar_producto` | `productos/views.py`, marcar como destacado |
| `calcular_costo_envio` | `envios/views.py`, cotización del envío |
| `historial_compras_usuario` | `ordenes/views.py`, historial de compras |
| `filtrar_productos` | `productos/views.py`, filtro por categoría, edad y película |
| `vista_reporte_ventas` | `ordenes/views.py`, reporte de ventas del panel |
| `vista_inventario_critico` | `productos/views.py`, productos con stock bajo |
| Triggers 1 y 2 | Descuentan el stock al insertar `linea_compra` (registro en `movimiento_stock`) |
| Trigger 3 | Repone el stock cuando un pago pasa a `CANCELADO` |
| Trigger 5 | Recalcula el total del carrito |
| Triggers 4, 6 y 7 | Bloquean cambios en compras pagadas, pagos mayores al total y comentarios sin compra |

### 3.4 Flujo de una compra

1. El cliente agrega productos al carrito (`POST /api/carrito/`).
2. Confirma la compra (`POST /api/ordenes/ordenes/crear_orden_usuario/`). `pr_concretar_compra` crea la compra, sus líneas, el pago en `PENDIENTE` y el envío, y los triggers descuentan el stock. La compra queda en estado `pendiente`.
3. El backend crea la preferencia de pago (`POST /api/pagos/pagos/crear-preferencia/`). El checkout abre Mercado Pago en una ventana emergente y el cliente paga ahí.
4. Mientras tanto, la pestaña de la tienda consulta cada 4 segundos `POST /api/pagos/pagos/verificar/`, y el backend busca en Mercado Pago un pago aprobado para esa compra. Cuando lo encuentra, la compra pasa a `pagado` y el pago a `APROBADO`; la tienda cierra la ventana de Mercado Pago, muestra el pago aprobado y redirige al inicio.
5. Si el cliente vuelve desde Mercado Pago (en producción, con HTTPS, Mercado Pago redirige solo), el frontend llama a `POST /api/pagos/pagos/confirmar-retorno/`, que consulta el pago a Mercado Pago:
   - aprobado: se confirma la compra como en el paso 4;
   - rechazado: la compra se cancela y el trigger 3 repone el stock.

   Además, el historial de compras del cliente y la pestaña Compras del panel verifican con Mercado Pago las compras pendientes, por si el cliente cerró todo antes de la confirmación.
6. El administrador avanza la compra a `procesando`, `enviado` y `entregado` desde el panel.

## 4. Frontend

- **Rutas** (`routes.jsx`): inicio, catálogo (`/productos`), detalle de producto, carrito, checkout, combos, ofertas, favoritos, historial de compras, login, registro, estado del pago y panel de administración (`/admin/productos`). Las rutas viejas del catálogo redirigen a `/productos`.
- **Estado global**: `CarritoContext` (carrito, resumen y avisos de stock) y `DeseosContext` (favoritos).
- **Servicios**: `carritoService`, `adminService`, `deseosService` y `envioService` concentran las llamadas a la API y agregan el token JWT.
- **Sesión**: el token de acceso y el de renovación se guardan en `localStorage`. Si el de acceso vence, se renueva con `/api/auth/token/refresh/`.
- **Menú** (`MenuPrincipal.jsx`): Inicio, Productos, Categorías, Por edad, Por película, Ofertas y Combos. Las opciones salen de la base.
- **Panel de administración** (`AdminDashboard.jsx`): pestañas de catálogo, combos, compras, promociones (con el monto de envío gratis), cupones y reporte de ventas.

## 5. Endpoints de la API

Todas las rutas empiezan con `/api/`. La documentación interactiva está en `/api/swagger/`.

Acceso: **Público** (sin iniciar sesión), **Cliente** (usuario autenticado), **Admin** (usuario con `es_admin`).

| Método | Ruta | Acceso | Descripción |
|---|---|---|---|
| POST | `usuarios/registro/` | Público | Registro de cliente |
| POST | `login/` | Público | Inicio de sesión con email y contraseña; devuelve los tokens |
| POST | `auth/token/refresh/` | Público | Renueva el token de acceso |
| GET, PATCH | `usuarios/perfil/`, `usuarios/{id}/` | Cliente | Perfil del usuario |
| GET | `productos/` | Público | Catálogo. Filtros: `search`, `categoria`, `edad`, `pelicula`, `precio_min`, `precio_max`, `en_stock`, `destacado` |
| GET | `productos/{id}/` | Público | Detalle de un producto |
| POST, PATCH, DELETE | `productos/`, `productos/{id}/` | Admin | Alta, edición y baja de productos |
| POST | `productos/{id}/reponer_stock/` | Admin | Reposición de stock (`pr_gestion_stock`) |
| POST | `productos/{id}/destacar/` | Admin | Marcar o desmarcar como destacado |
| GET | `productos/inventario_critico/` | Público | Vista `vista_inventario_critico` |
| GET | `productos/filtrar_sp/` | Público | Función `filtrar_productos` |
| GET | `categorias/` | Público | Categorías (`?con_productos=true`: solo las que tienen productos) |
| GET | `edades/`, `peliculas/` | Público | Rangos de edad y películas |
| GET, POST | `carrito/` | Cliente | Ver el carrito (`?con_avisos=true` incluye avisos de stock) y agregar productos |
| PATCH, DELETE | `carrito/{id_producto}/` | Cliente | Cambiar la cantidad o quitar un producto |
| POST | `carrito/agregar_combo/` | Cliente | Agregar un combo |
| DELETE | `carrito/limpiar/` | Cliente | Vaciar el carrito |
| GET, POST | `deseos/`, `deseos/toggle/` | Cliente | Favoritos |
| GET | `envios/cotizar/` | Público | Costo de envío por código postal |
| GET | `envios/configuracion/` | Público | Monto de envío gratis |
| PUT | `envios/configuracion/` | Admin | Cambiar el monto de envío gratis |
| POST | `cupones/validar/` | Público | Validar un cupón |
| GET | `ofertas/` | Público | Promociones vigentes |
| GET | `ofertas/combos/` | Público | Combos activos |
| POST, PATCH, DELETE | `ofertas/combos/`, `ofertas/combos/{id}/` | Admin | Gestión de combos |
| GET, POST | `resenas/` | Público / Cliente | Ver comentarios (`?producto=`) y comentar |
| POST | `ordenes/ordenes/crear_orden_usuario/` | Cliente | Crear la compra desde el carrito |
| GET | `ordenes/ordenes/historial/` | Cliente | Historial de compras |
| GET | `ordenes/ordenes/{id}/` | Cliente | Detalle de una compra |
| POST | `ordenes/ordenes/cancelar_orden_pendiente/` | Cliente | Cancelar una compra pendiente de pago |
| GET | `ordenes/ordenes/{id}/comprobante/` | Cliente / Admin | Comprobante de una compra pagada (HTML para ver, imprimir o guardar como PDF) |
| POST | `ordenes/ordenes/{id}/enviar_comprobante/` | Cliente / Admin | Enviar el comprobante al email del cliente |
| GET | `ordenes/ordenes/reporte_ventas/` | Admin | Reporte de ventas |
| POST | `pagos/pagos/crear-preferencia/` | Cliente | Crear el pago en Mercado Pago |
| POST | `pagos/pagos/verificar/` | Cliente | Consultar si la compra ya tiene un pago aprobado en Mercado Pago |
| POST | `pagos/pagos/confirmar-retorno/` | Público | Confirmar el pago al volver de Mercado Pago (se verifica con Mercado Pago) |
| POST | `pagos/pagos/webhook/` | Público | Notificación de Mercado Pago |
| GET | `ordenes/admin/` | Admin | Todas las compras (`?estado=`, `?buscar=`) |
| POST | `ordenes/admin/{id}/cambiar_estado/` | Admin | Cambiar el estado de una compra |
| GET, POST, PATCH, DELETE | `ofertas/admin/promociones/` | Admin | Gestión de promociones |
| GET, POST, PATCH, DELETE | `cupones/admin/` | Admin | Gestión de cupones |

## 6. Seguridad

- **Autenticación** con tokens JWT (vencen a la hora y se renuevan). Las contraseñas se guardan cifradas (PBKDF2).
- **Permisos**: el carrito, las compras y los favoritos exigen usuario autenticado; la gestión del catálogo, las compras, las promociones y los cupones exige `es_admin`. Un cliente solo ve sus propias compras y no puede modificarlas.
- **Pagos**: el estado de un pago siempre se consulta a Mercado Pago; lo que informa el navegador no se tiene en cuenta. El total, el envío y los precios de los combos los calcula el backend.
- **Datos sensibles**: contraseña de la base, credenciales de Mercado Pago y del email van en `backend/ecommerce/.env`, que no se sube al repositorio.

## 7. Pruebas

```bash
cd backend/ecommerce
python manage.py test
```

El ejecutor de pruebas (`ecommerce/test_runner.py`) crea una base PostgreSQL temporal con los scripts de `database/`, por lo que las pruebas también verifican los triggers y procedimientos. Las pruebas (`tests/test_flujo_compra.py`) cubren registro e inicio de sesión, catálogo y filtros, carrito y promociones, compra (stock, envío por código postal, envío gratis, retiro, cupones y cancelación), pagos con Mercado Pago simulado, comprobante (ver y enviar por email), comentarios, favoritos y el panel de administración.
