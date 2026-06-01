"""Cart context processor — injects cart into every template."""
from .cart import Cart


def cart(request):
    return {"cart": Cart(request)}
