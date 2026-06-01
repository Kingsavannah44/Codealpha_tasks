"""API endpoint tests."""
import json
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from apps.accounts.models import User
from apps.catalog.models import Category, Product
from apps.cart.models import CartItem
from apps.orders.models import Coupon
from django.utils import timezone


def make_product(name="API Widget", price="30.00", stock=20):
    cat, _ = Category.objects.get_or_create(name="API Cat", slug="api-cat")
    return Product.objects.create(
        name=name, slug=name.lower().replace(" ", "-"),
        sku=f"API-{name[:4].upper()}", category=cat,
        description="API test product", price=Decimal(price),
        stock=stock, is_active=True,
    )


class ProductAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.product = make_product()

    def test_list_products(self):
        resp = self.client.get("/api/products/")
        self.assertEqual(resp.status_code, 200)
        self.assertGreaterEqual(resp.data["count"], 1)

    def test_retrieve_product(self):
        resp = self.client.get(f"/api/products/{self.product.pk}/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["name"], self.product.name)

    def test_filter_by_category(self):
        resp = self.client.get("/api/products/?category=api-cat")
        self.assertEqual(resp.status_code, 200)

    def test_search_products(self):
        resp = self.client.get("/api/products/?q=API+Widget")
        self.assertEqual(resp.status_code, 200)
        self.assertGreaterEqual(resp.data["count"], 1)


class AuthAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register(self):
        resp = self.client.post("/api/auth/register/", {
            "email": "new@test.com",
            "username": "newuser",
            "first_name": "New",
            "last_name": "User",
            "password": "securepass123",
            "password2": "securepass123",
        })
        self.assertEqual(resp.status_code, 201)

    def test_register_password_mismatch(self):
        resp = self.client.post("/api/auth/register/", {
            "email": "x@test.com", "username": "xuser",
            "first_name": "X", "last_name": "Y",
            "password": "pass1", "password2": "pass2",
        })
        self.assertEqual(resp.status_code, 400)

    def test_token_obtain(self):
        User.objects.create_user(username="tokenuser", email="token@test.com", password="pass1234")
        resp = self.client.post("/api/auth/token/", {"email": "token@test.com", "password": "pass1234"})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("access", resp.data)

    def test_profile_requires_auth(self):
        resp = self.client.get("/api/auth/profile/")
        self.assertEqual(resp.status_code, 401)

    def test_profile_authenticated(self):
        user = User.objects.create_user(username="profuser", email="prof@test.com", password="pass1234")
        self.client.force_authenticate(user=user)
        resp = self.client.get("/api/auth/profile/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["email"], "prof@test.com")


class CartAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="cartapi", email="cartapi@test.com", password="pass1234")
        self.product = make_product()
        self.client.force_authenticate(user=self.user)

    def test_get_empty_cart(self):
        resp = self.client.get("/api/cart/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["count"], 0)

    def test_add_to_cart(self):
        resp = self.client.post("/api/cart/", {"product_id": self.product.pk, "quantity": 2})
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(CartItem.objects.filter(user=self.user).count(), 1)

    def test_add_exceeds_stock(self):
        resp = self.client.post("/api/cart/", {"product_id": self.product.pk, "quantity": 9999})
        self.assertEqual(resp.status_code, 400)

    def test_clear_cart(self):
        CartItem.objects.create(user=self.user, product=self.product, quantity=1)
        resp = self.client.delete("/api/cart/")
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(CartItem.objects.filter(user=self.user).exists())


class CouponAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        now = timezone.now()
        self.coupon = Coupon.objects.create(
            code="API10", discount_type="percent", discount_value=Decimal("10"),
            is_active=True,
            valid_from=now - timezone.timedelta(days=1),
            valid_to=now + timezone.timedelta(days=30),
        )

    def test_valid_coupon(self):
        resp = self.client.post("/api/coupons/validate/", {"code": "API10", "subtotal": "100.00"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.data["valid"])

    def test_invalid_coupon(self):
        resp = self.client.post("/api/coupons/validate/", {"code": "NOPE", "subtotal": "100.00"})
        self.assertEqual(resp.status_code, 404)
