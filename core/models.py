from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from datetime import timedelta
import uuid
from .validators import validar_rut

class Invitacion(models.Model):
    token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, verbose_name="Token de Invitación")
    usada = models.BooleanField(default=False, verbose_name="¿Ha sido usada?")
    creada_en = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Invitación {self.token} - {'Usada' if self.usada else 'Disponible'}"
    
    class Meta:
        verbose_name = "Invitación"
        verbose_name_plural = "Invitaciones"
        ordering = ['-creada_en']

class Centro(models.Model):
    TIPO_CHOICES = [
        ('Clinica', 'Centro / Centro Médico'),
        ('Terapia', 'Centro Terapéutico'),
        ('Gimnasio', 'Gimnasio'),
        ('Complejo', 'Complejo Deportivo'),
        ('Otro', 'Otro'),
    ]
    nombre = models.CharField(max_length=200, verbose_name="Nombre del Centro")
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='Clinica', verbose_name="Tipo de Centro")
    direccion = models.CharField(max_length=255, blank=True, null=True, verbose_name="Dirección")
    telefono = models.CharField(max_length=20, blank=True, null=True, verbose_name="Teléfono")
    creado_en = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.nombre
        
    class Meta:
        verbose_name = "Centro / Establecimiento"
        verbose_name_plural = "Centros / Establecimientos"
        ordering = ['nombre']

class Especialidad(models.Model):
    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre de la Especialidad/Disciplina")
    
    def __str__(self):
        return self.nombre
    
    class Meta:
        verbose_name = "Especialidad / Disciplina"
        verbose_name_plural = "Especialidades / Disciplinas"
        ordering = ['nombre']

class Perfil(models.Model):
    ROL_CHOICES = [
        ('Profesional', 'Profesional / Entrenador'),
        ('Recepcionista', 'Recepcionista / Admin Centro'),
        ('Administrador', 'Administrador de Sistema'),
    ]
    
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    rol = models.CharField(max_length=20, choices=ROL_CHOICES, default='Profesional', verbose_name="Rol en el Sistema")
    centro = models.ForeignKey(Centro, on_delete=models.SET_NULL, null=True, blank=True, related_name="personal", verbose_name="Centro Asociado")
    telefono = models.CharField(max_length=20, blank=True, null=True, verbose_name="Teléfono")
    especialidad = models.ForeignKey(Especialidad, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Especialidad / Disciplina", related_name="perfiles")
    
    def __str__(self):
        return f"Perfil de {self.usuario.username}"

@receiver(post_save, sender=User)
def crear_perfil_usuario(sender, instance, created, **kwargs):
    if created:
        Perfil.objects.create(usuario=instance)

@receiver(post_save, sender=User)
def guardar_perfil_usuario(sender, instance, **kwargs):
    instance.perfil.save()

class Servicio(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name="servicios")
    nombre = models.CharField(max_length=150, verbose_name="Nombre del Servicio")
    precio_base = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Precio Base ($)")
    
    def __str__(self):
        return f"{self.nombre} - ${self.precio_base}"
    
    class Meta:
        verbose_name = "Servicio"
        verbose_name_plural = "Catálogo de Servicios"
        ordering = ['nombre']

class Cliente(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name="clientes")
    rut = models.CharField(max_length=12, blank=True, null=True, validators=[validar_rut], verbose_name="RUT (Ej: 12345678-9)")
    nombre = models.CharField(max_length=200, verbose_name="Nombre Completo")
    correo = models.EmailField(verbose_name="Correo Electrónico")
    telefono = models.CharField(max_length=20, verbose_name="Teléfono (WhatsApp)")
    fecha_nacimiento = models.DateField(verbose_name="Fecha de Nacimiento")
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre
    
    class Meta:
        verbose_name = "Cliente / Paciente"
        verbose_name_plural = "Clientes / Pacientes"
        ordering = ['nombre']

class Ficha(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="fichas")
    
    # Modelo Clínico / SOAP
    motivo_consulta = models.TextField(verbose_name="Motivo de Consulta (S)", blank=True, null=True)
    evaluacion = models.TextField(verbose_name="Evaluación (O)", blank=True, null=True)
    diagnostico = models.TextField(verbose_name="Diagnóstico (A)", blank=True, null=True)
    plan = models.TextField(verbose_name="Plan de Tratamiento (P)", blank=True, null=True)
    
    # Modelo Físico / Deportivo
    rutina_asignada = models.TextField(verbose_name="Rutina Asignada", blank=True, null=True)
    mediciones = models.TextField(verbose_name="Mediciones (Peso, % Grasa, etc.)", blank=True, null=True)
    
    # Campo Legacy o General
    notas_generales = models.TextField(verbose_name="Notas Generales", blank=True, null=True)
    
    # Archivos adjuntos
    archivo_adjunto = models.FileField(upload_to='fichas/', blank=True, null=True, verbose_name="Archivo Adjunto (Opcional)")
    
    creado_en = models.DateTimeField(auto_now_add=True, verbose_name="Fecha y Hora")

    def __str__(self):
        return f"Ficha de {self.cliente.nombre} - {self.creado_en.strftime('%d/%m/%Y %H:%M')}"
    
    class Meta:
        verbose_name = "Ficha de Evolución / Registro"
        verbose_name_plural = "Fichas de Evolución / Registros"
        ordering = ['-creado_en']

class Evento(models.Model):
    ESTADO_OPCIONES = [
        ('Agendada', 'Agendada'),
        ('Confirmada', 'Confirmada'),
        ('Rechazada', 'Rechazada'),
        ('Asistio', 'Asistió'),
        ('No Asistio', 'No Asistió'),
    ]

    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name="eventos")
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="eventos")
    servicio = models.ForeignKey(Servicio, on_delete=models.SET_NULL, null=True, blank=True, related_name="eventos", verbose_name="Servicio a Realizar")
    inicio = models.DateTimeField(verbose_name="Fecha y Hora de Inicio")
    termino = models.DateTimeField(verbose_name="Fecha y Hora de Término")
    estado = models.CharField(max_length=20, choices=ESTADO_OPCIONES, default='Agendada', verbose_name="Estado de la Cita")
    recordatorio_enviado = models.BooleanField(default=False, verbose_name="Recordatorio Enviado")
    
    def clean(self):
        if self.inicio and not self.termino:
            self.termino = self.inicio + timedelta(hours=1)
            
        if self.inicio:
            if not self.pk:
                if self.inicio < timezone.now():
                    raise ValidationError({'inicio': 'No se pueden crear citas en el pasado.'})
            else:
                old_evento = Evento.objects.filter(pk=self.pk).first()
                if old_evento and self.inicio != old_evento.inicio:
                    if self.inicio < timezone.now():
                        raise ValidationError({'inicio': 'No se pueden reprogramar citas hacia el pasado.'})

        if self.inicio and self.termino:
            solapamientos = Evento.objects.filter(
                inicio__lt=self.termino,
                termino__gt=self.inicio
            )
            
            if hasattr(self, 'usuario_id') and self.usuario_id:
                solapamientos = solapamientos.filter(usuario_id=self.usuario_id)
                
            if self.pk:
                solapamientos = solapamientos.exclude(pk=self.pk)
            
            solapamientos = solapamientos.exclude(estado__in=['Rechazada', 'No Asistio'])

            if solapamientos.exists():
                raise ValidationError({'inicio': 'El horario seleccionado se solapa con otra cita existente en tu agenda.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Cita: {self.cliente.nombre} - {self.inicio.strftime('%d/%m/%Y %H:%M')}"
    
    class Meta:
        verbose_name = "Evento"
        verbose_name_plural = "Eventos"

class Pago(models.Model):
    METODO_OPCIONES = [
        ('Efectivo', 'Efectivo'),
        ('Transferencia', 'Transferencia'),
        ('Tarjeta', 'Tarjeta'),
        ('Otro', 'Otro'),
    ]
    ESTADO_OPCIONES = [
        ('Pendiente', 'Pendiente'),
        ('Pagado', 'Pagado'),
    ]

    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name="pagos")
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="pagos")
    evento = models.ForeignKey(Evento, on_delete=models.SET_NULL, null=True, blank=True, related_name="pagos", verbose_name="Cita Relacionada")
    monto = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Monto")
    metodo_pago = models.CharField(max_length=20, choices=METODO_OPCIONES, default='Efectivo', verbose_name="Método de Pago")
    estado = models.CharField(max_length=20, choices=ESTADO_OPCIONES, default='Pendiente', verbose_name="Estado")
    fecha_pago = models.DateTimeField(null=True, blank=True, verbose_name="Fecha de Pago Realizado")

    def __str__(self):
        return f"Pago {self.estado} - {self.cliente.nombre} (${self.monto})"
    
    class Meta:
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"
        ordering = ['-fecha_pago', 'estado']

class ConfiguracionHorario(models.Model):
    DIA_CHOICES = [
        (0, 'Lunes'),
        (1, 'Martes'),
        (2, 'Miércoles'),
        (3, 'Jueves'),
        (4, 'Viernes'),
        (5, 'Sábado'),
        (6, 'Domingo'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name="configuracion_horarios")
    dia_semana = models.IntegerField(choices=DIA_CHOICES, verbose_name="Día de la Semana")
    hora_inicio = models.TimeField(verbose_name="Hora de Inicio (Ej: 09:00)")
    hora_fin = models.TimeField(verbose_name="Hora de Fin (Ej: 18:00)")
    hora_inicio_descanso = models.TimeField(null=True, blank=True, verbose_name="Inicio Descanso/Colación")
    hora_fin_descanso = models.TimeField(null=True, blank=True, verbose_name="Fin Descanso/Colación")
    duracion_minutos = models.IntegerField(default=30, verbose_name="Duración por Sesión (minutos)")
    activo = models.BooleanField(default=True, verbose_name="Activo")
    
    class Meta:
        verbose_name = "Configuración de Horario"
        verbose_name_plural = "Configuraciones de Horarios"
        unique_together = ['usuario', 'dia_semana']
        ordering = ['dia_semana']

    def __str__(self):
        return f"{self.get_dia_semana_display()} ({self.hora_inicio.strftime('%H:%M')} - {self.hora_fin.strftime('%H:%M')})"
