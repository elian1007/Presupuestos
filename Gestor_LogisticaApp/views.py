from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.db.models import Case, ExpressionWrapper, F, Sum, Value, When
from django.db.models.functions import Coalesce
from django.core.files.storage import default_storage
from Gestor_LogisticaApp.models import (
    Presupuesto, Deuda, Pago, EventoCalendario, MetaPresupuesto,
    FuentePresupuesto, AbonoMeta,
)
from Gestor_LogisticaApp.forms import FotoMetaForm
from collections import defaultdict
from django.db.models import DecimalField
from datetime import date, datetime, timedelta
from datetime import date
from calendar import Calendar, monthrange
from decimal import Decimal, ROUND_HALF_UP
from django.utils.dateparse import parse_date
from django.db import transaction
from django.db.models import F, Sum, Value, DecimalField
from django.db.models.functions import Coalesce
from django.http import HttpResponseBadRequest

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

    contexto = {
        'tablas': tablas,
        'fecha_filtro': fecha_filtro,
        'error_fecha': error_fecha,
    }
    hoy = date.today()
    contexto.update(_contexto_calendario(hoy.year, hoy.month, modo_modal=True))
    return render(request, 'lista.html', contexto)


def _domingo_pascua(año):
    a = año % 19
    b = año // 100
    c = año % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return date(año, mes, dia)


def _lunes_siguiente(fecha):
    return fecha + timedelta(days=(7 - fecha.weekday()) % 7)


def _festivos_colombia(año):
    festivos = defaultdict(list)

    def agregar(fecha, nombre, trasladable=False):
        if trasladable:
            fecha = _lunes_siguiente(fecha)
        festivos[fecha].append(nombre)

    fechas_fijas = (
        (1, 1, 'Año Nuevo', False),
        (1, 6, 'Día de los Reyes Magos', True),
        (3, 19, 'Día de San José', True),
        (5, 1, 'Día del Trabajo', False),
        (6, 29, 'San Pedro y San Pablo', True),
        (7, 20, 'Día de la Independencia', False),
        (8, 7, 'Batalla de Boyacá', False),
        (8, 15, 'Asunción de la Virgen', True),
        (10, 12, 'Día de la Raza', True),
        (11, 1, 'Día de Todos los Santos', True),
        (11, 11, 'Independencia de Cartagena', True),
        (12, 8, 'Inmaculada Concepción', False),
        (12, 25, 'Navidad', False),
    )
    for mes, dia, nombre, trasladable in fechas_fijas:
        agregar(date(año, mes, dia), nombre, trasladable)

    pascua = _domingo_pascua(año)
    agregar(pascua - timedelta(days=3), 'Jueves Santo')
    agregar(pascua - timedelta(days=2), 'Viernes Santo')
    agregar(pascua + timedelta(days=39), 'Ascensión del Señor', True)
    agregar(pascua + timedelta(days=60), 'Corpus Christi', True)
    agregar(pascua + timedelta(days=68), 'Sagrado Corazón', True)
    return festivos


def _contexto_calendario(año, mes, modo_modal=False):
    festivos = _festivos_colombia(año)
    hoy = date.today()
    fechas_calendario = Calendar(firstweekday=0).monthdatescalendar(año, mes)
    fecha_inicio = fechas_calendario[0][0]
    fecha_fin = fechas_calendario[-1][-1]
    eventos_por_fecha = defaultdict(list)
    for evento in EventoCalendario.objects.filter(
        fecha__range=(fecha_inicio, fecha_fin)
    ):
        dias_hasta_evento = (evento.fecha - hoy).days
        eventos_por_fecha[evento.fecha].append({
            'id': evento.id,
            'titulo': evento.titulo,
            'fecha': evento.fecha.isoformat(),
            'dias': abs(dias_hasta_evento),
            'es_futuro': dias_hasta_evento > 0,
            'es_hoy': dias_hasta_evento == 0,
        })

    semanas = [
        [
            {
                'fecha': fecha,
                'es_mes_actual': fecha.month == mes,
                'es_hoy': fecha == hoy,
                'festivos': festivos.get(fecha, []),
                'eventos': eventos_por_fecha.get(fecha, []),
            }
            for fecha in semana
        ]
        for semana in fechas_calendario
    ]
    nombres_meses = (
        'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
        'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre',
    )
    mes_anterior = (año - 1, 12) if mes == 1 and año > 1 else (año, mes - 1)
    mes_siguiente = (año + 1, 1) if mes == 12 and año < 9999 else (año, mes + 1)

    return {
        'semanas': semanas,
        'mes_nombre': nombres_meses[mes - 1],
        'año': año,
        'mes': mes,
        'hoy': hoy,
        'fecha_evento': hoy.isoformat(),
        'titulo_evento': '',
        'error_evento': None,
        'modo_modal': modo_modal,
        'mes_anterior': mes_anterior,
        'mes_siguiente': mes_siguiente,
        'puede_ir_anterior': mes > 1 or año > 1,
        'puede_ir_siguiente': mes < 12 or año < 9999,
    }


def calendario(request):
    hoy = date.today()
    try:
        año = int(request.GET.get('año', hoy.year))
        mes = int(request.GET.get('mes', hoy.month))
    except (TypeError, ValueError):
        return HttpResponseBadRequest('El año y el mes deben ser números válidos.')

    if not 1 <= año <= 9999 or not 1 <= mes <= 12:
        return HttpResponseBadRequest('El año o el mes están fuera del rango válido.')

    modo_modal = request.GET.get('modal') == '1'
    contexto = _contexto_calendario(año, mes, modo_modal=modo_modal)
    plantilla = 'calendario_contenido.html' if modo_modal else 'calendario.html'

    if request.method == 'POST':
        accion = request.POST.get('accion')
        error_evento = None
        if accion == 'crear_evento':
            titulo = request.POST.get('titulo_evento', '').strip()
            fecha_texto = request.POST.get('fecha_evento', '').strip()
            fecha_evento = parse_date(fecha_texto)
            if not titulo or len(titulo) > 120 or fecha_evento is None:
                error_evento = (
                    'Ingresa un título de hasta 120 caracteres y una fecha válida.'
                )
            else:
                EventoCalendario.objects.create(titulo=titulo, fecha=fecha_evento)
                año, mes = fecha_evento.year, fecha_evento.month
        elif accion == 'eliminar_evento':
            evento_id = request.POST.get('evento_id')
            if not evento_id or not evento_id.isdigit():
                return HttpResponseBadRequest('El evento seleccionado no es válido.')
            get_object_or_404(EventoCalendario, id=evento_id).delete()
        else:
            return HttpResponseBadRequest('La acción del calendario no es válida.')

        contexto = _contexto_calendario(año, mes, modo_modal=modo_modal)
        if error_evento:
            contexto['error_evento'] = error_evento
            contexto['fecha_evento'] = fecha_texto
            contexto['titulo_evento'] = titulo
            return render(request, plantilla, contexto, status=400)
        if modo_modal:
            return render(request, plantilla, contexto)
        return redirect(
            f"{reverse('calendario')}?a%C3%B1o={año}&mes={mes}"
        )

    return render(request, plantilla, contexto)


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
from Gestor_LogisticaApp.models import CreditoLibre, AbonoLibre, AjusteCreditoLibre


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
        elif accion == 'ajustar_total':
            credito = get_object_or_404(CreditoLibre, id=request.POST.get('credito_id'))
            monto = _decimal(request.POST.get('monto'))
            if monto and request.POST.get('fecha'):
                total_anterior = credito.total
                with transaction.atomic():
                    credito.total = credito.total + monto
                    credito.save(update_fields=['total'])
                    AjusteCreditoLibre.objects.create(
                        credito=credito,
                        monto=monto,
                        total_anterior=total_anterior,
                        total_nuevo=credito.total,
                        fecha=request.POST['fecha'],
                        nota=request.POST.get('nota', ''),
                    )
            else:
                error = 'El monto a agregar y la fecha son obligatorios.'
        if not error:
            return redirect('creditos_libres')

    creditos = list(
        CreditoLibre.objects.annotate(
            total_abonado=Coalesce(
                Sum('abonos__monto'),
                Value(Decimal('0')),
                output_field=DecimalField(max_digits=14, decimal_places=2),
            )
        ).annotate(
            saldo_pendiente=Case(
                When(total__gt=F('total_abonado'), then=F('total') - F('total_abonado')),
                default=Value(Decimal('0')),
                output_field=DecimalField(max_digits=14, decimal_places=2),
            ),
            porcentaje_pagado=Case(
                When(total__lte=0, then=Value(100)),
                When(total_abonado__gte=F('total'), then=Value(100)),
                default=ExpressionWrapper(
                    F('total_abonado') * Value(100) / F('total'),
                    output_field=DecimalField(max_digits=6, decimal_places=2),
                ),
                output_field=DecimalField(max_digits=6, decimal_places=2),
            ),
        ).prefetch_related('abonos', 'ajustes')
    )
    resumen = {
        'cantidad': len(creditos),
        'total': sum((credito.total for credito in creditos), Decimal('0')),
        'pagado': sum((credito.total_abonado for credito in creditos), Decimal('0')),
        'saldo': sum((credito.saldo_pendiente for credito in creditos), Decimal('0')),
    }
    return render(
        request,
        'creditos_libres.html',
        {'creditos': creditos, 'error': error, 'hoy': date.today(), 'resumen': resumen},
    )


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


def presupuestos_meta(request):
    error = None
    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'crear_meta':
            nombre = request.POST.get('nombre', '').strip()
            objetivo = _monto_presupuesto(request.POST.get('valor_objetivo'))
            if not nombre or objetivo is None or objetivo <= 0:
                error = 'Ingresa un nombre y un valor de meta mayor a 0.'
            else:
                formulario_foto = FotoMetaForm(request.POST, request.FILES)
                if not formulario_foto.is_valid():
                    error = formulario_foto.errors['foto'][0]
                else:
                    meta = MetaPresupuesto(
                    nombre=nombre,
                    valor_objetivo=objetivo,
                    foto=formulario_foto.cleaned_data.get('foto'),
                    )
                    meta.save()
                    return redirect('presupuestos_meta')
        elif accion == 'actualizar_foto':
            meta = get_object_or_404(MetaPresupuesto, pk=request.POST.get('presupuesto_id'))
            formulario_foto = FotoMetaForm(request.POST, request.FILES)
            if not formulario_foto.is_valid():
                error = formulario_foto.errors['foto'][0]
            elif not formulario_foto.cleaned_data.get('foto'):
                error = 'Selecciona una imagen antes de guardarla.'
            else:
                foto_anterior = meta.foto.name if meta.foto else None
                meta.foto = formulario_foto.cleaned_data['foto']
                meta.save(update_fields=['foto'])
                if foto_anterior and foto_anterior != meta.foto.name:
                    default_storage.delete(foto_anterior)
                return redirect('presupuestos_meta')
        elif accion == 'eliminar_foto':
            meta = get_object_or_404(MetaPresupuesto, pk=request.POST.get('presupuesto_id'))
            if meta.foto:
                meta.foto.delete(save=False)
                meta.save(update_fields=['foto'])
            return redirect('presupuestos_meta')
        elif accion == 'agregar_abono':
            meta = get_object_or_404(MetaPresupuesto, pk=request.POST.get('presupuesto_id'))
            fuente_id = request.POST.get('fuente_id')
            fuente = None
            if fuente_id:
                fuente = get_object_or_404(
                    FuentePresupuesto,
                    pk=fuente_id,
                    presupuesto=meta,
                )
            monto = _monto_presupuesto(request.POST.get('monto'))
            fecha_abono = parse_date(request.POST.get('fecha', ''))
            if fuente is None:
                error = 'Selecciona la fuente de dinero de este abono.'
            elif monto is None or monto <= 0 or fecha_abono is None:
                error = 'Ingresa un abono mayor a 0 y una fecha válida.'
            elif monto > meta.fondos_disponibles:
                error = (
                    'El abono supera los fondos disponibles para esta meta. '
                    'Revisa lo conseguido y lo ya abonado.'
                )
            elif monto > fuente.fondos_disponibles:
                error = (
                    f'El abono supera los fondos disponibles de la fuente "{fuente.origen}". '
                    'Elige otra fuente o revisa el valor conseguido.'
                )
            else:
                AbonoMeta.objects.create(
                    presupuesto=meta,
                    fuente=fuente,
                    monto=monto,
                    fecha=fecha_abono,
                    nota=request.POST.get('nota', '').strip(),
                )
                return redirect('presupuestos_meta')
        elif accion == 'eliminar_abono':
            meta = get_object_or_404(MetaPresupuesto, pk=request.POST.get('presupuesto_id'))
            get_object_or_404(
                AbonoMeta,
                pk=request.POST.get('abono_id'),
                presupuesto=meta,
            ).delete()
            return redirect('presupuestos_meta')
        elif accion == 'agregar_fuente':
            meta = get_object_or_404(MetaPresupuesto, pk=request.POST.get('presupuesto_id'))
            origen = request.POST.get('origen', '').strip()
            presupuestado = _monto_presupuesto(request.POST.get('valor_presupuestado'))
            conseguido = _monto_presupuesto(request.POST.get('valor_conseguido'))
            if not origen or presupuestado is None or conseguido is None:
                error = 'Ingresa el origen y valores presupuestados y conseguidos válidos.'
            else:
                FuentePresupuesto.objects.create(
                    presupuesto=meta,
                    origen=origen,
                    valor_presupuestado=presupuestado,
                    valor_conseguido=conseguido,
                    destino=request.POST.get('destino', '').strip(),
                )
                return redirect('presupuestos_meta')
        elif accion == 'eliminar_fuente':
            meta = get_object_or_404(MetaPresupuesto, pk=request.POST.get('presupuesto_id'))
            get_object_or_404(
                FuentePresupuesto,
                pk=request.POST.get('fuente_id'),
                presupuesto=meta,
            ).delete()
            return redirect('presupuestos_meta')
        elif accion == 'eliminar_meta':
            meta = get_object_or_404(MetaPresupuesto, pk=request.POST.get('presupuesto_id'))
            if meta.foto:
                meta.foto.delete(save=False)
            meta.delete()
            return redirect('presupuestos_meta')

    metas = list(
        MetaPresupuesto.objects.prefetch_related(
            'fuentes__abonos',
            'abonos__fuente',
        )
    )
    for meta in metas:
        meta.faltante_por_recaudar = max(
            meta.valor_objetivo - meta.fondos_conseguidos,
            Decimal('0'),
        )
        meta.diferencia_fuentes = meta.fondos_conseguidos - meta.fuentes_presupuestadas
        meta.diferencia_fuentes_abs = abs(meta.diferencia_fuentes)
        meta.excedente_recaudado = max(
            meta.fondos_conseguidos - meta.valor_objetivo,
            Decimal('0'),
        )
        if meta.saldo_objetivo == 0:
            meta.analisis = 'completada'
        elif meta.fondos_disponibles > 0:
            meta.analisis = 'disponible'
        elif meta.faltante_por_recaudar > 0:
            meta.analisis = 'faltante'
        else:
            meta.analisis = 'conseguido'
        for fuente in meta.fuentes.all():
            fuente.diferencia = fuente.valor_conseguido - fuente.valor_presupuestado
            fuente.diferencia_abs = abs(fuente.diferencia)
            fuente.porcentaje_conseguido = (
                min(round(fuente.valor_conseguido / fuente.valor_presupuestado * 100, 2), 100)
                if fuente.valor_presupuestado > 0 else 0
            )
        meta.tiene_fuentes = bool(meta.fuentes.all())
        meta.puede_abonar = meta.tiene_fuentes and meta.fondos_disponibles > 0
    contexto = {
        'metas': metas,
        'error': error,
        'hoy': date.today(),
        'total_metas': len(metas),
        'total_objetivos': sum((meta.valor_objetivo for meta in metas), Decimal('0')),
        'total_recaudado': sum((meta.fondos_conseguidos for meta in metas), Decimal('0')),
        'total_abonado': sum((meta.valor_abonado for meta in metas), Decimal('0')),
        'total_disponible': sum((meta.fondos_disponibles for meta in metas), Decimal('0')),
    }
    return render(request, 'presupuestos_meta.html', contexto)


def _monto_presupuesto(valor):
    if not valor:
        return None
    texto = str(valor).strip().replace(' ', '').replace('$', '')
    if ',' in texto:
        texto = texto.replace('.', '').replace(',', '.')
    try:
        monto = Decimal(texto)
    except (InvalidOperation, TypeError):
        return None
    return monto if monto.is_finite() and monto >= 0 else None


def _fechas_vacaciones(fecha_inicio, cantidad_dias):
    fechas_vacaciones = []
    festivos_por_año = {}
    fecha_actual = fecha_inicio

    while len(fechas_vacaciones) < cantidad_dias:
        if fecha_actual.weekday() < 5:
            festivos = festivos_por_año.get(fecha_actual.year)
            if festivos is None:
                festivos = _festivos_colombia(fecha_actual.year)
                festivos_por_año[fecha_actual.year] = festivos
            if fecha_actual not in festivos:
                fechas_vacaciones.append(fecha_actual)
        if len(fechas_vacaciones) < cantidad_dias:
            try:
                fecha_actual += timedelta(days=1)
            except OverflowError:
                return None
    return fechas_vacaciones


def _calendario_anual_vacaciones(año):
    nombres_meses = (
        'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
        'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre',
    )
    calendarios = []
    festivos = _festivos_colombia(año)
    for mes in range(1, 13):
        semanas = []
        for semana in Calendar(firstweekday=0).monthdatescalendar(año, mes):
            semanas.append([
                {
                    'fecha': fecha,
                    'en_mes': fecha.month == mes,
                    'en_año': fecha.year == año,
                    'festivos': festivos.get(fecha, []),
                    'es_fin_semana': fecha.weekday() >= 5,
                    'es_habil': (
                        fecha.year == año
                        and fecha.weekday() < 5
                        and fecha not in festivos
                    ),
                }
                for fecha in semana
            ])
        calendarios.append({
            'mes_nombre': nombres_meses[mes - 1],
            'año': año,
            'semanas': semanas,
        })
    lista_festivos = [
        {'fecha': fecha, 'nombre': nombre}
        for fecha, nombres in sorted(festivos.items())
        for nombre in nombres
    ]
    return calendarios, lista_festivos


def calculadora_vacaciones(request):
    valores = {
        'salario': '2805540',
        'dias_prima': '11',
        'dias_dinero': '7',
        'dias_vacaciones': '8',
        'fecha_inicio': '',
    }
    resultado = None
    error = None
    años = (2027,)

    if request.method == 'POST':
        valores = {
            campo: request.POST.get(campo, '').strip()
            for campo in valores
        }
        try:
            salario = Decimal(valores['salario'])
            dias = {
                concepto: Decimal(valores[campo])
                for concepto, campo in (
                    ('prima', 'dias_prima'),
                    ('dinero', 'dias_dinero'),
                    ('vacaciones', 'dias_vacaciones'),
                )
            }
        except InvalidOperation:
            error = 'Ingresa un salario y una cantidad de días válidos.'
        else:
            if (
                not salario.is_finite()
                or any(not cantidad.is_finite() for cantidad in dias.values())
            ):
                error = 'Ingresa un salario y una cantidad de días válidos.'
            elif (
                salario <= 0
                or salario > Decimal('999999999999')
                or any(
                    cantidad < 0 or cantidad > 360
                    for concepto, cantidad in dias.items()
                    if concepto != 'vacaciones'
                )
                or dias['vacaciones'] < 1
                or dias['vacaciones'] > 360
                or dias['vacaciones'] != dias['vacaciones'].to_integral_value()
            ):
                error = (
                    'El salario debe estar entre 1 y 999.999.999.999 y cada concepto '
                    'debe tener días válidos; las vacaciones deben ser de 1 a 360 días hábiles enteros.'
                )
            else:
                fecha_inicio = parse_date(valores['fecha_inicio'])
                if fecha_inicio is None:
                    error = 'Selecciona una fecha Desde válida.'
                elif not 1900 <= fecha_inicio.year <= 9997:
                    error = 'Selecciona una fecha Desde entre los años 1900 y 9997.'
                elif (
                    fecha_inicio.weekday() >= 5
                    or fecha_inicio in _festivos_colombia(fecha_inicio.year)
                ):
                    error = 'El primer día debe ser hábil: lunes a viernes y no festivo.'
                else:
                    fechas_vacaciones = _fechas_vacaciones(
                        fecha_inicio,
                        int(dias['vacaciones']),
                    )
                    if fechas_vacaciones is None:
                        error = 'No se pudo completar el calendario con esa fecha Desde.'
                    else:
                        valor_dia = salario / Decimal('30')
                        montos = {
                            concepto: (valor_dia * cantidad).quantize(
                                Decimal('1'),
                                rounding=ROUND_HALF_UP,
                            )
                            for concepto, cantidad in dias.items()
                        }
                        resultado = {
                            'valor_dia': valor_dia.quantize(
                                Decimal('1'),
                                rounding=ROUND_HALF_UP,
                            ),
                            'prima': montos['prima'],
                            'dinero': montos['dinero'],
                            'vacaciones': montos['vacaciones'],
                            'total': sum(montos.values(), Decimal('0')),
                            'dias_vacaciones': len(fechas_vacaciones),
                            'fecha_inicio': fecha_inicio,
                            'fecha_fin': fechas_vacaciones[-1],
                            'fechas_vacaciones': fechas_vacaciones,
                        }

        fecha_inicio = parse_date(valores['fecha_inicio'])
        if fecha_inicio and 1900 <= fecha_inicio.year <= 9998:
            años = (fecha_inicio.year,)
            if resultado and resultado['fecha_fin'].year != fecha_inicio.year:
                años = tuple(range(fecha_inicio.year, resultado['fecha_fin'].year + 1))

    calendarios = []
    festivos_lista = []
    for año in años:
        calendario, festivos_del_año = _calendario_anual_vacaciones(año)
        calendarios.extend(calendario)
        festivos_lista.extend(festivos_del_año)

    return render(
        request,
        'calculadora_vacaciones.html',
        {
            'valores': valores,
            'resultado': resultado,
            'error': error,
            'año_calendario': años[0],
            'calendarios': calendarios,
            'festivos_lista': festivos_lista,
        },
    )
