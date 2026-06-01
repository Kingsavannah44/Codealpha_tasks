"""Order email notifications."""
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string


def send_order_confirmation(order):
    subject = f"Order Confirmation #{order.pk} — CodeAlpha"
    html = render_to_string("emails/order_confirmation.html", {"order": order, "site_url": settings.SITE_URL})
    text = render_to_string("emails/order_confirmation.txt", {"order": order, "site_url": settings.SITE_URL})
    send_mail(subject, text, settings.DEFAULT_FROM_EMAIL, [order.email], html_message=html, fail_silently=True)


def send_order_status_update(order):
    subject = f"Your Order #{order.pk} is now {order.get_status_display()} — CodeAlpha"
    html = render_to_string("emails/order_status.html", {"order": order, "site_url": settings.SITE_URL})
    text = render_to_string("emails/order_status.txt", {"order": order, "site_url": settings.SITE_URL})
    send_mail(subject, text, settings.DEFAULT_FROM_EMAIL, [order.email], html_message=html, fail_silently=True)
