"""Order views: checkout, confirmation, detail."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from apps.cart.cart import Cart
from .forms import CheckoutForm
from .models import Order
from .services import create_order, InsufficientStockError, EmptyCartError


def checkout(request):
    cart = Cart(request)
    if cart.is_empty():
        messages.warning(request, "Your cart is empty.")
        return redirect("cart:detail")

    form = CheckoutForm(user=request.user)

    if request.method == "POST":
        form = CheckoutForm(request.POST, user=request.user)
        if form.is_valid():
            coupon_code = form.cleaned_data.pop("coupon_code", "")
            try:
                order = create_order(request, form.cleaned_data, coupon_code=coupon_code)
                # Store order id in session for guest confirmation
                request.session["last_order_id"] = order.pk
                return redirect("orders:confirmation", pk=order.pk)
            except EmptyCartError as e:
                messages.error(request, str(e))
            except InsufficientStockError as e:
                messages.error(request, str(e))
            except ValueError as e:
                form.add_error("coupon_code", str(e))

    return render(request, "orders/checkout.html", {"cart": cart, "form": form})


def order_confirmation(request, pk):
    # Allow owner or guest who just placed the order
    order = get_object_or_404(Order, pk=pk)
    if order.user and order.user != request.user:
        if request.session.get("last_order_id") != pk:
            return redirect("catalog:home")
    return render(request, "orders/confirmation.html", {"order": order})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    return render(request, "orders/order_detail.html", {"order": order})
