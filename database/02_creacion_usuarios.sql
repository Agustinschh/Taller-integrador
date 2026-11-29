-- =====================================================================
-- 02_creacion_usuarios.sql
-- Crea los tres perfiles de acceso al sistema,
-- bm_admin (puede hacer todo), 
-- bm_cliente (puede comprar, comentar y manejar su carrito, pero no tocar el catálogo)
-- y bm_visitante (solo puede mirar productos).
-- =====================================================================


DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'bm_admin') THEN
        EXECUTE 'DROP OWNED BY bm_admin';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'bm_cliente') THEN
        EXECUTE 'DROP OWNED BY bm_cliente';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'bm_visitante') THEN
        EXECUTE 'DROP OWNED BY bm_visitante';
    END IF;
END $$;

DROP ROLE IF EXISTS bm_admin;
DROP ROLE IF EXISTS bm_cliente;
DROP ROLE IF EXISTS bm_visitante;

-- Rol administrador: control total sobre catalogo, stock, compras y clientes
CREATE ROLE bm_admin LOGIN PASSWORD 'admin_2025';
GRANT CONNECT ON DATABASE postgres TO bm_admin;
GRANT USAGE ON SCHEMA public TO bm_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO bm_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO bm_admin;

-- Rol cliente autenticado: puede navegar, comprar, comentar y gestionar
-- su propio carrito, pero no puede tocar catalogo ni stock directamente
CREATE ROLE bm_cliente LOGIN PASSWORD 'cliente_2025';
GRANT CONNECT ON DATABASE postgres TO bm_cliente;
GRANT USAGE ON SCHEMA public TO bm_cliente;
GRANT SELECT ON producto, categoria, edad, pelicula, promocion, cupon TO bm_cliente;
GRANT SELECT ON combo, linea_combo, configuracion_envio TO bm_cliente;
GRANT SELECT, INSERT, DELETE ON favorito TO bm_cliente;
GRANT SELECT, INSERT, UPDATE, DELETE ON carrito, linea_carrito TO bm_cliente;
GRANT SELECT, INSERT ON compra, linea_compra, pago, envio, comentario TO bm_cliente;
GRANT SELECT, UPDATE ON usuario TO bm_cliente;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO bm_cliente;

-- Rol visitante: solo lectura del catalogo publico
CREATE ROLE bm_visitante LOGIN PASSWORD 'visitante_2025';
GRANT CONNECT ON DATABASE postgres TO bm_visitante;
GRANT USAGE ON SCHEMA public TO bm_visitante;
GRANT SELECT ON producto, categoria, edad, pelicula, promocion, comentario TO bm_visitante;
GRANT SELECT ON combo, linea_combo, configuracion_envio TO bm_visitante;


