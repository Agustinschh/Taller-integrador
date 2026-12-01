from django.core.cache import cache

from .services import cancelar_pendientes_vencidas


class CancelarComprasVencidasMiddleware:
    """
    Revisa las compras pendientes vencidas mientras se usa la tienda, sin
    necesidad de una tarea programada. Corre como mucho una vez por minuto.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith('/api/') and cache.add('revision_compras_vencidas', True, 60):
            try:
                cancelar_pendientes_vencidas()
            except Exception:  # nunca debe romper el pedido del cliente
                cache.delete('revision_compras_vencidas')
        return self.get_response(request)
