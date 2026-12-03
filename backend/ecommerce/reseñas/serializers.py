from rest_framework import serializers
from django.db import connection
from .models import Reseña


def compro_producto(usuario, producto_id):
    """El usuario tiene una compra pagada de este producto."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT 1
            FROM linea_compra lc
            JOIN compra c ON c.id_compra = lc.id_compra
            WHERE c.id_usuario = %s AND lc.id_producto = %s
              AND c.estado IN ('pagado', 'procesando', 'enviado', 'entregado')
            LIMIT 1
            """,
            [usuario.id, producto_id],
        )
        return cursor.fetchone() is not None


class ReseñaSerializer(serializers.ModelSerializer):
    """Las reseñas son anonimas: solo se publican la calificacion, el texto y la fecha."""

    class Meta:
        model = Reseña
        fields = ['id', 'producto', 'calificacion', 'comentario', 'fecha']
        read_only_fields = ['fecha']

    def validate(self, data):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError("Debe estar autenticado para dejar una reseña.")

        producto = data.get('producto') or getattr(self.instance, 'producto', None)
        if not compro_producto(request.user, producto.id):
            raise serializers.ValidationError("Debe comprar el producto antes de poder dejar una reseña.")

        return data
