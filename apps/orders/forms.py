"""Checkout and coupon forms."""
from django import forms
from .models import Order


class CheckoutForm(forms.ModelForm):
    coupon_code = forms.CharField(max_length=50, required=False, label="Coupon Code")

    class Meta:
        model = Order
        fields = (
            "email", "first_name", "last_name",
            "address_line1", "address_line2",
            "city", "state", "postal_code", "country",
        )
        widgets = {
            "address_line2": forms.TextInput(attrs={"placeholder": "Apartment, suite, etc. (optional)"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and user.is_authenticated:
            self.fields["email"].initial = user.email
            self.fields["first_name"].initial = user.first_name
            self.fields["last_name"].initial = user.last_name
            self.fields["address_line1"].initial = user.address_line1
            self.fields["city"].initial = user.city
            self.fields["state"].initial = user.state
            self.fields["postal_code"].initial = user.postal_code
            self.fields["country"].initial = user.country or "US"
