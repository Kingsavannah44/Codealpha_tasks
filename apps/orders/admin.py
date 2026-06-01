"""Orders admin with inline items and status workflow."""
from django.contrib import admin
from django.utils.html import format_html
from .models import Order, OrderItem, Coupon


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product_name", "product_sku", "unit_price", "quantity", "subtotal")
    fields = ("product_name", "product_sku", "unit_price", "quantity", "subtotal")

    def subtotal(self, obj):
        return f"${obj.subtotal:.2f}"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "status_badge", "total", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("email", "first_name", "last_name", "stripe_session_id")
    readonly_fields = ("subtotal", "tax_amount", "discount_amount", "total", "stripe_session_id", "stripe_payment_intent", "created_at", "updated_at")
    inlines = [OrderItemInline]
    actions = ["mark_shipped", "mark_completed", "mark_cancelled"]

    fieldsets = (
        ("Customer", {"fields": ("user", "email", "first_name", "last_name")}),
        ("Shipping Address", {"fields": ("address_line1", "address_line2", "city", "state", "postal_code", "country")}),
        ("Order", {"fields": ("status", "coupon", "discount_amount", "subtotal", "tax_amount", "total")}),
        ("Payment", {"fields": ("stripe_session_id", "stripe_payment_intent")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )

    def status_badge(self, obj):
        colors = {
            "pending": "orange", "paid": "blue", "shipped": "purple",
            "completed": "green", "cancelled": "red",
        }
        color = colors.get(obj.status, "gray")
        return format_html('<span style="color:{};font-weight:bold">{}</span>', color, obj.get_status_display())
    status_badge.short_description = "Status"

    @admin.action(description="Mark selected orders as Shipped")
    def mark_shipped(self, request, queryset):
        updated = queryset.filter(status=Order.STATUS_PAID).update(status=Order.STATUS_SHIPPED)
        self.message_user(request, f"{updated} order(s) marked as shipped.")

    @admin.action(description="Mark selected orders as Completed")
    def mark_completed(self, request, queryset):
        updated = queryset.filter(status=Order.STATUS_SHIPPED).update(status=Order.STATUS_COMPLETED)
        self.message_user(request, f"{updated} order(s) marked as completed.")

    @admin.action(description="Mark selected orders as Cancelled")
    def mark_cancelled(self, request, queryset):
        updated = queryset.exclude(status__in=[Order.STATUS_COMPLETED, Order.STATUS_CANCELLED]).update(status=Order.STATUS_CANCELLED)
        self.message_user(request, f"{updated} order(s) cancelled.")


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_type", "discount_value", "uses", "max_uses", "is_active", "valid_from", "valid_to")
    list_filter = ("is_active", "discount_type")
    search_fields = ("code",)
    list_editable = ("is_active",)
