from datetime import datetime, timedelta, date, time
from .models import ConfiguracionHorario, Evento

def get_bloques_disponibles(usuario, fecha: date):
    """
    Dada una fecha y un usuario (doctor), devuelve una lista de strings con las
    horas disponibles (ej. ['09:00', '09:30']) restando los eventos ya agendados.
    """
    dia_semana = fecha.weekday() # 0 = Lunes, 6 = Domingo
    
    # 1. Obtener la configuración del horario para ese día
    configuraciones = ConfiguracionHorario.objects.filter(
        usuario=usuario,
        dia_semana=dia_semana,
        activo=True
    ).order_by('hora_inicio')
    
    if not configuraciones.exists():
        return []
        
    bloques_libres = []
    
    # 2. Obtener eventos (citas) agendados para ese día
    eventos = Evento.objects.filter(
        usuario=usuario,
        inicio__date=fecha
    ).exclude(estado__in=['Rechazada', 'No Asistio'])
    
    # Extraer los intervalos de tiempo ocupados
    intervalos_ocupados = []
    for evento in eventos:
        intervalos_ocupados.append((evento.inicio.time(), evento.termino.time()))
        
    def esta_ocupado(b_inicio: time, b_fin: time) -> bool:
        """Verifica si un bloque [b_inicio, b_fin] se solapa con algún evento."""
        for occ_ini, occ_fin in intervalos_ocupados:
            # Si el bloque empieza antes de que el evento termine
            # Y el bloque termina después de que el evento empieza, hay solapamiento
            if b_inicio < occ_fin and b_fin > occ_ini:
                return True
        return False
    
    # 3. Generar bloques según la configuración
    for config in configuraciones:
        duracion = timedelta(minutes=config.duracion_minutos)
        
        # Convertir hora_inicio a un datetime hoy para facilitar la suma de timedelta
        dt_actual = datetime.combine(fecha, config.hora_inicio)
        dt_fin_config = datetime.combine(fecha, config.hora_fin)
        
        while dt_actual + duracion <= dt_fin_config:
            b_inicio = dt_actual.time()
            b_fin = (dt_actual + duracion).time()
            
            # Si es el día de hoy, no mostrar horas en el pasado
            if fecha == date.today() and b_inicio <= datetime.now().time():
                pass
            # Si el bloque choca con el descanso
            elif config.hora_inicio_descanso and config.hora_fin_descanso and (
                (b_inicio >= config.hora_inicio_descanso and b_inicio < config.hora_fin_descanso) or
                (b_fin > config.hora_inicio_descanso and b_fin <= config.hora_fin_descanso) or
                (b_inicio <= config.hora_inicio_descanso and b_fin >= config.hora_fin_descanso)
            ):
                pass
            elif not esta_ocupado(b_inicio, b_fin):
                bloques_libres.append(b_inicio.strftime('%H:%M'))
                
            dt_actual += duracion
            
    return bloques_libres
