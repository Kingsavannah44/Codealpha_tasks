"""Cart logic: works for guests (session) and authenticated users (DB)."""
from decimal import Decimal
from django.conf import settings
from apps.catalog.models import Product
from .models import CartItem

CART_SESSION_KEY = "cart"


class Cart:
    """
    Unified cart that uses session for guests and DB for authenticated users.
    On login, session cart is merged into DB cart.
    """

    def __init__(self, request):
        self.request = request
        self.session = request.session
        self.user = request.user if request.user.is_authenticated else None

        if self.user:
            # Load from DB
            self._items = {
                str(item.product_id): {"quantity": item.quantity, "price": str(item.product.price)}
                for item in CartItem.objects.filter(user=self.user).select_related("product")
            }
        else:
            # Load from session
            self._items = self.session.get(CART_SESSION_KEY, {})

    # ------------------------------------------------------------------ #
    # Mutation helpers
    # ------------------------------------------------------------------ #

    def add(self, product, quantity=1, override=False):
        key = str(product.id)
        if self.user:
            item, _ = CartItem.objects.get_or_create(user=self.user, product=product)
            if override:
                item.quantity = quantity
            else:
                item.quantity += quantity
            item.quantity = max(1, min(item.quantity, product.stock))
            item.save()
        else:
            if key not in self._items:
                self._items[key] = {"quantity": 0, "price": str(product.price)}
            if override:
                self._items[key]["quantity"] = quantity
            else:
                self._items[key]["quantity"] += quantity
            self._items[key]["quantity"] = max(1, min(self._items[key]["quantity"], product.stock))
            self._save_session()

    def remove(self, product):
        key = str(product.id)
        if self.user:
            CartItem.objects.filter(user=self.user, product=product).delete()
        else:
            if key in self._items:
                del self._items[key]
                self._save_session()

    def clear(self):
        if self.user:
            CartItem.objects.filter(user=self.user).delete()
        else:
            self.session[CART_SESSION_KEY] = {}
            self.session.modified = True
        self._items = {}

    # ------------------------------------------------------------------ #
    # Merge session cart into DB on login
    # ------------------------------------------------------------------ #

    @classmethod
    def merge_session_to_db(cls, request, user):
        session_cart = request.session.get(CART_SESSION_KEY, {})
        for product_id, data in session_cart.items():
            try:
                product = Product.objects.get(pk=int(product_id), is_active=True)
                item, created = CartItem.objects.get_or_create(user=user, product=product)
                if created:
                    item.quantity = data["quantity"]
                else:
                    item.quantity += data["quantity"]
                item.quantity = max(1, min(item.quantity, product.stock))
                item.save()
            except (Product.DoesNotExist, ValueError, KeyError):
                pass
        # Clear session cart after merge
        request.session[CART_SESSION_KEY] = {}
        request.session.modified = True

    # ------------------------------------------------------------------ #
    # Read helpers
    # ------------------------------------------------------------------ #

    def _save_session(self):
        self.session[CART_SESSION_KEY] = self._items
        self.session.modified = True

    def __iter__(self):
        """Yield enriched cart item dicts."""
        if self.user:
            db_items = CartItem.objects.filter(user=self.user).select_related("product").prefetch_related("product__images")
            for item in db_items:
                yield {
                    "product": item.product,
                    "quantity": item.quantity,
                    "price": item.product.price,
                    "subtotal": item.subtotal,
                }
        else:
            product_ids = [int(k) for k in self._items.keys()]
            products = {str(p.id): p for p in Product.objects.filter(pk__in=product_ids).prefetch_related("images")}
            for pid, data in self._items.items():
                product = products.get(pid)
                if product:
                    qty = data["quantity"]
                    yield {
                        "product": product,
                        "quantity": qty,
                        "price": product.price,
                        "subtotal": product.price * qty,
                    }

    def __len__(self):
        if self.user:
            from django.db.models import Sum
            return CartItem.objects.filter(user=self.user).aggregate(
                total=Sum("quantity")
            )["total"] or 0
        return sum(item["quantity"] for item in self._items.values())

    @property
    def subtotal(self):
        return sum(item["subtotal"] for item in self)

    @property
    def tax(self):
        return round(self.subtotal * Decimal(str(settings.TAX_RATE)), 2)

    @property
    def total(self):
        return self.subtotal + self.tax

    def is_empty(self):
        return len(self) == 0
