from django.contrib import admin
from .models import Envio, ConfiguracionEnvio


@admin.register(Envio)
class EnvioAdmin(admin.ModelAdmin):
    list_display = ('id', 'orden', 'tipo', 'estado', 'costo', 'direccion', 'localidad', 'provincia')
    list_filter = ('tipo', 'estado', 'provincia')
    list_editable = ('estado',)
    search_fields = ('orden__id', 'direccion', 'localidad', 'codigo_postal')


@admin.register(ConfiguracionEnvio)
class ConfiguracionEnvioAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'monto_envio_gratis')
    list_editable = ('monto_envio_gratis',)
    list_display_links = ('__str__',)

    def has_add_permission(self, request):
        # Hay una sola configuracion
        return not ConfiguracionEnvio.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
