import django_filters
from django.db import models
from .models import Producto


class ProductoFilter(django_filters.FilterSet):
    precio_min = django_filters.NumberFilter(field_name="precio", lookup_expr='gte')
    precio_max = django_filters.NumberFilter(field_name="precio", lookup_expr='lte')
    en_stock = django_filters.BooleanFilter(method='filter_en_stock')
    categorias__nombre = django_filters.CharFilter(method='filter_categoria_nombre')
    categoria = django_filters.CharFilter(field_name='categoria__nombre', lookup_expr='iexact')
    destacado = django_filters.BooleanFilter(field_name="destacado")
    pelicula = django_filters.CharFilter(method='filter_pelicula_saga')
    saga = django_filters.CharFilter(method='filter_pelicula_saga')
    edad = django_filters.CharFilter(method='filter_edad')

    class Meta:
        model = Producto
        fields = ['destacado', 'categoria', 'pelicula', 'saga', 'edad']

    def filter_en_stock(self, queryset, name, value):
        if value:
            return queryset.filter(stock__gt=0)
        return queryset.filter(stock=0)

    def filter_categoria_nombre(self, queryset, name, value):
        if not value:
            return queryset
        val = value.strip()
        return queryset.filter(
            models.Q(categoria__nombre__icontains=val)
            | models.Q(pelicula__nombre__icontains=val)
            | models.Q(edad__rango__icontains=val)
            | models.Q(nombre__icontains=val)
        ).distinct()

    def filter_pelicula_saga(self, queryset, name, value):
        """Productos de una pelicula o franquicia (tabla pelicula)."""
        if not value:
            return queryset
        return queryset.filter(pelicula__nombre__iexact=value.strip())

    def filter_edad(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(edad__rango__icontains=value.strip()).distinct()
