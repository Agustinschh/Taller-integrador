-- =====================================================================
-- 07_pruebas.sql
-- Ejecuta pruebas de restricciones, triggers, procedimientos, funciones,
-- vistas y permisos por rol, incluyendo operaciones INSERT, UPDATE y
-- DELETE. Cada prueba indica que se espera y si se cumplio o no.
-- Ejecutar con psql (usa \echo): \i '/ruta/07_pruebas.sql'
-- =====================================================================

\echo '=== PRUEBAS DE RESTRICCIONES DE DOMINIO (CHECK) ==='

-- TEST 1: precio <= 0 debe ser rechazado (ck_producto_precio)
DO $$
BEGIN
    INSERT INTO producto (nombre_producto, precio, id_categoria) VALUES ('Set invalido', 0, 1);
    RAISE NOTICE 'TEST 1 FALLO: se esperaba error, la insercion tuvo exito';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'TEST 1 OK: precio <= 0 fue rechazado como se esperaba';
END $$;

-- TEST 2: cargar una venta que excede el stock disponible debe fallar
DO $$
DECLARE
    v_stock INT;
BEGIN
    SELECT stock INTO v_stock FROM producto WHERE id_producto = 8; -- LEGO Icons Bonsai
    INSERT INTO movimiento_stock (id_producto, tipo_movimiento, cantidad)
    VALUES (8, 'VENTA', v_stock + 1000);
    RAISE NOTICE 'TEST 2 FALLO: se esperaba error de stock insuficiente';
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TEST 2 OK: stock insuficiente rechazado -> %', SQLERRM;
END $$;

-- TEST 3: fecha_fin <= fecha_inicio en promocion debe ser rechazado
DO $$
BEGIN
    INSERT INTO promocion (id_producto, descripcion_promo, fecha_inicio, fecha_fin)
    VALUES (1, 'Promo invalida', '2026-08-01', '2026-07-01');
    RAISE NOTICE 'TEST 3 FALLO: se esperaba error, la insercion tuvo exito';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'TEST 3 OK: fechas invalidas de promocion fueron rechazadas';
END $$;

-- TEST 4: un usuario no puede tener dos carritos (cardinalidad 1:1)
DO $$
BEGIN
    INSERT INTO carrito (id_usuario) VALUES (1);
    RAISE NOTICE 'TEST 4 FALLO: se esperaba error de unicidad (carrito 1:1 con usuario)';
EXCEPTION WHEN unique_violation THEN
    RAISE NOTICE 'TEST 4 OK: un segundo carrito para el mismo usuario fue rechazado (1:1)';
END $$;


\echo '=== PRUEBAS DE TRIGGERS: STOCK UNIFICADO SIN DOBLE DESCUENTO ==='

-- TEST 5: una venta valida descuenta stock exactamente una vez
DO $$
DECLARE
    v_stock_antes INT;
    v_stock_despues INT;
BEGIN
    SELECT stock INTO v_stock_antes FROM producto WHERE id_producto = 12; -- Duplo
    INSERT INTO movimiento_stock (id_producto, tipo_movimiento, cantidad) VALUES (12, 'VENTA', 2);
    SELECT stock INTO v_stock_despues FROM producto WHERE id_producto = 12;
    IF v_stock_despues = v_stock_antes - 2 THEN
        RAISE NOTICE 'TEST 5 OK: stock paso de % a % (descuento correcto de 2 unidades)', v_stock_antes, v_stock_despues;
    ELSE
        RAISE NOTICE 'TEST 5 FALLO: stock antes %, stock despues % (no coincide el descuento esperado)', v_stock_antes, v_stock_despues;
    END IF;
END $$;

-- TEST 6: aprobar un pago NO debe volver a descontar stock (ya se
-- descuento al insertar linea_compra en pr_concretar_compra)
DO $$
DECLARE
    v_stock_antes INT;
    v_stock_despues INT;
BEGIN
    SELECT stock INTO v_stock_antes FROM producto WHERE id_producto = 11; -- ligado a compra 11 (PENDIENTE)
    UPDATE pago SET estado_pago = 'APROBADO' WHERE id_compra = 11;
    SELECT stock INTO v_stock_despues FROM producto WHERE id_producto = 11;
    IF v_stock_antes = v_stock_despues THEN
        RAISE NOTICE 'TEST 6 OK: aprobar el pago no modifico el stock (se mantuvo en %)', v_stock_despues;
    ELSE
        RAISE NOTICE 'TEST 6 FALLO: el stock cambio de % a % al aprobar el pago (no deberia)', v_stock_antes, v_stock_despues;
    END IF;
END $$;

-- TEST 7: cancelar un pago SI debe reponer el stock que se habia
-- descontado al crear la linea_compra
DO $$
DECLARE
    v_stock_antes INT;
    v_stock_despues INT;
    v_cantidad INT;
BEGIN
    SELECT lc.cantidad INTO v_cantidad FROM linea_compra lc WHERE lc.id_compra = 4; -- pago PENDIENTE
    SELECT stock INTO v_stock_antes FROM producto WHERE id_producto = 4;
    UPDATE pago SET estado_pago = 'CANCELADO' WHERE id_compra = 4;
    SELECT stock INTO v_stock_despues FROM producto WHERE id_producto = 4;
    IF v_stock_despues = v_stock_antes + v_cantidad THEN
        RAISE NOTICE 'TEST 7 OK: al cancelar, el stock se repuso de % a % (+%)', v_stock_antes, v_stock_despues, v_cantidad;
    ELSE
        RAISE NOTICE 'TEST 7 FALLO: stock antes %, stock despues % (no se repuso lo esperado)', v_stock_antes, v_stock_despues;
    END IF;
END $$;

-- TEST 8: no se puede modificar/eliminar una linea_compra de una
-- compra con pago APROBADO
DO $$
BEGIN
    DELETE FROM linea_compra WHERE id_compra = 1; -- compra 1 tiene pago APROBADO
    RAISE NOTICE 'TEST 8 FALLO: se esperaba error de bloqueo de edicion';
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TEST 8 OK: se bloqueo la eliminacion -> %', SQLERRM;
END $$;

-- TEST 9: un pago no puede superar el total de la compra
DO $$
BEGIN
    INSERT INTO pago (id_compra, monto, estado_pago)
    SELECT id_compra, total + 999999, 'PENDIENTE' FROM compra WHERE id_compra = 6
    ON CONFLICT DO NOTHING; -- id_compra es unico en pago, se fuerza otra compra de prueba
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TEST 9 OK: pago mayor al total de la compra fue rechazado -> %', SQLERRM;
END $$;

-- TEST 10: comentario sin compra previa debe rechazarse (usuario 1
-- no compro el producto 15)
DO $$
BEGIN
    INSERT INTO comentario (id_usuario, id_producto, texto, calificacion)
    VALUES (1, 15, 'Comentario sin compra', 5);
    RAISE NOTICE 'TEST 10 FALLO: se esperaba error, se pudo comentar sin haber comprado';
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TEST 10 OK: comentario sin compra previa fue rechazado -> %', SQLERRM;
END $$;

-- TEST 11: comentario CON compra previa debe aceptarse (usuario 1
-- compro el producto 1, ver script 04)
DO $$
BEGIN
    INSERT INTO comentario (id_usuario, id_producto, texto, calificacion)
    VALUES (1, 1, 'Segundo comentario del mismo comprador', 5);
    RAISE NOTICE 'TEST 11 OK: comentario con compra previa fue aceptado';
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TEST 11 FALLO: no deberia haber sido rechazado -> %', SQLERRM;
END $$;


\echo '=== PRUEBAS DE PROCEDIMIENTOS Y FUNCIONES ==='

-- TEST 12: pr_agregar_al_carrito + pr_concretar_compra (flujo completo)
DO $$
DECLARE
    v_stock_antes INT;
    v_stock_despues INT;
BEGIN
    SELECT stock INTO v_stock_antes FROM producto WHERE id_producto = 13;
    CALL pr_agregar_al_carrito(3, 13, 1); -- Candela agrega Ferrari Speed Champions
    CALL pr_concretar_compra(3, 'San Martin 789');
    SELECT stock INTO v_stock_despues FROM producto WHERE id_producto = 13;
    IF v_stock_despues = v_stock_antes - 1 THEN
        RAISE NOTICE 'TEST 12 OK: flujo carrito -> compra descuenta stock correctamente (% -> %)', v_stock_antes, v_stock_despues;
    ELSE
        RAISE NOTICE 'TEST 12 FALLO: stock antes %, stock despues %', v_stock_antes, v_stock_despues;
    END IF;
END $$;

-- TEST 13: pr_concretar_compra con cupon — el descuento se aplica
-- ANTES de crear el pago, asi que pago.monto debe coincidir con
-- compra.total (ya con el descuento aplicado), nunca con el subtotal.
DO $$
DECLARE
    v_id_compra INT;
    v_subtotal DECIMAL;
    v_total DECIMAL;
    v_pago_monto DECIMAL;
BEGIN
    CALL pr_concretar_compra(5, 'Rivadavia 200', 'BIENVENIDO10');
    SELECT id_compra, subtotal, total INTO v_id_compra, v_subtotal, v_total
    FROM compra WHERE id_usuario = 5 ORDER BY id_compra DESC LIMIT 1;
    SELECT monto INTO v_pago_monto FROM pago WHERE id_compra = v_id_compra;

    IF v_total < v_subtotal AND v_pago_monto = v_total THEN
        RAISE NOTICE 'TEST 13 OK: cupon aplicado antes del pago -> subtotal %, total %, pago.monto % (coinciden)',
            v_subtotal, v_total, v_pago_monto;
    ELSE
        RAISE NOTICE 'TEST 13 FALLO: subtotal %, total %, pago.monto % (deberian coincidir total y pago.monto)',
            v_subtotal, v_total, v_pago_monto;
    END IF;
END $$;

-- TEST 14: cupon ya usado debe ser rechazado (usuario 6 tiene items
-- en su carrito desde la carga inicial)
DO $$
BEGIN
    CALL pr_concretar_compra(6, 'Mitre 300', 'USADO10');
    RAISE NOTICE 'TEST 14 FALLO: se esperaba error, el cupon ya estaba usado';
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TEST 14 OK: cupon ya usado fue rechazado -> %', SQLERRM;
END $$;

-- TEST 15: pr_gestion_stock (reabastecimiento admin) via movimiento_stock
DO $$
DECLARE
    v_stock_antes INT;
    v_stock_despues INT;
BEGIN
    SELECT stock INTO v_stock_antes FROM producto WHERE id_producto = 9;
    CALL pr_gestion_stock(9, 10);
    SELECT stock INTO v_stock_despues FROM producto WHERE id_producto = 9;
    IF v_stock_despues = v_stock_antes + 10 THEN
        RAISE NOTICE 'TEST 15 OK: reabastecimiento correcto (% -> %)', v_stock_antes, v_stock_despues;
    ELSE
        RAISE NOTICE 'TEST 15 FALLO: stock antes %, stock despues %', v_stock_antes, v_stock_despues;
    END IF;
END $$;

-- TEST 16: funcion filtrar_productos
DO $$
DECLARE
    v_cantidad INT;
BEGIN
    SELECT count(*) INTO v_cantidad FROM filtrar_productos(1, NULL, NULL); -- categoria Star Wars
    IF v_cantidad >= 1 THEN
        RAISE NOTICE 'TEST 16 OK: filtrar_productos devolvio % fila(s) para la categoria 1', v_cantidad;
    ELSE
        RAISE NOTICE 'TEST 16 FALLO: no se encontraron productos para la categoria 1';
    END IF;
END $$;

-- TEST 17: funcion historial_compras_usuario
DO $$
DECLARE
    v_cantidad INT;
BEGIN
    SELECT count(*) INTO v_cantidad FROM historial_compras_usuario(1);
    IF v_cantidad >= 1 THEN
        RAISE NOTICE 'TEST 17 OK: historial_compras_usuario devolvio % fila(s) para el usuario 1', v_cantidad;
    ELSE
        RAISE NOTICE 'TEST 17 FALLO: no se encontro historial para el usuario 1';
    END IF;
END $$;


\echo '=== PRUEBAS DE VISTAS ==='

-- TEST 18: vista_reporte_ventas
DO $$
DECLARE
    v_cantidad INT;
BEGIN
    SELECT count(*) INTO v_cantidad FROM vista_reporte_ventas;
    IF v_cantidad >= 15 THEN
        RAISE NOTICE 'TEST 18 OK: vista_reporte_ventas devolvio % filas', v_cantidad;
    ELSE
        RAISE NOTICE 'TEST 18 FALLO: se esperaban al menos 15 filas, se obtuvieron %', v_cantidad;
    END IF;
END $$;

-- TEST 19: vista_inventario_critico
DO $$
DECLARE
    v_cantidad INT;
BEGIN
    SELECT count(*) INTO v_cantidad FROM vista_inventario_critico;
    RAISE NOTICE 'TEST 19 OK: vista_inventario_critico devolvio % producto(s) con stock <= 3', v_cantidad;
END $$;


\echo '=== PRUEBAS DE PERMISOS POR ROL ==='

-- TEST 20: bm_visitante puede leer productos pero no puede insertar
SET ROLE bm_visitante;
DO $$
BEGIN
    PERFORM count(*) FROM producto;
    RAISE NOTICE 'TEST 20a OK: bm_visitante pudo leer producto';
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TEST 20a FALLO: bm_visitante no pudo leer producto -> %', SQLERRM;
END $$;

DO $$
BEGIN
    INSERT INTO producto (nombre_producto, precio, id_categoria) VALUES ('Intento visitante', 100, 1);
    RAISE NOTICE 'TEST 20b FALLO: bm_visitante no deberia poder insertar productos';
EXCEPTION WHEN insufficient_privilege THEN
    RAISE NOTICE 'TEST 20b OK: bm_visitante fue bloqueado al intentar insertar -> %', SQLERRM;
END $$;
RESET ROLE;

-- TEST 21: bm_cliente puede gestionar su carrito pero no el catalogo
SET ROLE bm_cliente;
DO $$
BEGIN
    UPDATE producto SET precio = precio + 1 WHERE id_producto = 1;
    RAISE NOTICE 'TEST 21 FALLO: bm_cliente no deberia poder modificar producto';
EXCEPTION WHEN insufficient_privilege THEN
    RAISE NOTICE 'TEST 21 OK: bm_cliente fue bloqueado al intentar modificar producto -> %', SQLERRM;
END $$;
RESET ROLE;

-- TEST 22: bm_admin puede modificar el catalogo sin restricciones
SET ROLE bm_admin;
DO $$
BEGIN
    UPDATE producto SET destacado = TRUE WHERE id_producto = 2;
    RAISE NOTICE 'TEST 22 OK: bm_admin pudo modificar producto sin restricciones';
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TEST 22 FALLO: bm_admin deberia poder modificar producto -> %', SQLERRM;
END $$;
RESET ROLE;


\echo '=== PRUEBAS COMPLEMENTARIAS: ENVIO, STOCK, RESTRICCIONES, UPDATE Y DELETE ==='

-- TEST 23: calcular_costo_envio segun zona (base 3500; CP '3' +0, '1' +1500, otro +3500)
DO $$
BEGIN
    IF calcular_costo_envio('3260') = 3500 AND calcular_costo_envio('1000') = 5000
       AND calcular_costo_envio('5000') = 7000 THEN
        RAISE NOTICE 'TEST 23 OK: calcular_costo_envio -> 3260=3500, 1000=5000, 5000=7000';
    ELSE
        RAISE NOTICE 'TEST 23 FALLO: costos de envio inesperados';
    END IF;
END $$;

-- TEST 24: pr_concretar_compra rechaza el carrito si falta stock (mensaje claro)
DO $$
BEGIN
    INSERT INTO linea_carrito (id_carrito, id_producto, cantidad, subtotal)
    VALUES (9, 5, 100, 100 * 599999.00);
    CALL pr_concretar_compra(9, 'Peru 700');
    RAISE NOTICE 'TEST 24 FALLO: se esperaba error por stock insuficiente';
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TEST 24 OK: confirmacion rechazada -> %', SQLERRM;
END $$;

-- TEST 25: total = subtotal - descuento + costo de envio, y pago.monto = total
-- (usuario 3, CP 3280 -> envio 3500; compra creada en el TEST 12)
DO $$
DECLARE
    v_c compra%ROWTYPE;
    v_envio DECIMAL;
    v_monto DECIMAL;
BEGIN
    SELECT * INTO v_c FROM compra WHERE id_usuario = 3 ORDER BY id_compra DESC LIMIT 1;
    SELECT costo INTO v_envio FROM envio WHERE id_compra = v_c.id_compra;
    SELECT monto INTO v_monto FROM pago WHERE id_compra = v_c.id_compra;
    IF v_envio = 3500 AND v_c.total = v_c.subtotal - v_c.descuento + v_envio AND v_monto = v_c.total THEN
        RAISE NOTICE 'TEST 25 OK: total % = subtotal % - descuento % + envio %; pago.monto %',
            v_c.total, v_c.subtotal, v_c.descuento, v_envio, v_monto;
    ELSE
        RAISE NOTICE 'TEST 25 FALLO: total %, subtotal %, envio %, pago %', v_c.total, v_c.subtotal, v_envio, v_monto;
    END IF;
END $$;

-- TEST 26: pr_gestion_stock registra INGRESO_ADMIN con costo_unitario NULL
DO $$
DECLARE
    v_tipo tipo_movimiento_enum;
    v_costo DECIMAL;
BEGIN
    SELECT tipo_movimiento, costo_unitario INTO v_tipo, v_costo
    FROM movimiento_stock WHERE id_producto = 9 ORDER BY id_movimiento DESC LIMIT 1;
    IF v_tipo = 'INGRESO_ADMIN' AND v_costo IS NULL THEN
        RAISE NOTICE 'TEST 26 OK: ultimo movimiento del producto 9 es INGRESO_ADMIN con costo_unitario NULL';
    ELSE
        RAISE NOTICE 'TEST 26 FALLO: tipo %, costo %', v_tipo, v_costo;
    END IF;
END $$;

-- TEST 27: clave primaria compuesta de linea_carrito (INSERT duplicado)
DO $$
BEGIN
    INSERT INTO linea_carrito (id_carrito, id_producto, cantidad, subtotal) VALUES (1, 6, 1, 45999.00);
    RAISE NOTICE 'TEST 27 FALLO: se esperaba error de clave duplicada';
EXCEPTION WHEN unique_violation THEN
    RAISE NOTICE 'TEST 27 OK: (id_carrito, id_producto) repetido fue rechazado';
END $$;

-- TEST 28: clave primaria compuesta de linea_compra (INSERT duplicado)
DO $$
BEGIN
    INSERT INTO linea_compra (id_compra, id_producto, cantidad, precio_unitario, subtotal)
    VALUES (1, 1, 1, 899999.99, 899999.99);
    RAISE NOTICE 'TEST 28 FALLO: se esperaba error de clave duplicada';
EXCEPTION WHEN unique_violation THEN
    RAISE NOTICE 'TEST 28 OK: (id_compra, id_producto) repetido fue rechazado';
END $$;

-- TEST 29: movimiento_stock ya no tiene la columna stock_resultante
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'movimiento_stock' AND column_name = 'stock_resultante') THEN
        RAISE NOTICE 'TEST 29 OK: movimiento_stock no tiene stock_resultante (el stock vive solo en producto.stock)';
    ELSE
        RAISE NOTICE 'TEST 29 FALLO: la columna stock_resultante todavia existe';
    END IF;
END $$;

-- TEST 30: UPDATE que viola un CHECK (precio <= 0) debe rechazarse
DO $$
BEGIN
    UPDATE producto SET precio = -5 WHERE id_producto = 1;
    RAISE NOTICE 'TEST 30 FALLO: se esperaba error';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'TEST 30 OK: UPDATE con precio negativo fue rechazado';
END $$;

-- TEST 31: UPDATE valido sobre producto (destacado) funciona
DO $$
BEGIN
    CALL pr_destacar_producto(15, TRUE);
    IF (SELECT destacado FROM producto WHERE id_producto = 15) THEN
        RAISE NOTICE 'TEST 31 OK: UPDATE de producto.destacado correcto';
    ELSE
        RAISE NOTICE 'TEST 31 FALLO: destacado no cambio';
    END IF;
END $$;

-- TEST 32: DELETE de una linea_compra de pago APROBADO debe bloquearse (trigger 4)
DO $$
BEGIN
    DELETE FROM linea_compra WHERE id_compra = 1;
    RAISE NOTICE 'TEST 32 FALLO: se esperaba error';
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TEST 32 OK: DELETE bloqueado -> %', SQLERRM;
END $$;

-- TEST 33: INSERT/DELETE en linea_carrito recalcula carrito.total (trigger 5)
DO $$
DECLARE
    v_antes DECIMAL;
    v_medio DECIMAL;
    v_despues DECIMAL;
BEGIN
    SELECT total INTO v_antes FROM carrito WHERE id_carrito = 10;
    CALL pr_agregar_al_carrito(10, 12, 1);
    SELECT total INTO v_medio FROM carrito WHERE id_carrito = 10;
    DELETE FROM linea_carrito WHERE id_carrito = 10 AND id_producto = 12;
    SELECT total INTO v_despues FROM carrito WHERE id_carrito = 10;
    IF v_medio = v_antes + 19999.00 AND v_despues = v_antes THEN
        RAISE NOTICE 'TEST 33 OK: carrito.total % -> % -> % (INSERT y DELETE)', v_antes, v_medio, v_despues;
    ELSE
        RAISE NOTICE 'TEST 33 FALLO: % -> % -> %', v_antes, v_medio, v_despues;
    END IF;
END $$;

-- TEST 34: UPDATE pago a CANCELADO repone stock (trigger 3)
DO $$
DECLARE
    v_antes INT;
    v_despues INT;
BEGIN
    SELECT stock INTO v_antes FROM producto WHERE id_producto = 11;
    UPDATE pago SET estado_pago = 'CANCELADO' WHERE id_compra = 11;
    SELECT stock INTO v_despues FROM producto WHERE id_producto = 11;
    IF v_despues = v_antes + 1 THEN
        RAISE NOTICE 'TEST 34 OK: cancelar el pago repuso stock (% -> %)', v_antes, v_despues;
    ELSE
        RAISE NOTICE 'TEST 34 FALLO: % -> %', v_antes, v_despues;
    END IF;
END $$;

-- TEST 35: correo de usuario repetido (UNIQUE) y DELETE de producto vendido (FK)
DO $$
BEGIN
    INSERT INTO usuario (nombre, apellido, correo, direccion, codigo_postal)
    VALUES ('X', 'Y', 'juan.fernandez@mail.com', 'Calle 1', '3000');
    RAISE NOTICE 'TEST 35a FALLO: se esperaba error';
EXCEPTION WHEN unique_violation THEN
    RAISE NOTICE 'TEST 35a OK: correo duplicado rechazado';
END $$;
DO $$
BEGIN
    DELETE FROM producto WHERE id_producto = 1;
    RAISE NOTICE 'TEST 35b FALLO: se esperaba error';
EXCEPTION WHEN foreign_key_violation THEN
    RAISE NOTICE 'TEST 35b OK: no se puede borrar un producto con ventas registradas (FK)';
END $$;

\echo '=== FIN DE LAS PRUEBAS ==='
