from django.db import models
from usuarios.models import Usuario


class Orden(models.Model):
    """
    Tabla compra del DER. La crea el procedimiento pr_concretar_compra.
    Los productos estan en linea_compra; el costo y tipo de entrega en envio.
    """
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente de pago'),
        ('pagado', 'Pagado'),
        ('procesando', 'Procesando'),
        ('enviado', 'Enviado'),
        ('entregado', 'Entregado'),
        ('cancelado', 'Cancelado'),
    ]

    METODO_ENTREGA_DISPLAY = {
        'delivery': 'Envío a domicilio',
        'retiro': 'Retiro en el local',
    }

    id = models.AutoField(primary_key=True, db_column='id_compra')
    fecha = models.DateTimeField(auto_now_add=True, db_column='fecha')
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='ordenes',
        db_column='id_usuario',
    )
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0, db_column='subtotal')
    descuento = models.DecimalField(max_digits=10, decimal_places=2, default=0, db_column='descuento')
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0, db_column='total')
    cupon = models.ForeignKey(
        'cupones.Cupon',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ordenes',
        db_column='id_cupon',
    )
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default='pendiente',
        verbose_name='Estado de la compra',
        db_column='estado',
    )

    class Meta:
        db_table = 'compra'
        managed = False
        ordering = ['-fecha']
        verbose_name = 'Compra'
        verbose_name_plural = 'Compras'

    def __str__(self):
        return f"Compra #{self.id} - {self.usuario}"

    def _envio(self):
        try:
            return self.envio
        except Exception:
            return None

    @property
    def costo_envio(self):
        envio = self._envio()
        return envio.costo if envio else 0

    @property
    def metodo_entrega(self):
        envio = self._envio()
        return envio.tipo if envio else 'delivery'

    def get_metodo_entrega_display(self):
        return self.METODO_ENTREGA_DISPLAY.get(self.metodo_entrega, self.metodo_entrega)

    @property
    def direccion_envio(self):
        envio = self._envio()
        return envio.direccion_completa if envio else self.usuario.direccion

    @property
    def email_contacto(self):
        return self.usuario.email

    @property
    def nombre_completo(self):
        return self.usuario.get_full_name() or self.usuario.email
