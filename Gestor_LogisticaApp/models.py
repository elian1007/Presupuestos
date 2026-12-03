from django.db import models
from django.db.models import Sum
from django.core.validators import MinValueValidator, MaxValueValidator


class Presupuesto(models.Model):
    sueldo = models.IntegerField(default=0, null=True, blank=True)
    abono = models.IntegerField(default=0, null=True, blank=True)
    fecha = models.DateField(null=True, blank=True)
    pagar = models.IntegerField(default=0, null=True, blank=True)
    observaciones = models.CharField(max_length=255, null=True, blank=True)

    # Crédito relacionado
    deuda = models.ForeignKey(
        'Deuda',
        related_name='presupuestos',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    # Número de cuota
    numero_cuota = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    # Fecha real en que vence la cuota
    fecha_vencimiento = models.DateField(
        null=True,
        blank=True
    )

    class Meta:
        db_table = "Presupuesto"

    def __str__(self):
        return self.observaciones or f"Presupuesto {self.id}"


class Deuda(models.Model):
    descripcion = models.CharField(max_length=255)

    # Valor total del crédito
    total = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    # Fecha de la primera cuota
    fecha = models.DateField()

    # Valor mensual de la cuota
    valor_cuota = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    # Día habitual de pago
    dia_pago = models.PositiveSmallIntegerField(
        default=1,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(31)
        ]
    )

    # Cantidad de cuotas
    numero_cuotas = models.PositiveIntegerField(
        default=1
    )

    @property
    def pagado(self):
        return self.pagos.aggregate(
            total=Sum('monto')
        )['total'] or 0

    @property
    def saldo(self):
        return self.total - self.pagado

    @property
    def progreso(self):
        if self.total > 0:
            return round(
                (self.pagado / self.total) * 100,
                2
            )
        return 0

    @property
    def color_progreso(self):
        if self.progreso >= 100:
            return "#22c55e"
        elif self.progreso >= 50:
            return "#f59e0b"
        return "#ef4444"


class Pago(models.Model):
    deuda = models.ForeignKey(
        Deuda,
        related_name='pagos',
        on_delete=models.CASCADE
    )

    monto = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    fecha = models.DateField()

    def __str__(self):
        return f"Pago {self.monto} a {self.deuda.descripcion}"


class CreditoLibre(models.Model):
    descripcion = models.CharField(max_length=255)
    total = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    fecha = models.DateField()
    observaciones = models.CharField(max_length=255, blank=True)

    @property
    def pagado(self):
        return self.abonos.aggregate(t=Sum('monto'))['t'] or 0

    @property
    def saldo(self):
        return self.total - self.pagado

    def __str__(self):
        return self.descripcion


class AbonoLibre(models.Model):
    credito = models.ForeignKey(CreditoLibre, related_name='abonos', on_delete=models.CASCADE)
    monto = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    fecha = models.DateField()
    nota = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-fecha', '-id']


class EventoCalendario(models.Model):
    titulo = models.CharField(max_length=120)
    fecha = models.DateField()

    class Meta:
        ordering = ['fecha', 'titulo', 'id']

    def __str__(self):
        return self.titulo

