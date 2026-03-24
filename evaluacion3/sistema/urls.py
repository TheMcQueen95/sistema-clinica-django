from django.urls import path
from . import views
from django.conf import settings
from django.contrib.staticfiles.urls import static


urlpatterns = [
    path('',views.inicio,name='inicio'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('admin_inicio/', views.admin_inicio, name='admin_inicio'),
    path('medico_inicio/', views.medico_inicio, name='medico_inicio'),
    path('paciente_inicio/', views.paciente_inicio, name='paciente_inicio'),
    path('usuarios/', views.usuarios_listar, name='usuarios_listar'),
    path('usuarios/crear/', views.usuarios_crear, name='usuarios_crear'),
    path('usuarios/editar/<int:id>/', views.usuarios_editar, name='usuarios_editar'),
    path('usuarios/eliminar/<int:id>/', views.usuarios_eliminar, name='usuarios_eliminar'),
    path('reservas/crear/', views.reserva_crear, name='reserva_crear'),
    path('reservas/', views.reserva_listar, name='reserva_listar'),
    path('reservas/editar/<int:id>/', views.reserva_editar, name='reserva_editar'),
    path('reservas/eliminar/<int:id>/', views.reserva_eliminar, name='reserva_eliminar'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('api/reservas-filter/', views.reservas_filter_ajax, name='reservas_filter_ajax'),
    path('bitacora/', views.bitacora_listar, name='bitacora_listar'),
    path('reserva/cancelar/<int:id>/', views.reserva_cancelar, name='reserva_cancelar'),




] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)