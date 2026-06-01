"""Cart logic tests."""
import json
from decimal import Decimal
from django.test import TestCase, Client, RequestFactory
from django.urls import reverse
from apps.accounts.models import User
from apps.catalog.models import Category, Product
from .cart import Cart
from .models import CartItem


def make_product(name="Widget", price="25.00", stock=10):
    cat, _ = Category.objects.get_or_create(name="Test", slug="test")
    return Product.objects.create(
        name=name, slug=name.lower().replace(" ", "-"),
        sku=f"SKU-{name[:4].upper()}", category=cat,
        description="x", price=Decimal(price), stock=stock, is_active=True,
    )


class SessionCartTest(TestCase):
    """Cart behaviour for anonymous (session) users."""

    def setUp(self):
        self.factory = RequestFactory()
        self.product = make_product()

    def _make_request(self):
        request = self.factory.get("/")
        request.session = self.client.session
        request.user = type("AnonymousUser", (), {"is_authenticated": False})()
        return request

    def test_add_to_cart(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.product, quantity=2)
        self.assertEqual(len(cart), 2)

    def test_remove_from_cart(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.product, quantity=3)
        cart.remove(self.product)
        self.assertEqual(len(cart), 0)

    def test_override_quantity(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.product, quantity=2)
        cart.add(self.product, quantity=5, override=True)
        self.assertEqual(len(cart), 5)

    def test_stock_cap(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.product, quantity=999)
        self.assertEqual(len(cart), self.product.stock)

    def test_subtotal(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.product, quantity=2)
        self.assertEqual(cart.subtotal, Decimal("50.00"))

    def test_clear(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.product, quantity=2)
        cart.clear()
        self.assertTrue(cart.is_empty())


class DBCartTest(TestCase):
    """Cart behaviour for authenticated users (DB-backed)."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="cartuser", email="cart@test.com", password="pass1234"
        )
        self.product = make_product()
        self.client.login(username="cart@test.com", password="pass1234")

    def test_add_via_api(self):
        resp = self.client.post(
            reverse("cart:add", args=[self.product.id]),
            data=json.dumps({"quantity": 2}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(CartItem.objects.filter(user=self.user).count(), 1)

    def test_update_via_api(self):
        CartItem.objects.create(user=self.user, product=self.product, quantity=1)
        resp = self.client.post(
            reverse("cart:update", args=[self.product.id]),
            data=json.dumps({"quantity": 4}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(CartItem.objects.get(user=self.user, product=self.product).quantity, 4)

    def test_remove_via_api(self):
        CartItem.objects.create(user=self.user, product=self.product, quantity=1)
        resp = self.client.post(
            reverse("cart:remove", args=[self.product.id]),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(CartItem.objects.filter(user=self.user).exists())

    def test_cart_detail_view(self):
        resp = self.client.get(reverse("cart:detail"))
        self.assertEqual(resp.status_code, 200)

    def test_invalid_quantity_rejected(self):
        resp = self.client.post(
            reverse("cart:add", args=[self.product.id]),
            data=json.dumps({"quantity": 0}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)
