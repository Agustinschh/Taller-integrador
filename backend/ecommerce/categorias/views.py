from django.db.models import Count, Q
from rest_framework import serializers, viewsets

from categorias.models import Categoria


class CategoriaSerializer(serializers.ModelSerializer):
    cantidad_productos = serializers.IntegerField(read_only=True)

    class Meta:
        model = Categoria
        fields = ['id', 'nombre', 'descripcion', 'activo', 'cantidad_productos']


class CategoriaViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Categorias activas. Con ?con_productos=true devuelve solo las que tienen
    productos a la venta (las que se muestran en el menu).
    """
    serializer_class = CategoriaSerializer
    pagination_class = None

    def get_queryset(self):
        qs = Categoria.objects.filter(activo=True).annotate(
            cantidad_productos=Count('productos', filter=Q(productos__activo=True))
        )
        if self.request.query_params.get('con_productos') == 'true':
            qs = qs.filter(cantidad_productos__gt=0).order_by('-cantidad_productos', 'nombre')
        return qs
