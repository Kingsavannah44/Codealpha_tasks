"""Account views."""
from django.contrib import messages
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView, PasswordResetView
from django.shortcuts import render, redirect
from django_ratelimit.decorators import ratelimit

from .forms import RegisterForm, LoginForm, ProfileForm


@ratelimit(key="ip", rate="10/m", method="POST", block=True)
def register(request):
    if request.user.is_authenticated:
        return redirect("/")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome! Your account has been created.")
            return redirect("/")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form})


class CustomLoginView(LoginView):
    form_class = LoginForm
    template_name = "accounts/login.html"

    @ratelimit(key="ip", rate="20/m", method="POST", block=True)
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


@login_required
def profile(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "accounts/profile.html", {"form": form})


@login_required
def order_history(request):
    orders = request.user.orders.select_related().prefetch_related("items__product").order_by("-created_at")
    return render(request, "accounts/order_history.html", {"orders": orders})
