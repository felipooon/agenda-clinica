from django.urls import path
from . import views

urlpatterns = [
    # Dashboard principal
    path('', views.dashboard_view, name='dashboard'),
    
    # Calendario y API
    path('calendario/', views.calendario_view, name='calendario'),
    path('api/eventos/', views.api_eventos, name='api_eventos'),
    path('api/eventos/actualizar/', views.actualizar_evento, name='actualizar_evento'),
    path('api/eventos/<int:pk>/estado/', views.cambiar_estado_evento, name='cambiar_estado_evento'),
    path('api/clientes/<int:cliente_id>/eventos/', views.api_eventos_cliente, name='api_eventos_cliente'),
    path('api/servicios/<int:servicio_id>/', views.api_servicios, name='api_servicios'),
    path('citas/nueva/', views.evento_create, name='evento_create'),
    
    # Gestión de Clientes
    path('clientes/', views.clientes_list, name='clientes_list'),
    path('clientes/<int:pk>/', views.cliente_detail, name='cliente_detail'),
    path('clientes/<int:pk>/exportar-pdf/', views.exportar_ficha_pdf, name='exportar_ficha_pdf'),
    path('clientes/nuevo/', views.cliente_create, name='cliente_create'),
    
    # Horarios y Autoreserva
    path('configuracion/horarios/', views.configuracion_horario_view, name='configuracion_horario'),
    path('reservar/<str:username>/', views.portal_reserva_view, name='portal_reserva'),
    path('api/bloques-disponibles/<str:username>/', views.api_bloques_disponibles, name='api_bloques_disponibles'),
    
    # Gestión de Pagos
    path('pagos/', views.pagos_list, name='pagos_list'),
    path('pagos/nuevo/', views.pago_create, name='pago_create'),
    path('pagos/exportar/', views.exportar_pagos_csv, name='exportar_pagos_csv'),
    path('pagos/<int:pk>/marcar-pagado/', views.marcar_pagado, name='marcar_pagado'),

    # Perfil de Usuario
    path('mi-perfil/', views.mi_perfil_view, name='mi_perfil'),
    
    # Automatización
    path('recordatorios/lanzar/', views.lanzar_recordatorios, name='lanzar_recordatorios'),
    
    # Configuración de Servicios
    path('servicios/', views.servicios_list, name='servicios_list'),
    path('servicios/nuevo/', views.servicio_create, name='servicio_create'),
    path('servicios/<int:pk>/editar/', views.servicio_edit, name='servicio_edit'),
    path('servicios/<int:pk>/eliminar/', views.servicio_delete, name='servicio_delete'),

    # Admin de Usuarios
    path('admin-usuarios/', views.admin_usuarios_list, name='admin_usuarios_list'),
    path('admin-usuarios/generar-invitacion/', views.admin_generar_invitacion, name='admin_generar_invitacion'),
    path('admin-usuarios/<int:pk>/toggle/', views.admin_toggle_usuario, name='admin_toggle_usuario'),
    path('admin-usuarios/<int:pk>/editar/', views.admin_usuario_edit_view, name='admin_usuario_edit'),
    
    # Especialidades (Admin)
    path('admin-especialidades/', views.admin_especialidades_list, name='admin_especialidades_list'),
    path('admin-especialidades/<int:pk>/eliminar/', views.admin_especialidad_delete, name='admin_especialidad_delete'),
    
    # Centros (Admin)
    path('admin-centros/', views.admin_centros_list, name='admin_centros_list'),
    path('admin-centros/<int:pk>/eliminar/', views.admin_centro_delete, name='admin_centro_delete'),
]
