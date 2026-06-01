"""Order creation service — validates stock, applies coupon, builds Order."""
from decimal import Decimal
from django.conf import settings
from django.db import transaction

from apps.cart.cart import Cart
from .models import Order, OrderItem, Coupon


class InsufficientStockError(Exception):
    pass


class EmptyCartError(Exception):
    pass


@transaction.atomic
def create_order(request, form_data: dict, coupon_code: str = "") -> Order:
    """
    Build an Order from the current cart.
    Raises InsufficientStockError or EmptyCartError on validation failure.
    """
    cart = Cart(request)

    if cart.is_empty():
        raise EmptyCartError("Your cart is empty.")

    # Validate stock for every item
    cart_items = list(cart)
    for item in cart_items:
        product = item["product"]
        if product.stock < item["quantity"]:
            raise InsufficientStockError(
                f"Only {product.stock} unit(s) of '{product.name}' available."
            )

    subtotal = cart.subtotal
    discount = Decimal("0.00")
    coupon_obj = None

    if coupon_code:
        try:
            coupon_obj = Coupon.objects.get(code__iexact=coupon_code)
            valid, msg = coupon_obj.is_valid(subtotal)
            if valid:
                discount = coupon_obj.apply(subtotal)
            else:
                raise ValueError(msg)
        except Coupon.DoesNotExist:
            raise ValueError("Invalid coupon code.")

    taxable = subtotal - discount
    tax = round(taxable * Decimal(str(settings.TAX_RATE)), 2)
    total = taxable + tax

    order = Order.objects.create(
        user=request.user if request.user.is_authenticated else None,
        coupon=coupon_obj,
        discount_amount=discount,
        subtotal=subtotal,
        tax_amount=tax,
        total=total,
        **{k: v for k, v in form_data.items() if k != "coupon_code"},
    )

    # Create order items and decrement stock
    for item in cart_items:
        product = item["product"]
        OrderItem.objects.create(
            order=order,
            product=product,
            product_name=product.name,
            product_sku=product.sku,
            unit_price=product.price,
            quantity=item["quantity"],
        )
        product.stock -= item["quantity"]
        product.save(update_fields=["stock"])

    if coupon_obj:
        coupon_obj.uses += 1
        coupon_obj.save(update_fields=["uses"])

    cart.clear()
    return order
