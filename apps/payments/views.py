"""Stripe Checkout integration and webhook handler."""
import json
import stripe
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.orders.models import Order
from apps.orders.emails import send_order_confirmation, send_order_status_update

stripe.api_key = settings.STRIPE_SECRET_KEY


def create_checkout_session(request, order_pk):
    """Create a Stripe Checkout session for the given order."""
    order = get_object_or_404(Order, pk=order_pk, status=Order.STATUS_PENDING)

    # Only the order owner (or guest with session) can pay
    if order.user and order.user != request.user:
        if request.session.get("last_order_id") != order_pk:
            return redirect("catalog:home")

    if not settings.STRIPE_SECRET_KEY or settings.STRIPE_SECRET_KEY.startswith("sk_test_replace"):
        # Stub: skip real Stripe in dev when keys aren't set
        order.status = Order.STATUS_PAID
        order.save(update_fields=["status"])
        send_order_confirmation(order)
        return redirect("orders:confirmation", pk=order.pk)

    line_items = [
        {
            "price_data": {
                "currency": "usd",
                "unit_amount": int(item.unit_price * 100),
                "product_data": {"name": item.product_name, "description": item.product_sku},
            },
            "quantity": item.quantity,
        }
        for item in order.items.all()
    ]

    # Add tax as a line item
    if order.tax_amount:
        line_items.append({
            "price_data": {
                "currency": "usd",
                "unit_amount": int(order.tax_amount * 100),
                "product_data": {"name": "Tax"},
            },
            "quantity": 1,
        })

    # Discount
    discounts = []
    if order.discount_amount:
        coupon = stripe.Coupon.create(
            amount_off=int(order.discount_amount * 100),
            currency="usd",
            duration="once",
            name=order.coupon.code if order.coupon else "Discount",
        )
        discounts = [{"coupon": coupon.id}]

    session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        line_items=line_items,
        discounts=discounts or None,
        mode="payment",
        customer_email=order.email,
        success_url=f"{settings.SITE_URL}/payments/success/?session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{settings.SITE_URL}/orders/confirmation/{order.pk}/",
        metadata={"order_id": str(order.pk)},
    )

    order.stripe_session_id = session.id
    order.save(update_fields=["stripe_session_id"])

    return redirect(session.url, permanent=False)


def payment_success(request):
    session_id = request.GET.get("session_id", "")
    order = None
    if session_id:
        order = Order.objects.filter(stripe_session_id=session_id).first()
    return render(request, "payments/success.html", {"order": order})


def payment_cancel(request):
    return render(request, "payments/cancel.html")


@csrf_exempt
@require_POST
def stripe_webhook(request):
    """Handle Stripe webhook events."""
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")

    if not settings.STRIPE_WEBHOOK_SECRET or settings.STRIPE_WEBHOOK_SECRET.startswith("whsec_replace"):
        return HttpResponse(status=200)

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, settings.STRIPE_WEBHOOK_SECRET)
    except (ValueError, stripe.error.SignatureVerificationError):
        return HttpResponse(status=400)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        order_id = session.get("metadata", {}).get("order_id")
        if order_id:
            try:
                order = Order.objects.get(pk=int(order_id))
                order.status = Order.STATUS_PAID
                order.stripe_payment_intent = session.get("payment_intent", "")
                order.save(update_fields=["status", "stripe_payment_intent"])
                send_order_confirmation(order)
            except Order.DoesNotExist:
                pass

    return HttpResponse(status=200)
