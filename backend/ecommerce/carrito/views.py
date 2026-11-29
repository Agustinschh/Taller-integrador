from decimal import Decimal, ROUND_HALF_UP

from django.db import connection
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Carrito
from productos.models import Producto
from productos.serializers import ProductoSerializer

CENTAVO = Decimal('0.01')


def precio_vigente(producto):
    """Precio del producto con la promocion vigente aplicada (si tiene)."""
    now = timezone.now()
    oferta = producto.ofertas.filter(
        activo=True,
        fecha_inicio__lte=now,
        fecha_fin__gte=now,
    ).first()
    if oferta:
        return Decimal(oferta.precio_con_descuento).quantize(CENTAVO, rounding=ROUND_HALF_UP), True, int(oferta.porcentaje_descuento)
    return Decimal(producto.precio), False, 0


class CarritoViewSet(viewsets.ViewSet):
    """
    Carrito del usuario autenticado (requerimiento: solo usuarios
    autenticados pueden comprar). Usa el procedimiento pr_agregar_al_carrito
    y el trigger 5 mantiene actualizado carrito.total.
    """
    permission_classes = [IsAuthenticated]

    def _get_carrito(self, request, create=False):
        carrito = Carrito.objects.filter(usuario=request.user).first()
        if not carrito and create:
            carrito = Carrito.objects.create(usuario=request.user, total=0)
        return carrito

    def _leer_linea(self, carrito_id, producto_id):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT cantidad, subtotal FROM linea_carrito WHERE id_carrito = %s AND id_producto = %s",
                [carrito_id, producto_id],
            )
            return cursor.fetchone()

    def _get_lineas_sanitizadas(self, carrito, request, avisos=None):
        """
        Devuelve los productos del carrito revisados contra el stock actual.
        El carrito no reserva stock: si un producto se quedo sin stock o se dio
        de baja se quita, y si queda menos stock se ajusta la cantidad. Cada
        cambio se agrega a `avisos` para informarle al cliente.
        """
        avisos = avisos if avisos is not None else []
        if not carrito:
            return []

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id_producto, cantidad, subtotal FROM linea_carrito WHERE id_carrito = %s ORDER BY id_producto",
                [carrito.id],
            )
            rows = cursor.fetchall()

        if not rows:
            return []

        productos_map = {
            p.id: p
            for p in Producto.objects.select_related('categoria', 'edad', 'pelicula').filter(id__in=[r[0] for r in rows])
        }

        items = []
        for prod_id, cantidad, subtotal in rows:
            producto = productos_map.get(prod_id)
            # Se quitan del carrito los productos dados de baja o sin stock
            if not producto or not producto.activo or producto.stock <= 0:
                nombre = producto.nombre if producto else 'Un producto'
                motivo = 'se quedó sin stock' if producto and producto.activo else 'ya no está disponible'
                avisos.append(f'{nombre} {motivo} y se quitó de tu carrito.')
                with connection.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM linea_carrito WHERE id_carrito = %s AND id_producto = %s",
                        [carrito.id, prod_id],
                    )
                continue

            subtotal = Decimal(subtotal)
            precio_unitario = (subtotal / cantidad).quantize(CENTAVO, rounding=ROUND_HALF_UP)

            if cantidad > producto.stock:
                avisos.append(
                    f'{producto.nombre}: solo quedan {producto.stock} '
                    f'{"unidad" if producto.stock == 1 else "unidades"}, se ajustó la cantidad.'
                )
                cantidad = producto.stock
                subtotal = (precio_unitario * cantidad).quantize(CENTAVO, rounding=ROUND_HALF_UP)
                with connection.cursor() as cursor:
                    cursor.execute(
                        "UPDATE linea_carrito SET cantidad = %s, subtotal = %s WHERE id_carrito = %s AND id_producto = %s",
                        [cantidad, subtotal, carrito.id, prod_id],
                    )

            precio_lista = Decimal(producto.precio)
            tiene_descuento = precio_unitario < precio_lista - CENTAVO
            pct = round((1 - precio_unitario / precio_lista) * 100) if tiene_descuento and precio_lista > 0 else 0

            items.append({
                'id': producto.id,
                'usuario': carrito.usuario_id,
                'producto': ProductoSerializer(producto, context={'request': request}).data,
                'cantidad': cantidad,
                'subtotal': float(subtotal),
                'precio_unitario': float(precio_unitario),
                'tiene_oferta': tiene_descuento,
                'porcentaje_descuento': pct,
            })

        return items

    def list(self, request):
        carrito = self._get_carrito(request)
        avisos = []
        items = self._get_lineas_sanitizadas(carrito, request, avisos)
        if request.query_params.get('con_avisos') == 'true':
            return Response({'items': items, 'avisos': avisos})
        return Response(items)

    def create(self, request):
        producto_id = request.data.get('producto') or request.data.get('producto_id')
        try:
            cantidad = int(request.data.get('cantidad', 1))
        except (ValueError, TypeError):
            cantidad = 1

        if not producto_id:
            return Response({'error': 'ID del producto es requerido'}, status=status.HTTP_400_BAD_REQUEST)
        if cantidad <= 0:
            return Response({'error': 'La cantidad debe ser mayor a 0'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            producto = Producto.objects.get(id=producto_id, activo=True)
        except (Producto.DoesNotExist, ValueError):
            return Response({'error': 'Producto no encontrado'}, status=status.HTTP_404_NOT_FOUND)

        carrito = self._get_carrito(request, create=True)
        linea = self._leer_linea(carrito.id, producto.id)
        cantidad_previa, subtotal_previo = (linea[0], Decimal(linea[1])) if linea else (0, Decimal('0'))

        if cantidad_previa + cantidad > producto.stock:
            return Response(
                {'error': f'Stock insuficiente. Máximo disponible: {producto.stock}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        precio, _, _ = precio_vigente(producto)
        with connection.cursor() as cursor:
            try:
                # El procedimiento valida el stock y agrega la linea al carrito
                cursor.execute(
                    "CALL pr_agregar_al_carrito(%s, %s, %s)",
                    [request.user.id, producto.id, cantidad],
                )
            except Exception as e:
                return Response({'error': str(e).split('\n')[0]}, status=status.HTTP_400_BAD_REQUEST)

            # El procedimiento usa el precio de lista: si hay una promocion
            # vigente se corrige el subtotal de lo que se acaba de agregar.
            if precio != Decimal(producto.precio):
                cursor.execute(
                    "UPDATE linea_carrito SET subtotal = %s WHERE id_carrito = %s AND id_producto = %s",
                    [subtotal_previo + precio * cantidad, carrito.id, producto.id],
                )

        items = self._get_lineas_sanitizadas(carrito, request)
        item = next((i for i in items if i['id'] == producto.id), None)
        return Response(item or {'id': producto.id, 'cantidad': cantidad}, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        return self.update(request, pk=pk)

    def update(self, request, pk=None):
        carrito = self._get_carrito(request)
        if not carrito:
            return Response({'error': 'Carrito no encontrado'}, status=status.HTTP_404_NOT_FOUND)

        try:
            cantidad = int(request.data.get('cantidad', 1))
            prod_id = int(pk)
        except (ValueError, TypeError):
            return Response({'error': 'Datos inválidos'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            producto = Producto.objects.get(id=prod_id)
        except Producto.DoesNotExist:
            return Response({'error': 'Producto no encontrado'}, status=status.HTTP_404_NOT_FOUND)

        if cantidad <= 0:
            return self.destroy(request, pk=pk)

        if cantidad > producto.stock:
            return Response(
                {'error': f'Stock insuficiente. Máximo disponible: {producto.stock}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        linea = self._leer_linea(carrito.id, prod_id)
        if not linea:
            return Response({'error': 'El producto no está en el carrito'}, status=status.HTTP_404_NOT_FOUND)

        # Se mantiene el precio unitario con el que se agrego el producto
        precio_unitario = Decimal(linea[1]) / linea[0]
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE linea_carrito SET cantidad = %s, subtotal = %s WHERE id_carrito = %s AND id_producto = %s",
                [cantidad, (precio_unitario * cantidad).quantize(CENTAVO, rounding=ROUND_HALF_UP), carrito.id, prod_id],
            )

        items = self._get_lineas_sanitizadas(carrito, request)
        item = next((i for i in items if i['id'] == prod_id), None)
        return Response(item or {'id': prod_id, 'cantidad': cantidad})

    def destroy(self, request, pk=None):
        carrito = self._get_carrito(request)
        if carrito:
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM linea_carrito WHERE id_carrito = %s AND id_producto = %s",
                    [carrito.id, int(pk)],
                )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['post'])
    def agregar_combo(self, request):
        """
        Agrega al carrito los productos de un combo creado por el administrador.
        El precio del combo se reparte entre sus productos en linea_carrito.subtotal.
        El precio siempre sale de la base, nunca del navegador.
        """
        from ofertas.models import Combo

        combo_id = request.data.get('combo_id')
        if not combo_id:
            return Response({'error': 'Se requiere combo_id'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            combo = Combo.objects.prefetch_related('items__producto').get(id=combo_id, activo=True)
        except (Combo.DoesNotExist, ValueError):
            return Response({'error': 'Combo no encontrado'}, status=status.HTTP_404_NOT_FOUND)

        items_combo = [(ci.producto, ci.cantidad) for ci in combo.items.all() if ci.producto.activo]
        if not items_combo or len(items_combo) != combo.items.count():
            return Response({'error': 'El combo no está disponible'}, status=status.HTTP_400_BAD_REQUEST)

        carrito = self._get_carrito(request, create=True)

        for prod, cant in items_combo:
            linea = self._leer_linea(carrito.id, prod.id)
            actual = linea[0] if linea else 0
            if actual + cant > prod.stock:
                return Response(
                    {'error': f'Stock insuficiente para {prod.nombre}. Disponible: {prod.stock}'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # Reparto proporcional del precio del combo (exacto al centavo)
        precio_combo = Decimal(combo.precio)
        total_lista = sum(Decimal(prod.precio) * cant for prod, cant in items_combo)
        acumulado = Decimal('0.00')
        distribucion = []
        for idx, (prod, cant) in enumerate(items_combo):
            if idx == len(items_combo) - 1:
                sub = precio_combo - acumulado
            else:
                sub = (precio_combo * Decimal(prod.precio) * cant / total_lista).quantize(CENTAVO, rounding=ROUND_HALF_UP)
                acumulado += sub
            distribucion.append((prod, cant, max(sub, CENTAVO)))

        with connection.cursor() as cursor:
            for prod, cant, sub in distribucion:
                cursor.execute(
                    """
                    INSERT INTO linea_carrito (id_carrito, id_producto, cantidad, subtotal)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (id_carrito, id_producto)
                    DO UPDATE SET
                        cantidad = linea_carrito.cantidad + EXCLUDED.cantidad,
                        subtotal = linea_carrito.subtotal + EXCLUDED.subtotal
                    """,
                    [carrito.id, prod.id, cant, sub],
                )

        return Response({
            'message': 'Combo agregado al carrito',
            'precio_combo': float(precio_combo),
            'items': self._get_lineas_sanitizadas(carrito, request),
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def resumen(self, request):
        items = self._get_lineas_sanitizadas(self._get_carrito(request), request)
        return Response({
            'total_items': sum(i['cantidad'] for i in items),
            'total_precio': sum(i['subtotal'] for i in items),
            'items_count': len(items),
        })

    @action(detail=False, methods=['delete'])
    def limpiar(self, request):
        carrito = self._get_carrito(request)
        count = 0
        if carrito:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM linea_carrito WHERE id_carrito = %s", [carrito.id])
                count = cursor.rowcount
        return Response({'message': f'{count} items eliminados del carrito'}, status=status.HTTP_200_OK)
