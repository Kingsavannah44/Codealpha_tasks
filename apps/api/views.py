"""DRF API views."""
from decimal import Decimal
from django.contrib.auth import get_user_model
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.catalog.models import Category, Product, Review
from apps.cart.models import CartItem
from apps.orders.models import Order, Coupon
from apps.orders.services import create_order, InsufficientStockError, EmptyCartError
from .serializers import (
    CategorySerializer, ProductListSerializer, ProductDetailSerializer,
    ReviewSerializer, CartItemSerializer, OrderSerializer,
    RegisterSerializer, UserProfileSerializer, CouponValidateSerializer,
)

User = get_user_model()


# ── Catalog ──────────────────────────────────────────────────────────────────

class CategoryListView(generics.ListAPIView):
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = Product.objects.filter(is_active=True).select_related("category").prefetch_related("images", "tags")
        category = self.request.query_params.get("category")
        tag = self.request.query_params.get("tag")
        q = self.request.query_params.get("q", "").strip()
        sort = self.request.query_params.get("sort", "-created_at")
        if category:
            qs = qs.filter(category__slug=category)
        if tag:
            qs = qs.filter(tags__slug=tag)
        if q:
            from django.db.models import Q
            qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
        allowed = ["price", "-price", "-created_at", "name"]
        if sort in allowed:
            qs = qs.order_by(sort)
        return qs

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProductDetailSerializer
        return ProductListSerializer

    @action(detail=True, methods=["get", "post"], permission_classes=[IsAuthenticated])
    def reviews(self, request, pk=None):
        product = self.get_object()
        if request.method == "GET":
            reviews = product.reviews.filter(is_approved=True)
            return Response(ReviewSerializer(reviews, many=True).data)
        # POST
        if product.reviews.filter(user=request.user).exists():
            return Response({"detail": "Already reviewed."}, status=status.HTTP_400_BAD_REQUEST)
        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(product=product, user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


# ── Cart ─────────────────────────────────────────────────────────────────────

class CartView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        items = CartItem.objects.filter(user=request.user).select_related("product")
        serializer = CartItemSerializer(items, many=True)
        subtotal = sum(i.subtotal for i in items)
        return Response({"items": serializer.data, "subtotal": subtotal, "count": items.count()})

    def post(self, request):
        """Add or update item."""
        serializer = CartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = serializer.validated_data["product"]
        quantity = serializer.validated_data.get("quantity", 1)
        if quantity > product.stock:
            return Response({"detail": f"Only {product.stock} in stock."}, status=status.HTTP_400_BAD_REQUEST)
        item, created = CartItem.objects.get_or_create(user=request.user, product=product)
        item.quantity = quantity if created else item.quantity + quantity
        item.quantity = min(item.quantity, product.stock)
        item.save()
        return Response(CartItemSerializer(item).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    def delete(self, request):
        CartItem.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CartItemView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_item(self, request, pk):
        return CartItem.objects.filter(user=request.user, pk=pk).select_related("product").first()

    def patch(self, request, pk):
        item = self._get_item(request, pk)
        if not item:
            return Response(status=status.HTTP_404_NOT_FOUND)
        qty = request.data.get("quantity")
        if qty is None or int(qty) < 1:
            return Response({"detail": "Invalid quantity."}, status=status.HTTP_400_BAD_REQUEST)
        item.quantity = min(int(qty), item.product.stock)
        item.save()
        return Response(CartItemSerializer(item).data)

    def delete(self, request, pk):
        item = self._get_item(request, pk)
        if item:
            item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ── Checkout ──────────────────────────────────────────────────────────────────

class CheckoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from apps.orders.forms import CheckoutForm
        data = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        coupon_code = data.pop("coupon_code", "") or ""
        if isinstance(coupon_code, list):
            coupon_code = coupon_code[0] if coupon_code else ""
        form = CheckoutForm(data, user=request.user)
        if not form.is_valid():
            return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)
        try:
            order = create_order(request, form.cleaned_data, coupon_code=coupon_code)
            return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
        except (EmptyCartError, InsufficientStockError, ValueError) as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ── Orders ────────────────────────────────────────────────────────────────────

class OrderListView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related("items")


class OrderDetailView(generics.RetrieveAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related("items")


# ── Coupon ────────────────────────────────────────────────────────────────────

class CouponValidateView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CouponValidateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data["code"]
        subtotal = serializer.validated_data["subtotal"]
        try:
            coupon = Coupon.objects.get(code__iexact=code)
            valid, msg = coupon.is_valid(subtotal)
            if valid:
                discount = coupon.apply(subtotal)
                return Response({"valid": True, "discount": discount, "message": msg})
            return Response({"valid": False, "message": msg}, status=status.HTTP_400_BAD_REQUEST)
        except Coupon.DoesNotExist:
            return Response({"valid": False, "message": "Invalid coupon."}, status=status.HTTP_404_NOT_FOUND)


# ── Auth ──────────────────────────────────────────────────────────────────────

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = "email"


class EmailTokenObtainPairView(TokenObtainPairView):
    """JWT token view that accepts email instead of username."""
    serializer_class = EmailTokenObtainPairSerializer


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user
