from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import F, Sum, Value
from django.db.models.functions import Coalesce
from Gestor_LogisticaApp.models import Presupuesto, Deuda,Pago
from collections import defaultdict
from django.db.models import DecimalField
from datetime import date, datetime
from datetime import date
from calendar import monthrange
from decimal import Decimal
from django.utils.dateparse import parse_date
from django.db import transaction
from django.db.models import F, Sum, Value, DecimalField
from django.db.models.functions import Coalesce

def index(request):
    if request.method == 'POST':
        sueldo = request.POST.get('sueldo')
        abono = request.POST.get('abono')
        fecha = request.POST.get('fecha')
        pagar = request.POST.get('pagar')
        observaciones = request.POST.get('observaciones')

        Presupuesto.objects.create(
            sueldo=sueldo,
            abono=abono,
            fecha=fecha,
            pagar=pagar,
            observaciones=observaciones,
        )

        return redirect('index')

    return render(request, 'index.html')


from django.db import transaction


@transaction.atomic
def pagar_presupuesto(request, id):

    presupuesto = get_object_or_404(
        Presupuesto,
        id=id
    )

    if request.method == 'POST':

        # Evitar pagar dos veces la misma programación
        if presupuesto.abono < presupuesto.pagar:

            monto = presupuesto.pagar - presupuesto.abono

            presupuesto.abono = presupuesto.pagar
            presupuesto.save()

            # Si pertenece a un crédito,
            # registrar también el pago del crédito
            if presupuesto.deuda:

                Pago.objects.create(
                    deuda=presupuesto.deuda,
                    monto=monto,
                    fecha=date.today()
                )

    return redirect('lista_presupuestos')

def lista_presupuestos(request):

    fecha_filtro = request.GET.get('fecha', '').strip()
    fecha_seleccionada = parse_date(fecha_filtro) if fecha_filtro else None
    error_fecha = bool(fecha_filtro and fecha_seleccionada is None)

    consulta = Presupuesto.objects.all()
    if fecha_seleccionada:
        consulta = consulta.filter(fecha=fecha_seleccionada)

    presupuestos = consulta.annotate(
        saldo=F('pagar') - F('abono')
    ).order_by('fecha')

    presupuestos_por_fecha = defaultdict(list)

    for p in presupuestos:
        presupuestos_por_fecha[p.fecha].append(p)

    tablas = []

    for fecha, items in presupuestos_por_fecha.items():

        totales = Presupuesto.objects.filter(
            fecha=fecha
        ).aggregate(

            total_sueldo=Coalesce(
                Sum('sueldo'),
                Value(0),
                output_field=DecimalField()
            ),

            total_pagar=Coalesce(
                Sum('pagar'),
                Value(0),
                output_field=DecimalField()
            ),

            total_abono=Coalesce(
                Sum('abono'),
                Value(0),
                output_field=DecimalField()
            ),
        )

        # -------------------------------------------------
        # TOTAL QUE TODAVÍA FALTA POR PAGAR
        # -------------------------------------------------

        total_saldo = (
            totales['total_pagar'] - totales['total_abono']
        )

        # Evitar que por algún dato inconsistente
        # el saldo quede negativo
        if total_saldo < 0:
            total_saldo = Decimal('0')


        total_sueldo_neto = (
            totales['total_sueldo'] - totales['total_abono']
        )

        total_sueldo_menos_pagar = (
            totales['total_sueldo'] - totales['total_pagar']
        )


        if total_saldo == 0:

            estado = 'Pagado'

        elif totales['total_abono'] > 0:

            estado = 'Parcial'

        else:

            estado = 'Pendiente'

        tablas.append({

            'fecha': fecha,

            'presupuestos': items,

            'total_sueldo': totales['total_sueldo'],

            'total_pagar': totales['total_pagar'],

            'total_abono': totales['total_abono'],

            'total_saldo': total_saldo,

            'total_sueldo_neto': total_sueldo_neto,

            'total_sueldo_menos_pagar': total_sueldo_menos_pagar,

            'estado': estado,
        })

    return render(
        request,
        'lista.html',
        {
            'tablas': tablas,
            'fecha_filtro': fecha_filtro,
            'error_fecha': error_fecha,
        }
    )


def editar_presupuesto(request, id):
    presupuesto = get_object_or_404(Presupuesto, id=id)

    if request.method == 'POST':
        presupuesto.sueldo = request.POST.get('sueldo')
        presupuesto.abono = request.POST.get('abono')
        presupuesto.fecha = request.POST.get('fecha')
        presupuesto.pagar = request.POST.get('pagar') or 0
        presupuesto.observaciones = request.POST.get('observaciones')
        presupuesto.save()

        return redirect('lista_presupuestos')

    return render(request, 'editar.html', {'presupuesto': presupuesto})

def eliminar_presupuesto(request, id):
    presupuesto = get_object_or_404(Presupuesto, id=id)

    if request.method == 'POST':
        presupuesto.delete()
        return redirect('lista_presupuestos')

    return render(request, 'eliminar.html', {'presupuesto': presupuesto})


from django.db.models import Sum, Value, DecimalField
from django.db.models.functions import Coalesce

def sumar_mes(fecha, meses=1):
    """
    Suma meses a una fecha sin utilizar librerías externas.
    """

    mes = fecha.month - 1 + meses
    año = fecha.year + mes // 12
    mes = mes % 12 + 1

    ultimo_dia = monthrange(año, mes)[1]

    dia = min(fecha.day, ultimo_dia)

    return date(año, mes, dia)


def calcular_fecha_programacion(fecha_vencimiento):
    """
    Decide en qué quincena debe aparecer una cuota.

    Ejemplo:

    Vence 13/09/2026
    → programación 31/08/2026

    Vence 25/09/2026
    → programación 15/09/2026
    """

    # Cuotas del día 1 al 15
    # se preparan en la quincena anterior
    if fecha_vencimiento.day <= 15:

        if fecha_vencimiento.month == 1:
            año = fecha_vencimiento.year - 1
            mes = 12
        else:
            año = fecha_vencimiento.year
            mes = fecha_vencimiento.month - 1

        ultimo_dia = monthrange(año, mes)[1]

        return date(
            año,
            mes,
            ultimo_dia
        )

    # Cuotas del 16 al 31
    # se preparan en la quincena del 15
    return date(
        fecha_vencimiento.year,
        fecha_vencimiento.month,
        15
    )

def generar_cuotas_deuda(deuda):

    fecha_vencimiento = deuda.fecha

    # Seguridad: convertir a date si por alguna razón
    # llega como texto
    if isinstance(fecha_vencimiento, str):
        fecha_vencimiento = datetime.strptime(
            fecha_vencimiento,
            '%Y-%m-%d'
        ).date()

    saldo_restante = Decimal(
        str(deuda.total)
    )

    numero_cuotas = int(
        deuda.numero_cuotas
    )

    valor_cuota = Decimal(
        str(deuda.valor_cuota)
    )

    for numero in range(
        1,
        numero_cuotas + 1
    ):

        if saldo_restante <= 0:
            break

        if numero == numero_cuotas:
            valor = saldo_restante
        else:
            valor = min(
                valor_cuota,
                saldo_restante
            )

        fecha_programacion = calcular_fecha_programacion(
            fecha_vencimiento
        )

        Presupuesto.objects.create(
            sueldo=0,
            abono=0,
            fecha=fecha_programacion,
            pagar=int(valor),
            observaciones=(
                f"{deuda.descripcion} "
                f"- Cuota {numero}/{numero_cuotas}"
            ),
            deuda=deuda,
            numero_cuota=numero,
            fecha_vencimiento=fecha_vencimiento
        )

        saldo_restante -= valor

        fecha_vencimiento = sumar_mes(
            fecha_vencimiento,
            1
        )

def creditos(request):

    if request.method == 'POST':

        # Crear deuda
        if 'crear' in request.POST:

            descripcion = request.POST.get('descripcion')

            total = Decimal(
                request.POST.get('total') or '0'
            )

            fecha_texto = request.POST.get('fecha')

            fecha = datetime.strptime(
                fecha_texto,
                '%Y-%m-%d'
            ).date()

            valor_cuota = Decimal(
                request.POST.get('valor_cuota') or '0'
            )

            dia_pago = int(
                request.POST.get('dia_pago') or 1
            )

            numero_cuotas = int(
                request.POST.get('numero_cuotas') or 1
            )

            deuda = Deuda.objects.create(
                descripcion=descripcion,
                total=total,
                fecha=fecha,
                valor_cuota=valor_cuota,
                dia_pago=dia_pago,
                numero_cuotas=numero_cuotas
            )

            generar_cuotas_deuda(deuda)

        # Abonar a deuda
        elif 'abonar' in request.POST:
            deuda_id = request.POST.get('deuda_id')
            monto = request.POST.get('monto')

            if monto:
                Pago.objects.create(
                    deuda_id=deuda_id,
                    monto=monto,
                    fecha=date.today()
                )

            return redirect('creditos')

    deudas = Deuda.objects.all()


    data = []
    for d in deudas:
        pagado = d.pagos.aggregate(
            total=Coalesce(Sum('monto'), Value(0, output_field=DecimalField()))
        )['total']

        if d.total > 0:
            progreso = round((pagado / d.total) * 100, 2)
        else:
            progreso = 0

        # color dinámico
        if progreso >= 100:
            color = "#22c55e"
        elif progreso >= 50:
            color = "#f59e0b"
        else:
            color = "#ef4444"

        data.append({
            'id': d.id,
            'descripcion': d.descripcion,
            'total': d.total,
            'pagado': pagado,
            'saldo': d.total - pagado,
            'progreso': progreso,
            'color': color
        })

    return render(request, 'creditos.html', {'deudas': deudas})


def editar_credito(request, id):
    deuda = get_object_or_404(Deuda, id=id)

    if request.method == 'POST':
        deuda.descripcion = request.POST.get('descripcion')
        deuda.total = request.POST.get('total') or 0
        deuda.fecha = request.POST.get('fecha')
        deuda.save()

        return redirect('creditos')

    return render(request, 'editar_credito.html', {'deuda': deuda})
from django.shortcuts import get_object_or_404, render, redirect

def editar_pago(request, id):
    pago = get_object_or_404(Pago, id=id)

    if request.method == 'POST':
        pago.monto = request.POST.get('monto') or 0
        pago.fecha = request.POST.get('fecha')
        pago.save()

        return redirect('creditos')  # o a detalle de la deuda

    return render(request, 'editar_pago.html', {'pago': pago})

@property
def color_progreso(self):
    if self.progreso >= 100:
        return "var(--success)"
    elif self.progreso >= 50:
        return "#f59e0b"
    return "var(--danger)"

from decimal import InvalidOperation
from Gestor_LogisticaApp.models import CreditoLibre, AbonoLibre


def _decimal(valor):
    try:
        d = Decimal(valor)
    except (InvalidOperation, TypeError):
        return None
    return d if d > 0 else None


def creditos_libres(request):
    error = None
    if request.method == 'POST':
        accion = request.POST.get('accion')
        fecha = request.POST.get('fecha') or date.today()
        if accion == 'crear':
            total = _decimal(request.POST.get('total'))
            if total and request.POST.get('descripcion'):
                CreditoLibre.objects.create(
                    descripcion=request.POST['descripcion'],
                    total=total,
                    fecha=fecha,
                    observaciones=request.POST.get('observaciones', ''),
                )
            else:
                error = 'Descripción y total (mayor a 0) son obligatorios.'
        elif accion == 'abonar':
            credito = get_object_or_404(CreditoLibre, id=request.POST.get('credito_id'))
            monto = _decimal(request.POST.get('monto'))
            if monto:
                AbonoLibre.objects.create(
                    credito=credito, monto=monto, fecha=fecha,
                    nota=request.POST.get('nota', ''),
                )
            else:
                error = 'El abono debe ser mayor a 0.'
        elif accion == 'eliminar_abono':
            AbonoLibre.objects.filter(id=request.POST.get('abono_id')).delete()
        elif accion == 'eliminar_credito':
            CreditoLibre.objects.filter(id=request.POST.get('credito_id')).delete()
        if not error:
            return redirect('creditos_libres')

    creditos = CreditoLibre.objects.prefetch_related('abonos')
    return render(request, 'creditos_libres.html', {'creditos': creditos, 'error': error, 'hoy': date.today()})


def editar_abono_libre(request, id):
    abono = get_object_or_404(AbonoLibre, id=id)
    error = None
    if request.method == 'POST':
        monto = _decimal(request.POST.get('monto'))
        if monto and request.POST.get('fecha'):
            abono.monto = monto
            abono.fecha = request.POST['fecha']
            abono.nota = request.POST.get('nota', '')
            abono.save()
            return redirect('creditos_libres')
        error = 'Monto (mayor a 0) y fecha son obligatorios.'
    return render(request, 'editar_abono_libre.html', {'abono': abono, 'error': error})


def eliminar_credito(request, id):
    if request.method == 'POST':
        get_object_or_404(Deuda, id=id).delete()
    return redirect('creditos')
