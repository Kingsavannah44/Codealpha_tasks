"""Custom template tags and filters."""
from django import template

register = template.Library()


@register.filter
def getitem(obj, key):
    """Allow dict/form field access by key in templates."""
    try:
        return obj[key]
    except (KeyError, TypeError):
        return ""


@register.filter
def split(value, delimiter=","):
    return value.split(delimiter)
