from django.core.management.base import BaseCommand
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from datetime import timedelta
from core.models import Evento

class Command(BaseCommand):
    help = 'Envía recordatorios de citas por correo a los clientes para las citas del día siguiente.'

    def handle(self, *args, **kwargs):
        mañana = timezone.now().date() + timedelta(days=1)
        
        # Filtrar citas que:
        # 1. Sean para mañana
        # 2. Estén agendadas
        # 3. No se les haya enviado recordatorio aún
        eventos = Evento.objects.filter(
            inicio__date=mañana,
            estado='Agendada',
            recordatorio_enviado=False
        )

        enviados = 0

        for evento in eventos:
            cliente = evento.cliente
            doctor = evento.usuario
            
            # Formatear la hora
            hora = evento.inicio.strftime('%H:%M')
            fecha_str = evento.inicio.strftime('%d/%m/%Y')
            
            asunto = f"Recordatorio de Cita Médica - {fecha_str}"
            
            # Nombre del profesional a mostrar
            nombre_profesional = f"{doctor.first_name} {doctor.last_name}" if doctor.first_name else doctor.username
            especialidad = doctor.perfil.especialidad if hasattr(doctor, 'perfil') and doctor.perfil.especialidad else "Centro"
            
            mensaje = f"""Hola {cliente.nombre},

Te escribimos para recordarte que tienes una cita programada para el día de mañana.

Detalles de tu cita:
- Fecha: {fecha_str}
- Hora: {hora}
- Profesional: {nombre_profesional} ({especialidad})
- Servicio: {evento.servicio.nombre if evento.servicio else 'Consulta General'}

Por favor, trata de llegar con 10 minutos de anticipación.
Si no puedes asistir, te pedimos que te comuniques a la brevedad para reagendar tu hora.

¡Te esperamos!

Saludos,
El equipo de {nombre_profesional}
"""

            # Enviar el correo
            try:
                send_mail(
                    subject=asunto,
                    message=mensaje,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[cliente.correo],
                    fail_silently=False,
                )
                
                # Marcar como enviado
                evento.recordatorio_enviado = True
                evento.save()
                enviados += 1
                
                self.stdout.write(self.style.SUCCESS(f'Recordatorio enviado a {cliente.nombre} ({cliente.correo})'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Error al enviar a {cliente.nombre}: {str(e)}'))

        self.stdout.write(self.style.SUCCESS(f'\nProceso finalizado. {enviados} recordatorios enviados en total.'))
