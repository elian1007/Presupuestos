import struct
import zlib
from tempfile import TemporaryDirectory
from datetime import date, timedelta
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import (
    AbonoLibre, Deuda, EventoCalendario, FuentePresupuesto, MetaPresupuesto, Pago,
    Presupuesto, CreditoLibre, AjusteCreditoLibre,
)
from .views import _festivos_colombia


def imagen_prueba(nombre='meta.png'):
    def chunk(tipo, datos):
        bloque = tipo + datos
        return struct.pack('>I', len(datos)) + bloque + struct.pack('>I', zlib.crc32(bloque) & 0xffffffff)

    cabecera = struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0)
    pixels = zlib.compress(b'\x00\x46\x5a\xb4')
    contenido = (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', cabecera)
        + chunk(b'IDAT', pixels)
        + chunk(b'IEND', b'')
    )
    return SimpleUploadedFile(nombre, contenido, content_type='image/png')


class RegistrarPresupuestoTests(TestCase):
    def test_post_creates_budget_and_returns_to_registration_form(self):
        response = self.client.post(
            reverse('index'),
            {
                'sueldo': '2600000',
                'abono': '500000',
                'fecha': '2026-11-17',
                'pagar': '300000',
                'observaciones': 'Registro de prueba',
            },
            follow=True,
        )

        self.assertRedirects(response, reverse('index'))
        self.assertEqual(Presupuesto.objects.count(), 1)
        self.assertContains(response, 'Registrar Presupuesto')


class FiltroPresupuestoTests(TestCase):
    def test_filter_shows_budgets_for_selected_date(self):
        Presupuesto.objects.create(
            sueldo=2600000,
            abono=0,
            fecha=date(2026, 11, 17),
            pagar=300000,
            observaciones='Fecha seleccionada',
        )
        Presupuesto.objects.create(
            sueldo=1800000,
            abono=0,
            fecha=date(2026, 11, 18),
            pagar=200000,
            observaciones='Otra fecha',
        )

        response = self.client.get(
            reverse('lista_presupuestos'),
            {'fecha': '2026-11-17'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Fecha seleccionada')
        self.assertNotContains(response, 'Otra fecha')
        self.assertEqual(len(response.context['tablas']), 1)


class CalendarioFestivosTests(TestCase):
    def test_moveable_holidays_follow_colombian_calendar_rules(self):
        festivos = _festivos_colombia(2026)

        self.assertIn('Viernes Santo', festivos[date(2026, 4, 3)])
        self.assertIn('Ascensión del Señor', festivos[date(2026, 5, 18)])
        self.assertIn('Corpus Christi', festivos[date(2026, 6, 8)])
        self.assertIn('Sagrado Corazón', festivos[date(2026, 6, 15)])

    def test_calendar_displays_colombian_holidays_for_selected_month(self):
        response = self.client.get(
            reverse('calendario'),
            {'año': '2026', 'mes': '1'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Festivos de Colombia · enero 2026')
        self.assertContains(response, 'Año Nuevo')
        self.assertContains(response, 'Día de los Reyes Magos')

    def test_calendar_rejects_invalid_month(self):
        response = self.client.get(
            reverse('calendario'),
            {'año': '2026', 'mes': '13'},
        )

        self.assertEqual(response.status_code, 400)

    def test_calendar_marks_today(self):
        hoy = date.today()
        response = self.client.get(
            reverse('calendario'),
            {'año': hoy.year, 'mes': hoy.month},
        )

        self.assertTrue(
            any(
                dia['es_hoy']
                for semana in response.context['semanas']
                for dia in semana
            )
        )
        self.assertContains(response, 'class="indicador-hoy">Hoy</span>')

    def test_calendar_navigation_stays_in_modal_mode(self):
        response = self.client.get(
            reverse('calendario'),
            {'año': '2026', 'mes': '1', 'modal': '1'},
        )

        self.assertTrue(response.context['modo_modal'])
        self.assertContains(response, 'mes=2&amp;modal=1')

    def test_budget_screen_has_calendar_link(self):
        response = self.client.get(reverse('lista_presupuestos'))

        self.assertContains(response, reverse('calendario'))
        self.assertContains(response, 'Ver calendario')
        self.assertContains(response, 'id="contenido-calendario"')
        self.assertContains(response, 'class="calendario-tabla"')
        self.assertNotContains(response, '<iframe')


class CalendarioEventosTests(TestCase):
    def test_create_event_and_show_it_on_calendar(self):
        response = self.client.post(
            reverse('calendario'),
            {
                'accion': 'crear_evento',
                'titulo_evento': 'Cita médica',
                'fecha_evento': '2026-10-24',
            },
            follow=True,
        )

        self.assertEqual(EventoCalendario.objects.count(), 1)
        self.assertContains(response, 'Cita médica')
        self.assertContains(response, 'Contar días')

    def test_calendar_event_shows_days_remaining_or_elapsed(self):
        hoy = date.today()
        fecha_futura = hoy + timedelta(days=2)
        EventoCalendario.objects.create(titulo='Próximo evento', fecha=fecha_futura)
        respuesta_futura = self.client.get(
            reverse('calendario'),
            {'año': fecha_futura.year, 'mes': fecha_futura.month},
        )

        self.assertContains(respuesta_futura, 'Faltan 2 días')

        fecha_pasada = hoy - timedelta(days=3)
        EventoCalendario.objects.create(titulo='Evento pasado', fecha=fecha_pasada)
        respuesta_pasada = self.client.get(
            reverse('calendario'),
            {'año': fecha_pasada.year, 'mes': fecha_pasada.month},
        )

        self.assertContains(respuesta_pasada, 'Hace 3 días')

    def test_event_form_rejects_missing_title_or_invalid_date(self):
        response = self.client.post(
            reverse('calendario'),
            {
                'accion': 'crear_evento',
                'titulo_evento': '',
                'fecha_evento': 'no-es-fecha',
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, 'Ingresa un título', status_code=400)
        self.assertEqual(EventoCalendario.objects.count(), 0)

    def test_modal_can_delete_event_and_returns_calendar_fragment(self):
        evento = EventoCalendario.objects.create(
            titulo='Recordatorio',
            fecha=date(2026, 10, 24),
        )

        response = self.client.post(
            reverse('calendario') + '?a%C3%B1o=2026&mes=10&modal=1',
            {'accion': 'eliminar_evento', 'evento_id': evento.id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="contenido-calendario"')
        self.assertNotContains(response, 'Recordatorio')
        self.assertFalse(EventoCalendario.objects.exists())


class CreditosAbonosTests(TestCase):
    def test_free_credits_page_shows_aggregates_and_payment_status(self):
        credito = CreditoLibre.objects.create(
            descripcion='Préstamo de prueba',
            total=Decimal('1000.00'),
            fecha=date(2026, 12, 26),
        )
        AbonoLibre.objects.create(
            credito=credito,
            monto=Decimal('250.00'),
            fecha=date(2026, 12, 27),
        )

        response = self.client.get(reverse('creditos_libres'))

        self.assertEqual(response.context['resumen'], {
            'cantidad': 1,
            'total': Decimal('1000.00'),
            'pagado': Decimal('250.00'),
            'saldo': Decimal('750.00'),
        })
        self.assertContains(response, 'En curso')
        self.assertContains(response, '25% pagado')
        self.assertContains(response, 'style="width: 25%"')

    def test_post_creates_payment_for_debt(self):
        deuda = Deuda.objects.create(
            descripcion='Credito de prueba',
            total=Decimal('500.00'),
            fecha=date(2026, 1, 1),
        )

        response = self.client.post(
            reverse('creditos'),
            {
                'abonar': '',
                'deuda_id': deuda.id,
                'monto': '150.00',
            },
        )

        self.assertRedirects(response, reverse('creditos'))
        pago = Pago.objects.get(deuda=deuda)
        self.assertEqual(pago.monto, Decimal('150.00'))

    def test_adding_to_free_credit_preserves_adjustment_history(self):
        credito = CreditoLibre.objects.create(
            descripcion='Prestamo Moto',
            total=Decimal('3000000'),
            fecha=date(2026, 12, 26),
        )

        response = self.client.post(
            reverse('creditos_libres'),
            {
                'accion': 'ajustar_total',
                'credito_id': credito.id,
                'monto': '2000000',
                'fecha': '2026-12-26',
                'nota': 'Se agregó nuevo saldo',
            },
        )

        self.assertRedirects(response, reverse('creditos_libres'))
        credito.refresh_from_db()
        self.assertEqual(credito.total, Decimal('5000000'))
        ajuste = AjusteCreditoLibre.objects.get(credito=credito)
        self.assertEqual(ajuste.monto, Decimal('2000000'))
        self.assertEqual(ajuste.total_anterior, Decimal('3000000'))
        self.assertEqual(ajuste.total_nuevo, Decimal('5000000'))


class MetasPresupuestoTests(TestCase):
    def test_create_replace_and_remove_inspirational_photo(self):
        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(
                    reverse('presupuestos_meta'),
                    {
                        'accion': 'crear_meta',
                        'nombre': 'Viaje soñado',
                        'valor_objetivo': '5000000',
                        'foto': imagen_prueba('playa.png'),
                    },
                )
                self.assertRedirects(response, reverse('presupuestos_meta'))
                meta = MetaPresupuesto.objects.get()
                foto_anterior = meta.foto.name
                self.assertTrue(meta.foto.storage.exists(foto_anterior))

                self.client.post(
                    reverse('presupuestos_meta'),
                    {
                        'accion': 'actualizar_foto',
                        'presupuesto_id': meta.id,
                        'foto': imagen_prueba('montana.png'),
                    },
                )
                meta.refresh_from_db()
                foto_actual = meta.foto.name
                self.assertNotEqual(foto_actual, foto_anterior)
                self.assertFalse(meta.foto.storage.exists(foto_anterior))
                self.assertTrue(meta.foto.storage.exists(foto_actual))

                self.client.post(
                    reverse('presupuestos_meta'),
                    {
                        'accion': 'eliminar_foto',
                        'presupuesto_id': meta.id,
                    },
                )
                meta.refresh_from_db()
                self.assertFalse(meta.foto)
                self.assertFalse(meta.foto.storage.exists(foto_actual))

    def test_photo_upload_rejects_non_image_files(self):
        response = self.client.post(
            reverse('presupuestos_meta'),
            {
                'accion': 'crear_meta',
                'nombre': 'Meta con archivo inválido',
                'valor_objetivo': '5000000',
                'foto': SimpleUploadedFile(
                    'no-es-imagen.jpg',
                    b'esto no es una imagen',
                    content_type='image/jpeg',
                ),
            },
        )

        self.assertEqual(MetaPresupuesto.objects.count(), 0)
        self.assertContains(response, 'no es una imagen válida')

    def test_create_meta_and_source_and_show_calculated_analysis(self):
        self.client.post(
            reverse('presupuestos_meta'),
            {
                'accion': 'crear_meta',
                'nombre': 'Moto XR190L 2.0',
                'valor_objetivo': '15000000',
            },
        )
        meta = MetaPresupuesto.objects.get()
        self.client.post(
            reverse('presupuestos_meta'),
            {
                'accion': 'agregar_fuente',
                'presupuesto_id': meta.id,
                'origen': 'Libranza móvil',
                'valor_presupuestado': '4500000',
                'valor_conseguido': '4000000',
                'destino': 'Moto',
            },
        )

        respuesta = self.client.get(reverse('presupuestos_meta'))

        meta.refresh_from_db()
        self.assertEqual(meta.fuentes_presupuestadas, Decimal('4500000'))
        self.assertEqual(meta.fondos_conseguidos, Decimal('4000000'))
        self.assertEqual(meta.saldo_objetivo, Decimal('15000000'))
        self.assertContains(respuesta, 'Moto XR190L 2.0')
        self.assertContains(respuesta, 'Libranza móvil')
        self.assertContains(respuesta, '11.000.000')

    def test_register_abono_reduces_available_funds_and_updates_analysis(self):
        meta = MetaPresupuesto.objects.create(
            nombre='Moto XR190L 2.0',
            valor_objetivo=Decimal('15000000'),
        )
        fuente = FuentePresupuesto.objects.create(
            presupuesto=meta,
            origen='Libranza móvil',
            valor_presupuestado=Decimal('4500000'),
            valor_conseguido=Decimal('4500000'),
        )

        respuesta = self.client.post(
            reverse('presupuestos_meta'),
            {
                'accion': 'agregar_abono',
                'presupuesto_id': meta.id,
                'fuente_id': fuente.id,
                'monto': '4500000',
                'fecha': '2026-12-16',
                'nota': 'Pago inicial',
            },
        )

        self.assertRedirects(respuesta, reverse('presupuestos_meta'))
        abono = meta.abonos.get()
        self.assertEqual(abono.fuente, fuente)
        meta.refresh_from_db()
        self.assertEqual(meta.valor_abonado, Decimal('4500000'))
        self.assertEqual(meta.fondos_disponibles, Decimal('0'))
        self.assertEqual(meta.saldo_objetivo, Decimal('10500000'))
        respuesta = self.client.get(reverse('presupuestos_meta'))
        self.assertContains(respuesta, 'Pago inicial')
        self.assertContains(respuesta, '10.500.000')

    def test_abono_cannot_exceed_available_funds(self):
        meta = MetaPresupuesto.objects.create(
            nombre='Meta de prueba',
            valor_objetivo=Decimal('10000'),
        )
        fuente = FuentePresupuesto.objects.create(
            presupuesto=meta,
            origen='Ahorros',
            valor_presupuestado=Decimal('4500'),
            valor_conseguido=Decimal('4500'),
        )

        respuesta = self.client.post(
            reverse('presupuestos_meta'),
            {
                'accion': 'agregar_abono',
                'presupuesto_id': meta.id,
                'fuente_id': fuente.id,
                'monto': '4501',
                'fecha': '2026-12-16',
            },
        )

        self.assertEqual(meta.abonos.count(), 0)
        self.assertContains(respuesta, 'supera los fondos disponibles')

    def test_abono_cannot_exceed_selected_source_even_if_another_source_has_funds(self):
        meta = MetaPresupuesto.objects.create(
            nombre='Meta de prueba',
            valor_objetivo=Decimal('15000'),
        )
        fuente_elegida = FuentePresupuesto.objects.create(
            presupuesto=meta,
            origen='Ahorros',
            valor_presupuestado=Decimal('4500'),
            valor_conseguido=Decimal('4500'),
        )
        FuentePresupuesto.objects.create(
            presupuesto=meta,
            origen='Rifa',
            valor_presupuestado=Decimal('4500'),
            valor_conseguido=Decimal('4500'),
        )

        respuesta = self.client.post(
            reverse('presupuestos_meta'),
            {
                'accion': 'agregar_abono',
                'presupuesto_id': meta.id,
                'fuente_id': fuente_elegida.id,
                'monto': '5000',
                'fecha': '2026-12-16',
            },
        )

        self.assertEqual(meta.abonos.count(), 0)
        self.assertContains(respuesta, 'fondos disponibles de la fuente')
        self.assertContains(respuesta, 'Ahorros')

    def test_deleting_abono_restores_available_funds(self):
        meta = MetaPresupuesto.objects.create(
            nombre='Meta de prueba',
            valor_objetivo=Decimal('10000'),
        )
        fuente = FuentePresupuesto.objects.create(
            presupuesto=meta,
            origen='Ahorros',
            valor_presupuestado=Decimal('4500'),
            valor_conseguido=Decimal('4500'),
        )
        abono = meta.abonos.create(
            monto=Decimal('3000'),
            fecha=date(2026, 12, 16),
            fuente=fuente,
        )

        respuesta_historial = self.client.get(reverse('presupuestos_meta'))
        self.assertContains(respuesta_historial, 'Ahorros')
        self.assertContains(respuesta_historial, 'Eliminar')

        self.client.post(
            reverse('presupuestos_meta'),
            {
                'accion': 'eliminar_abono',
                'presupuesto_id': meta.id,
                'abono_id': abono.id,
            },
        )

        self.assertFalse(meta.abonos.exists())
        self.assertEqual(meta.fondos_disponibles, Decimal('4500'))

    def test_deleting_source_keeps_abono_history(self):
        meta = MetaPresupuesto.objects.create(
            nombre='Meta de prueba',
            valor_objetivo=Decimal('10000'),
        )
        fuente = FuentePresupuesto.objects.create(
            presupuesto=meta,
            origen='Ahorros',
            valor_presupuestado=Decimal('5000'),
            valor_conseguido=Decimal('5000'),
        )
        abono = meta.abonos.create(
            monto=Decimal('1000'),
            fecha=date(2026, 12, 16),
            fuente=fuente,
        )

        fuente.delete()
        abono.refresh_from_db()

        self.assertIsNone(abono.fuente)
        self.assertEqual(meta.valor_abonado, Decimal('1000'))

    def test_invalid_meta_and_source_values_are_reported(self):
        respuesta_meta = self.client.post(
            reverse('presupuestos_meta'),
            {'accion': 'crear_meta', 'nombre': 'Meta inválida', 'valor_objetivo': '-1'},
        )
        self.assertEqual(MetaPresupuesto.objects.count(), 0)
        self.assertContains(respuesta_meta, 'Ingresa un nombre', status_code=200)

        meta = MetaPresupuesto.objects.create(
            nombre='Meta válida',
            valor_objetivo=Decimal('1000'),
        )
        respuesta_fuente = self.client.post(
            reverse('presupuestos_meta'),
            {
                'accion': 'agregar_fuente',
                'presupuesto_id': meta.id,
                'origen': 'Ahorros',
                'valor_presupuestado': 'abc',
                'valor_conseguido': '500',
            },
        )
        self.assertEqual(FuentePresupuesto.objects.count(), 0)
        self.assertContains(respuesta_fuente, 'valores presupuestados', status_code=200)

    def test_delete_actions_only_remove_sources_from_the_selected_meta(self):
        meta = MetaPresupuesto.objects.create(
            nombre='Meta',
            valor_objetivo=Decimal('1000'),
        )
        otra_meta = MetaPresupuesto.objects.create(
            nombre='Otra meta',
            valor_objetivo=Decimal('2000'),
        )
        fuente = FuentePresupuesto.objects.create(
            presupuesto=otra_meta,
            origen='Ahorros',
            valor_presupuestado=Decimal('500'),
            valor_conseguido=Decimal('250'),
        )

        self.client.post(
            reverse('presupuestos_meta'),
            {
                'accion': 'eliminar_fuente',
                'presupuesto_id': meta.id,
                'fuente_id': fuente.id,
            },
        )

        self.assertTrue(FuentePresupuesto.objects.filter(pk=fuente.pk).exists())


class CalculadoraVacacionesTests(TestCase):
    def test_page_is_linked_from_the_budget_list(self):
        response = self.client.get(reverse('calculadora_vacaciones'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Referencia legal colombiana')
        self.assertEqual(response.context['año_calendario'], 2027)
        self.assertEqual(len(response.context['calendarios']), 12)
        self.assertEqual(len(response.context['festivos_lista']), 18)
        self.assertTrue(
            any(
                festivo['fecha'] == date(2027, 1, 1)
                and festivo['nombre'] == 'Año Nuevo'
                for festivo in response.context['festivos_lista']
            )
        )
        self.assertContains(
            self.client.get(reverse('lista_presupuestos')),
            reverse('calculadora_vacaciones'),
        )

    def test_calculates_daily_pay_and_user_provided_concepts(self):
        response = self.client.post(
            reverse('calculadora_vacaciones'),
            {
                'salario': '2805540',
                'dias_prima': '11',
                'dias_dinero': '7',
                'dias_vacaciones': '8',
                'fecha_inicio': '2027-03-12',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['resultado']['valor_dia'], Decimal('93518'))
        self.assertEqual(response.context['resultado']['prima'], Decimal('1028698'))
        self.assertEqual(response.context['resultado']['dinero'], Decimal('654626'))
        self.assertEqual(response.context['resultado']['vacaciones'], Decimal('748144'))
        self.assertEqual(response.context['resultado']['total'], Decimal('2431468'))
        self.assertEqual(response.context['resultado']['dias_vacaciones'], 8)
        self.assertEqual(response.context['resultado']['fecha_fin'], date(2027, 3, 24))
        self.assertEqual(response.context['resultado']['fechas_vacaciones'], [
            date(2027, 3, 12),
            date(2027, 3, 15),
            date(2027, 3, 16),
            date(2027, 3, 17),
            date(2027, 3, 18),
            date(2027, 3, 19),
            date(2027, 3, 23),
            date(2027, 3, 24),
        ])
        self.assertContains(response, 'días hábiles de vacaciones')
        self.assertContains(response, '24/03/2027')

    def test_rejects_weekend_or_holiday_as_first_vacation_day(self):
        for fecha in ('2027-03-13', '2027-03-22'):
            with self.subTest(fecha=fecha):
                response = self.client.post(
                    reverse('calculadora_vacaciones'),
                    {
                        'salario': '2805540',
                        'dias_prima': '0',
                        'dias_dinero': '0',
                        'dias_vacaciones': '8',
                        'fecha_inicio': fecha,
                    },
                )

                self.assertContains(response, 'El primer día debe ser hábil')
                self.assertIsNone(response.context['resultado'])

    def test_calendar_expands_when_calculated_end_crosses_into_next_year(self):
        response = self.client.post(
            reverse('calculadora_vacaciones'),
            {
                'salario': '2805540',
                'dias_prima': '0',
                'dias_dinero': '0',
                'dias_vacaciones': '8',
                'fecha_inicio': '2027-12-24',
            },
        )

        self.assertEqual(response.context['resultado']['fecha_fin'], date(2028, 1, 4))
        self.assertEqual(len(response.context['calendarios']), 24)
        self.assertContains(response, 'Colombia · 2027')
        self.assertContains(response, 'Enero 2028')

    def test_rejects_negative_concept_days(self):
        response = self.client.post(
            reverse('calculadora_vacaciones'),
            {
                'salario': '2805540',
                'dias_prima': '0',
                'dias_dinero': '-1',
                'dias_vacaciones': '8',
                'fecha_inicio': '2026-03-12',
            },
        )

        self.assertIsNone(response.context['resultado'])
        self.assertContains(response, 'días válidos')

