from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Deuda, EventoCalendario, Pago, Presupuesto
from .views import _festivos_colombia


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

