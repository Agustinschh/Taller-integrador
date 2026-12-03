from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from productos.models import Producto


class Oferta(models.Model):
    """Tabla promocion del DER: descuento en porcentaje durante un periodo."""
    id = models.AutoField(primary_key=True, db_column='id_promo')
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        related_name='ofertas',
        null=True,
        blank=True,
        db_column='id_producto',
    )
    descripcion = models.CharField(max_length=200, default='Oferta especial', db_column='descripcion_promo')
    fecha_inicio = models.DateTimeField(default=timezone.now, db_column='fecha_inicio')
    fecha_fin = models.DateTimeField(db_column='fecha_fin')
    porcentaje_descuento = models.PositiveIntegerField(
        default=0,
        help_text="Porcentaje de descuento (ej: 25 para 25%)",
        db_column='porcentaje_descuento',
    )
    activo = models.BooleanField(default=True, db_column='activo')

    class Meta:
        db_table = 'promocion'
        managed = False
        ordering = ['-fecha_inicio']
        verbose_name = 'Promoción'
        verbose_name_plural = 'Promociones'

    def __str__(self):
        prod_name = self.producto.nombre if self.producto else 'General'
        return f"Promoción {self.porcentaje_descuento}% - {prod_name}"

    @property
    def precio_con_descuento(self):
        if not self.producto:
            return 0
        descuento = (self.producto.precio * self.porcentaje_descuento) / 100
        return self.producto.precio - descuento

    def is_active(self):
        now = timezone.now()
        return self.activo and self.fecha_inicio <= now <= self.fecha_fin

    @staticmethod
    def superpuesta(producto_id, inicio, fin, excluir_id=None):
        """
        Otra promocion activa del mismo producto cuyo periodo se pisa con
        [inicio, fin]. Un producto no puede tener dos promociones a la vez.
        """
        if not (producto_id and inicio and fin):
            return None
        return (Oferta.objects.filter(producto_id=producto_id, activo=True,
                                      fecha_inicio__lt=fin, fecha_fin__gt=inicio)
                .exclude(id=excluir_id).first())

    @staticmethod
    def mensaje_superpuesta(otra):
        return (f'Este producto ya tiene una oferta del {otra.porcentaje_descuento}% del '
                f'{otra.fecha_inicio:%d/%m/%Y} al {otra.fecha_fin:%d/%m/%Y}. '
                'Editala o desactivala antes de crear otra.')

    def clean(self):
        """Validacion del admin de Django."""
        if self.activo:
            otra = Oferta.superpuesta(self.producto_id, self.fecha_inicio, self.fecha_fin, self.pk)
            if otra:
                raise ValidationError(Oferta.mensaje_superpuesta(otra))


def precio_vigente(producto):
    """Precio del producto con la promocion vigente aplicada (si tiene)."""
    now = timezone.now()
    oferta = producto.ofertas.filter(
        activo=True,
        fecha_inicio__lte=now,
        fecha_fin__gte=now,
    ).first()
    if oferta:
        precio = Decimal(oferta.precio_con_descuento).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        return precio, True, int(oferta.porcentaje_descuento)
    return Decimal(producto.precio), False, 0


class Combo(models.Model):
    """Tabla combo: conjunto de productos con un precio especial."""
    id = models.AutoField(primary_key=True, db_column='id_combo')
    nombre = models.CharField(max_length=200, db_column='nombre')
    descripcion = models.TextField(blank=True, null=True, db_column='descripcion')
    precio = models.DecimalField(max_digits=10, decimal_places=2, help_text="Precio especial del combo", db_column='precio')
    imagen = models.ImageField(upload_to='combos/', null=True, blank=True, db_column='imagen')
    imagen_url = models.URLField(max_length=500, null=True, blank=True, db_column='imagen_url')
    tema = models.CharField(max_length=100, default='Especial', blank=True, db_column='tema')
    activo = models.BooleanField(default=True, db_column='activo')
    destacado = models.BooleanField(default=False, db_column='destacado')
    created_at = models.DateTimeField(auto_now_add=True, db_column='fecha_alta')

    class Meta:
        db_table = 'combo'
        managed = False
        ordering = ['-created_at']

    def __str__(self):
        return f"Combo: {self.nombre}"

    @property
    def precio_original_total(self):
        """
        Lo que costarian los productos comprados por separado, con sus ofertas
        vigentes. Contra este valor se calcula el ahorro del combo, asi no se
        muestra un ahorro mayor al real cuando algun producto ya esta en oferta.
        """
        return sum(precio_vigente(item.producto)[0] * item.cantidad for item in self.items.all())

    @property
    def porcentaje_ahorro(self):
        orig = float(self.precio_original_total)
        precio_actual = float(self.precio)
        if orig > 0 and precio_actual < orig:
            return round(((orig - precio_actual) / orig) * 100)
        return 0

    @property
    def stock(self):
        """Combos disponibles segun el stock de cada producto incluido."""
        items = list(self.items.all())
        if not items:
            return 0
        return min(item.producto.stock // item.cantidad for item in items)


class ComboProducto(models.Model):
    """Tabla linea_combo: productos que forman cada combo."""
    id = models.AutoField(primary_key=True, db_column='id_linea_combo')
    combo = models.ForeignKey(Combo, on_delete=models.CASCADE, related_name='items', db_column='id_combo')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='combo_items', db_column='id_producto')
    cantidad = models.PositiveIntegerField(default=1, help_text="Cantidad de este producto incluida en 1 combo", db_column='cantidad')

    class Meta:
        db_table = 'linea_combo'
        managed = False
        unique_together = ['combo', 'producto']

    def __str__(self):
        return f"{self.cantidad}x {self.producto.nombre} en {self.combo.nombre}"
