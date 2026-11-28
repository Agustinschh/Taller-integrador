from django.contrib import admin
from django.db import connection
from django.utils.html import format_html

from .models import Orden
from .services import cancelar_orden
from envios.models import Envio
from pagos.models import Pago

COLORES_ESTADO = {
    'pendiente': '#f39c12',
    'pagado': '#27ae60',
    'procesando': '#3498db',
    'enviado': '#9b59b6',
    'entregado': '#16a085',
    'cancelado': '#e74c3c',
}


class EnvioInline(admin.StackedInline):
    model = Envio
    extra = 0
    can_delete = False
    fields = ['tipo', 'direccion', 'costo', 'estado']
    readonly_fields = ['tipo', 'direccion', 'costo']
    verbose_name_plural = "Envío"


class PagoInline(admin.StackedInline):
    model = Pago
    extra = 0
    can_delete = False
    fields = ['monto', 'estado', 'metodo_pago', 'payment_id', 'payment_type', 'fecha']
    readonly_fields = fields
    verbose_name_plural = "Pago (Mercado Pago)"

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Orden)
class OrdenAdmin(admin.ModelAdmin):
    """Gestion de compras por los administradores."""
    list_display = ['numero_orden', 'cliente', 'total_formateado', 'estado_display', 'fecha']
    list_filter = ['estado', 'fecha']
    search_fields = ['id', 'usuario__email', 'usuario__first_name', 'usuario__last_name']
    date_hierarchy = 'fecha'
    ordering = ['-fecha']
    list_per_page = 25
    inlines = [EnvioInline, PagoInline]
    fields = ['usuario', 'fecha', 'productos', 'subtotal', 'descuento', 'cupon', 'total', 'estado']
    readonly_fields = ['usuario', 'fecha', 'productos', 'subtotal', 'descuento', 'cupon', 'total']
    actions = ['marcar_procesando', 'marcar_enviado', 'marcar_entregado', 'marcar_cancelado']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('usuario', 'cupon')

    def has_add_permission(self, request):
        # Las compras las crea el cliente desde la tienda
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        # Cancelar una compra pendiente desde el formulario tambien repone el stock
        if change and 'estado' in form.changed_data and obj.estado == 'cancelado':
            if form.initial.get('estado') == 'pendiente':
                cancelar_orden(obj)
                return
        super().save_model(request, obj, form, change)

    def numero_orden(self, obj):
        return f"#{obj.id}"
    numero_orden.short_description = "Nº"
    numero_orden.admin_order_field = 'id'

    def cliente(self, obj):
        return format_html('{}<br><small>{}</small>', obj.nombre_completo, obj.usuario.email)
    cliente.short_description = "Cliente"

    def total_formateado(self, obj):
        return f"${obj.total:,.2f}"
    total_formateado.short_description = "Total"
    total_formateado.admin_order_field = 'total'

    def estado_display(self, obj):
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;border-radius:10px;font-size:11px;">{}</span>',
            COLORES_ESTADO.get(obj.estado, '#95a5a6'), obj.get_estado_display().upper(),
        )
    estado_display.short_description = "Estado"

    def productos(self, obj):
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT p.nombre_producto, lc.cantidad, lc.subtotal
                   FROM linea_compra lc JOIN producto p ON p.id_producto = lc.id_producto
                   WHERE lc.id_compra = %s""",
                [obj.id],
            )
            filas = cursor.fetchall()
        return format_html('<br>'.join(f"{cant} x {nombre} (${sub:,.2f})" for nombre, cant, sub in filas)) if filas else '-'
    productos.short_description = "Productos"

    def _cambiar_estado(self, request, queryset, estado, estado_envio=None):
        count = 0
        for orden in queryset.exclude(estado__in=['pendiente', 'cancelado']):
            orden.estado = estado
            orden.save(update_fields=['estado'])
            if estado_envio:
                Envio.objects.filter(orden=orden).update(estado=estado_envio)
            count += 1
        self.message_user(request, f'{count} compras actualizadas a "{estado}". Las pendientes o canceladas no se modifican.')

    @admin.action(description="Marcar como procesando")
    def marcar_procesando(self, request, queryset):
        self._cambiar_estado(request, queryset, 'procesando', 'PREPARACION')

    @admin.action(description="Marcar como enviado")
    def marcar_enviado(self, request, queryset):
        self._cambiar_estado(request, queryset, 'enviado', 'EN_CAMINO')

    @admin.action(description="Marcar como entregado")
    def marcar_entregado(self, request, queryset):
        self._cambiar_estado(request, queryset, 'entregado', 'ENTREGADO')

    @admin.action(description="Cancelar compras pendientes (repone stock)")
    def marcar_cancelado(self, request, queryset):
        count = 0
        for orden in queryset.filter(estado='pendiente'):
            cancelar_orden(orden)
            count += 1
        self.message_user(request, f'{count} compras pendientes canceladas.')
