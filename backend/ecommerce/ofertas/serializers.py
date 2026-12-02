from rest_framework import serializers
from .models import Oferta, Combo, ComboProducto
from productos.models import Producto
from productos.serializers import ProductoSerializer
from django.db import transaction
import json

class OfertaSerializer(serializers.ModelSerializer):
    producto = ProductoSerializer(read_only=True)
    precio_con_descuento = serializers.ReadOnlyField()
    is_active = serializers.ReadOnlyField()

    class Meta:
        model = Oferta
        fields = [
            'id',
            'producto',
            'porcentaje_descuento',
            'descripcion',
            'activo',
            'fecha_inicio',
            'fecha_fin',
            'precio_con_descuento',
            'is_active',
        ]


class PromocionAdminSerializer(serializers.ModelSerializer):
    """Alta y edicion de promociones desde el panel de administracion."""
    producto_nombre = serializers.CharField(source='producto.nombre', read_only=True)
    producto_precio = serializers.DecimalField(source='producto.precio', max_digits=10, decimal_places=2, read_only=True)
    precio_con_descuento = serializers.ReadOnlyField()
    vigente = serializers.SerializerMethodField()

    class Meta:
        model = Oferta
        fields = [
            'id', 'producto', 'producto_nombre', 'producto_precio', 'descripcion',
            'porcentaje_descuento', 'fecha_inicio', 'fecha_fin', 'activo',
            'precio_con_descuento', 'vigente',
        ]
        extra_kwargs = {'producto': {'required': True, 'allow_null': False}}

    def get_vigente(self, obj):
        return obj.is_active()

    def validate_porcentaje_descuento(self, value):
        if not 1 <= value <= 100:
            raise serializers.ValidationError('El descuento debe estar entre 1 y 100.')
        return value

    def validate(self, data):
        inicio = data.get('fecha_inicio', getattr(self.instance, 'fecha_inicio', None))
        fin = data.get('fecha_fin', getattr(self.instance, 'fecha_fin', None))
        if inicio and fin and fin <= inicio:
            raise serializers.ValidationError({'fecha_fin': 'La fecha de fin debe ser posterior a la de inicio.'})
        activo = data.get('activo', getattr(self.instance, 'activo', True))
        producto = data.get('producto', getattr(self.instance, 'producto', None))
        if activo and producto:
            otra = Oferta.superpuesta(producto.id, inicio, fin, getattr(self.instance, 'id', None))
            if otra:
                raise serializers.ValidationError(Oferta.mensaje_superpuesta(otra))
        return data


class ComboProductoSerializer(serializers.ModelSerializer):
    producto = ProductoSerializer(read_only=True)
    producto_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = ComboProducto
        fields = ['id', 'producto', 'producto_id', 'cantidad']


class ComboSerializer(serializers.ModelSerializer):
    items = ComboProductoSerializer(many=True, read_only=True)
    items_input = serializers.CharField(write_only=True, required=False)
    precio_original_total = serializers.ReadOnlyField()
    porcentaje_ahorro = serializers.ReadOnlyField()
    stock = serializers.ReadOnlyField()
    imagen = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = Combo
        fields = [
            'id',
            'nombre',
            'descripcion',
            'precio',
            'stock',
            'imagen',
            'imagen_url',
            'tema',
            'activo',
            'destacado',
            'precio_original_total',
            'porcentaje_ahorro',
            'items',
            'items_input',
            'created_at'
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.imagen:
            img_str = str(instance.imagen)
            if not img_str.startswith('http'):
                request = self.context.get('request')
                if request is not None:
                    data['imagen'] = request.build_absolute_uri(instance.imagen.url)
                else:
                    data['imagen'] = instance.imagen.url
            else:
                data['imagen'] = img_str
        elif instance.imagen_url:
            data['imagen'] = instance.imagen_url
        else:
            data['imagen'] = None
        return data

    def create(self, validated_data):
        items_input_raw = validated_data.pop('items_input', None)
        
        with transaction.atomic():
            combo = Combo.objects.create(**validated_data)
            
            # Parsear items_input si viene como JSON string o lista
            items_list = []
            if items_input_raw:
                try:
                    if isinstance(items_input_raw, str):
                        items_list = json.loads(items_input_raw)
                    elif isinstance(items_input_raw, list):
                        items_list = items_input_raw
                except Exception as e:
                    raise serializers.ValidationError({"items_input": f"Formato inválido de items: {str(e)}"})

            for item in items_list:
                prod_id = item.get('producto_id') or item.get('id')
                cant = int(item.get('cantidad', 1))
                if prod_id:
                    ComboProducto.objects.create(
                        combo=combo,
                        producto_id=prod_id,
                        cantidad=cant
                    )

            # El stock de los productos individuales se descuenta al concretar la compra
            # mediante los triggers de PostgreSQL (linea_compra -> movimiento_stock -> producto.stock).
            return combo

    def update(self, instance, validated_data):
        items_input_raw = validated_data.pop('items_input', None)

        with transaction.atomic():
            if items_input_raw is not None:
                instance.items.all().delete()
                items_list = []
                try:
                    if isinstance(items_input_raw, str):
                        items_list = json.loads(items_input_raw)
                    elif isinstance(items_input_raw, list):
                        items_list = items_input_raw
                except Exception as e:
                    raise serializers.ValidationError({"items_input": f"Formato inválido de items: {str(e)}"})

                for item in items_list:
                    prod_id = item.get('producto_id') or item.get('id')
                    cant = int(item.get('cantidad', 1))
                    if prod_id:
                        ComboProducto.objects.create(
                            combo=instance,
                            producto_id=prod_id,
                            cantidad=cant
                        )

            for attr, value in validated_data.items():
                setattr(instance, attr, value)

            instance.save()
            return instance