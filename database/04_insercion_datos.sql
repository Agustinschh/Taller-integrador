-- =====================================================================
-- 04_insercion_datos.sql
-- Carga la base con datos de prueba.
-- =====================================================================


INSERT INTO categoria (nombre_categoria, descripcion) VALUES
 ('Star Wars', 'Sets con licencia Star Wars'),
 ('Ciudad', 'Sets de LEGO City'),
 ('Tecnica', 'LEGO Technic'),
 ('Icons', 'Sets de coleccion Icons'),
 ('Super Heroes', 'Marvel y DC'),
 ('Ninjago', 'Universo Ninjago'),
 ('Arquitectura', 'LEGO Architecture'),
 ('Friends', 'LEGO Friends'),
 ('Duplo', 'Primeras edades'),
 ('Harry Potter', 'Sets con licencia Harry Potter'),
 ('Minecraft', 'Sets con licencia Minecraft'),
 ('Ideas', 'LEGO Ideas'),
 ('Speed Champions', 'Autos de carrera'),
 ('Disney', 'Sets con licencia Disney'),
 ('Classic', 'Piezas libres clasicas');

INSERT INTO pelicula (nombre_pelicula) VALUES
 ('Star Wars: Episodio IV'),
 ('El Senor de los Anillos'),
 ('Batman'),
 ('Avengers: Endgame'),
 ('Harry Potter y la Piedra Filosofal'),
 ('Jurassic Park'),
 ('Minecraft: la Pelicula'),
 ('Ninjago: la Pelicula'),
 ('Indiana Jones'),
 ('Cars'),
 ('Frozen'),
 ('Spider-Man: No Way Home'),
 ('Los Increibles'),
 ('Toy Story'),
 ('Sin pelicula asociada');

INSERT INTO edad (rango) VALUES
 ('+2'), ('+4'), ('+6'), ('+8'), ('+9'), ('+10'), ('+12'), ('+14'),
 ('+16'), ('+18'), ('+3'), ('+5'), ('+7'), ('+11'), ('+13');

INSERT INTO cupon (codigo, porcentaje, usado, fecha_vencimiento) VALUES
 ('BIENVENIDO10', 10, FALSE, '2026-12-31'),
 ('VERANO15', 15, FALSE, '2026-03-01'),
 ('LEGO20', 20, FALSE, '2026-06-30'),
 ('BLACKFRIDAY', 30, FALSE, '2026-11-30'),
 ('CYBER25', 25, FALSE, '2026-07-15'),
 ('NAVIDAD10', 10, FALSE, '2026-12-25'),
 ('AMIGO5', 5, FALSE, '2026-12-31'),
 ('VENCIDO50', 50, FALSE, '2024-01-01'),
 ('USADO10', 10, TRUE, '2026-12-31'),
 ('OTONIO12', 12, FALSE, '2026-05-01'),
 ('PRIMAVERA8', 8, FALSE, '2026-10-01'),
 ('INVIERNO18', 18, FALSE, '2026-08-01'),
 ('MEGA40', 40, FALSE, '2026-09-01'),
 ('DESCUENTO5', 5, FALSE, '2026-12-31'),
 ('FLASH10', 10, FALSE, '2026-04-01');


INSERT INTO usuario (nombre, apellido, correo, direccion, codigo_postal, es_admin) VALUES
 ('Juan', 'Fernandez', 'juan.fernandez@mail.com', 'Av. Siempre Viva 123', '3260', TRUE),
 ('Agustin', 'Scheffler', 'agustin.scheffler@mail.com', 'Calle Falsa 456', '3200', TRUE),
 ('Candela', 'Rojas', 'candela.rojas@mail.com', 'San Martin 789', '3280', FALSE),
 ('Maria', 'Gomez', 'maria.gomez@mail.com', 'Belgrano 100', '3100', FALSE),
 ('Pedro', 'Lopez', 'pedro.lopez@mail.com', 'Rivadavia 200', '2000', FALSE),
 ('Lucia', 'Diaz', 'lucia.diaz@mail.com', 'Mitre 300', '5000', FALSE),
 ('Martin', 'Perez', 'martin.perez@mail.com', 'Sarmiento 400', '1900', FALSE),
 ('Sofia', 'Garcia', 'sofia.garcia@mail.com', 'Cordoba 500', '1000', FALSE),
 ('Diego', 'Martinez', 'diego.martinez@mail.com', '9 de Julio 600', '4000', FALSE),
 ('Valentina', 'Sanchez', 'valentina.sanchez@mail.com', 'Peru 700', '8300', FALSE),
 ('Nicolas', 'Romero', 'nicolas.romero@mail.com', 'Chile 800', '3400', FALSE),
 ('Camila', 'Torres', 'camila.torres@mail.com', 'Brasil 900', '3500', FALSE),
 ('Federico', 'Alvarez', 'federico.alvarez@mail.com', 'Uruguay 111', '3600', FALSE),
 ('Julieta', 'Ramirez', 'julieta.ramirez@mail.com', 'Colombia 222', '3700', FALSE),
 ('Tomas', 'Flores', 'tomas.flores@mail.com', 'Bolivia 333', '3800', FALSE);


INSERT INTO producto (nombre_producto, descripcion, precio, destacado, id_categoria, id_edad, id_pelicula) VALUES
 ('Millennium Falcon', 'Nave icónica de Star Wars', 899999.99, TRUE, 1, 7, 1),
 ('Torre de Barad-dur', 'Set de coleccion LOTR', 459999.00, TRUE, 4, 9, 2),
 ('Batmobile Tumbler', 'Batimovil escala coleccionista', 269999.00, TRUE, 5, 8, 3),
 ('Avengers Tower', 'Torre de los Vengadores', 349999.00, FALSE, 5, 9, 4),
 ('Castillo de Hogwarts', 'Castillo completo de Harry Potter', 599999.00, TRUE, 10, 10, 5),
 ('Jeep de Rescate', 'Vehiculo todoterreno LEGO City', 45999.00, FALSE, 2, 6, NULL),
 ('Excavadora Technic', 'Maquinaria pesada articulada', 129999.00, FALSE, 3, 9, NULL),
 ('LEGO Icons Bonsai', 'Arbol bonsai decorativo', 49999.00, FALSE, 4, 12, NULL),
 ('Casa del Arbol Ninjago', 'Base de entrenamiento ninja', 189999.00, FALSE, 6, 8, 8),
 ('Estudio Central Friends', 'Estudio musical de Heartlake City', 99999.00, FALSE, 8, 8, NULL),
 ('Casa Familiar Minecraft', 'Refugio de superviviente', 89999.00, FALSE, 11, 8, 7),
 ('Bloques Duplo Iniciales', 'Set de piezas grandes para bebes', 19999.00, FALSE, 9, 2, NULL),
 ('Ferrari Speed Champions', 'Auto de carrera a escala', 39999.00, FALSE, 13, 7, NULL),
 ('Castillo de Cenicienta', 'Palacio de Disney Princess', 279999.00, FALSE, 14, 8, NULL),
 ('Caja de Ladrillos Classic', 'Piezas libres para construir', 29999.00, FALSE, 15, 4, NULL);



INSERT INTO movimiento_stock (id_producto, tipo_movimiento, cantidad, costo_unitario) VALUES
 (1, 'INGRESO', 5, 650000.00),
 (2, 'INGRESO', 4, 320000.00),
 (3, 'INGRESO', 8, 190000.00),
 (4, 'INGRESO', 10, 250000.00),
 (5, 'INGRESO', 3, 420000.00),
 (6, 'INGRESO', 25, 30000.00),
 (7, 'INGRESO', 15, 90000.00),
 (8, 'INGRESO', 40, 32000.00),
 (9, 'INGRESO', 12, 130000.00),
 (10, 'INGRESO', 18, 65000.00),
 (11, 'INGRESO', 20, 60000.00),
 (12, 'INGRESO', 50, 12000.00),
 (13, 'INGRESO', 30, 25000.00),
 (14, 'INGRESO', 6, 190000.00),
 (15, 'INGRESO', 60, 18000.00);

INSERT INTO carrito (id_usuario) VALUES
 (1), (2), (3), (4), (5),
 (6), (7), (8), (9), (10),
 (11), (12), (13), (14), (15);


INSERT INTO linea_carrito (id_carrito, id_producto, cantidad, subtotal) VALUES
 (1, 6, 1, 45999.00),
 (2, 7, 2, 259998.00),
 (3, 8, 3, 149997.00),
 (4, 9, 1, 189999.00),
 (5, 10, 2, 199998.00),
 (6, 11, 1, 89999.00),
 (7, 12, 4, 79996.00),
 (8, 13, 2, 79998.00),
 (9, 14, 1, 279999.00),
 (10, 15, 5, 149995.00),
 (11, 6, 2, 91998.00),
 (12, 7, 1, 129999.00),
 (13, 8, 2, 99998.00),
 (14, 12, 3, 59997.00),
 (15, 13, 1, 39999.00);


INSERT INTO compra (id_usuario, subtotal, descuento, total) VALUES
 (1, 899999.99, 0.00, 903499.99),
 (2, 459999.00, 45999.90, 417499.10),
 (3, 269999.00, 0.00, 273499.00),
 (4, 349999.00, 0.00, 353499.00),
 (5, 599999.00, 59999.90, 546999.10),
 (6, 45999.00, 0.00, 52999.00),
 (7, 129999.00, 0.00, 134999.00),
 (8, 49999.00, 0.00, 54999.00),
 (9, 189999.00, 18999.90, 177999.10),
 (10, 99999.00, 0.00, 106999.00),
 (11, 89999.00, 0.00, 93499.00),
 (12, 19999.00, 0.00, 23499.00),
 (13, 39999.00, 0.00, 43499.00),
 (14, 279999.00, 0.00, 283499.00),
 (15, 29999.00, 0.00, 33499.00);


INSERT INTO linea_compra (id_compra, id_producto, cantidad, precio_unitario, subtotal) VALUES
 (1, 1, 1, 899999.99, 899999.99),
 (2, 2, 1, 459999.00, 459999.00),
 (3, 3, 1, 269999.00, 269999.00),
 (4, 4, 1, 349999.00, 349999.00),
 (5, 5, 1, 599999.00, 599999.00),
 (6, 6, 1, 45999.00, 45999.00),
 (7, 7, 1, 129999.00, 129999.00),
 (8, 8, 1, 49999.00, 49999.00),
 (9, 9, 1, 189999.00, 189999.00),
 (10, 10, 1, 99999.00, 99999.00),
 (11, 11, 1, 89999.00, 89999.00),
 (12, 12, 1, 19999.00, 19999.00),
 (13, 13, 1, 39999.00, 39999.00),
 (14, 14, 1, 279999.00, 279999.00),
 (15, 15, 1, 29999.00, 29999.00);


INSERT INTO pago (id_compra, monto, estado_pago) VALUES
 (1, 903499.99, 'APROBADO'),
 (2, 417499.10, 'APROBADO'),
 (3, 273499.00, 'APROBADO'),
 (4, 353499.00, 'PENDIENTE'),
 (5, 546999.10, 'APROBADO'),
 (6, 52999.00, 'APROBADO'),
 (7, 134999.00, 'CANCELADO'),
 (8, 54999.00, 'APROBADO'),
 (9, 177999.10, 'APROBADO'),
 (10, 106999.00, 'APROBADO'),
 (11, 93499.00, 'PENDIENTE'),
 (12, 23499.00, 'APROBADO'),
 (13, 43499.00, 'APROBADO'),
 (14, 283499.00, 'APROBADO'),
 (15, 33499.00, 'APROBADO');


INSERT INTO envio (id_compra, direccion_destino, costo, envio_estado) VALUES
 (1, 'Av. Siempre Viva 123', 3500, 'ENTREGADO'),
 (2, 'Calle Falsa 456', 3500, 'EN_CAMINO'),
 (3, 'San Martin 789', 3500, 'PREPARACION'),
 (4, 'Belgrano 100', 3500, 'PREPARACION'),
 (5, 'Rivadavia 200', 7000, 'ENTREGADO'),
 (6, 'Mitre 300', 7000, 'EN_CAMINO'),
 (7, 'Sarmiento 400', 5000, 'PREPARACION'),
 (8, 'Cordoba 500', 5000, 'ENTREGADO'),
 (9, '9 de Julio 600', 7000, 'EN_CAMINO'),
 (10, 'Peru 700', 7000, 'PREPARACION'),
 (11, 'Chile 800', 3500, 'PREPARACION'),
 (12, 'Brasil 900', 3500, 'ENTREGADO'),
 (13, 'Uruguay 111', 3500, 'EN_CAMINO'),
 (14, 'Colombia 222', 3500, 'PREPARACION'),
 (15, 'Bolivia 333', 3500, 'ENTREGADO');


INSERT INTO comentario (id_usuario, id_producto, texto, calificacion) VALUES
 (1, 1, 'Increible nivel de detalle, superó mis expectativas', 5),
 (2, 2, 'Hermoso set, aunque tardó bastante en llegar', 4),
 (3, 3, 'El Batmobile es una obra de arte', 5),
 (4, 4, 'Muy buen set para exhibir', 4),
 (5, 5, 'El castillo es enorme, vale cada peso', 5),
 (6, 6, 'Ideal para mi hijo de 6 años', 4),
 (7, 7, 'La excavadora tiene mecanismos reales, sorprendente', 5),
 (8, 8, 'Lindo para decorar el escritorio', 4),
 (9, 9, 'Buen detalle pero esperaba mas piezas', 3),
 (10, 10, 'A mi hija le encantó', 5),
 (11, 11, 'Perfecto para fans de Minecraft', 4),
 (12, 12, 'Piezas grandes, seguras para bebes', 5),
 (13, 13, 'El auto quedó genial en la vitrina', 4),
 (14, 14, 'El castillo de Cenicienta es precioso', 5),
 (15, 15, 'Buena caja para empezar a construir', 4);

INSERT INTO promocion (id_producto, descripcion_promo, fecha_inicio, fecha_fin) VALUES
 (1, 'Preventa exclusiva', '2026-01-01', '2026-01-15'),
 (2, 'Semana LOTR', '2026-02-01', '2026-02-10'),
 (3, 'Semana de superheroes', '2026-03-01', '2026-03-10'),
 (4, 'Descuento Avengers', '2026-03-15', '2026-03-25'),
 (5, 'Semana magica', '2026-04-01', '2026-04-10'),
 (6, 'Promo ciudad', '2026-04-15', '2026-04-25'),
 (7, 'Semana technic', '2026-05-01', '2026-05-10'),
 (8, 'Promo icons', '2026-05-15', '2026-05-25'),
 (9, 'Semana ninja', '2026-06-01', '2026-06-10'),
 (10, 'Promo friends', '2026-06-15', '2026-06-25'),
 (11, 'Semana minecraft', '2026-07-01', '2026-07-10'),
 (12, 'Promo duplo', '2026-07-15', '2026-07-25'),
 (13, 'Semana speed', '2026-08-01', '2026-08-10'),
 (14, 'Promo disney', '2026-08-15', '2026-08-25'),
 (15, 'Semana classic', '2026-09-01', '2026-09-10');


