from rest_framework import serializers
from .models import Cupon


class CuponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cupon
        fields = ['codigo', 'porcentaje_descuento']


class CuponAdminSerializer(serializers.ModelSerializer):
    """Alta y edicion de cupones desde el panel de administracion."""
    vigente = serializers.SerializerMethodField()

    class Meta:
        model = Cupon
        fields = ['id', 'codigo', 'porcentaje_descuento', 'usado', 'fecha_fin', 'vigente']

    def get_vigente(self, obj):
        return obj.is_valid()

    def validate_codigo(self, value):
        value = value.upper().strip()
        if not value.isalnum():
            raise serializers.ValidationError('El código solo puede tener letras y números.')
        return value

    def validate_porcentaje_descuento(self, value):
        if not 0 < value <= 100:
            raise serializers.ValidationError('El descuento debe ser mayor a 0 y hasta 100.')
        return value
