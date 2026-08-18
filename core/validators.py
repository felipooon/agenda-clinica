import re
from django.core.exceptions import ValidationError

def validar_rut(value):
    """
    Valida un RUT Chileno usando el algoritmo de Módulo 11.
    Acepta formatos como 12345678-9, 12.345.678-9, o sin guion 123456789.
    """
    if not value:
        return

    # Limpiar el input
    rut_limpio = value.replace(".", "").replace("-", "").upper()

    # Verificar formato básico (7 u 8 dígitos + dígito verificador que puede ser número o 'K')
    if not re.match(r'^\d{7,8}[0-9K]$', rut_limpio):
        raise ValidationError("El formato del RUT no es válido. Ej: 12345678-9")

    cuerpo = rut_limpio[:-1]
    dv_ingresado = rut_limpio[-1]

    # Calcular Módulo 11
    suma = 0
    multiplo = 2
    for c in reversed(cuerpo):
        suma += int(c) * multiplo
        multiplo = multiplo + 1 if multiplo < 7 else 2

    dv_esperado = 11 - (suma % 11)
    if dv_esperado == 11:
        dv_esperado = '0'
    elif dv_esperado == 10:
        dv_esperado = 'K'
    else:
        dv_esperado = str(dv_esperado)

    if dv_ingresado != dv_esperado:
        raise ValidationError("El RUT ingresado no es válido (Dígito verificador incorrecto).")
