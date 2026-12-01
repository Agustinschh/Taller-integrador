# Base de datos de Bloque Mundo

Scripts de PostgreSQL de la base `bloque_mundo`. Parten del modelo aprobado en la materia Base de Datos (15 tablas, 7 triggers, 2 vistas, 3 funciones y 4 procedimientos) y lo amplían con lo necesario para que funcione el ecommerce.

## Scripts

| Script | Contenido | ¿Lo necesita la tienda? |
|---|---|---|
| `01_creacion_bbdd_reglas_controles.sql` | Tablas, claves y restricciones (19 tablas) | Sí |
| `02_creacion_usuarios.sql` | Roles `bm_admin`, `bm_cliente` y `bm_visitante` | No (Django se conecta con el usuario `postgres`) |
| `03_creacion_triggers.sql` | 7 triggers | Sí |
| `04_insercion_datos.sql` | Datos de prueba del TP de Base de Datos | No (usar el 08) |
| `05_vistas_consultas.sql` | Vistas `vista_reporte_ventas` y `vista_inventario_critico` | Sí |
| `06_stored_procedures_funciones.sql` | Funciones y procedimientos almacenados | Sí |
| `07_pruebas.sql` | Pruebas de restricciones, triggers y procedimientos (usa los datos del 04) | No |
| `08_catalogo_tienda.sql` | Catálogo real de la tienda: categorías, películas, edades, productos, promociones, cupones y combos | Sí |
| `09_direccion_envio.sql` | Agrega las columnas de la dirección de envío a una base creada antes de este cambio | Solo en una base que ya existía |

Orden para la tienda: 01, 03, 05, 06, 08 y después `python manage.py migrate` (crea las tablas internas de Django: sesiones, administración y permisos).

Si la base ya estaba creada desde antes de que se agregaran los datos de la dirección de envío, alcanza con ejecutar el 09 sobre ella (no borra datos).

Orden para las pruebas del TP de Base de Datos: 01, 02, 03, 04, 05, 06 y 07.

## Cambios respecto del modelo aprobado

Los triggers, vistas, funciones y procedimientos no cambiaron.

### Columnas agregadas

| Tabla | Columna | Tipo | Nulos | Default | Motivo |
|---|---|---|---|---|---|
| usuario | contrasena | VARCHAR(128) | No | '' | Inicio de sesión (se guarda cifrada) |
| usuario | ultimo_acceso | TIMESTAMP | Sí | - | Registro del último inicio de sesión |
| usuario | activo | BOOLEAN | No | TRUE | Dar de baja una cuenta sin borrarla |
| categoria | activo | BOOLEAN | No | TRUE | Ocultar categorías sin borrarlas |
| producto | imagen | VARCHAR(255) | Sí | - | Foto del producto (URL o archivo) |
| producto | activo | BOOLEAN | No | TRUE | Dar de baja un producto sin borrarlo |
| producto | fecha_alta | TIMESTAMP | No | now() | Ordenar por novedades |
| compra | estado | VARCHAR(20) | No | 'pendiente' | Seguimiento de la compra: pendiente, pagado, procesando, enviado, entregado, cancelado |
| pago | fecha_pago | TIMESTAMP | No | now() | Fecha del pago |
| pago | id_preferencia_mp | VARCHAR(100) | Sí | - | Identificador de la preferencia de Mercado Pago |
| pago | id_pago_mp | VARCHAR(100) | Sí | - | Identificador del pago en Mercado Pago |
| pago | tipo_pago_mp | VARCHAR(50) | Sí | - | Tipo de pago (tarjeta, dinero en cuenta, etc.) |
| envio | tipo_entrega | VARCHAR(20) | No | 'delivery' | Envío a domicilio ('delivery') o retiro en el local ('retiro') |
| envio | departamento | VARCHAR(30) | Sí | - | Piso o departamento de la dirección de envío (opcional) |
| envio | localidad | VARCHAR(80) | Sí | - | Localidad de la dirección de envío (vacía si se retira en el local) |
| envio | provincia | VARCHAR(50) | Sí | - | Provincia de la dirección de envío (vacía si se retira en el local) |
| envio | codigo_postal | VARCHAR(10) | Sí | - | Código postal del envío; con él se calcula el costo (vacío si se retira en el local) |
| promocion | porcentaje_descuento | INT | No | 0 | Cuánto descuenta la promoción (0 a 100) |
| promocion | activo | BOOLEAN | No | TRUE | Pausar una promoción sin borrarla |

### Tablas agregadas

| Tabla | Columnas | Relaciones | Motivo (requerimiento) |
|---|---|---|---|
| favorito | id_favorito (PK), id_usuario, id_producto, fecha | usuario 1:N favorito, producto 1:N favorito. Único (id_usuario, id_producto) | Sección de productos favoritos |
| combo | id_combo (PK), nombre, descripcion, precio, imagen, imagen_url, tema, activo, destacado, fecha_alta | - | Combos creados por el administrador |
| linea_combo | id_linea_combo (PK), id_combo, id_producto, cantidad | combo 1:N linea_combo, producto 1:N linea_combo. Único (id_combo, id_producto) | Productos que forman cada combo |
| configuracion_envio | id_configuracion (PK), monto_envio_gratis | - | Envío gratis a partir de un monto configurable |

### Restricciones agregadas

- `ck_compra_estado`: el estado de la compra solo puede ser uno de los seis valores listados.
- `ck_envio_tipo_entrega`: el tipo de entrega solo puede ser 'delivery' o 'retiro'.
- `ck_promocion_porcentaje`: el porcentaje de la promoción está entre 0 y 100.
- `ck_combo_precio`, `ck_linea_combo_cantidad`, `ck_configuracion_monto`: valores positivos.

### Tablas internas de Django (no van en el DER)

Al ejecutar `python manage.py migrate`, Django crea sus propias tablas: `django_session`, `django_admin_log`, `django_content_type`, `django_migrations`, `auth_permission`, `auth_group` y `auth_group_permissions`. Son del framework y no forman parte del modelo de negocio.
