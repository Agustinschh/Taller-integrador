-- =====================================================================
-- 01_creacion_bbdd_reglas_controles.sql
-- Construye la base del sistema: crea las 19 tablas, define las claves
-- primarias, las claves foraneas y las restricciones necesarias.
--
-- Parte del modelo aprobado en Base de Datos (15 tablas) y lo amplia con
-- lo necesario para que funcione el ecommerce:
--   * Columnas nuevas en usuario, categoria, producto, compra, pago,
--     envio y promocion (marcadas con "Agregado para el ecommerce").
--   * Tablas nuevas: favorito, combo, linea_combo, configuracion_envio.
-- =====================================================================

DROP SCHEMA IF EXISTS public CASCADE;
CREATE SCHEMA public;


CREATE TYPE tipo_movimiento_enum AS ENUM (
    'INGRESO', 'INGRESO_ADMIN', 'VENTA', 'DEVOLUCION_CANCELACION', 'AJUSTE'
);
CREATE TYPE estado_pago_enum AS ENUM (
    'PENDIENTE', 'APROBADO', 'CANCELADO'
);
CREATE TYPE envio_estado_enum AS ENUM (
    'PREPARACION', 'EN_CAMINO', 'ENTREGADO'
);


CREATE TABLE usuario (
    id_usuario      SERIAL PRIMARY KEY,
    nombre          VARCHAR(50)  NOT NULL,
    apellido        VARCHAR(50)  NOT NULL,
    correo          VARCHAR(100) NOT NULL UNIQUE,
    direccion       VARCHAR(150) NOT NULL,
    codigo_postal   VARCHAR(10)  NOT NULL,
    es_admin        BOOLEAN      NOT NULL DEFAULT FALSE,
    -- Agregado para el ecommerce: inicio de sesion
    contrasena      VARCHAR(128) NOT NULL DEFAULT '',
    ultimo_acceso   TIMESTAMP,
    activo          BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT ck_usuario_correo CHECK (correo ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

CREATE TABLE categoria (
    id_categoria    SERIAL PRIMARY KEY,
    nombre_categoria VARCHAR(50) NOT NULL UNIQUE,
    descripcion     VARCHAR(200),
    -- Agregado para el ecommerce: ocultar categorias sin borrarlas
    activo          BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE pelicula (
    id_pelicula     SERIAL PRIMARY KEY,
    nombre_pelicula VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE edad (
    id_edad         SERIAL PRIMARY KEY,
    rango           VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE cupon (
    id_cupon            SERIAL PRIMARY KEY,
    codigo              VARCHAR(30) NOT NULL UNIQUE,
    porcentaje          DECIMAL(5,2) NOT NULL,
    usado               BOOLEAN NOT NULL DEFAULT FALSE,
    fecha_vencimiento   TIMESTAMP NOT NULL,
    CONSTRAINT ck_cupon_porcentaje CHECK (porcentaje > 0 AND porcentaje <= 100)
);


CREATE TABLE producto (
    id_producto     SERIAL PRIMARY KEY,
    nombre_producto VARCHAR(100) NOT NULL,
    descripcion     VARCHAR(300),
    precio          DECIMAL(10,2) NOT NULL,
    stock           INT NOT NULL DEFAULT 0,
    destacado       BOOLEAN NOT NULL DEFAULT FALSE,
    id_categoria    INT NOT NULL REFERENCES categoria(id_categoria),
    id_edad         INT REFERENCES edad(id_edad),
    id_pelicula     INT REFERENCES pelicula(id_pelicula),
    -- Agregado para el ecommerce: foto, alta/baja logica y fecha de alta
    imagen          VARCHAR(255),
    activo          BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_alta      TIMESTAMP NOT NULL DEFAULT now(),
    -- Reemplaza al antiguo "Trigger 6: Control de Precios Coherentes"
    CONSTRAINT ck_producto_precio CHECK (precio > 0),
    -- Reemplaza al antiguo "Trigger 4: Control de Stock Positivo"
    CONSTRAINT ck_producto_stock CHECK (stock >= 0)
);


CREATE TABLE carrito (
    id_carrito      SERIAL PRIMARY KEY,
    id_usuario      INT NOT NULL UNIQUE REFERENCES usuario(id_usuario),
    total           DECIMAL(10,2) NOT NULL DEFAULT 0,
    CONSTRAINT ck_carrito_total CHECK (total >= 0)
);

CREATE TABLE linea_carrito (
    id_carrito       INT NOT NULL REFERENCES carrito(id_carrito) ON DELETE CASCADE,
    id_producto      INT NOT NULL REFERENCES producto(id_producto),
    cantidad         INT NOT NULL,
    subtotal         DECIMAL(10,2) NOT NULL,
    CONSTRAINT ck_linea_carrito_cantidad CHECK (cantidad > 0),
    CONSTRAINT ck_linea_carrito_subtotal CHECK (subtotal >= 0),
    CONSTRAINT pk_linea_carrito PRIMARY KEY (id_carrito, id_producto)
);


CREATE TABLE compra (
    id_compra   SERIAL PRIMARY KEY,
    fecha       TIMESTAMP NOT NULL DEFAULT now(),
    id_usuario  INT NOT NULL REFERENCES usuario(id_usuario),
    subtotal    DECIMAL(10,2) NOT NULL,
    descuento   DECIMAL(10,2) NOT NULL DEFAULT 0,
    total       DECIMAL(10,2) NOT NULL,
    id_cupon    INT REFERENCES cupon(id_cupon),
    -- Agregado para el ecommerce: seguimiento de la compra por el administrador
    estado      VARCHAR(20) NOT NULL DEFAULT 'pendiente',
    CONSTRAINT ck_compra_subtotal CHECK (subtotal >= 0),
    CONSTRAINT ck_compra_descuento CHECK (descuento >= 0),
    CONSTRAINT ck_compra_total CHECK (total >= 0),
    CONSTRAINT ck_compra_estado CHECK (estado IN ('pendiente', 'pagado', 'procesando', 'enviado', 'entregado', 'cancelado'))
);

CREATE TABLE movimiento_stock (
    id_movimiento     SERIAL PRIMARY KEY,
    id_producto       INT NOT NULL REFERENCES producto(id_producto),
    id_compra         INT REFERENCES compra(id_compra),
    tipo_movimiento   tipo_movimiento_enum NOT NULL,
    cantidad          INT NOT NULL,
    costo_unitario    DECIMAL(10,2),
    fecha_movimiento  TIMESTAMP NOT NULL DEFAULT now(),
    CONSTRAINT ck_movimiento_cantidad CHECK (cantidad > 0)
);

CREATE TABLE linea_compra (
    id_compra        INT NOT NULL REFERENCES compra(id_compra),
    id_producto      INT NOT NULL REFERENCES producto(id_producto),
    cantidad         INT NOT NULL,
    precio_unitario  DECIMAL(10,2) NOT NULL,
    subtotal         DECIMAL(10,2) NOT NULL,
    CONSTRAINT ck_linea_compra_cantidad CHECK (cantidad > 0),
    CONSTRAINT ck_linea_compra_precio CHECK (precio_unitario > 0),
    CONSTRAINT ck_linea_compra_subtotal CHECK (subtotal >= 0),
    CONSTRAINT pk_linea_compra PRIMARY KEY (id_compra, id_producto)
);

CREATE TABLE pago (
    id_pago       SERIAL PRIMARY KEY,
    id_compra     INT NOT NULL UNIQUE REFERENCES compra(id_compra),
    monto         DECIMAL(10,2) NOT NULL,
    metodo_pago   VARCHAR(20) NOT NULL DEFAULT 'MERCADOPAGO',
    estado_pago   estado_pago_enum NOT NULL DEFAULT 'PENDIENTE',
    -- Agregado para el ecommerce: datos que devuelve Mercado Pago
    fecha_pago         TIMESTAMP NOT NULL DEFAULT now(),
    id_preferencia_mp  VARCHAR(100),
    id_pago_mp         VARCHAR(100),
    tipo_pago_mp       VARCHAR(50),
    CONSTRAINT ck_pago_monto CHECK (monto > 0),
    CONSTRAINT ck_pago_metodo CHECK (metodo_pago = 'MERCADOPAGO')
);

CREATE TABLE envio (
    id_envio          SERIAL PRIMARY KEY,
    id_compra         INT NOT NULL UNIQUE REFERENCES compra(id_compra),
    direccion_destino VARCHAR(150) NOT NULL,
    costo             DECIMAL(10,2) NOT NULL DEFAULT 0,
    envio_estado      envio_estado_enum NOT NULL DEFAULT 'PREPARACION',
    -- Agregado para el ecommerce: envio a domicilio o retiro en el local
    tipo_entrega      VARCHAR(20) NOT NULL DEFAULT 'delivery',
    -- Agregado para el ecommerce: datos de la direccion de envio a domicilio
    -- (vacios cuando se retira en el local)
    departamento      VARCHAR(30),
    localidad         VARCHAR(80),
    provincia         VARCHAR(50),
    codigo_postal     VARCHAR(10),
    CONSTRAINT ck_envio_costo CHECK (costo >= 0),
    CONSTRAINT ck_envio_tipo_entrega CHECK (tipo_entrega IN ('delivery', 'retiro'))
);



CREATE TABLE comentario (
    id_comentario  SERIAL PRIMARY KEY,
    id_usuario     INT NOT NULL REFERENCES usuario(id_usuario),
    id_producto    INT NOT NULL REFERENCES producto(id_producto),
    texto          VARCHAR(300) NOT NULL,
    calificacion   INT NOT NULL,
    fecha          TIMESTAMP NOT NULL DEFAULT now(),
    CONSTRAINT ck_comentario_calificacion CHECK (calificacion BETWEEN 1 AND 5)
);

CREATE TABLE promocion (
    id_promo         SERIAL PRIMARY KEY,
    id_producto      INT REFERENCES producto(id_producto),
    descripcion_promo VARCHAR(200) NOT NULL,
    fecha_inicio     TIMESTAMP NOT NULL,
    fecha_fin        TIMESTAMP NOT NULL,
    -- Agregado para el ecommerce: cuanto descuenta la promocion y si esta vigente
    porcentaje_descuento INT NOT NULL DEFAULT 0,
    activo           BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT ck_promocion_fechas CHECK (fecha_fin > fecha_inicio),
    CONSTRAINT ck_promocion_porcentaje CHECK (porcentaje_descuento BETWEEN 0 AND 100)
);


-- ---------------------------------------------------------------------
-- Tablas agregadas para el ecommerce
-- ---------------------------------------------------------------------

-- Productos favoritos de cada usuario (requerimiento: seccion de favoritos)
CREATE TABLE favorito (
    id_favorito    SERIAL PRIMARY KEY,
    id_usuario     INT NOT NULL REFERENCES usuario(id_usuario) ON DELETE CASCADE,
    id_producto    INT NOT NULL REFERENCES producto(id_producto) ON DELETE CASCADE,
    fecha          TIMESTAMP NOT NULL DEFAULT now(),
    CONSTRAINT uq_favorito_usuario_producto UNIQUE (id_usuario, id_producto)
);

-- Combos armados por el administrador (requerimiento: combos)
CREATE TABLE combo (
    id_combo       SERIAL PRIMARY KEY,
    nombre         VARCHAR(200) NOT NULL,
    descripcion    TEXT,
    precio         DECIMAL(10,2) NOT NULL,
    imagen         VARCHAR(255),
    imagen_url     VARCHAR(500),
    tema           VARCHAR(100) NOT NULL DEFAULT 'Especial',
    activo         BOOLEAN NOT NULL DEFAULT TRUE,
    destacado      BOOLEAN NOT NULL DEFAULT FALSE,
    fecha_alta     TIMESTAMP NOT NULL DEFAULT now(),
    CONSTRAINT ck_combo_precio CHECK (precio > 0)
);

-- Productos que forman cada combo
CREATE TABLE linea_combo (
    id_linea_combo SERIAL PRIMARY KEY,
    id_combo       INT NOT NULL REFERENCES combo(id_combo) ON DELETE CASCADE,
    id_producto    INT NOT NULL REFERENCES producto(id_producto) ON DELETE CASCADE,
    cantidad       INT NOT NULL DEFAULT 1,
    CONSTRAINT ck_linea_combo_cantidad CHECK (cantidad > 0),
    CONSTRAINT uq_linea_combo_producto UNIQUE (id_combo, id_producto)
);

-- Monto a partir del cual el envio es gratis (requerimiento: monto configurable).
-- El costo base del envio lo calcula la funcion calcular_costo_envio().
CREATE TABLE configuracion_envio (
    id_configuracion   SERIAL PRIMARY KEY,
    monto_envio_gratis DECIMAL(10,2) NOT NULL DEFAULT 50000,
    CONSTRAINT ck_configuracion_monto CHECK (monto_envio_gratis >= 0)
);

INSERT INTO configuracion_envio (monto_envio_gratis) VALUES (50000);
