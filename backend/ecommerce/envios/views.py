from rest_framework import viewsets, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.db import connection
from .models import Envio, ConfiguracionEnvio
from .serializers import EnvioSerializer
from .correo_argentino import calcular_cotizacion_correo_argentino


class EnvioViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = EnvioSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Envio.objects.filter(orden__usuario=self.request.user)


@api_view(['POST', 'GET'])
@permission_classes([permissions.AllowAny])
def cotizar_envio(request):
    """
    Endpoint público para cotizar envíos integrando la función PostgreSQL
    calcular_costo_envio(cp) con el formato de opciones esperado por el frontend.
    """
    if request.method == 'GET':
        codigo_postal = request.query_params.get('codigo_postal', '')
        try:
            subtotal = float(request.query_params.get('subtotal', 0))
        except (ValueError, TypeError):
            subtotal = 0
    else:
        codigo_postal = request.data.get('codigo_postal', '')
        try:
            subtotal = float(request.data.get('subtotal', 0))
        except (ValueError, TypeError):
            subtotal = 0

    cp = str(codigo_postal).strip()
    if not cp:
        return Response(
            {'error': 'Debes proporcionar un código postal para cotizar el envío.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    monto_envio_gratis = float(ConfiguracionEnvio.monto_gratis())

    # 1. Consultar la función PostgreSQL calcular_costo_envio(p_codigo_postal)
    with connection.cursor() as cursor:
        cursor.execute("SELECT calcular_costo_envio(%s)", [cp])
        costo_pg = float(cursor.fetchone()[0])

    # 2. Construir la estructura completa esperada por el frontend (incluyendo opciones y region)
    cotizacion = calcular_cotizacion_correo_argentino(
        codigo_postal=cp,
        subtotal_carrito=subtotal,
        monto_envio_gratis=monto_envio_gratis,
    )

    aplica_gratis = cotizacion.get('envio_gratis_activo', False)
    costo_domicilio_final = 0 if aplica_gratis else costo_pg

    # La base registra dos formas de entrega (tabla envio, tipo_entrega):
    # envio a domicilio y retiro en el local. El costo del domicilio sale
    # de calcular_costo_envio(), que es el mismo que cobra pr_concretar_compra.
    cotizacion['opciones'] = [o for o in cotizacion.get('opciones', []) if o['id'] != 'correo_sucursal']
    for opcion in cotizacion['opciones']:
        if opcion['id'] == 'correo_domicilio':
            opcion['costo'] = costo_domicilio_final
            opcion['costo_original'] = costo_pg

    cotizacion['costo'] = costo_domicilio_final
    cotizacion['costo_envio'] = costo_domicilio_final
    cotizacion['costo_original'] = costo_pg
    cotizacion['envio_gratis'] = aplica_gratis

    return Response(cotizacion, status=status.HTTP_200_OK)


@api_view(['GET', 'PUT'])
@permission_classes([permissions.AllowAny])
def configuracion_envio(request):
    """
    GET (publico): monto a partir del cual el envio es gratis.
    PUT (administradores): cambia ese monto.
    """
    config = ConfiguracionEnvio.objects.first() or ConfiguracionEnvio.objects.create()
    if request.method == 'PUT':
        if not (request.user.is_authenticated and request.user.is_staff):
            return Response({'error': 'Solo administradores.'}, status=status.HTTP_403_FORBIDDEN)
        try:
            monto = float(request.data.get('monto_envio_gratis'))
            if monto < 0:
                raise ValueError
        except (TypeError, ValueError):
            return Response({'error': 'Ingresá un monto válido.'}, status=status.HTTP_400_BAD_REQUEST)
        config.monto_envio_gratis = monto
        config.save()
    return Response({'monto_envio_gratis': float(config.monto_envio_gratis)})
