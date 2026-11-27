from decimal import Decimal, InvalidOperation
from django import template
import functools
register = template.Library()

#recibe el username de un usuario y una lista de usuarios
@register.filter(name='findUser')
def findUser(username, list):
    result = map(lambda u: u.id, list)
    return username in result

@register.filter(name='get_first_char')
def get_first_char(value):
    if not value:  # Si value es None o vacío
        return "?"  # O cualquier otro valor por defecto
    return value[0].upper()
  
@register.filter(name='to_int')
def to_int(value):
    return int(value)


@register.filter(name='format')
def format(value, fmt):
    return fmt.format(value)
# @register.filter(name='upper')
# def upper(value):
#   return value.upper()

@register.filter(name='miles')
def miles(value):
    """Formatea con punto de miles y coma decimal: 1356000.50 -> 1.356.000,5"""
    if value in (None, ''):
        return ''
    try:
        d = Decimal(str(value))
    except InvalidOperation:
        return value
    texto = f"{d:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    if texto.endswith(',00'):
        texto = texto[:-3]
    return texto
