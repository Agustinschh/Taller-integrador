import logging
from decimal import Decimal, InvalidOperation

import mercadopago
from django.conf import settings
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from ordenes.models import Orden
from ordenes.serializers import obtener_lineas_compra
from ordenes.services import cancelar_orden, confirmar_pago, vencimiento
from .models import Pago

logger = logging.getLogger(__name__)


def consultar_pago_mp(payment_id):
    """Consulta a Mercado Pago el estado real de un pago. Devuelve dict o None."""
    if not payment_id:
        return None
    try:
        sdk = mercadopago.SDK(settings.MERCADOPAGO_ACCESS_TOKEN)
        respuesta = sdk.payment().get(str(payment_id))
        if respuesta.get('status') in (200, 201):
            return respuesta.get('response', {})
        logger.warning(f"Mercado Pago respondio {respuesta.get('status')} al consultar el pago {payment_id}")
    except Exception as e:
        logger.error(f"Error consultando el pago {payment_id} en Mercado Pago: {e}")
    return None


def referencia_externa(orden):
    """
    Referencia que identifica la compra en Mercado Pago. Combina el numero de
    compra con el momento en que se creo, para que no se confunda con pagos
    de compras con el mismo numero hechas en otra base de datos.
    """
    return f"bm-{orden.id}-{int(orden.fecha.timestamp())}"


def pago_corresponde(orden, payment):
    """El pago es de esta compra: misma referencia y mismo monto."""
    if str(payment.get('external_reference') or '') != referencia_externa(orden):
        return False
    try:
        return abs(Decimal(str(payment.get('transaction_amount'))) - orden.total) < Decimal('0.01')
    except (InvalidOperation, TypeError):
        return False


def buscar_pago_aprobado(orden):
    """
    Busca en Mercado Pago un pago aprobado de la compra. Sirve cuando el
    cliente no vuelve a la tienda despues de pagar. Devuelve el pago o None.
    """
    try:
        sdk = mercadopago.SDK(settings.MERCADOPAGO_ACCESS_TOKEN)
        respuesta = sdk.payment().search({
            'external_reference': referencia_externa(orden), 'sort': 'date_created', 'criteria': 'desc',
        })
        pagos = respuesta.get('response', {}).get('results', []) if respuesta.get('status') == 200 else []
    except Exception as e:
        logger.error(f"Error buscando pagos de la compra #{orden.id} en Mercado Pago: {e}")
        return None
    return next((p for p in pagos if p.get('status') == 'approved' and pago_corresponde(orden, p)), None)


def verificar_ordenes_pendientes(ordenes):
    """
    Confirma las compras pendientes que ya tienen un pago aprobado en
    Mercado Pago. Los pagos rechazados no se aplican aca: el cliente puede
    reintentar el pago con la misma compra.
    """
    for orden in ordenes:
        if orden.estado == 'pendiente':
            pago = buscar_pago_aprobado(orden)
            if pago:
                confirmar_pago(orden, pago.get('id'), pago.get('payment_type_id'))


def orden_de_pago(payment):
    """Compra a la que corresponde un pago, segun su referencia y su monto."""
    partes = str(payment.get('external_reference') or '').split('-')
    if len(partes) != 3 or partes[0] != 'bm' or not partes[1].isdigit():
        return None
    orden = Orden.objects.filter(id=int(partes[1])).first()
    return orden if orden and pago_corresponde(orden, payment) else None


def aplicar_estado_pago(orden, payment):
    """
    Actualiza la compra segun el estado que informa Mercado Pago.
    Es lo unico que puede marcar una compra como pagada.
    """
    estado_mp = payment.get('status')
    if estado_mp == 'approved':
        confirmar_pago(orden, payment.get('id'), payment.get('payment_type_id'))
    elif estado_mp in ('rejected', 'cancelled') and orden.estado == 'pendiente':
        cancelar_orden(orden, devolver_al_carrito=True)
    orden.refresh_from_db()
    return estado_mp


class PagoViewSet(viewsets.GenericViewSet):
    """Integracion con Mercado Pago Checkout Pro (unico metodo de pago)."""
    queryset = Pago.objects.none()

    @action(detail=False, methods=['post'], url_path='crear-preferencia',
            permission_classes=[permissions.IsAuthenticated])
    def crear_preferencia(self, request):
        orden_id = request.data.get('orden_id')
        orden = Orden.objects.filter(id=orden_id, usuario=request.user, estado='pendiente').first()
        if not orden:
            return Response({'error': 'Orden no encontrada o ya procesada'}, status=status.HTTP_404_NOT_FOUND)

        moneda = settings.MERCADOPAGO_CURRENCY_ID
        productos = obtener_lineas_compra(orden.id)
        costo_envio = float(orden.costo_envio or 0)
        total_productos = sum(item['subtotal'] for item in productos)

        # El cupon descuenta sobre los productos: se reparte en cada precio
        # para que la suma de los items coincida con el total de la compra.
        objetivo = max(0.0, float(orden.total) - costo_envio)
        factor = objetivo / total_productos if total_productos > 0 else 1.0

        items = []
        for item in productos:
            titulo = item['nombre_producto']
            if factor < 0.999:
                titulo = f"{titulo} ({round((1 - factor) * 100)}% OFF)"
            items.append({
                "title": titulo[:255],
                "quantity": item['cantidad'],
                "unit_price": max(0.01, round(item['precio_producto'] * factor, 2)),
                "currency_id": moneda,
            })

        if costo_envio > 0:
            items.append({
                "title": "Envío a domicilio",
                "quantity": 1,
                "unit_price": costo_envio,
                "currency_id": moneda,
            })

        origin = request.headers.get('Origin') or 'http://localhost:5173'
        back_urls = {
            "success": settings.MERCADOPAGO_SUCCESS_URL or f"{origin}/pago/exitoso",
            "failure": settings.MERCADOPAGO_FAILURE_URL or f"{origin}/pago/fallido",
            "pending": settings.MERCADOPAGO_PENDING_URL or f"{origin}/pago/pendiente",
        }

        preference_data = {
            "items": items,
            "payer": {"email": request.user.email, "name": request.user.get_full_name()},
            "back_urls": back_urls,
            "external_reference": referencia_externa(orden),
            "statement_descriptor": "BLOQUE MUNDO",
            # El link de pago vence junto con la compra (hora de Argentina)
            "expires": True,
            "expiration_date_from": orden.fecha.strftime('%Y-%m-%dT%H:%M:%S.000-03:00'),
            "expiration_date_to": vencimiento(orden).strftime('%Y-%m-%dT%H:%M:%S.000-03:00'),
        }

        # Mercado Pago solo acepta auto_return y notificaciones con URLs publicas HTTPS
        if back_urls["success"].startswith('https://'):
            preference_data["auto_return"] = "approved"
        if settings.MERCADOPAGO_WEBHOOK_URL.startswith('https://'):
            preference_data["notification_url"] = settings.MERCADOPAGO_WEBHOOK_URL

        try:
            sdk = mercadopago.SDK(settings.MERCADOPAGO_ACCESS_TOKEN)
            respuesta = sdk.preference().create(preference_data)
        except Exception as e:
            logger.error(f"Error creando preferencia de Mercado Pago: {e}")
            return Response({'error': 'No se pudo conectar con Mercado Pago'}, status=status.HTTP_502_BAD_GATEWAY)

        preference = respuesta.get("response", {})
        if respuesta.get("status") != 201:
            logger.error(f"Mercado Pago rechazo la preferencia: {preference}")
            return Response({'error': f'Mercado Pago: {preference}'}, status=status.HTTP_400_BAD_REQUEST)

        Pago.objects.filter(orden=orden).update(preference_id=preference.get('id'))

        return Response({
            'preference_id': preference.get('id'),
            'init_point': preference.get('init_point'),
            'sandbox_init_point': preference.get('sandbox_init_point'),
            'orden_id': orden.id,
            'total': float(orden.total),
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='confirmar-retorno',
            permission_classes=[permissions.AllowAny])
    def confirmar_retorno(self, request):
        """
        Lo llama el frontend al volver de Mercado Pago. El estado del pago se
        consulta SIEMPRE a Mercado Pago con el payment_id; lo que mande el
        navegador (status, collection_status) no se tiene en cuenta.
        """
        payment_id = request.data.get('payment_id')
        payment = consultar_pago_mp(payment_id)

        # Sin numero de pago (por ejemplo, el cliente volvio sin pasar por
        # Mercado Pago): se busca un pago aprobado de la compra.
        referencia = str(request.data.get('external_reference') or '').replace('orden_', '')
        if not payment and referencia.isdigit():
            orden = Orden.objects.filter(id=int(referencia)).first()
            if orden:
                verificar_ordenes_pendientes([orden])
                orden.refresh_from_db()
                aprobada = orden.estado not in ('pendiente', 'cancelado')
                return Response({
                    'status': 'approved' if aprobada else 'pending',
                    'orden_id': orden.id,
                    'estado_orden': orden.estado,
                }, status=status.HTTP_200_OK)

        if not payment:
            return Response({
                'status': 'no_verificado',
                'message': 'No se pudo verificar el pago con Mercado Pago',
            }, status=status.HTTP_200_OK)

        orden = orden_de_pago(payment)
        if not orden:
            return Response({'status': payment.get('status'), 'message': 'Compra no encontrada'}, status=status.HTTP_200_OK)

        estado_mp = aplicar_estado_pago(orden, payment)
        return Response({
            'status': estado_mp,
            'orden_id': orden.id,
            'estado_orden': orden.estado,
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='verificar',
            permission_classes=[permissions.IsAuthenticated])
    def verificar(self, request):
        """
        La tienda lo consulta mientras el cliente paga en otra pestaña.
        Si Mercado Pago ya aprobo el pago, la compra queda pagada.
        """
        orden = Orden.objects.filter(id=request.data.get('orden_id')).first()
        if not orden or (orden.usuario_id != request.user.id and not request.user.is_staff):
            return Response({'error': 'Compra no encontrada'}, status=status.HTTP_404_NOT_FOUND)
        verificar_ordenes_pendientes([orden])
        orden.refresh_from_db()
        return Response({'orden_id': orden.id, 'estado_orden': orden.estado})

    @action(detail=False, methods=['post'], url_path='webhook',
            permission_classes=[permissions.AllowAny])
    def webhook(self, request):
        """Notificacion de Mercado Pago (solo funciona con una URL publica HTTPS)."""
        topic = request.data.get('topic') or request.data.get('type') or request.query_params.get('topic')
        if topic != 'payment':
            return Response({'status': 'ok'})

        payment_id = (request.data.get('data') or {}).get('id') or request.query_params.get('id')
        payment = consultar_pago_mp(payment_id)
        if payment:
            orden = orden_de_pago(payment)
            if orden:
                aplicar_estado_pago(orden, payment)
        return Response({'status': 'ok'})
