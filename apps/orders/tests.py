"""Order and coupon tests."""
from decimal import Decimal
from django.test import TestCase, Client, RequestFactory
from django.urls import reverse
from django.utils import timezone
from apps.accounts.models import User
from apps.catalog.models import Category, Product
from apps.cart.models import CartItem
from .models import Order, OrderItem, Coupon
from .services import create_order, InsufficientStockError, EmptyCartError


def make_product(name="Gadget", price="50.00", stock=10):
    cat, _ = Category.objects.get_or_create(name="Test", slug="test")
    return Product.objects.create(
        name=name, slug=name.lower().replace(" ", "-"),
        sku=f"SKU-{name[:4].upper()}", category=cat,
        description="x", price=Decimal(price), stock=stock, is_active=True,
    )


def make_coupon(code="TEST10", discount_type="percent", value="10.00", min_amount="0.00"):
    now = timezone.now()
    return Coupon.objects.create(
        code=code,
        discount_type=discount_type,
        discount_value=Decimal(value),
        min_order_amount=Decimal(min_amount),
        is_active=True,
        valid_from=now - timezone.timedelta(days=1),
        valid_to=now + timezone.timedelta(days=30),
    )


SHIPPING = {
    "email": "buyer@test.com",
    "first_name": "John",
    "last_name": "Doe",
    "address_line1": "123 Main St",
    "address_line2": "",
    "city": "Springfield",
    "state": "IL",
    "postal_code": "62701",
    "country": "US",
}


class CouponModelTest(TestCase):
    def test_percent_coupon_apply(self):
        coupon = make_coupon(value="20.00")
        discount = coupon.apply(Decimal("100.00"))
        self.assertEqual(discount, Decimal("20.00"))

    def test_fixed_coupon_apply(self):
        coupon = make_coupon(discount_type="fixed", value="15.00")
        discount = coupon.apply(Decimal("100.00"))
        self.assertEqual(discount, Decimal("15.00"))

    def test_fixed_coupon_capped_at_subtotal(self):
        coupon = make_coupon(discount_type="fixed", value="200.00")
        discount = coupon.apply(Decimal("50.00"))
        self.assertEqual(discount, Decimal("50.00"))

    def test_expired_coupon_invalid(self):
        now = timezone.now()
        coupon = Coupon.objects.create(
            code="EXPIRED", discount_type="percent", discount_value=Decimal("10"),
            is_active=True,
            valid_from=now - timezone.timedelta(days=10),
            valid_to=now - timezone.timedelta(days=1),
        )
        valid, msg = coupon.is_valid()
        self.assertFalse(valid)

    def test_min_order_not_met(self):
        coupon = make_coupon(min_amount="100.00")
        valid, msg = coupon.is_valid(Decimal("50.00"))
        self.assertFalse(valid)

    def test_max_uses_reached(self):
        coupon = make_coupon()
        coupon.max_uses = 5
        coupon.uses = 5
        coupon.save()
        valid, msg = coupon.is_valid()
        self.assertFalse(valid)


class OrderServiceTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="buyer", email="buyer@test.com", password="pass1234"
        )
        self.product = make_product()
        self.factory = RequestFactory()

    def _make_request(self, with_cart=True):
        request = self.factory.post("/")
        request.session = {}
        request.user = self.user
        if with_cart:
            CartItem.objects.create(user=self.user, product=self.product, quantity=2)
        return request

    def test_create_order_success(self):
        request = self._make_request()
        order = create_order(request, SHIPPING)
        self.assertEqual(order.status, Order.STATUS_PENDING)
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.items.first().quantity, 2)
        # Stock decremented
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

    def test_empty_cart_raises(self):
        request = self._make_request(with_cart=False)
        with self.assertRaises(EmptyCartError):
            create_order(request, SHIPPING)

    def test_insufficient_stock_raises(self):
        self.product.stock = 1
        self.product.save()
        CartItem.objects.create(user=self.user, product=self.product, quantity=5)
        request = self._make_request(with_cart=False)
        with self.assertRaises(InsufficientStockError):
            create_order(request, SHIPPING)

    def test_coupon_applied(self):
        make_coupon(code="SAVE10", value="10.00")
        request = self._make_request()
        order = create_order(request, SHIPPING, coupon_code="SAVE10")
        self.assertGreater(order.discount_amount, Decimal("0"))

    def test_invalid_coupon_raises(self):
        request = self._make_request()
        with self.assertRaises(ValueError):
            create_order(request, SHIPPING, coupon_code="BADCODE")

    def test_order_total_calculation(self):
        request = self._make_request()
        order = create_order(request, SHIPPING)
        expected_subtotal = Decimal("100.00")  # 2 × $50
        self.assertEqual(order.subtotal, expected_subtotal)
        self.assertGreater(order.total, order.subtotal)  # tax added


class CheckoutViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username="checkoutuser", email="checkout@test.com", password="pass1234"
        )
        self.product = make_product()

    def test_empty_cart_redirects(self):
        self.client.login(username="checkout@test.com", password="pass1234")
        resp = self.client.get(reverse("orders:checkout"))
        self.assertRedirects(resp, reverse("cart:detail"))

    def test_checkout_post_creates_order(self):
        self.client.login(username="checkout@test.com", password="pass1234")
        CartItem.objects.create(user=self.user, product=self.product, quantity=1)
        resp = self.client.post(reverse("orders:checkout"), {**SHIPPING, "coupon_code": ""})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Order.objects.count(), 1)
