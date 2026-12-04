from django import template

register = template.Library()


@register.filter
def valor(obj, campo):
    """Devuelve el valor de un campo, usando el texto legible en choices y Si/No en booleanos."""
    display = getattr(obj, f'get_{campo}_display', None)
    v = display() if display else getattr(obj, campo, '')
    if v is True:
        return 'Sí'
    if v is False:
        return 'No'
    return '' if v is None else v
