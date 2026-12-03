# Base de datos de Bloque Mundo

Scripts de PostgreSQL de la base `bloque_mundo`. Parten del modelo aprobado en la materia Base de Datos (15 tablas, 7 triggers, 2 vistas, 3 funciones y 4 procedimientos) y lo amplían con lo necesario para que funcione el ecommerce.

## Scripts

| Script | Contenido |
|---|---|
| `01_creacion_bbdd_reglas_controles.sql` | Tablas, claves y restricciones (19 tablas) |
| `02_creacion_usuarios.sql` | Roles `bm_admin`, `bm_cliente` y `bm_visitante` |
| `03_creacion_triggers.sql` | 7 triggers |
| `04_insercion_datos.sql` | Datos de prueba del TP de Base de Datos |
| `05_vistas_consultas.sql` | Vistas `vista_reporte_ventas` y `vista_inventario_critico` |
| `06_stored_procedures_funciones.sql` | Funciones y procedimientos almacenados |
| `07_pruebas.sql` | Pruebas de restricciones, triggers y procedimientos (usa los datos del 04) |
| `08_catalogo_tienda.sql` | Catálogo real de la tienda: categorías, películas, edades, productos, promociones, cupones y combos |
| `09_direccion_envio.sql` | Agrega las columnas de la dirección de envío a una base creada antes de este cambio |

Orden para la tienda: 01, 03, 05, 06, 08 y después `python manage.py migrate` (crea las tablas internas de Django: sesiones, administración y permisos).

Si la base ya estaba creada desde antes de que se agregaran los datos de la dirección de envío, alcanza con ejecutar el 09 sobre ella (no borra datos).

Orden para las pruebas del TP de Base de Datos: 01, 02, 03, 04, 05, 06 y 07.

## Tablas del sistema

### carrito

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_carrito | INTEGER | No | autoincremental | PK |
| id_usuario | INTEGER | No | - | FK a usuario, Único |
| total | DECIMAL(10,2) | No | 0 | - |

### categoria

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_categoria | INTEGER | No | autoincremental | PK |
| nombre_categoria | VARCHAR(50) | No | - | Único |
| descripcion | VARCHAR(200) | Sí | - | - |
| activo | BOOLEAN | No | TRUE | - |

### combo

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_combo | INTEGER | No | autoincremental | PK |
| nombre | VARCHAR(200) | No | - | - |
| descripcion | TEXT | Sí | - | - |
| precio | DECIMAL(10,2) | No | - | - |
| imagen | VARCHAR(255) | Sí | - | - |
| imagen_url | VARCHAR(500) | Sí | - | - |
| tema | VARCHAR(100) | No | 'Especial' | - |
| activo | BOOLEAN | No | TRUE | - |
| destacado | BOOLEAN | No | FALSE | - |
| fecha_alta | TIMESTAMP | No | now() | - |

### comentario

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_comentario | INTEGER | No | autoincremental | PK |
| id_usuario | INTEGER | No | - | FK a usuario |
| id_producto | INTEGER | No | - | FK a producto |
| texto | VARCHAR(300) | No | - | - |
| calificacion | INTEGER | No | - | - |
| fecha | TIMESTAMP | No | now() | - |

### compra

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_compra | INTEGER | No | autoincremental | PK |
| fecha | TIMESTAMP | No | now() | - |
| id_usuario | INTEGER | No | - | FK a usuario |
| subtotal | DECIMAL(10,2) | No | - | - |
| descuento | DECIMAL(10,2) | No | 0 | - |
| total | DECIMAL(10,2) | No | - | - |
| id_cupon | INTEGER | Sí | - | FK a cupon |
| estado | VARCHAR(20) | No | 'pendiente' | - |

### configuracion_envio

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_configuracion | INTEGER | No | autoincremental | PK |
| monto_envio_gratis | DECIMAL(10,2) | No | 50000 | - |

### cupon

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_cupon | INTEGER | No | autoincremental | PK |
| codigo | VARCHAR(30) | No | - | Único |
| porcentaje | DECIMAL(5,2) | No | - | - |
| usado | BOOLEAN | No | FALSE | - |
| fecha_vencimiento | TIMESTAMP | No | - | - |

### edad

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_edad | INTEGER | No | autoincremental | PK |
| rango | VARCHAR(20) | No | - | Único |

### envio

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_envio | INTEGER | No | autoincremental | PK |
| id_compra | INTEGER | No | - | FK a compra, Único |
| direccion_destino | VARCHAR(150) | No | - | - |
| costo | DECIMAL(10,2) | No | 0 | - |
| envio_estado | ENVIO_ESTADO_ENUM | No | 'PREPARACION' | - |
| tipo_entrega | VARCHAR(20) | No | 'delivery' | - |
| departamento | VARCHAR(30) | Sí | - | - |
| localidad | VARCHAR(80) | Sí | - | - |
| provincia | VARCHAR(50) | Sí | - | - |
| codigo_postal | VARCHAR(10) | Sí | - | - |

### favorito

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_favorito | INTEGER | No | autoincremental | PK |
| id_usuario | INTEGER | No | - | FK a usuario, Único |
| id_producto | INTEGER | No | - | FK a producto, Único |
| fecha | TIMESTAMP | No | now() | - |

### linea_carrito

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_carrito | INTEGER | No | - | PK, FK a carrito |
| id_producto | INTEGER | No | - | PK, FK a producto |
| cantidad | INTEGER | No | - | - |
| subtotal | DECIMAL(10,2) | No | - | - |

### linea_combo

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_linea_combo | INTEGER | No | autoincremental | PK |
| id_combo | INTEGER | No | - | FK a combo, Único |
| id_producto | INTEGER | No | - | FK a producto, Único |
| cantidad | INTEGER | No | 1 | - |

### linea_compra

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_compra | INTEGER | No | - | PK, FK a compra |
| id_producto | INTEGER | No | - | PK, FK a producto |
| cantidad | INTEGER | No | - | - |
| precio_unitario | DECIMAL(10,2) | No | - | - |
| subtotal | DECIMAL(10,2) | No | - | - |

### movimiento_stock

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_movimiento | INTEGER | No | autoincremental | PK |
| id_producto | INTEGER | No | - | FK a producto |
| id_compra | INTEGER | Sí | - | FK a compra |
| tipo_movimiento | TIPO_MOVIMIENTO_ENUM | No | - | - |
| cantidad | INTEGER | No | - | - |
| costo_unitario | DECIMAL(10,2) | Sí | - | - |
| fecha_movimiento | TIMESTAMP | No | now() | - |

### pago

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_pago | INTEGER | No | autoincremental | PK |
| id_compra | INTEGER | No | - | FK a compra, Único |
| monto | DECIMAL(10,2) | No | - | - |
| metodo_pago | VARCHAR(20) | No | 'MERCADOPAGO' | - |
| estado_pago | ESTADO_PAGO_ENUM | No | 'PENDIENTE' | - |
| fecha_pago | TIMESTAMP | No | now() | - |
| id_preferencia_mp | VARCHAR(100) | Sí | - | - |
| id_pago_mp | VARCHAR(100) | Sí | - | - |
| tipo_pago_mp | VARCHAR(50) | Sí | - | - |

### pelicula

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_pelicula | INTEGER | No | autoincremental | PK |
| nombre_pelicula | VARCHAR(50) | No | - | Único |

### producto

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_producto | INTEGER | No | autoincremental | PK |
| nombre_producto | VARCHAR(100) | No | - | - |
| descripcion | VARCHAR(300) | Sí | - | - |
| precio | DECIMAL(10,2) | No | - | - |
| stock | INTEGER | No | 0 | - |
| destacado | BOOLEAN | No | FALSE | - |
| id_categoria | INTEGER | No | - | FK a categoria |
| id_edad | INTEGER | Sí | - | FK a edad |
| id_pelicula | INTEGER | Sí | - | FK a pelicula |
| imagen | VARCHAR(255) | Sí | - | - |
| activo | BOOLEAN | No | TRUE | - |
| fecha_alta | TIMESTAMP | No | now() | - |

### promocion

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_promo | INTEGER | No | autoincremental | PK |
| id_producto | INTEGER | Sí | - | FK a producto |
| descripcion_promo | VARCHAR(200) | No | - | - |
| fecha_inicio | TIMESTAMP | No | - | - |
| fecha_fin | TIMESTAMP | No | - | - |
| porcentaje_descuento | INTEGER | No | 0 | - |
| activo | BOOLEAN | No | TRUE | - |

### usuario

| Columna | Tipo | Nulos | Default | Clave |
|---|---|---|---|---|
| id_usuario | INTEGER | No | autoincremental | PK |
| nombre | VARCHAR(50) | No | - | - |
| apellido | VARCHAR(50) | No | - | - |
| correo | VARCHAR(100) | No | - | Único |
| direccion | VARCHAR(150) | No | - | - |
| codigo_postal | VARCHAR(10) | No | - | - |
| es_admin | BOOLEAN | No | FALSE | - |
| contrasena | VARCHAR(128) | No | '' | - |
| ultimo_acceso | TIMESTAMP | Sí | - | - |
| activo | BOOLEAN | No | TRUE | - |

## Tablas internas de Django (no van en el DER)

Al ejecutar `python manage.py migrate`, Django crea sus propias tablas: `django_session`, `django_admin_log`, `django_content_type`, `django_migrations`, `auth_permission`, `auth_group` y `auth_group_permissions`. Son del framework y no forman parte del modelo de negocio.
