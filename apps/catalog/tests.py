"""Catalog model and view tests."""
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from .models import Category, Product, Tag, Review
from apps.accounts.models import User


def make_category(name="Electronics", slug="electronics"):
    return Category.objects.create(name=name, slug=slug)


def make_product(category=None, name="Test Product", price="29.99", stock=10, featured=False):
    if category is None:
        category = make_category()
    return Product.objects.create(
        name=name,
        slug=name.lower().replace(" ", "-"),
        sku=f"SKU-{name[:5].upper()}",
        category=category,
        description="A test product.",
        price=Decimal(price),
        stock=stock,
        is_active=True,
        is_featured=featured,
    )


class CategoryModelTest(TestCase):
    def test_str(self):
        cat = make_category()
        self.assertEqual(str(cat), "Electronics")

    def test_slug_auto_generated(self):
        cat = Category.objects.create(name="Home Garden")
        self.assertEqual(cat.slug, "home-garden")


class ProductModelTest(TestCase):
    def setUp(self):
        self.cat = make_category()
        self.product = make_product(self.cat, price="100.00")

    def test_str(self):
        self.assertIn("Test Product", str(self.product))

    def test_in_stock(self):
        self.assertTrue(self.product.in_stock)
        self.product.stock = 0
        self.product.save()
        self.assertFalse(self.product.in_stock)

    def test_discount_percent(self):
        self.product.compare_price = Decimal("200.00")
        self.product.save()
        self.assertEqual(self.product.discount_percent, 50)

    def test_no_discount_when_no_compare_price(self):
        self.assertEqual(self.product.discount_percent, 0)

    def test_average_rating_none_when_no_reviews(self):
        self.assertIsNone(self.product.average_rating)

    def test_slug_auto_generated(self):
        p = Product.objects.create(
            name="Auto Slug Product", sku="SKU-AUTO",
            category=self.cat, description="x", price=Decimal("10.00"), stock=5,
        )
        self.assertEqual(p.slug, "auto-slug-product")


class ProductViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.cat = make_category()
        self.product = make_product(self.cat)

    def test_home_view(self):
        resp = self.client.get(reverse("catalog:home"))
        self.assertEqual(resp.status_code, 200)

    def test_product_list_view(self):
        resp = self.client.get(reverse("catalog:product_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Test Product")

    def test_product_detail_view(self):
        resp = self.client.get(reverse("catalog:product_detail", args=[self.product.slug]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.product.name)

    def test_product_list_filter_by_category(self):
        resp = self.client.get(reverse("catalog:product_list") + "?category=electronics")
        self.assertEqual(resp.status_code, 200)

    def test_product_list_search(self):
        resp = self.client.get(reverse("catalog:product_list") + "?q=Test")
        self.assertContains(resp, "Test Product")

    def test_inactive_product_returns_404(self):
        self.product.is_active = False
        self.product.save()
        resp = self.client.get(reverse("catalog:product_detail", args=[self.product.slug]))
        self.assertEqual(resp.status_code, 404)


class ReviewTest(TestCase):
    def setUp(self):
        self.cat = make_category()
        self.product = make_product(self.cat)
        self.user = User.objects.create_user(
            username="reviewer", email="r@test.com", password="pass1234"
        )

    def test_review_submission(self):
        self.client.login(username="r@test.com", password="pass1234")
        resp = self.client.post(
            reverse("catalog:product_detail", args=[self.product.slug]),
            {"rating": 5, "title": "Great!", "body": "Loved it."},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Review.objects.count(), 1)

    def test_duplicate_review_blocked(self):
        Review.objects.create(product=self.product, user=self.user, rating=4, title="Good", body="Nice")
        self.client.login(username="r@test.com", password="pass1234")
        resp = self.client.post(
            reverse("catalog:product_detail", args=[self.product.slug]),
            {"rating": 5, "title": "Again", "body": "Trying again."},
        )
        self.assertEqual(Review.objects.count(), 1)
