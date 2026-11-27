from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Deuda, Pago, Presupuesto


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

