"""Cart views."""
import json
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt

from apps.catalog.models import Product
from .cart import Cart


def cart_detail(request):
    cart = Cart(request)
    return render(request, "cart/cart.html", {"cart": cart})


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    try:
        data = json.loads(request.body)
        quantity = int(data.get("quantity", 1))
        override = bool(data.get("override", False))
    except (json.JSONDecodeError, ValueError):
        quantity = 1
        override = False

    if quantity < 1 or quantity > product.stock:
        return JsonResponse({"error": "Invalid quantity"}, status=400)

    cart.add(product, quantity=quantity, override=override)
    return JsonResponse({"cart_count": len(cart), "message": "Added to cart"})


@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, pk=product_id)
    cart.remove(product)
    return JsonResponse({"cart_count": len(cart), "message": "Removed from cart"})


@require_POST
def cart_update(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    try:
        data = json.loads(request.body)
        quantity = int(data.get("quantity", 1))
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({"error": "Invalid data"}, status=400)

    if quantity < 1:
        cart.remove(product)
    else:
        cart.add(product, quantity=quantity, override=True)
    return JsonResponse({"cart_count": len(cart), "message": "Cart updated"})


@require_POST
def cart_clear(request):
    cart = Cart(request)
    cart.clear()
    return redirect("cart:detail")
