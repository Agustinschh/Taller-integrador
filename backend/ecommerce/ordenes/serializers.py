from rest_framework import serializers
from django.db import connection
from .models import Orden
from .services import vencimiento


def obtener_lineas_compra(orden_id):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT lc.id_producto, p.nombre_producto, lc.precio_unitario, lc.cantidad, lc.subtotal
            FROM linea_compra lc
            JOIN producto p ON p.id_producto = lc.id_producto
            WHERE lc.id_compra = %s
            ORDER BY lc.id_producto
            """,
            [orden_id],
        )
        rows = cursor.fetchall()
    return [
        {
            'id': r[0],
            'orden': orden_id,
            'producto_id': r[0],
            'nombre_producto': r[1],
            'precio_producto': float(r[2]),
            'cantidad': r[3],
            'subtotal': float(r[4]),
        }
        for r in rows
    ]


class OrdenSerializer(serializers.ModelSerializer):
    productos = serializers.SerializerMethodField()
    total_productos = serializers.SerializerMethodField()
    fecha_formateada = serializers.SerializerMethodField()
    metodo_entrega_display = serializers.SerializerMethodField()
    metodo_entrega = serializers.ReadOnlyField()
    costo_envio = serializers.ReadOnlyField()
    estado_envio = serializers.SerializerMethodField()
    estado_pago = serializers.SerializerMethodField()
    direccion_envio = serializers.ReadOnlyField()
    email_contacto = serializers.ReadOnlyField()
    nombre_completo = serializers.ReadOnlyField()
    vence = serializers.SerializerMethodField()

    class Meta:
        model = Orden
        fields = '__all__'

    def get_productos(self, obj):
        return obtener_lineas_compra(obj.id)

    def get_total_productos(self, obj):
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM linea_compra WHERE id_compra = %s", [obj.id])
            return cursor.fetchone()[0]

    def get_fecha_formateada(self, obj):
        return obj.fecha.strftime('%d/%m/%Y %H:%M') if obj.fecha else ''

    def get_metodo_entrega_display(self, obj):
        return obj.get_metodo_entrega_display()

    def get_estado_envio(self, obj):
        envio = obj._envio()
        return envio.get_estado_display() if envio else None

    def get_vence(self, obj):
        """Hasta cuando se puede pagar una compra pendiente."""
        return vencimiento(obj).isoformat() if obj.estado == 'pendiente' and obj.fecha else None

    def get_estado_pago(self, obj):
        pago = getattr(obj, 'pago', None)
        return pago.estado if pago else None
