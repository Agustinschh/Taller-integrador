from decimal import Decimal

from django.conf import settings
from django.db import connection, models, transaction
from django.http import HttpResponse
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Orden
from .serializers import OrdenSerializer, obtener_lineas_compra
from .services import (
    ESTADOS_CON_COMPROBANTE, cambiar_estado_admin, cancelar_orden, comprobante_html, confirmar_pago,
    enviar_comprobante as enviar_comprobante_email,
)
from carrito.models import Carrito
from pagos.models import Pago
from envios.models import Envio, ConfiguracionEnvio


PROVINCIAS = [
    'Buenos Aires', 'Ciudad Autónoma de Buenos Aires', 'Catamarca', 'Chaco', 'Chubut',
    'Córdoba', 'Corrientes', 'Entre Ríos', 'Formosa', 'Jujuy', 'La Pampa', 'La Rioja',
    'Mendoza', 'Misiones', 'Neuquén', 'Río Negro', 'Salta', 'San Juan', 'San Luis',
    'Santa Cruz', 'Santa Fe', 'Santiago del Estero', 'Tierra del Fuego', 'Tucumán',
]


def leer_direccion_envio(data):
    """
    Lee la direccion de envio a domicilio del pedido. Devuelve los datos
    limpios y la lista de campos obligatorios que faltan.
    """
    def texto(campo, largo):
        return str(data.get(campo) or '').strip()[:largo]

    datos = {
        'direccion': texto('direccion', 150),
        'departamento': texto('departamento', 30) or None,
        'localidad': texto('localidad', 80),
        'provincia': texto('provincia', 50),
        'codigo_postal': texto('codigo_postal', 10),
    }
    faltantes = [nombre for campo, nombre in [
        ('direccion', 'calle y número'), ('localidad', 'localidad'),
        ('provincia', 'provincia'), ('codigo_postal', 'código postal'),
    ] if not datos[campo]]
    if datos['provincia'] and datos['provincia'] not in PROVINCIAS:
        faltantes.append('provincia válida')
    return datos, faltantes


def costo_envio_por_cp(codigo_postal):
    """Costo del envio a domicilio segun la funcion calcular_costo_envio de la base."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT calcular_costo_envio(%s)", [codigo_postal])
        return Decimal(cursor.fetchone()[0])

ESTADOS_VENDIDOS = ('pagado', 'procesando', 'enviado', 'entregado')



def tiene_productos_con_stock(carrito):
    """El carrito tiene al menos un producto que se puede comprar."""
    if not carrito:
        return False
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT 1 FROM linea_carrito lc JOIN producto p ON p.id_producto = lc.id_producto
            WHERE lc.id_carrito = %s AND p.stock > 0 AND p.activo
            LIMIT 1
            """,
            [carrito.id],
        )
        return cursor.fetchone() is not None

class OrdenViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Compras del usuario autenticado. Las compras se crean con
    crear_orden_usuario y solo cambian de estado por el pago de Mercado Pago
    o desde el panel de administracion.
    """
    serializer_class = OrdenSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Orden.objects.select_related('usuario', 'envio', 'cupon')
        if self.request.user.is_staff and self.action in ['retrieve', 'detalle_orden', 'comprobante', 'enviar_comprobante']:
            return qs
        return qs.filter(usuario=self.request.user)

    @action(detail=False, methods=['get'])
    def historial(self, request):
        from pagos.views import verificar_ordenes_pendientes
        # Si el cliente pago pero no volvio a la tienda, se confirma aca
        verificar_ordenes_pendientes(Orden.objects.filter(usuario=request.user, estado='pendiente')[:5])
        ordenes = self.get_queryset().order_by('-fecha')
        return Response(self.get_serializer(ordenes, many=True).data)

    @action(detail=False, methods=['get'])
    def historial_sp(self, request):
        """Consulta la funcion PostgreSQL historial_compras_usuario(p_id_usuario)."""
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id_compra, fecha, total, nombre_producto, cantidad FROM historial_compras_usuario(%s)",
                [request.user.id],
            )
            rows = cursor.fetchall()
        return Response([
            {'id_compra': r[0], 'fecha': r[1], 'total': float(r[2]), 'nombre_producto': r[3], 'cantidad': r[4]}
            for r in rows
        ])

    @action(detail=True, methods=['get'])
    def detalle_orden(self, request, pk=None):
        return Response(self.get_serializer(self.get_object()).data)

    @action(detail=True, methods=['get'])
    def comprobante(self, request, pk=None):
        """Comprobante de la compra en HTML, para ver, imprimir o guardar como PDF."""
        orden = self.get_object()
        if orden.estado not in ESTADOS_CON_COMPROBANTE:
            return Response({'error': 'El comprobante está disponible cuando la compra está pagada.'},
                            status=status.HTTP_400_BAD_REQUEST)
        return HttpResponse(comprobante_html(orden), content_type='text/html; charset=utf-8')

    @action(detail=True, methods=['post'])
    def enviar_comprobante(self, request, pk=None):
        """Envia el comprobante al email del cliente."""
        orden = self.get_object()
        if orden.estado not in ESTADOS_CON_COMPROBANTE:
            return Response({'error': 'El comprobante está disponible cuando la compra está pagada.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if not enviar_comprobante_email(orden):
            return Response({'error': 'No se pudo enviar el email. Revisá la configuración de email.'},
                            status=status.HTTP_502_BAD_GATEWAY)
        return Response({'message': f'Comprobante enviado a {orden.usuario.email}'})

    @action(detail=False, methods=['get'])
    def verificar_orden_pendiente(self, request):
        orden = Orden.objects.filter(usuario=request.user, estado='pendiente').order_by('-fecha').first()
        if not orden:
            return Response({'tiene_pendiente': False})
        productos = [
            {
                'nombre': item['nombre_producto'],
                'cantidad': item['cantidad'],
                'precio': item['precio_producto'],
                'subtotal': item['subtotal'],
            }
            for item in obtener_lineas_compra(orden.id)
        ]
        return Response({
            'tiene_pendiente': True,
            'orden': {'id': orden.id, 'total': float(orden.total), 'fecha': orden.fecha, 'productos': productos},
        })

    @action(detail=False, methods=['post'])
    def cancelar_orden_pendiente(self, request):
        orden_id = request.data.get('orden_id')
        if not orden_id:
            return Response({'error': 'Se requiere orden_id'}, status=status.HTTP_400_BAD_REQUEST)
        orden = Orden.objects.filter(id=orden_id, usuario=request.user, estado='pendiente').first()
        if not orden:
            return Response({'error': 'Orden no encontrada o ya procesada'}, status=status.HTTP_404_NOT_FOUND)
        # Si el cliente llego a pagar, la compra se confirma en vez de cancelarse
        from pagos.views import buscar_pago_aprobado
        pago = buscar_pago_aprobado(orden)
        if pago:
            confirmar_pago(orden, pago.get('id'), pago.get('payment_type_id'))
            return Response({'message': 'La compra ya estaba pagada', 'orden_id': orden.id, 'estado': 'pagado'})
        cancelar_orden(orden, devolver_al_carrito=True)
        return Response({'message': 'Compra cancelada: los productos volvieron a tu carrito', 'orden_id': orden.id, 'estado': 'cancelado'})

    @action(detail=False, methods=['post'])
    def crear_orden_usuario(self, request):
        """
        Convierte el carrito en una compra con el procedimiento
        pr_concretar_compra, que valida stock, aplica el cupon, calcula el
        envio con calcular_costo_envio() e inserta compra, linea_compra
        (dispara los triggers 2 y 1 que descuentan stock), pago y envio.
        Despues se aplica el envio gratis o el retiro en el local.
        """
        carrito = Carrito.objects.filter(usuario=request.user).first()
        if not tiene_productos_con_stock(carrito):
            # El cliente volvio atras desde el pago: su compra pendiente vuelve
            # al carrito y se arma de nuevo (por ejemplo, con otra direccion)
            pendiente = Orden.objects.filter(usuario=request.user, estado='pendiente').order_by('-id').first()
            if pendiente:
                cancelar_orden(pendiente, devolver_al_carrito=True)
                carrito = Carrito.objects.filter(usuario=request.user).first()
        if not tiene_productos_con_stock(carrito):
            return Response({'error': 'El carrito está vacío'}, status=status.HTTP_400_BAD_REQUEST)

        metodo_entrega = request.data.get('metodo_entrega', 'delivery')
        if metodo_entrega not in ['delivery', 'retiro']:
            metodo_entrega = 'delivery'

        datos_envio = {}
        if metodo_entrega == 'retiro':
            direccion_envio = 'Retiro en el local'
        else:
            datos_envio, faltantes = leer_direccion_envio(request.data)
            if faltantes:
                return Response(
                    {'error': f'Completá la dirección de envío: {", ".join(faltantes)}.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            direccion_envio = datos_envio.pop('direccion')

        cupon_codigo = (request.data.get('cupon_codigo') or '').upper().strip() or None

        try:
            with transaction.atomic():
                # Una compra pendiente anterior se cancela (el trigger 3 repone el stock)
                for pendiente in Orden.objects.filter(usuario=request.user, estado='pendiente'):
                    cancelar_orden(pendiente)

                with connection.cursor() as cursor:
                    # Los productos sin stock no se compran: se apartan antes del
                    # procedimiento y despues vuelven al carrito
                    cursor.execute(
                        """
                        DELETE FROM linea_carrito lc USING producto p
                        WHERE lc.id_carrito = %s AND p.id_producto = lc.id_producto AND p.stock <= 0
                        RETURNING lc.id_producto, lc.cantidad, lc.subtotal
                        """,
                        [carrito.id],
                    )
                    apartadas = cursor.fetchall()

                    cursor.execute(
                        "CALL pr_concretar_compra(%s, %s, %s)",
                        [request.user.id, direccion_envio, cupon_codigo],
                    )

                    for id_producto, cantidad, subtotal in apartadas:
                        cursor.execute(
                            "INSERT INTO linea_carrito (id_carrito, id_producto, cantidad, subtotal) VALUES (%s, %s, %s, %s)",
                            [carrito.id, id_producto, cantidad, subtotal],
                        )

                orden = Orden.objects.filter(usuario=request.user).order_by('-id').first()
                envio = Envio.objects.get(orden=orden)
                envio_gratis = orden.subtotal >= ConfiguracionEnvio.monto_gratis()

                envio.tipo = metodo_entrega
                if metodo_entrega == 'delivery':
                    for campo, valor in datos_envio.items():
                        setattr(envio, campo, valor)
                    # pr_concretar_compra cotiza con el CP del registro; el envio
                    # se cobra segun el CP de la direccion que eligio el cliente
                    costo_cp = costo_envio_por_cp(envio.codigo_postal)
                    if costo_cp != envio.costo:
                        orden.total = orden.total - envio.costo + costo_cp
                        envio.costo = costo_cp
                        orden.save(update_fields=['total'])
                        Pago.objects.filter(orden=orden).update(monto=orden.total)
                if metodo_entrega == 'retiro' or envio_gratis:
                    orden.total = max(Decimal('0.01'), orden.total - envio.costo)
                    envio.costo = Decimal('0')
                    orden.save(update_fields=['total'])
                    Pago.objects.filter(orden=orden).update(monto=orden.total)
                envio.save()
        except Exception as e:
            # Errores del procedimiento: stock insuficiente, cupon invalido, etc.
            mensaje = str(e).split('\n')[0]
            return Response({'error': f'No se pudo crear la compra: {mensaje}'}, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'orden_id': orden.id,
            'total': float(orden.total),
            'total_productos': float(orden.subtotal),
            'metodo_entrega': metodo_entrega,
            'costo_envio': float(envio.costo),
            'descuento_cupon': float(orden.descuento),
            'envio_gratis_desbloqueado': envio_gratis,
            'minutos_para_pagar': settings.MINUTOS_PARA_PAGAR,
            'message': 'Orden creada exitosamente',
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def reporte_ventas(self, request):
        if not request.user.is_staff:
            return Response({'error': 'Permiso denegado. Solo administradores.'}, status=status.HTTP_403_FORBIDDEN)

        ordenes = Orden.objects.select_related('usuario', 'envio')
        ordenes_pagadas = ordenes.filter(estado__in=ESTADOS_VENDIDOS)

        total_ingresos = sum(float(o.total) for o in ordenes_pagadas)
        total_pagadas = ordenes_pagadas.count()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT lc.id_producto, p.nombre_producto, p.imagen,
                       SUM(lc.cantidad) AS unidades, SUM(lc.subtotal) AS total_generado
                FROM linea_compra lc
                JOIN compra c ON c.id_compra = lc.id_compra
                JOIN producto p ON p.id_producto = lc.id_producto
                WHERE c.estado IN %s
                GROUP BY lc.id_producto, p.nombre_producto, p.imagen
                ORDER BY unidades DESC
                LIMIT 8
                """,
                [ESTADOS_VENDIDOS],
            )
            top_rows = cursor.fetchall()

            # Vista PostgreSQL vista_reporte_ventas
            cursor.execute("SELECT * FROM vista_reporte_ventas ORDER BY fecha_compra DESC LIMIT 50")
            cols = [col[0] for col in cursor.description]
            reporte_vista = [dict(zip(cols, row)) for row in cursor.fetchall()]

        top_productos = []
        for prod_id, nombre, imagen, unidades, total_gen in top_rows:
            imagen_url = None
            if imagen:
                img = str(imagen)
                imagen_url = img if img.startswith('http') else request.build_absolute_uri(f'/media/{img}')
            top_productos.append({
                'id': prod_id,
                'nombre': nombre,
                'imagen': imagen_url,
                'unidades': int(unidades or 0),
                'total_generado': float(total_gen or 0),
            })

        estados_count = {}
        for orden in ordenes:
            estados_count[orden.estado] = estados_count.get(orden.estado, 0) + 1

        return Response({
            'total_ingresos': total_ingresos,
            'total_ordenes': ordenes.count(),
            'total_pagadas': total_pagadas,
            'ticket_promedio': (total_ingresos / total_pagadas) if total_pagadas else 0,
            'total_unidades': sum(p['unidades'] for p in top_productos),
            'estados_count': estados_count,
            'top_productos': top_productos,
            'ordenes_recientes': OrdenSerializer(ordenes.order_by('-fecha')[:15], many=True, context={'request': request}).data,
            'vista_reporte_ventas': reporte_vista,
        })


class AdminOrdenViewSet(viewsets.ReadOnlyModelViewSet):
    """Gestion de compras desde el panel de administracion de la tienda."""
    serializer_class = OrdenSerializer
    permission_classes = [permissions.IsAdminUser]
    pagination_class = None

    def list(self, request, *args, **kwargs):
        from pagos.views import verificar_ordenes_pendientes
        # Las compras pendientes recientes se verifican con Mercado Pago
        verificar_ordenes_pendientes(Orden.objects.filter(estado='pendiente').order_by('-fecha')[:10])
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        qs = Orden.objects.select_related('usuario', 'envio', 'cupon').order_by('-fecha')
        estado = self.request.query_params.get('estado')
        if estado:
            qs = qs.filter(estado=estado)
        buscar = (self.request.query_params.get('buscar') or '').strip()
        if buscar:
            filtro = (
                models.Q(usuario__email__icontains=buscar)
                | models.Q(usuario__first_name__icontains=buscar)
                | models.Q(usuario__last_name__icontains=buscar)
            )
            if buscar.lstrip('#').isdigit():
                filtro |= models.Q(id=int(buscar.lstrip('#')))
            qs = qs.filter(filtro)
        return qs

    @action(detail=True, methods=['post'])
    def cambiar_estado(self, request, pk=None):
        orden = self.get_object()
        error = cambiar_estado_admin(orden, request.data.get('estado'))
        if error:
            return Response({'error': error}, status=status.HTTP_400_BAD_REQUEST)
        orden.refresh_from_db()
        return Response(self.get_serializer(orden).data)
