from django.contrib import admin
from .models import Cupon


@admin.register(Cupon)
class CuponAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'porcentaje_descuento', 'usado', 'fecha_fin')
    list_filter = ('usado', 'fecha_fin')
    search_fields = ('codigo',)
