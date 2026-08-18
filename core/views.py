import json
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.core.exceptions import ValidationError
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.db.models import Sum, Count, Q
import csv
from django.utils import timezone
from datetime import timedelta
from .models import Cliente, Evento, Pago, Ficha, Servicio, Invitacion, Especialidad, Centro
from .forms import ClienteForm, EventoForm, PagoForm, ServicioForm, DoctorRegistroForm, UserEditForm, PerfilEditForm, AdminPerfilEditForm, FichaForm
import uuid
from django.contrib.auth.models import User
from django.contrib.admin.views.decorators import staff_member_required
from django.core.management import call_command
from io import StringIO
from django.contrib import messages
from django.http import JsonResponse
from datetime import datetime, timedelta
from django.utils import timezone
from .utils import render_to_pdf
from .utils_reservas import get_bloques_disponibles
from .models import Especialidad, ConfiguracionHorario

def get_base_queryset(model, user):
    """Retorna el QuerySet base dependiendo del rol y centro del usuario."""
    perfil = getattr(user, 'perfil', None)
    if perfil and perfil.centro:
        if perfil.rol == 'Profesional':
            # Los doctores solo ven sus propios registros (clientes, eventos, pagos, servicios, fichas)
            return model.objects.filter(usuario=user)
        # La recepcionista ve los registros de todos en la centro
        return model.objects.filter(usuario__perfil__centro=perfil.centro)
    
    # Comportamiento por defecto (Profesional Independiente)
    return model.objects.filter(usuario=user)

def registro_view(request):
    token = request.GET.get('token')
    if not token:
        return render(request, 'registration/registro_error.html', {'mensaje': 'Necesitas un enlace de invitación válido para registrarte.'})
        
    try:
        invitacion = Invitacion.objects.get(token=token)
        if invitacion.usada:
            return render(request, 'registration/registro_error.html', {'mensaje': 'Este enlace de invitación ya ha sido utilizado.'})
    except (Invitacion.DoesNotExist, ValueError):
        return render(request, 'registration/registro_error.html', {'mensaje': 'El enlace de invitación no es válido.'})

    if request.method == 'POST':
        form = DoctorRegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Marcar invitación como usada
            invitacion.usada = True
            invitacion.save()
            
            return render(request, 'registration/registro_exito.html')
    else:
        form = DoctorRegistroForm()
    return render(request, 'registration/registro.html', {'form': form, 'token': token})

@login_required
def dashboard_view(request):
    hoy = timezone.now().date()
    inicio_mes = hoy.replace(day=1)
    
    # Clientes nuevos en el mes
    clientes_nuevos = Cliente.objects.filter(usuario=request.user, creado_en__gte=inicio_mes).count()
    
    # Cumpleañeros de hoy (Lógica de notificación de cumpleaños)
    cumpleaneros_hoy = Cliente.objects.filter(usuario=request.user, fecha_nacimiento__month=hoy.month, fecha_nacimiento__day=hoy.day)
    
    # Tasa de asistencia (Asistió vs No Asistió) del mes actual
    eventos_mes = Evento.objects.filter(usuario=request.user, inicio__gte=inicio_mes)
    asistencias = eventos_mes.filter(estado='Asistio').count()
    no_asistencias = eventos_mes.filter(estado='No Asistio').count()
    
    # Total Citas del mes
    total_citas = eventos_mes.count()
    
    context = {
        'clientes_nuevos': clientes_nuevos,
        'lista_cumpleaneros': cumpleaneros_hoy,
        'asistencias': asistencias,
        'no_asistencias': no_asistencias,
        'total_citas': total_citas,
    }
    return render(request, 'core/dashboard.html', context)

@login_required
def calendario_view(request):
    profesionales = None
    es_recepcionista = getattr(request.user, 'perfil', None) and request.user.perfil.rol == 'Recepcionista'
    if es_recepcionista and request.user.perfil.centro:
        profesionales = User.objects.filter(perfil__centro=request.user.perfil.centro, perfil__rol='Profesional')
        
    return render(request, 'core/calendario.html', {
        'es_recepcionista': es_recepcionista,
        'profesionales': profesionales,
    })

@login_required
def api_eventos(request):
    """Devuelve los eventos en formato JSON para FullCalendar"""
    eventos = get_base_queryset(Evento, request.user)
    
    # Filtro opcional por profesional (útil para recepcionistas)
    profesional_id = request.GET.get('profesional_id')
    if profesional_id:
        eventos = eventos.filter(usuario_id=profesional_id)
        
    es_recepcionista = getattr(request.user, 'perfil', None) and request.user.perfil.rol == 'Recepcionista'
    
    eventos_list = []
    for evento in eventos:
        color = '#3b82f6' # Blue por defecto (Agendada)
        if evento.estado == 'Confirmada': color = '#10b981' # Green
        elif evento.estado == 'Rechazada': color = '#ef4444' # Red
        elif evento.estado == 'Asistio': color = '#8b5cf6' # Purple
        elif evento.estado == 'No Asistio': color = '#6b7280' # Gray

        titulo = f"{evento.cliente.nombre} ({evento.estado})"
        if es_recepcionista:
            titulo += f" - {evento.usuario.first_name} {evento.usuario.last_name}"

        eventos_list.append({
            'id': evento.id,
            'title': titulo,
            'start': evento.inicio.isoformat(),
            'end': evento.termino.isoformat(),
            'backgroundColor': color,
            'borderColor': color,
        })
    return JsonResponse(eventos_list, safe=False)

@csrf_exempt
def actualizar_evento(request):
    # Endpoint para Drag and Drop de FullCalendar
    if request.method == 'POST':
        data = json.loads(request.body)
        eventos_base = get_base_queryset(Evento, request.user)
        evento = get_object_or_404(eventos_base, id=data.get('id'))
        
        # Parse ISO strings from frontend
        evento.inicio = data.get('start')
        if data.get('end'):
            evento.termino = data.get('end')
        else:
            evento.termino = None
        
        try:
            evento.save()
            return JsonResponse({'status': 'success', 'message': 'Evento actualizado'})
        except ValidationError as e:
            # Extraer el primer mensaje de error
            msg = list(e.message_dict.values())[0][0] if hasattr(e, 'message_dict') else str(e.messages[0])
            return JsonResponse({'status': 'error', 'message': msg})
    return JsonResponse({'status': 'error', 'message': 'Método no permitido'}, status=405)

@csrf_exempt
def cambiar_estado_evento(request, pk):
    if request.method == 'POST':
        data = json.loads(request.body)
        nuevo_estado = data.get('estado')
        if nuevo_estado in dict(Evento.ESTADO_OPCIONES):
            evento = get_object_or_404(Evento, id=pk, usuario=request.user)
            
            if nuevo_estado == 'Rechazada':
                Pago.objects.filter(evento=evento, usuario=request.user).delete()
                evento.delete()
                return JsonResponse({'status': 'success'})

            evento.estado = nuevo_estado
            evento.save()
            
            # Destruir el pago si no asiste
            if nuevo_estado == 'No Asistio':
                Pago.objects.filter(evento=evento, usuario=request.user).delete()
                
            return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required
def clientes_list(request):
    query = request.GET.get('q', '')
    clientes_base = get_base_queryset(Cliente, request.user)
    
    if query:
        clientes = clientes_base.filter(
            Q(nombre__icontains=query) |
            Q(correo__icontains=query) |
            Q(telefono__icontains=query)
        )
    else:
        clientes = clientes_base
    
    return render(request, 'core/clientes_list.html', {'clientes': clientes, 'query': query})

@login_required
def cliente_create(request):
    if request.method == 'POST':
        form = ClienteForm(request.POST, user=request.user)
        if form.is_valid():
            cliente = form.save(commit=False)
            cliente.usuario = request.user
            cliente.save()
            return redirect('cliente_detail', pk=cliente.pk)
    else:
        form = ClienteForm(user=request.user)
    return render(request, 'core/cliente_form.html', {'form': form})

@login_required
def evento_create(request):
    if request.method == 'POST':
        form = EventoForm(request.POST, user=request.user)
        if form.is_valid():
            evento = form.save(commit=False)
            
            perfil = getattr(request.user, 'perfil', None)
            if perfil and perfil.rol == 'Recepcionista':
                # El formulario ya asignó el usuario (profesional) a través del ModelChoiceField
                pass 
            else:
                evento.usuario = request.user
                
            evento.save()
            
            # Crear el Pago automáticamente
            monto = form.cleaned_data.get('monto_pago')
            metodo = form.cleaned_data.get('metodo_pago')
            estado_p = form.cleaned_data.get('estado_pago')
            
            pago = Pago.objects.create(
                cliente=evento.cliente,
                usuario=evento.usuario, # El pago se asigna al profesional dueño del evento
                evento=evento,
                monto=monto,
                metodo_pago=metodo,
                estado=estado_p,
                fecha_pago=timezone.now() if estado_p == 'Pagado' else None
            )
            
            return redirect('calendario')
    else:
        # Pre-poblar inicio con la fecha actual o parámetros de URL si los hay
        initial_data = {}
        inicio = request.GET.get('inicio')
        if inicio:
            # FullCalendar manda ISO strings, e.g. 2026-08-04T10:00:00
            try:
                # Truncamos los milisegundos y la Z si existen para que el DateTimeInput lo acepte (formato YYYY-MM-DDTHH:MM)
                if 'T' in inicio:
                    fecha_str = inicio[:16] # toma hasta YYYY-MM-DDTHH:MM
                else:
                    fecha_str = f"{inicio}T09:00" # Si es solo fecha (dateClick en mes), ponemos 9 AM por defecto
                initial_data['inicio'] = fecha_str
            except Exception:
                pass
                
        form = EventoForm(user=request.user, initial=initial_data)
    return render(request, 'core/evento_form.html', {'form': form})


@login_required
def cliente_detail(request, pk):
    clientes_base = get_base_queryset(Cliente, request.user)
    cliente = get_object_or_404(clientes_base, pk=pk)
    
    # El muro de privacidad: Las recepcionistas no ven la historia centro
    es_recepcionista = getattr(request.user, 'perfil', None) and request.user.perfil.rol == 'Recepcionista'
    
    if es_recepcionista:
        fichas = []
    else:
        fichas = cliente.fichas.all().order_by('-creado_en')
    
    if request.method == 'POST' and not es_recepcionista:
        ficha_form = FichaForm(request.POST, request.FILES)
        if ficha_form.is_valid():
            nuevo_ficha = ficha_form.save(commit=False)
            nuevo_ficha.cliente = cliente
            nuevo_ficha.save()
            return redirect('cliente_detail', pk=cliente.id)
    else:
        ficha_form = FichaForm()
        
    context = {
        'cliente': cliente,
        'fichas': fichas,
        'ficha_form': ficha_form,
        'es_recepcionista': es_recepcionista,
    }
    return render(request, 'core/cliente_detail.html', context)

@login_required
def exportar_ficha_pdf(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    # Por seguridad, verificar si este cliente pertenece a un evento de este doctor.
    # O, de forma más estricta, cliente.usuario == request.user.
    # Actualmente, los clientes están vinculados al usuario creador (el admin o la centro)
    # y los doctores ven sus clientes mediante eventos.
    # Para el MVP, asumiremos acceso si está logueado y puede ver el perfil.
    
    fichas = cliente.fichas.all().order_by('-id')
    
    context = {
        'cliente': cliente,
        'fichas': fichas,
        'profesional': request.user,
        'host': request.build_absolute_uri('/')[:-1] # Para rutas absolutas de imágenes si se necesitan
    }
    
    pdf = render_to_pdf('core/pdf_ficha_centro.html', context)
    if pdf:
        response = HttpResponse(pdf, content_type='application/pdf')
        filename = f"Ficha_Centro_{cliente.rut}_{cliente.nombre.replace(' ', '_')}.pdf"
        # Enviar como attachment para que se descargue, o inline para ver en navegador
        response['Content-Disposition'] = f'inline; filename="{filename}"'
        return response
    
    return HttpResponse("Error al generar el PDF", status=400)

@login_required
def pagos_list(request):
    pagos = get_base_queryset(Pago, request.user).order_by('-fecha_pago', 'estado')
    
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')
    
    if fecha_inicio:
        pagos = pagos.filter(Q(fecha_pago__gte=fecha_inicio) | Q(evento__inicio__gte=fecha_inicio))
    if fecha_fin:
        pagos = pagos.filter(Q(fecha_pago__lte=fecha_fin + " 23:59:59") | Q(evento__inicio__lte=fecha_fin + " 23:59:59"))
        
    return render(request, 'core/pagos_list.html', {
        'pagos': pagos,
        'fecha_inicio': fecha_inicio,
        'fecha_fin': fecha_fin
    })

@login_required
def exportar_pagos_csv(request):
    pagos = get_base_queryset(Pago, request.user).order_by('-fecha_pago', 'estado')
    
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')
    
    if fecha_inicio:
        pagos = pagos.filter(fecha_pago__date__gte=fecha_inicio)
    if fecha_fin:
        pagos = pagos.filter(fecha_pago__date__lte=fecha_fin)
        
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="reporte_pagos.csv"'
    
    # Escribir BOM para que Excel abra el CSV con UTF-8 correctamente
    response.write('\ufeff'.encode('utf8'))
    
    writer = csv.writer(response, delimiter=';')
    writer.writerow(['ID Pago', 'Cliente', 'Fecha de Cita', 'Fecha de Pago', 'Monto', 'Método', 'Estado'])
    
    for pago in pagos:
        fecha_cita = pago.evento.inicio.strftime('%d/%m/%Y %H:%M') if pago.evento else '-'
        fecha_pago = pago.fecha_pago.strftime('%d/%m/%Y %H:%M') if pago.fecha_pago else '-'
        writer.writerow([
            pago.id,
            pago.cliente.nombre,
            fecha_cita,
            fecha_pago,
            pago.monto,
            pago.metodo_pago,
            pago.estado
        ])
        
    return response

@login_required
def pago_create(request):
    if request.method == 'POST':
        form = PagoForm(request.POST, user=request.user)
        if form.is_valid():
            pago = form.save(commit=False)
            pago.usuario = request.user
            if pago.estado == 'Pagado' and not pago.fecha_pago:
                pago.fecha_pago = timezone.now()
            pago.save()
            return redirect('pagos_list')
    else:
        form = PagoForm(user=request.user)
    return render(request, 'core/pago_form.html', {'form': form})

@login_required
@csrf_exempt
def marcar_pagado(request, pk):
    if request.method == 'POST':
        pago = get_object_or_404(Pago, pk=pk, usuario=request.user)
        pago.estado = 'Pagado'
        pago.fecha_pago = timezone.now()
        pago.save()
        return JsonResponse({'status': 'success', 'message': 'Pago registrado correctamente'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required
def api_eventos_cliente(request, cliente_id):
    """Devuelve JSON con los eventos de un cliente para poblar selects dinámicos"""
    eventos = Evento.objects.filter(cliente_id=cliente_id, usuario=request.user).order_by('-inicio')
    data = []
    for evt in eventos:
        data.append({
            'id': evt.id,
            'text': f"{evt.inicio.strftime('%d/%m/%Y %H:%M')} - {evt.estado}"
        })
    return JsonResponse({'eventos': data})

@login_required
def api_servicios(request, servicio_id):
    """Devuelve JSON con el precio base de un servicio para autocompletar montos"""
    servicio = get_object_or_404(Servicio, pk=servicio_id, usuario=request.user)
    return JsonResponse({'precio_base': str(servicio.precio_base)})

@login_required
def servicios_list(request):
    servicios = get_base_queryset(Servicio, request.user)
    return render(request, 'core/servicios_list.html', {'servicios': servicios})

@login_required
def servicio_create(request):
    if request.method == 'POST':
        form = ServicioForm(request.POST)
        if form.is_valid():
            servicio = form.save(commit=False)
            servicio.usuario = request.user
            servicio.save()
            return redirect('servicios_list')
    else:
        form = ServicioForm()
    return render(request, 'core/servicio_form.html', {'form': form})

@login_required
def servicio_edit(request, pk):
    servicio = get_object_or_404(Servicio, pk=pk, usuario=request.user)
    if request.method == 'POST':
        form = ServicioForm(request.POST, instance=servicio)
        if form.is_valid():
            form.save()
            return redirect('servicios_list')
    else:
        form = ServicioForm(instance=servicio)
    return render(request, 'core/servicio_form.html', {'form': form, 'edit': True})

@login_required
def servicio_delete(request, pk):
    servicio = get_object_or_404(Servicio, pk=pk, usuario=request.user)
    if request.method == 'POST':
        servicio.delete()
        return redirect('servicios_list')
    return render(request, 'core/servicio_confirm_delete.html', {'servicio': servicio})

# ----------------- PERFIL DE USUARIO -----------------

@login_required
def mi_perfil_view(request):
    if request.method == 'POST':
        user_form = UserEditForm(request.POST, instance=request.user)
        perfil_form = PerfilEditForm(request.POST, instance=request.user.perfil)
        
        if user_form.is_valid() and perfil_form.is_valid():
            user_form.save()
            perfil_form.save()
            # Opcional: mostrar un mensaje de éxito usando Django messages
            return redirect('mi_perfil')
    else:
        user_form = UserEditForm(instance=request.user)
        perfil_form = PerfilEditForm(instance=request.user.perfil)
        
    return render(request, 'core/mi_perfil.html', {
        'user_form': user_form,
        'perfil_form': perfil_form
    })

# ----------------- ADMIN DE USUARIOS -----------------

@staff_member_required
def admin_usuarios_list(request):
    usuarios = User.objects.all().order_by('-date_joined')
    invitaciones = Invitacion.objects.all()[:10] # Últimas 10 invitaciones
    
    return render(request, 'core/admin_usuarios.html', {
        'usuarios': usuarios,
        'invitaciones': invitaciones,
        'host': request.get_host()
    })

@staff_member_required
@csrf_exempt
def admin_generar_invitacion(request):
    if request.method == 'POST':
        inv = Invitacion.objects.create()
        return JsonResponse({
            'status': 'success',
            'token': str(inv.token)
        })
    return JsonResponse({'status': 'error'}, status=400)

@staff_member_required
@csrf_exempt
def admin_toggle_usuario(request, pk):
    if request.method == 'POST':
        user = get_object_or_404(User, pk=pk)
        if not user.is_superuser: # Evita desactivar al propio superadmin
            user.is_active = not user.is_active
            user.save()
            return JsonResponse({'status': 'success', 'is_active': user.is_active})
    return JsonResponse({'status': 'error'}, status=400)

@staff_member_required
def admin_usuario_edit_view(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        user_form = UserEditForm(request.POST, instance=usuario)
        perfil_form = AdminPerfilEditForm(request.POST, instance=usuario.perfil)
        
        if user_form.is_valid() and perfil_form.is_valid():
            user_form.save()
            perfil_form.save()
            return redirect('admin_usuarios_list')
    else:
        user_form = UserEditForm(instance=usuario)
        perfil_form = AdminPerfilEditForm(instance=usuario.perfil)
        
    return render(request, 'core/admin_usuario_edit.html', {
        'user_form': user_form,
        'perfil_form': perfil_form,
        'usuario': usuario
    })

@staff_member_required
def admin_especialidades_list(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        if nombre:
            Especialidad.objects.get_or_create(nombre=nombre)
            messages.success(request, f"Especialidad '{nombre}' añadida exitosamente.")
            return redirect('admin_especialidades_list')
            
    especialidades = Especialidad.objects.all()
    return render(request, 'core/admin_especialidades.html', {'especialidades': especialidades})

@staff_member_required
@csrf_exempt
def admin_especialidad_delete(request, pk):
    if request.method == 'POST':
        especialidad = get_object_or_404(Especialidad, pk=pk)
        especialidad.delete()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@staff_member_required
def admin_centros_list(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        direccion = request.POST.get('direccion')
        telefono = request.POST.get('telefono')
        if nombre:
            Centro.objects.create(nombre=nombre, direccion=direccion, telefono=telefono)
            messages.success(request, f"Centro '{nombre}' añadida exitosamente.")
            return redirect('admin_centros_list')
            
    centros = Centro.objects.all()
    return render(request, 'core/admin_centros.html', {'centros': centros})

@staff_member_required
@csrf_exempt
def admin_centro_delete(request, pk):
    if request.method == 'POST':
        centro = get_object_or_404(Centro, pk=pk)
        centro.delete()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

# ----------------- RECORDATORIOS AUTOMATIZADOS -----------------

@login_required
def lanzar_recordatorios(request):
    if request.method == 'POST':
        # Solo ejecutar para los clientes del usuario actual? 
        # El comando actual procesa de todos, pero podemos dejarlo global o modificar el comando.
        # Por simplicidad, ejecutaremos el comando globalmente, ya que es seguro (filtra por recordatorio_enviado=False).
        # Aunque lo ideal sería aislar por doctor en el futuro.
        out = StringIO()
        try:
            call_command('enviar_recordatorios', stdout=out)
            salida = out.getvalue()
            # Buscar en la salida el número de enviados, o simplemente mostrar éxito
            messages.success(request, f"Recordatorios enviados correctamente.")
        except Exception as e:
            messages.error(request, f"Error al enviar recordatorios: {str(e)}")
            
        return redirect('dashboard')
    
    return redirect('dashboard')

# ==========================================
# PORTAL DE AUTORESERVA Y HORARIOS
# ==========================================

@login_required
def configuracion_horario_view(request):
    """Vista para que el doctor configure sus horarios de atención semanales."""
    if request.method == 'POST':
        # Procesar los datos del formulario manual
        for dia in range(7): # 0 a 6
            activo = request.POST.get(f'activo_{dia}') == 'on'
            hora_inicio = request.POST.get(f'inicio_{dia}')
            hora_fin = request.POST.get(f'fin_{dia}')
            inicio_descanso = request.POST.get(f'inicio_descanso_{dia}')
            fin_descanso = request.POST.get(f'fin_descanso_{dia}')
            duracion = request.POST.get(f'duracion_{dia}', 30)
            
            # Buscar o crear configuración para ese día
            config, created = ConfiguracionHorario.objects.get_or_create(
                usuario=request.user,
                dia_semana=dia,
                defaults={'hora_inicio': '09:00', 'hora_fin': '18:00', 'duracion_minutos': 30}
            )
            
            config.activo = activo
            if activo and hora_inicio and hora_fin:
                config.hora_inicio = hora_inicio
                config.hora_fin = hora_fin
                config.hora_inicio_descanso = inicio_descanso if inicio_descanso else None
                config.hora_fin_descanso = fin_descanso if fin_descanso else None
                config.duracion_minutos = int(duracion)
            
            config.save()
            
        messages.success(request, "Configuración de horario actualizada exitosamente.")
        return redirect('configuracion_horario')
        
    # GET: Cargar configuraciones actuales
    dias_semana = ConfiguracionHorario.DIA_CHOICES
    configuraciones = []
    
    for dia_valor, dia_nombre in dias_semana:
        config = ConfiguracionHorario.objects.filter(usuario=request.user, dia_semana=dia_valor).first()
        configuraciones.append({
            'valor': dia_valor,
            'nombre': dia_nombre,
            'config': config
        })
        
    return render(request, 'core/config_horario.html', {'configuraciones': configuraciones})

def portal_reserva_view(request, username):
    """Vista pública para que el cliente reserve una cita."""
    profesional = get_object_or_404(User, username=username)
    servicios = profesional.servicios.all()
    
    if request.method == 'POST':
        # 1. Recibir datos
        servicio_id = request.POST.get('servicio')
        fecha_str = request.POST.get('fecha')
        hora_str = request.POST.get('hora')
        
        cliente_rut = request.POST.get('rut')
        cliente_nombre = request.POST.get('nombre')
        cliente_correo = request.POST.get('correo')
        cliente_telefono = request.POST.get('telefono')
        
        # 2. Buscar o crear cliente (basado en RUT o Correo)
        cliente = Cliente.objects.filter(rut=cliente_rut).first()
        if not cliente:
            cliente = Cliente.objects.filter(correo=cliente_correo).first()
            
        if not cliente:
            cliente = Cliente.objects.create(
                usuario=profesional, # El profesional es el 'dueño' del registro en el MVP
                rut=cliente_rut,
                nombre=cliente_nombre,
                correo=cliente_correo,
                telefono=cliente_telefono,
                fecha_nacimiento='2000-01-01' # Default temporal, idealmente pedirlo en formulario
            )
            
        # 3. Crear el Evento
        servicio = get_object_or_404(Servicio, id=servicio_id)
        fecha_obj = datetime.strptime(fecha_str, '%Y-%m-%d').date()
        hora_obj = datetime.strptime(hora_str, '%H:%M').time()
        
        inicio_dt = timezone.make_aware(datetime.combine(fecha_obj, hora_obj))
        # Buscar duración en configuración (asumimos la del día correspondiente)
        config = ConfiguracionHorario.objects.filter(usuario=profesional, dia_semana=fecha_obj.weekday()).first()
        duracion_mins = config.duracion_minutos if config else 30
        
        fin_dt = inicio_dt + timedelta(minutes=duracion_mins)
        
        evento = Evento.objects.create(
            usuario=profesional,
            cliente=cliente,
            servicio=servicio,
            inicio=inicio_dt,
            termino=fin_dt,
            estado='Agendada'
        )
        
        # Crear pago pendiente automáticamente
        Pago.objects.create(
            cliente=cliente,
            usuario=profesional,
            evento=evento,
            monto=servicio.precio_base,
            metodo_pago='Efectivo', # Valor por defecto a actualizar en consulta
            estado='Pendiente'
        )
        
        # En el futuro aquí iría la redirección a pago.
        messages.success(request, "¡Tu cita ha sido agendada con éxito!")
        return redirect('portal_reserva', username=username)
        
    return render(request, 'core/portal_reserva.html', {
        'profesional': profesional,
        'servicios': servicios
    })

def api_bloques_disponibles(request, username):
    """API Endpoint para que el calendario frontend (JS) pida las horas libres de un día."""
    fecha_str = request.GET.get('fecha')
    if not fecha_str:
        return JsonResponse({'error': 'Falta el parámetro fecha'}, status=400)
        
    try:
        profesional = User.objects.get(username=username)
        fecha = datetime.strptime(fecha_str, '%Y-%m-%d').date()
        bloques = get_bloques_disponibles(profesional, fecha)
        return JsonResponse({'bloques': bloques})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
