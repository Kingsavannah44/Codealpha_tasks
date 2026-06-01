# CodeAlpha E-Commerce Platform

Production-ready Django 4.x e-commerce application for [www.codealpha.tech](https://www.codealpha.tech).

## Tech Stack

- **Backend**: Django 4.2, Django REST Framework
- **Database**: PostgreSQL 15
- **Cache/Sessions**: Redis
- **Frontend**: Bootstrap 5, Vanilla JS
- **Payments**: Stripe Checkout
- **Reverse Proxy**: Nginx
- **Containerization**: Docker + Docker Compose

---

## Quick Start (Local Dev)

### Prerequisites
- Docker & Docker Compose
- Git

### 1. Clone and configure

```bash
git clone https://github.com/your-org/codealpha.git
cd codealpha
cp .env.example .env
# Edit .env with your values
```

### 2. Start services

```bash
docker compose up --build
```

### 3. Run migrations and seed data

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_data
docker compose exec web python manage.py createsuperuser
```

### 4. Access

- App: http://localhost
- Admin: http://localhost/admin
- API docs: http://localhost/api/schema/swagger-ui/

---

## Running Tests

```bash
docker compose exec web python manage.py test --verbosity=2
# Or with coverage:
docker compose exec web coverage run manage.py test
docker compose exec web coverage report
```

---

## Stripe Configuration

1. Create a Stripe account at https://stripe.com
2. Get your keys from the Stripe Dashboard → Developers → API keys
3. Set in `.env`:
   ```
   STRIPE_PUBLISHABLE_KEY=pk_live_...
   STRIPE_SECRET_KEY=sk_live_...
   STRIPE_WEBHOOK_SECRET=whsec_...
   ```
4. For webhooks, configure your Stripe dashboard to send `checkout.session.completed` events to:
   `https://www.codealpha.tech/payments/webhook/`

For local testing use Stripe CLI:
```bash
stripe listen --forward-to localhost/payments/webhook/
```

---

## SMTP / Email Configuration

Development uses the console backend (emails print to stdout).

For production, set in `.env`:
```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=your_sendgrid_api_key
DEFAULT_FROM_EMAIL=noreply@codealpha.tech
```

---

## Deployment on VPS / Render

### VPS (Ubuntu 22.04)

1. **Install Docker**:
   ```bash
   curl -fsSL https://get.docker.com | sh
   sudo usermod -aG docker $USER
   ```

2. **Clone repo and configure**:
   ```bash
   git clone https://github.com/your-org/codealpha.git /opt/codealpha
   cd /opt/codealpha
   cp .env.example .env
   # Fill in production values, set DJANGO_ENV=production
   ```

3. **Start**:
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
   ```

4. **HTTPS with Let's Encrypt** (Certbot):
   ```bash
   sudo apt install certbot python3-certbot-nginx
   sudo certbot --nginx -d www.codealpha.tech -d codealpha.tech
   sudo certbot renew --dry-run
   ```
   Then update `nginx/nginx.conf` to use the generated certs.

### DNS Configuration for www.codealpha.tech

In your DNS provider, add:
```
A     @     <your-server-ip>
A     www   <your-server-ip>
```

### Render.com

1. Create a new Web Service pointing to this repo
2. Set build command: `pip install -r requirements.txt`
3. Set start command: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
4. Add a PostgreSQL database add-on
5. Set all environment variables from `.env.example`

---

## API Documentation

Interactive Swagger UI: `/api/schema/swagger-ui/`
ReDoc: `/api/schema/redoc/`
OpenAPI JSON: `/api/schema/`

See `postman_collection.json` in the repo root for a ready-to-import Postman collection.

---

## Project Structure

```
codealpha/
├── config/                 # Django settings, urls, wsgi
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   ├── catalog/            # Product, Category, Tag models
│   ├── cart/               # Cart logic (session + DB)
│   ├── orders/             # Order, OrderItem, Coupon
│   ├── payments/           # Stripe integration
│   ├── accounts/           # User auth, profile
│   └── api/                # DRF viewsets and serializers
├── templates/              # HTML templates
├── static/                 # CSS, JS, images
├── nginx/                  # Nginx config
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── manage.py
```
