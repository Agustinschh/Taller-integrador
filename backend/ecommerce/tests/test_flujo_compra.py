"""
Pruebas automaticas de Bloque Mundo.

Se ejecutan con:  python manage.py test
Cada clase cubre un grupo de requerimientos. La base de prueba se crea con
los scripts de database/, asi que tambien se prueban los triggers y los
procedimientos almacenados.
"""
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.utils import timezone
from rest_framework.test import APITestCase

from carrito.models import Carrito
from categorias.models import Categoria
from cupones.models import Cupon
from envios.models import ConfiguracionEnvio, Envio
from ofertas.models import Combo, ComboProducto, Oferta
from ordenes.models import Orden
from pagos.models import Pago
from productos.models import Edad, Pelicula, Producto
from usuarios.models import Usuario


class BaseBloqueMundo(APITestCase):
    """Datos comunes: un cliente, un administrador y un catalogo chico."""

    @classmethod
    def setUpTestData(cls):
        cls.categoria = Categoria.objects.create(nombre='Star Wars')
        cls.edad = Edad.objects.create(rango='18+ Adultos')
        cls.pelicula = Pelicula.objects.create(nombre='Star Wars')
        cls.halcon = Producto.objects.create(
            nombre='Halcón Milenario', precio=Decimal('100000'), stock=5,
            categoria=cls.categoria, edad=cls.edad, pelicula=cls.pelicula,
        )
        cls.yoda = Producto.objects.create(nombre='Yoda', precio=Decimal('20000'), stock=1, categoria=cls.categoria)
        cls.cliente = Usuario.objects.create_user(
            email='cliente@test.com', password='ClaveSegura123',
            first_name='Ana', last_name='Pérez', direccion='San Martín 100', codigo_postal='3260',
        )
        cls.admin = Usuario.objects.create_superuser(email='admin@test.com', password='ClaveSegura123')

    def setUp(self):
        super().setUp()
        # Las pruebas no consultan a Mercado Pago de verdad
        parche = patch('pagos.views.buscar_pago_aprobado', return_value=None)
        self.buscar_pago = parche.start()
        self.addCleanup(parche.stop)
        cache.clear()

    def login(self, usuario=None):
        self.client.force_authenticate(user=usuario or self.cliente)

    def agregar(self, producto, cantidad=1):
        return self.client.post('/api/carrito/', {'producto_id': producto.id, 'cantidad': cantidad}, format='json')

    DIRECCION = {
        'direccion': 'Rocamora 50', 'departamento': '2B', 'localidad': 'Concepción del Uruguay',
        'provincia': 'Entre Ríos', 'codigo_postal': '3260',
    }

    def comprar(self, **datos):
        datos.setdefault('metodo_entrega', 'delivery')
        if datos['metodo_entrega'] == 'delivery':
            datos = {**self.DIRECCION, **datos}
        return self.client.post('/api/ordenes/ordenes/crear_orden_usuario/', datos, format='json')


class RegistroYLoginTests(BaseBloqueMundo):
    def test_registro_guarda_los_datos_requeridos(self):
        datos = {
            'email': 'Nuevo@Test.com', 'password': 'OtraClave456!',
            'first_name': 'Juan', 'last_name': 'Gómez',
            'direccion': 'Rocamora 50', 'codigo_postal': '3260',
        }
        r = self.client.post('/api/usuarios/registro/', datos, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        u = Usuario.objects.get(email='nuevo@test.com')
        self.assertEqual((u.first_name, u.last_name, u.direccion, u.codigo_postal), ('Juan', 'Gómez', 'Rocamora 50', '3260'))
        self.assertFalse(u.is_staff)

    def test_registro_exige_direccion_y_codigo_postal(self):
        r = self.client.post('/api/usuarios/registro/', {
            'email': 'x@test.com', 'password': 'OtraClave456!', 'first_name': 'X', 'last_name': 'Y',
        }, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('direccion', r.data)
        self.assertIn('codigo_postal', r.data)

    def test_login_con_email_devuelve_token(self):
        r = self.client.post('/api/login/', {'email': 'cliente@test.com', 'password': 'ClaveSegura123'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertIn('access', r.data)

    def test_administrador_tiene_permisos_completos(self):
        self.assertTrue(self.admin.is_staff)
        self.assertTrue(self.admin.has_perm('ordenes.change_orden'))
        self.assertFalse(self.cliente.has_perm('ordenes.change_orden'))


class PerfilTests(BaseBloqueMundo):
    URL = '/api/usuarios/perfil/'

    def test_editar_datos_de_contacto(self):
        self.login()
        r = self.client.patch(self.URL, {
            'first_name': 'Anita', 'last_name': 'Gómez', 'direccion': 'Urquiza 900', 'codigo_postal': '3280',
        }, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.cliente.refresh_from_db()
        self.assertEqual(
            (self.cliente.first_name, self.cliente.last_name, self.cliente.direccion, self.cliente.codigo_postal),
            ('Anita', 'Gómez', 'Urquiza 900', '3280'),
        )

    def test_el_email_no_se_puede_cambiar(self):
        self.login()
        email = self.cliente.email
        self.client.patch(self.URL, {'email': 'otro@test.com'}, format='json')
        self.cliente.refresh_from_db()
        self.assertEqual(self.cliente.email, email)

    def test_no_se_pueden_dejar_datos_vacios(self):
        self.login()
        r = self.client.patch(self.URL, {'direccion': '', 'first_name': ''}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('direccion', r.data)
        self.assertIn('first_name', r.data)

    def test_requiere_sesion(self):
        r = self.client.patch(self.URL, {'first_name': 'X'}, format='json')
        self.assertEqual(r.status_code, 401)


class CatalogoTests(BaseBloqueMundo):
    def test_filtros_por_edad_pelicula_y_precio(self):
        ids = lambda r: {p['id'] for p in r.data}
        self.assertEqual(ids(self.client.get('/api/productos/', {'edad': '18+'})), {self.halcon.id})
        self.assertEqual(ids(self.client.get('/api/productos/', {'pelicula': 'Star Wars'})), {self.halcon.id})
        self.assertEqual(ids(self.client.get('/api/productos/', {'precio_min': 50000, 'precio_max': 150000})), {self.halcon.id})

    def test_listado_por_categoria(self):
        r = self.client.get('/api/productos/', {'categorias__nombre': 'Star Wars'})
        self.assertEqual(len(r.data), 2)

    def test_solo_administradores_dan_de_alta_productos(self):
        datos = {'nombre': 'Nuevo set', 'precio': '5000', 'stock': 3, 'categoria_id': self.categoria.id}
        self.login()
        self.assertEqual(self.client.post('/api/productos/', datos, format='json').status_code, 403)
        self.login(self.admin)
        self.assertEqual(self.client.post('/api/productos/', datos, format='json').status_code, 201)

    def test_reponer_stock_usa_procedimiento_y_registra_movimiento(self):
        self.login(self.admin)
        r = self.client.post(f'/api/productos/{self.yoda.id}/reponer_stock/', {'cantidad': 4}, format='json')
        self.assertEqual(r.status_code, 200)
        self.yoda.refresh_from_db()
        self.assertEqual(self.yoda.stock, 5)
        self.assertTrue(self.yoda.movimientos_stock.filter(tipo_movimiento='INGRESO_ADMIN', cantidad=4).exists())


class CarritoTests(BaseBloqueMundo):
    def test_carrito_requiere_usuario_autenticado(self):
        self.assertEqual(self.agregar(self.halcon).status_code, 401)
        self.assertEqual(self.client.get('/api/carrito/').status_code, 401)

    def test_agregar_producto_y_total_por_trigger(self):
        self.login()
        self.assertEqual(self.agregar(self.halcon, 2).status_code, 201)
        carrito = Carrito.objects.get(usuario=self.cliente)
        self.assertEqual(carrito.total, Decimal('200000'))  # trigger 5

    def test_no_permite_superar_el_stock(self):
        self.login()
        self.assertEqual(self.agregar(self.yoda, 2).status_code, 400)

    def test_aplica_la_promocion_vigente(self):
        Oferta.objects.create(
            producto=self.halcon, porcentaje_descuento=25,
            fecha_inicio=timezone.now() - timedelta(days=1), fecha_fin=timezone.now() + timedelta(days=1),
        )
        self.login()
        r = self.agregar(self.halcon)
        self.assertEqual(r.data['precio_unitario'], 75000.0)

    def test_promocion_vencida_no_se_aplica(self):
        Oferta.objects.create(
            producto=self.halcon, porcentaje_descuento=25,
            fecha_inicio=timezone.now() - timedelta(days=10), fecha_fin=timezone.now() - timedelta(days=1),
        )
        self.login()
        self.assertEqual(self.agregar(self.halcon).data['precio_unitario'], 100000.0)

    def test_carrito_abandonado_avisa_cambios_de_stock(self):
        self.login()
        self.agregar(self.halcon, 3)
        self.agregar(self.yoda, 1)
        # Mientras el carrito queda abandonado, otros clientes compran
        Producto.objects.filter(id=self.halcon.id).update(stock=2)
        Producto.objects.filter(id=self.yoda.id).update(stock=0)
        r = self.client.get('/api/carrito/', {'con_avisos': 'true'})
        # Yoda queda en el carrito marcado sin stock
        self.assertEqual([(i['id'], i['cantidad'], i['sin_stock']) for i in r.data['items']],
                         [(self.halcon.id, 2, False), (self.yoda.id, 1, True)])
        self.assertEqual(len(r.data['avisos']), 2)
        self.assertIn('Yoda se quedó sin stock', ' '.join(r.data['avisos']))
        # El resumen no cuenta los productos sin stock
        self.assertEqual(self.client.get('/api/carrito/resumen/').data['total_precio'], 200000.0)
        # La segunda vez el carrito ya esta corregido y no hay avisos nuevos
        self.assertEqual(self.client.get('/api/carrito/', {'con_avisos': 'true'}).data['avisos'], [])

    def test_producto_sin_stock_vuelve_cuando_se_repone(self):
        self.login()
        self.agregar(self.yoda, 1)
        Producto.objects.filter(id=self.yoda.id).update(stock=0)
        self.client.get('/api/carrito/', {'con_avisos': 'true'})
        # Otro cliente cancela su compra y el stock vuelve
        Producto.objects.filter(id=self.yoda.id).update(stock=1)
        r = self.client.get('/api/carrito/', {'con_avisos': 'true'})
        self.assertEqual([(i['id'], i['sin_stock']) for i in r.data['items']], [(self.yoda.id, False)])
        self.assertEqual(r.data['avisos'], ['Yoda volvió a tener stock.'])

    def test_comprar_deja_en_el_carrito_lo_que_no_tiene_stock(self):
        self.login()
        self.agregar(self.halcon, 1)
        self.agregar(self.yoda, 1)
        Producto.objects.filter(id=self.yoda.id).update(stock=0)
        r = self.comprar(metodo_entrega='retiro')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(Orden.objects.get(id=r.data['orden_id']).subtotal, Decimal('100000'))
        items = self.client.get('/api/carrito/').data
        self.assertEqual([(i['id'], i['sin_stock']) for i in items], [(self.yoda.id, True)])

    def test_no_se_compra_un_carrito_solo_con_productos_sin_stock(self):
        self.login()
        self.agregar(self.yoda, 1)
        Producto.objects.filter(id=self.yoda.id).update(stock=0)
        r = self.comprar(metodo_entrega='retiro')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(len(self.client.get('/api/carrito/').data), 1)

    def test_combo_usa_el_precio_de_la_base(self):
        combo = Combo.objects.create(nombre='Pack', precio=Decimal('90000'))
        ComboProducto.objects.create(combo=combo, producto=self.halcon, cantidad=1)
        self.login()
        r = self.client.post('/api/carrito/agregar_combo/', {'combo_id': combo.id, 'precio_combo': 1}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Carrito.objects.get(usuario=self.cliente).total, Decimal('90000'))

    def test_ahorro_del_combo_considera_las_ofertas(self):
        combo = Combo.objects.create(nombre='Pack', precio=Decimal('90000'))
        ComboProducto.objects.create(combo=combo, producto=self.halcon, cantidad=1)
        ComboProducto.objects.create(combo=combo, producto=self.yoda, cantidad=1)
        self.assertEqual(combo.porcentaje_ahorro, 25)  # 120000 por separado
        Oferta.objects.create(producto=self.halcon, porcentaje_descuento=20,
                              fecha_fin=timezone.now() + timedelta(days=1))
        # Con la oferta, por separado cuesta 80000 + 20000 = 100000
        self.assertEqual(combo.precio_original_total, Decimal('100000'))
        self.assertEqual(combo.porcentaje_ahorro, 10)
        # Los descuentos no se suman: el combo se sigue cobrando 90000
        self.login()
        self.client.post('/api/carrito/agregar_combo/', {'combo_id': combo.id}, format='json')
        self.assertEqual(Carrito.objects.get(usuario=self.cliente).total, Decimal('90000'))

    def test_combo_sin_id_es_rechazado(self):
        self.login()
        r = self.client.post('/api/carrito/agregar_combo/', {
            'items': [{'producto_id': self.halcon.id, 'cantidad': 1}], 'precio_combo': 1,
        }, format='json')
        self.assertEqual(r.status_code, 400)


class CompraTests(BaseBloqueMundo):
    def test_compra_descuenta_stock_y_vacia_carrito(self):
        self.login()
        self.agregar(self.halcon, 2)
        r = self.comprar()
        self.assertEqual(r.status_code, 201, r.data)
        self.halcon.refresh_from_db()
        self.assertEqual(self.halcon.stock, 3)  # triggers 2 y 1
        self.assertEqual(Carrito.objects.get(usuario=self.cliente).total, 0)
        orden = Orden.objects.get(id=r.data['orden_id'])
        self.assertEqual(orden.estado, 'pendiente')
        self.assertEqual(orden.pago.estado, 'PENDIENTE')

    def test_costo_de_envio_segun_codigo_postal(self):
        ConfiguracionEnvio.objects.update(monto_envio_gratis=Decimal('999999'))
        self.login()
        self.agregar(self.yoda)
        r = self.comprar()
        # calcular_costo_envio: base 3500, CP que empieza con 3 = zona local
        self.assertEqual(r.data['costo_envio'], 3500.0)
        self.assertEqual(r.data['total'], 23500.0)

    def test_guarda_la_direccion_de_envio(self):
        self.login()
        self.agregar(self.yoda)
        r = self.comprar()
        envio = Envio.objects.get(orden_id=r.data['orden_id'])
        self.assertEqual(
            (envio.direccion, envio.departamento, envio.localidad, envio.provincia, envio.codigo_postal),
            ('Rocamora 50', '2B', 'Concepción del Uruguay', 'Entre Ríos', '3260'),
        )
        orden = Orden.objects.get(id=r.data['orden_id'])
        self.assertEqual(orden.direccion_envio, 'Rocamora 50, 2B, Concepción del Uruguay, Entre Ríos (CP 3260)')

    def test_envio_a_domicilio_exige_la_direccion_completa(self):
        self.login()
        self.agregar(self.yoda)
        r = self.comprar(localidad='', provincia='')
        self.assertEqual(r.status_code, 400)
        self.assertIn('localidad', r.data['error'])
        self.assertIn('provincia', r.data['error'])
        self.assertFalse(Orden.objects.filter(usuario=self.cliente).exists())

    def test_departamento_es_opcional(self):
        self.login()
        self.agregar(self.yoda)
        r = self.comprar(departamento='')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertIsNone(Envio.objects.get(orden_id=r.data['orden_id']).departamento)

    def test_costo_de_envio_segun_el_cp_de_la_direccion_elegida(self):
        # El cliente se registro con CP 3260 pero envia a CP 1425 (base 3500 + 1500)
        ConfiguracionEnvio.objects.update(monto_envio_gratis=Decimal('999999'))
        self.login()
        self.agregar(self.yoda)
        r = self.comprar(codigo_postal='1425', provincia='Ciudad Autónoma de Buenos Aires', localidad='Palermo')
        self.assertEqual(r.data['costo_envio'], 5000.0)
        self.assertEqual(r.data['total'], 25000.0)
        self.assertEqual(Pago.objects.get(orden_id=r.data['orden_id']).monto, Decimal('25000'))

    def test_envio_gratis_desde_monto_configurable(self):
        ConfiguracionEnvio.objects.update(monto_envio_gratis=Decimal('50000'))
        self.login()
        self.agregar(self.halcon)
        r = self.comprar()
        self.assertTrue(r.data['envio_gratis_desbloqueado'])
        self.assertEqual(r.data['costo_envio'], 0.0)
        self.assertEqual(r.data['total'], 100000.0)
        self.assertEqual(Pago.objects.get(orden_id=r.data['orden_id']).monto, Decimal('100000'))

    def test_retiro_en_el_local_no_cobra_envio(self):
        ConfiguracionEnvio.objects.update(monto_envio_gratis=Decimal('999999'))
        self.login()
        self.agregar(self.yoda)
        r = self.comprar(metodo_entrega='retiro')
        self.assertEqual(r.data['costo_envio'], 0.0)
        self.assertEqual(Envio.objects.get(orden_id=r.data['orden_id']).tipo, 'retiro')

    def test_cupon_en_porcentaje_de_un_solo_uso(self):
        Cupon.objects.create(codigo='LEGO10', porcentaje_descuento=10, fecha_fin=timezone.now() + timedelta(days=5))
        self.login()
        self.agregar(self.halcon)
        r = self.comprar(cupon_codigo='lego10')
        self.assertEqual(r.data['descuento_cupon'], 10000.0)
        self.assertTrue(Cupon.objects.get(codigo='LEGO10').usado)

    def test_cancelar_compra_repone_stock_y_cupon(self):
        Cupon.objects.create(codigo='LEGO10', porcentaje_descuento=10, fecha_fin=timezone.now() + timedelta(days=5))
        self.login()
        self.agregar(self.halcon, 2)
        orden_id = self.comprar(cupon_codigo='LEGO10').data['orden_id']
        r = self.client.post('/api/ordenes/ordenes/cancelar_orden_pendiente/', {'orden_id': orden_id}, format='json')
        self.assertEqual(r.status_code, 200)
        self.halcon.refresh_from_db()
        self.assertEqual(self.halcon.stock, 5)  # trigger 3
        self.assertFalse(Cupon.objects.get(codigo='LEGO10').usado)

    def test_el_cliente_no_puede_modificar_su_compra(self):
        self.login()
        self.agregar(self.yoda)
        orden_id = self.comprar().data['orden_id']
        r = self.client.patch(f'/api/ordenes/ordenes/{orden_id}/', {'estado': 'pagado'}, format='json')
        self.assertEqual(r.status_code, 405)
        self.assertEqual(Orden.objects.get(id=orden_id).estado, 'pendiente')


class CompraSinPagarTests(BaseBloqueMundo):
    """Una compra que no se paga no deja el stock trabado."""

    def setUp(self):
        super().setUp()
        self.login()
        self.agregar(self.halcon, 2)
        self.orden_id = self.comprar().data['orden_id']
        self.halcon.refresh_from_db()
        self.assertEqual(self.halcon.stock, 3)

    def envejecer(self, minutos=31):
        Orden.objects.filter(id=self.orden_id).update(fecha=timezone.now() - timedelta(minutes=minutos))

    def carrito(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT lc.id_producto, lc.cantidad FROM linea_carrito lc JOIN carrito c USING (id_carrito) WHERE c.id_usuario = %s",
                [self.cliente.id],
            )
            return cursor.fetchall()

    def test_compra_vencida_devuelve_stock_y_carrito(self):
        from ordenes.services import cancelar_pendientes_vencidas
        self.envejecer()
        self.assertEqual(cancelar_pendientes_vencidas(), 1)
        self.assertEqual(Orden.objects.get(id=self.orden_id).estado, 'cancelado')
        self.halcon.refresh_from_db()
        self.assertEqual(self.halcon.stock, 5)
        self.assertEqual(self.carrito(), [(self.halcon.id, 2)])
        self.assertEqual(Carrito.objects.get(usuario=self.cliente).total, Decimal('200000'))

    def test_detalle_informa_hasta_cuando_se_puede_pagar(self):
        r = self.client.get(f'/api/ordenes/ordenes/{self.orden_id}/detalle_orden/')
        self.assertEqual(r.status_code, 200)
        orden = Orden.objects.get(id=self.orden_id)
        self.assertEqual(r.data['vence'], (orden.fecha + timedelta(minutes=30)).isoformat())
        Orden.objects.filter(id=self.orden_id).update(estado='cancelado')
        r = self.client.get(f'/api/ordenes/ordenes/{self.orden_id}/detalle_orden/')
        self.assertIsNone(r.data['vence'])

    def test_compra_dentro_del_plazo_sigue_pendiente(self):
        from ordenes.services import cancelar_pendientes_vencidas
        self.envejecer(10)
        self.assertEqual(cancelar_pendientes_vencidas(), 0)
        self.assertEqual(Orden.objects.get(id=self.orden_id).estado, 'pendiente')

    def test_compra_vencida_pero_pagada_no_se_cancela(self):
        from ordenes.services import cancelar_pendientes_vencidas
        from pagos.views import referencia_externa
        self.envejecer()
        orden = Orden.objects.get(id=self.orden_id)
        self.buscar_pago.return_value = {'id': 555, 'status': 'approved', 'payment_type_id': 'account_money',
                                         'external_reference': referencia_externa(orden),
                                         'transaction_amount': float(orden.total)}
        cancelar_pendientes_vencidas()
        self.assertEqual(Orden.objects.get(id=self.orden_id).estado, 'pagado')

    def test_se_revisa_sola_mientras_se_usa_la_tienda(self):
        from django.core.cache import cache
        cache.delete('revision_compras_vencidas')
        self.envejecer()
        self.client.get('/api/productos/')
        self.assertEqual(Orden.objects.get(id=self.orden_id).estado, 'cancelado')

    def test_el_cliente_cancela_la_compra_sin_pagar(self):
        r = self.client.post('/api/ordenes/ordenes/cancelar_orden_pendiente/', {'orden_id': self.orden_id}, format='json')
        self.assertEqual(r.data['estado'], 'cancelado')
        self.halcon.refresh_from_db()
        self.assertEqual(self.halcon.stock, 5)
        self.assertEqual(self.carrito(), [(self.halcon.id, 2)])

    def test_volver_atras_y_confirmar_de_nuevo_rearma_la_compra(self):
        # El carrito quedo vacio al crear la compra; al confirmar otra vez se rearma
        r = self.comprar(codigo_postal='1425', provincia='Ciudad Autónoma de Buenos Aires', localidad='Palermo')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(Orden.objects.get(id=self.orden_id).estado, 'cancelado')
        self.assertEqual(Envio.objects.get(orden_id=r.data['orden_id']).codigo_postal, '1425')
        self.halcon.refresh_from_db()
        self.assertEqual(self.halcon.stock, 3)

    def test_el_link_de_pago_vence_con_la_compra(self):
        respuesta = {'status': 201, 'response': {'id': 'pref-1', 'init_point': 'https://mp/x'}}
        with patch('pagos.views.mercadopago.SDK') as sdk:
            sdk.return_value.preference.return_value.create.return_value = respuesta
            self.client.post('/api/pagos/pagos/crear-preferencia/', {'orden_id': self.orden_id}, format='json')
            datos = sdk.return_value.preference.return_value.create.call_args[0][0]
        self.assertTrue(datos['expires'])
        orden = Orden.objects.get(id=self.orden_id)
        self.assertEqual(datos['expiration_date_to'][:16], (orden.fecha + timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M'))


class PagoTests(BaseBloqueMundo):
    def setUp(self):
        super().setUp()
        self.login()
        self.agregar(self.yoda)
        self.orden_id = self.comprar().data['orden_id']
        self.client.force_authenticate(user=None)

    def pago_mp(self, estado='approved', **extra):
        """Pago como lo devuelve Mercado Pago para la compra de la prueba."""
        from pagos.views import referencia_externa
        orden = Orden.objects.get(id=self.orden_id)
        datos = {'id': 999, 'status': estado, 'external_reference': referencia_externa(orden),
                 'transaction_amount': float(orden.total), 'payment_type_id': 'credit_card'}
        datos.update(extra)
        return datos

    def test_no_se_puede_marcar_pagado_sin_mercado_pago(self):
        # El navegador dice "approved", pero Mercado Pago no confirma el pago
        with patch('pagos.views.consultar_pago_mp', return_value=None):
            r = self.client.post('/api/pagos/pagos/confirmar-retorno/', {
                'external_reference': self.orden_id, 'status': 'approved', 'payment_id': '123',
            }, format='json')
        self.assertNotEqual(r.data['status'], 'approved')
        self.assertEqual(Orden.objects.get(id=self.orden_id).estado, 'pendiente')

    def test_pago_aprobado_por_mercado_pago(self):
        pago_mp = self.pago_mp()
        with patch('pagos.views.consultar_pago_mp', return_value=pago_mp):
            r = self.client.post('/api/pagos/pagos/confirmar-retorno/', {'payment_id': '999'}, format='json')
        self.assertEqual(r.data['estado_orden'], 'pagado')
        self.assertEqual(Pago.objects.get(orden_id=self.orden_id).estado, 'APROBADO')
        # El comprobante no se envia solo: se envia con el boton
        self.assertEqual(len(mail.outbox), 0)

    def test_la_tienda_detecta_el_pago_sin_volver_de_mercado_pago(self):
        # El cliente paga en otra pestaña y nunca vuelve a la tienda
        self.buscar_pago.return_value = self.pago_mp(id=777)
        self.login()
        r = self.client.post('/api/pagos/pagos/verificar/', {'orden_id': self.orden_id}, format='json')
        self.assertEqual(r.data['estado_orden'], 'pagado')

    def test_un_pago_de_otra_compra_con_el_mismo_numero_no_la_confirma(self):
        # Pago aprobado viejo de la cuenta de prueba: mismo numero de compra,
        # pero de otra base de datos (otra referencia) y otro monto
        from pagos.views import pago_corresponde
        orden = Orden.objects.get(id=self.orden_id)
        viejo = self.pago_mp(external_reference=str(self.orden_id), transaction_amount=4100)
        self.assertFalse(pago_corresponde(orden, viejo))
        self.assertFalse(pago_corresponde(orden, self.pago_mp(transaction_amount=4100)))
        with patch('pagos.views.consultar_pago_mp', return_value=viejo):
            self.client.post('/api/pagos/pagos/confirmar-retorno/', {'payment_id': '1'}, format='json')
        self.assertEqual(Orden.objects.get(id=self.orden_id).estado, 'pendiente')

    def test_otro_cliente_no_puede_verificar_la_compra(self):
        otro = Usuario.objects.create_user(email='otro@test.com', password='ClaveSegura123',
                                           first_name='O', last_name='T', direccion='X 1', codigo_postal='3260')
        self.login(otro)
        r = self.client.post('/api/pagos/pagos/verificar/', {'orden_id': self.orden_id}, format='json')
        self.assertEqual(r.status_code, 404)

    def test_pago_rechazado_cancela_y_repone_stock(self):
        pago_mp = self.pago_mp('rejected', id=5)
        with patch('pagos.views.consultar_pago_mp', return_value=pago_mp):
            self.client.post('/api/pagos/pagos/confirmar-retorno/', {'payment_id': '5'}, format='json')
        self.assertEqual(Orden.objects.get(id=self.orden_id).estado, 'cancelado')
        self.yoda.refresh_from_db()
        self.assertEqual(self.yoda.stock, 1)

    def test_el_pago_se_confirma_una_sola_vez(self):
        pago_mp = self.pago_mp()
        with patch('pagos.views.consultar_pago_mp', return_value=pago_mp):
            r1 = self.client.post('/api/pagos/pagos/confirmar-retorno/', {'payment_id': '999'}, format='json')
            self.client.post('/api/pagos/pagos/webhook/', {'type': 'payment', 'data': {'id': '999'}}, format='json')
        self.assertEqual(r1.data['estado_orden'], 'pagado')
        self.assertEqual(Orden.objects.get(id=self.orden_id).estado, 'pagado')
        self.assertEqual(Pago.objects.filter(orden_id=self.orden_id).count(), 1)

    def test_comprobante_ver_y_enviar_por_email(self):
        url = f'/api/ordenes/ordenes/{self.orden_id}/'
        self.login()
        # Sin pagar no hay comprobante
        self.assertEqual(self.client.get(url + 'comprobante/').status_code, 400)
        Orden.objects.filter(id=self.orden_id).update(estado='pagado')
        r = self.client.get(url + 'comprobante/')
        self.assertEqual(r.status_code, 200)
        self.assertIn(f'#{self.orden_id}', r.content.decode())
        self.assertIn('no es una factura', r.content.decode())
        r = self.client.post(url + 'enviar_comprobante/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['cliente@test.com'])
        # El administrador tambien puede enviarlo
        self.login(self.admin)
        self.assertEqual(self.client.post(url + 'enviar_comprobante/').status_code, 200)
        self.assertEqual(len(mail.outbox), 2)


class ComentariosTests(BaseBloqueMundo):
    def comentar(self):
        return self.client.post('/api/resenas/', {
            'producto': self.yoda.id, 'calificacion': 5, 'comentario': 'Excelente',
        }, format='json')

    def test_comentar_requiere_login(self):
        self.assertEqual(self.comentar().status_code, 401)

    def test_solo_comenta_quien_compro(self):
        self.login()
        self.assertEqual(self.comentar().status_code, 400)

        # Una compra pendiente (sin pagar) todavia no habilita a comentar
        self.agregar(self.yoda)
        orden_id = self.comprar().data['orden_id']
        self.assertEqual(self.comentar().status_code, 400)

        Orden.objects.filter(id=orden_id).update(estado='pagado')
        self.assertEqual(self.comentar().status_code, 201)

    def test_la_tienda_sabe_si_puede_comentar(self):
        url = f'/api/resenas/puede_comentar/?producto={self.yoda.id}'
        self.assertEqual(self.client.get(url).status_code, 401)
        self.login()
        self.assertFalse(self.client.get(url).data['puede'])
        self.agregar(self.yoda)
        Orden.objects.filter(id=self.comprar().data['orden_id']).update(estado='pagado')
        self.assertTrue(self.client.get(url).data['puede'])

    def test_las_resenas_son_anonimas(self):
        self.login()
        self.agregar(self.yoda)
        Orden.objects.filter(id=self.comprar().data['orden_id']).update(estado='pagado')
        self.comentar()
        self.client.force_authenticate(user=None)
        resena = self.client.get(f'/api/resenas/?producto={self.yoda.id}').data[0]
        self.assertEqual(set(resena), {'id', 'producto', 'calificacion', 'comentario', 'fecha'})
        self.assertNotIn('Ana', str(resena))


class FavoritosTests(BaseBloqueMundo):
    def test_agregar_y_quitar_favorito(self):
        self.login()
        r = self.client.post('/api/deseos/toggle/', {'producto_id': self.halcon.id}, format='json')
        self.assertTrue(r.data['in_wishlist'])
        self.assertEqual(len(self.client.get('/api/deseos/').data), 1)
        r = self.client.post('/api/deseos/toggle/', {'producto_id': self.halcon.id}, format='json')
        self.assertFalse(r.data['in_wishlist'])


class EnvioCotizacionTests(BaseBloqueMundo):
    def test_cotizacion_muestra_costo_basico_por_codigo_postal(self):
        r = self.client.get('/api/envios/cotizar/', {'codigo_postal': '1425', 'subtotal': 1000})
        self.assertEqual(r.status_code, 200)
        with connection.cursor() as cursor:
            cursor.execute("SELECT calcular_costo_envio('1425')")
            esperado = float(cursor.fetchone()[0])
        self.assertEqual(r.data['costo_envio'], esperado)
        self.assertNotIn('correo_sucursal', [o['id'] for o in r.data['opciones']])


class PanelAdministracionTests(BaseBloqueMundo):
    """Pestañas del panel de la tienda: compras, promociones, cupones y envío."""

    def crear_compra(self):
        self.login()
        self.agregar(self.yoda)
        orden_id = self.comprar().data['orden_id']
        self.login(self.admin)
        return orden_id

    def test_solo_administradores(self):
        self.login()
        for url in ['/api/ordenes/admin/', '/api/ofertas/admin/promociones/', '/api/cupones/admin/']:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        r = self.client.put('/api/envios/configuracion/', {'monto_envio_gratis': 1}, format='json')
        self.assertEqual(r.status_code, 403)

    def test_gestionar_estado_de_compras(self):
        orden_id = self.crear_compra()
        url = f'/api/ordenes/admin/{orden_id}/cambiar_estado/'
        # Una compra sin pagar no se puede marcar como enviada
        self.assertEqual(self.client.post(url, {'estado': 'enviado'}, format='json').status_code, 400)
        Orden.objects.filter(id=orden_id).update(estado='pagado')
        r = self.client.post(url, {'estado': 'enviado'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['estado'], 'enviado')
        self.assertEqual(Envio.objects.get(orden_id=orden_id).estado, 'EN_CAMINO')
        self.assertEqual(len(self.client.get('/api/ordenes/admin/', {'estado': 'enviado'}).data), 1)

    def test_cancelar_compra_pendiente_repone_stock(self):
        orden_id = self.crear_compra()
        r = self.client.post(f'/api/ordenes/admin/{orden_id}/cambiar_estado/', {'estado': 'cancelado'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.yoda.refresh_from_db()
        self.assertEqual(self.yoda.stock, 1)

    def test_crear_promocion_por_periodo(self):
        self.login(self.admin)
        datos = {
            'producto': self.halcon.id, 'descripcion': 'Black Friday', 'porcentaje_descuento': 20,
            'fecha_inicio': (timezone.now() - timedelta(hours=1)).isoformat(),
            'fecha_fin': (timezone.now() + timedelta(days=3)).isoformat(), 'activo': True,
        }
        r = self.client.post('/api/ofertas/admin/promociones/', datos, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertTrue(r.data['vigente'])
        self.assertEqual(len(self.client.get('/api/ofertas/').data), 1)
        datos['fecha_fin'] = datos['fecha_inicio']
        self.assertEqual(self.client.post('/api/ofertas/admin/promociones/', datos, format='json').status_code, 400)

    def test_no_se_superponen_promociones_del_mismo_producto(self):
        self.login(self.admin)
        ahora = timezone.now()
        datos = {
            'producto': self.halcon.id, 'descripcion': 'Diciembre', 'porcentaje_descuento': 20,
            'fecha_inicio': ahora.isoformat(), 'fecha_fin': (ahora + timedelta(days=30)).isoformat(), 'activo': True,
        }
        primera = self.client.post('/api/ofertas/admin/promociones/', datos, format='json')
        self.assertEqual(primera.status_code, 201)
        # Otra en fechas que se pisan: rechazada
        datos.update(porcentaje_descuento=10, fecha_inicio=(ahora + timedelta(days=10)).isoformat(),
                     fecha_fin=(ahora + timedelta(days=40)).isoformat())
        r = self.client.post('/api/ofertas/admin/promociones/', datos, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('ya tiene una oferta del 20%', str(r.data))
        # Programada para despues de que termine la primera: permitida
        datos.update(fecha_inicio=(ahora + timedelta(days=30)).isoformat(),
                     fecha_fin=(ahora + timedelta(days=60)).isoformat())
        self.assertEqual(self.client.post('/api/ofertas/admin/promociones/', datos, format='json').status_code, 201)
        # Editar la primera no choca consigo misma
        url = f"/api/ofertas/admin/promociones/{primera.data['id']}/"
        self.assertEqual(self.client.patch(url, {'porcentaje_descuento': 25}, format='json').status_code, 200)
        # Desactivada no cuenta: se puede crear otra en sus fechas
        self.client.patch(url, {'activo': False}, format='json')
        datos.update(fecha_inicio=ahora.isoformat(), fecha_fin=(ahora + timedelta(days=5)).isoformat())
        self.assertEqual(self.client.post('/api/ofertas/admin/promociones/', datos, format='json').status_code, 201)

    def test_crear_cupon(self):
        self.login(self.admin)
        r = self.client.post('/api/cupones/admin/', {
            'codigo': 'verano15', 'porcentaje_descuento': 15,
            'fecha_fin': (timezone.now() + timedelta(days=10)).isoformat(),
        }, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['codigo'], 'VERANO15')
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.post('/api/cupones/validar/', {'codigo': 'VERANO15'}, format='json').status_code, 200)

    def test_monto_de_envio_gratis_configurable(self):
        self.login(self.admin)
        r = self.client.put('/api/envios/configuracion/', {'monto_envio_gratis': 80000}, format='json')
        self.assertEqual(r.data['monto_envio_gratis'], 80000.0)
        self.assertEqual(ConfiguracionEnvio.monto_gratis(), Decimal('80000'))
