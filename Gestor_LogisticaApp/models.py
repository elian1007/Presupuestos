from decimal import Decimal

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


class AjusteCreditoLibre(models.Model):
    credito = models.ForeignKey(CreditoLibre, related_name='ajustes', on_delete=models.CASCADE)
    monto = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    total_anterior = models.DecimalField(max_digits=14, decimal_places=2)
    total_nuevo = models.DecimalField(max_digits=14, decimal_places=2)
    fecha = models.DateField()
    nota = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-fecha', '-id']


class MetaPresupuesto(models.Model):
    nombre = models.CharField(max_length=255)
    valor_objetivo = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    abono_inicial = models.DecimalField(max_digits=14, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    foto = models.FileField(upload_to='metas/', blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado', '-id']

    @property
    def fuentes_presupuestadas(self):
        return sum((fuente.valor_presupuestado for fuente in self.fuentes.all()), Decimal('0'))

    @property
    def fondos_conseguidos(self):
        return sum((fuente.valor_conseguido for fuente in self.fuentes.all()), Decimal('0'))

    @property
    def valor_abonado(self):
        return self.abono_inicial + sum((abono.monto for abono in self.abonos.all()), Decimal('0'))

    @property
    def saldo_objetivo(self):
        return max(self.valor_objetivo - self.valor_abonado, Decimal('0'))

    @property
    def fondos_disponibles(self):
        fondos_pendientes = max(self.fondos_conseguidos - self.valor_abonado, Decimal('0'))
        saldo_objetivo = max(self.valor_objetivo - self.valor_abonado, Decimal('0'))
        return min(fondos_pendientes, saldo_objetivo)

    @property
    def porcentaje_recaudado(self):
        if self.valor_objetivo <= 0:
            return 0
        return min(round(self.fondos_conseguidos / self.valor_objetivo * 100, 2), 100)

    @property
    def porcentaje_abonado(self):
        if self.valor_objetivo <= 0:
            return 0
        return min(round(self.valor_abonado / self.valor_objetivo * 100, 2), 100)

    def __str__(self):
        return self.nombre


class AbonoMeta(models.Model):
    presupuesto = models.ForeignKey(MetaPresupuesto, related_name='abonos', on_delete=models.CASCADE)
    monto = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    fecha = models.DateField()
    nota = models.CharField(max_length=255, blank=True)
    fuente = models.ForeignKey(
        'FuentePresupuesto',
        related_name='abonos',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    class Meta:
        ordering = ['-fecha', '-id']

    def __str__(self):
        return f'Abono de {self.monto} a {self.presupuesto.nombre}'


class FuentePresupuesto(models.Model):
    presupuesto = models.ForeignKey(MetaPresupuesto, related_name='fuentes', on_delete=models.CASCADE)
    origen = models.CharField(max_length=120)
    valor_presupuestado = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    valor_conseguido = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    destino = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ['id']

    @property
    def valor_abonado(self):
        return sum((abono.monto for abono in self.abonos.all()), Decimal('0'))

    @property
    def fondos_disponibles(self):
        return max(self.valor_conseguido - self.valor_abonado, Decimal('0'))

    def __str__(self):
        return f'{self.origen} - {self.presupuesto.nombre}'


class EventoCalendario(models.Model):
    titulo = models.CharField(max_length=120)
    fecha = models.DateField()

    class Meta:
        ordering = ['fecha', 'titulo', 'id']

    def __str__(self):
        return self.titulo

