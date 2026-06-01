"""Order URL patterns."""
from django.urls import path
from . import views

app_name = "orders"

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("confirmation/<int:pk>/", views.order_confirmation, name="confirmation"),
    path("<int:pk>/", views.order_detail, name="detail"),
]
