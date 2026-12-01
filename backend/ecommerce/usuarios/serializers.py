from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import Usuario


class UsuarioSerializer(serializers.ModelSerializer):
    """Listado de usuarios (solo administradores)."""
    class Meta:
        model = Usuario
        fields = ['id', 'email', 'first_name', 'last_name', 'direccion', 'codigo_postal', 'is_staff', 'is_active']
        read_only_fields = fields


class UsuarioProfileSerializer(serializers.ModelSerializer):
    """Perfil del usuario autenticado."""
    username = serializers.ReadOnlyField()

    class Meta:
        model = Usuario
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'direccion', 'codigo_postal', 'is_staff', 'is_superuser',
        ]
        read_only_fields = ['id', 'username', 'email', 'is_staff', 'is_superuser']
        # Los datos de contacto se pueden editar pero no dejar vacios
        extra_kwargs = {
            'first_name': {'allow_blank': False},
            'last_name': {'allow_blank': False},
            'direccion': {'allow_blank': False},
            'codigo_postal': {'allow_blank': False},
        }

    def validate(self, attrs):
        return {k: v.strip() if isinstance(v, str) else v for k, v in attrs.items()}


class RegistroUsuarioSerializer(serializers.ModelSerializer):
    """
    Registro de clientes. Pide los datos que exige el requerimiento:
    nombre y apellido, email, direccion de envio y codigo postal.
    """
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = Usuario
        fields = ['email', 'password', 'first_name', 'last_name', 'direccion', 'codigo_postal']
        extra_kwargs = {
            'first_name': {'required': True, 'allow_blank': False},
            'last_name': {'required': True, 'allow_blank': False},
            'direccion': {'required': True, 'allow_blank': False},
            'codigo_postal': {'required': True, 'allow_blank': False},
        }

    def validate_email(self, value):
        value = value.lower().strip()
        if Usuario.objects.filter(email=value).exists():
            raise serializers.ValidationError("Este email ya está registrado.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        email = validated_data.pop('email')
        return Usuario.objects.create_user(email=email, password=password, **validated_data)
