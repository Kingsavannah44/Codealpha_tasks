"""Catalog views."""
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages

from .models import Category, Product, Review
from .forms import ReviewForm


def home(request):
    featured = Product.objects.filter(is_active=True, is_featured=True).prefetch_related("images")[:8]
    categories = Category.objects.filter(is_active=True, parent=None)[:6]
    return render(request, "catalog/home.html", {"featured": featured, "categories": categories})


def product_list(request):
    products = Product.objects.filter(is_active=True).select_related("category").prefetch_related("images")
    categories = Category.objects.filter(is_active=True)

    # Filters
    category_slug = request.GET.get("category")
    tag_slug = request.GET.get("tag")
    q = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "-created_at")

    if category_slug:
        products = products.filter(category__slug=category_slug)
    if tag_slug:
        products = products.filter(tags__slug=tag_slug)
    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(sku__icontains=q))

    allowed_sorts = ["price", "-price", "-created_at", "name"]
    if sort in allowed_sorts:
        products = products.order_by(sort)

    return render(request, "catalog/product_list.html", {
        "products": products,
        "categories": categories,
        "current_category": category_slug,
        "query": q,
        "sort": sort,
    })


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    images = product.images.all()
    reviews = product.reviews.filter(is_approved=True).select_related("user")
    related = Product.objects.filter(
        category=product.category, is_active=True
    ).exclude(pk=product.pk).prefetch_related("images")[:4]

    review_form = None
    user_review = None
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
        if not user_review:
            review_form = ReviewForm()

    if request.method == "POST" and request.user.is_authenticated:
        if user_review:
            messages.warning(request, "You have already reviewed this product.")
        else:
            review_form = ReviewForm(request.POST)
            if review_form.is_valid():
                r = review_form.save(commit=False)
                r.product = product
                r.user = request.user
                r.save()
                messages.success(request, "Review submitted.")
                return redirect("catalog:product_detail", slug=slug)

    return render(request, "catalog/product_detail.html", {
        "product": product,
        "images": images,
        "reviews": reviews,
        "related": related,
        "review_form": review_form,
        "user_review": user_review,
    })
