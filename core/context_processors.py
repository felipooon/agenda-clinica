from django.utils import timezone
from .models import Cliente

def notificaciones_globales(request):
    hoy = timezone.now().date()
    cumpleaneros_hoy = Cliente.objects.filter(
        fecha_nacimiento__month=hoy.month, 
        fecha_nacimiento__day=hoy.day
    ).exists()
    
    return {
        'cumpleaneros_hoy': cumpleaneros_hoy
    }
