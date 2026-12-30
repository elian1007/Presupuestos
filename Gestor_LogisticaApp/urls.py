from django.urls import path
from . import views
from Gestor_LogisticaApp.views import *
from django.contrib.auth.views import LoginView, LogoutView


urlpatterns = [
    path('', views.lista_presupuestos, name='lista_presupuestos'),
    path('calendario/', views.calendario, name='calendario'),
    path('index/', views.index, name='index'),
    path('pagar/<int:id>/', views.pagar_presupuesto, name='pagar_presupuesto'),
    path('editar/<int:id>/', views.editar_presupuesto, name='editar_presupuesto'),
    path('eliminar/<int:id>/', views.eliminar_presupuesto, name='eliminar_presupuesto'),
    path('creditos/', views.creditos, name='creditos'),
    path('creditos/editar/<int:id>/', views.editar_credito, name='editar_credito'),
    path('editar-pago/<int:id>/', views.editar_pago, name='editar_pago'),
]
urlpatterns += [path('creditos-libres/', views.creditos_libres, name='creditos_libres')]
urlpatterns += [path('creditos-libres/abono/<int:id>/editar/', views.editar_abono_libre, name='editar_abono_libre')]
urlpatterns += [path('creditos/eliminar/<int:id>/', views.eliminar_credito, name='eliminar_credito')]
urlpatterns += [path('presupuestos-meta/', views.presupuestos_meta, name='presupuestos_meta')]
urlpatterns += [path('calculadora-vacaciones/', views.calculadora_vacaciones, name='calculadora_vacaciones')]
