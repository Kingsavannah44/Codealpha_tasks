"""API URL patterns."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

router = DefaultRouter()
router.register("products", views.ProductViewSet, basename="product")

app_name = "api"

urlpatterns = [
    path("", include(router.urls)),
    path("categories/", views.CategoryListView.as_view(), name="categories"),
    # Cart
    path("cart/", views.CartView.as_view(), name="cart"),
    path("cart/<int:pk>/", views.CartItemView.as_view(), name="cart-item"),
    # Checkout
    path("checkout/", views.CheckoutView.as_view(), name="checkout"),
    # Orders
    path("orders/", views.OrderListView.as_view(), name="orders"),
    path("orders/<int:pk>/", views.OrderDetailView.as_view(), name="order-detail"),
    # Coupon
    path("coupons/validate/", views.CouponValidateView.as_view(), name="coupon-validate"),
    # Auth
    path("auth/register/", views.RegisterView.as_view(), name="register"),
    path("auth/token/", views.EmailTokenObtainPairView.as_view(), name="token-obtain"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/profile/", views.ProfileView.as_view(), name="profile"),
]
