"""
Cambios de estado de una compra que se usan desde varias vistas
(ordenes, pagos y el panel de administracion).
"""
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


@transaction.atomic
def cancelar_orden(orden):
    """
    Cancela una compra pendiente. Al pasar el pago a CANCELADO, el
    trigger 3 (trg_reponer_stock_por_cancelacion) devuelve el stock.
    El cupon usado vuelve a quedar disponible.
    """
    from pagos.models import Pago

    pago = Pago.objects.filter(orden=orden).first()
    if pago and pago.estado != 'CANCELADO':
        pago.estado = 'CANCELADO'
        pago.save(update_fields=['estado'])

    orden.estado = 'cancelado'
    orden.save(update_fields=['estado'])

    if orden.cupon and orden.cupon.usado:
        orden.cupon.usado = False
        orden.cupon.save(update_fields=['usado'])


def confirmar_pago(orden, payment_id=None, payment_type=None):
    """
    Marca la compra como pagada. Solo se llama cuando Mercado Pago confirma
    que el pago esta aprobado. Devuelve True si la compra cambio de estado.
    """
    from pagos.models import Pago

    with transaction.atomic():
        orden = type(orden).objects.select_for_update().get(pk=orden.pk)
        if orden.estado != 'pendiente':
            return False

        orden.estado = 'pagado'
        orden.save(update_fields=['estado'])

        pago, _ = Pago.objects.get_or_create(orden=orden, defaults={'monto': orden.total})
        pago.estado = 'APROBADO'
        if payment_id:
            pago.payment_id = str(payment_id)
        if payment_type:
            pago.payment_type = payment_type
        pago.save()

    return True


ESTADOS_CON_COMPROBANTE = ('pagado', 'procesando', 'enviado', 'entregado')


def contexto_comprobante(orden):
    from .serializers import obtener_lineas_compra

    return {
        'orden': orden,
        'usuario': orden.usuario,
        'productos': obtener_lineas_compra(orden.id),
        'costo_envio': orden.costo_envio,
        'metodo_entrega': orden.get_metodo_entrega_display(),
        'direccion_envio': orden.direccion_envio,
    }


def comprobante_html(orden):
    """Comprobante de la compra en HTML (para ver, imprimir o guardar como PDF)."""
    return render_to_string('emails/comprobante_compra.html', contexto_comprobante(orden))


def enviar_comprobante(orden):
    """
    Envia el comprobante de la compra al email del cliente. Lo usa el boton
    "Enviar por email". Devuelve True si se envio.
    """
    contexto = contexto_comprobante(orden)
    try:
        html = render_to_string('emails/comprobante_compra.html', contexto)
        texto = render_to_string('emails/comprobante_compra.txt', contexto)
        send_mail(
            subject=f'Bloque Mundo - Comprobante de tu compra #{orden.id}',
            message=texto,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[orden.usuario.email],
            html_message=html,
        )
        return True
    except Exception as e:
        logger.error(f"No se pudo enviar el comprobante de la compra #{orden.id}: {e}")
        return False


# Estados que el administrador puede asignar a una compra pagada, y el
# estado del envio que corresponde a cada uno.
ESTADOS_ADMIN = {
    'procesando': 'PREPARACION',
    'enviado': 'EN_CAMINO',
    'entregado': 'ENTREGADO',
}


def cambiar_estado_admin(orden, estado):
    """
    Cambio de estado hecho por un administrador.
    - Una compra pagada avanza a procesando, enviado o entregado.
    - Una compra pendiente (sin pagar) se puede cancelar: se repone el stock.
    Devuelve un mensaje de error o None si el cambio se hizo.
    """
    from envios.models import Envio

    if estado == 'cancelado':
        if orden.estado != 'pendiente':
            return 'Solo se pueden cancelar compras pendientes de pago.'
        cancelar_orden(orden)
        return None

    if estado not in ESTADOS_ADMIN:
        return 'Estado no válido.'
    if orden.estado in ('pendiente', 'cancelado'):
        return 'La compra todavía no está pagada o fue cancelada.'

    with transaction.atomic():
        orden.estado = estado
        orden.save(update_fields=['estado'])
        Envio.objects.filter(orden=orden).update(estado=ESTADOS_ADMIN[estado])
    return None
