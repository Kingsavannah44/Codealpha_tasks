"""Management command to seed sample data: 3 categories, 20 products, 2 coupons."""
import random
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.catalog.models import Category, Tag, Product
from apps.orders.models import Coupon


CATEGORIES = [
    {"name": "Electronics", "slug": "electronics", "description": "Gadgets and tech accessories."},
    {"name": "Clothing", "slug": "clothing", "description": "Fashion for everyone."},
    {"name": "Home & Garden", "slug": "home-garden", "description": "Everything for your home."},
]

TAGS = ["sale", "new", "popular", "eco-friendly", "limited"]

PRODUCTS = [
    # Electronics
    ("Wireless Noise-Cancelling Headphones", "electronics", 149.99, 199.99, 50, True),
    ("Mechanical Keyboard RGB", "electronics", 89.99, None, 30, True),
    ("USB-C Hub 7-in-1", "electronics", 39.99, 59.99, 100, False),
    ("Portable Bluetooth Speaker", "electronics", 59.99, 79.99, 75, True),
    ("Smart Watch Series 5", "electronics", 199.99, 249.99, 40, True),
    ("Webcam 1080p HD", "electronics", 49.99, None, 60, False),
    ("LED Desk Lamp", "electronics", 29.99, 39.99, 80, False),
    # Clothing
    ("Classic White T-Shirt", "clothing", 19.99, None, 200, False),
    ("Slim Fit Chinos", "clothing", 49.99, 69.99, 120, True),
    ("Hooded Sweatshirt", "clothing", 39.99, None, 90, True),
    ("Running Sneakers", "clothing", 79.99, 99.99, 55, True),
    ("Leather Belt", "clothing", 24.99, None, 150, False),
    ("Wool Beanie", "clothing", 14.99, 19.99, 200, False),
    # Home & Garden
    ("Ceramic Coffee Mug Set", "home-garden", 24.99, None, 100, False),
    ("Bamboo Cutting Board", "home-garden", 19.99, 29.99, 80, False),
    ("Scented Soy Candle", "home-garden", 12.99, None, 150, True),
    ("Indoor Plant Pot Set", "home-garden", 34.99, 44.99, 60, True),
    ("Stainless Steel Water Bottle", "home-garden", 22.99, None, 120, False),
    ("Throw Pillow Cover", "home-garden", 16.99, 22.99, 90, False),
    ("Wooden Photo Frame", "home-garden", 18.99, None, 70, False),
]

COUPONS = [
    {
        "code": "WELCOME10",
        "discount_type": "percent",
        "discount_value": Decimal("10.00"),
        "min_order_amount": Decimal("0.00"),
        "max_uses": 1000,
    },
    {
        "code": "SAVE20",
        "discount_type": "fixed",
        "discount_value": Decimal("20.00"),
        "min_order_amount": Decimal("100.00"),
        "max_uses": 500,
    },
]


class Command(BaseCommand):
    help = "Seed the database with sample categories, products, and coupons."

    def handle(self, *args, **options):
        self.stdout.write("Seeding categories...")
        cat_map = {}
        for data in CATEGORIES:
            cat, _ = Category.objects.get_or_create(slug=data["slug"], defaults=data)
            cat_map[data["slug"]] = cat

        self.stdout.write("Seeding tags...")
        tag_objs = []
        for name in TAGS:
            tag, _ = Tag.objects.get_or_create(name=name, defaults={"slug": name})
            tag_objs.append(tag)

        self.stdout.write("Seeding products...")
        for name, cat_slug, price, compare, stock, featured in PRODUCTS:
            from django.utils.text import slugify
            slug = slugify(name)
            sku = f"CA-{slug[:8].upper().replace('-', '')}-{random.randint(100,999)}"
            product, created = Product.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "sku": sku,
                    "category": cat_map[cat_slug],
                    "description": f"{name} — a high-quality product from CodeAlpha. "
                                   f"Built to last and designed for everyday use.",
                    "short_description": f"Premium {name.lower()} at a great price.",
                    "price": Decimal(str(price)),
                    "compare_price": Decimal(str(compare)) if compare else None,
                    "stock": stock,
                    "is_active": True,
                    "is_featured": featured,
                    "meta_title": f"{name} — CodeAlpha",
                    "meta_description": f"Buy {name} online at CodeAlpha. Best price guaranteed.",
                },
            )
            if created:
                product.tags.set(random.sample(tag_objs, k=random.randint(1, 3)))

        self.stdout.write("Seeding coupons...")
        now = timezone.now()
        for data in COUPONS:
            Coupon.objects.get_or_create(
                code=data["code"],
                defaults={
                    **data,
                    "is_active": True,
                    "valid_from": now,
                    "valid_to": now.replace(year=now.year + 1),
                },
            )

        self.stdout.write(self.style.SUCCESS(
            f"Done! {len(PRODUCTS)} products, {len(CATEGORIES)} categories, {len(COUPONS)} coupons seeded."
        ))
