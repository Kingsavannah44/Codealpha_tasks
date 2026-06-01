/**
 * CodeAlpha cart JS — progressive enhancement.
 * Pages work without JS; this adds async add-to-cart behaviour.
 */

function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
  return '';
}

function updateCartBadge(count) {
  document.querySelectorAll('.cart-count').forEach(el => {
    el.textContent = count;
    el.style.display = count > 0 ? '' : 'none';
  });
}

function showToast(message, type = 'success') {
  const container = document.getElementById('toast-container') || (() => {
    const el = document.createElement('div');
    el.id = 'toast-container';
    el.style.cssText = 'position:fixed;bottom:1rem;right:1rem;z-index:9999;';
    document.body.appendChild(el);
    return el;
  })();

  const toast = document.createElement('div');
  toast.className = `alert alert-${type} alert-dismissible shadow mb-2`;
  toast.style.minWidth = '220px';
  toast.innerHTML = `${message}<button type="button" class="btn-close" data-bs-dismiss="alert"></button>`;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3500);
}

// Async add-to-cart for product cards and detail page
document.addEventListener('click', async function (e) {
  const btn = e.target.closest('.add-to-cart-btn');
  if (!btn) return;

  e.preventDefault();
  const productId = btn.dataset.productId;
  const qtyInputId = btn.dataset.qtyInput;
  const quantity = qtyInputId
    ? parseInt(document.getElementById(qtyInputId)?.value || '1', 10)
    : 1;

  btn.disabled = true;
  const original = btn.innerHTML;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';

  try {
    const res = await fetch(`/cart/add/${productId}/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken'),
      },
      body: JSON.stringify({ quantity }),
    });

    const data = await res.json();
    if (res.ok) {
      updateCartBadge(data.cart_count);
      showToast(`<i class="bi bi-cart-check"></i> Added to cart!`);
    } else {
      showToast(data.error || 'Could not add to cart.', 'danger');
    }
  } catch {
    showToast('Network error. Please try again.', 'danger');
  } finally {
    btn.disabled = false;
    btn.innerHTML = original;
  }
});
