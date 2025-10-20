# Project Hermes - Deployment Guide

## Quick Start (Development)

### 1. Set up Environment Variables

Create `.env` file in the project root:

```bash
# Django
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=hermes_db
DB_USER=hermes_user
DB_PASSWORD=secure_password
DB_HOST=localhost
DB_PORT=5432

# Celery
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/1

# Aegis Integration
AEGIS_API_URL=http://localhost:8000
AEGIS_SERVICE_SECRET=shared-secret-with-aegis
AEGIS_JWT_AUDIENCE=gosentrix-api

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3003

# Logging
LOG_LEVEL=INFO
```

### 2. Install Dependencies

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Set up Database

```bash
# Create PostgreSQL database
createdb -U postgres hermes_db

# Or using psql:
psql -U postgres -c "CREATE DATABASE hermes_db;"
psql -U postgres -c "CREATE USER hermes_user WITH PASSWORD 'hermes_pass';"
psql -U postgres -c "GRANT ALL PRIVILEGES ON DATABASE hermes_db TO hermes_user;"
```

### 4. Run Migrations

```bash
python manage.py migrate
```

### 5. Create Superuser

```bash
python manage.py createsuperuser
```

### 6. Run Development Server

```bash
# Terminal 1: Django server
python manage.py runserver 8001

# Terminal 2: Celery worker
celery -A hermes_service worker -l info

# Terminal 3: Celery beat (scheduler)
celery -A hermes_service beat -l info
```

### 7. Access the Application

- **API Documentation**: http://localhost:8001/api/docs/
- **Admin Interface**: http://localhost:8001/admin/
- **Health Check**: http://localhost:8001/api/v1/integrations/healthz

---

## Docker Deployment

### 1. Set Environment Variables

Create `.env` file in the root directory:

```bash
# Database Passwords
AEGIS_DB_PASSWORD=secure_aegis_password
HERMES_DB_PASSWORD=secure_hermes_password

# Django Secret Keys
DJANGO_SECRET_KEY=aegis_secret_key
HERMES_SECRET_KEY=hermes_secret_key

# Service Authentication
AEGIS_SERVICE_SECRET=shared_secret_between_services

# Debug Mode
DEBUG=False
```

### 2. Build and Start Services

```bash
# Build images
docker-compose -f docker-compose.hermes.yml build

# Start all services
docker-compose -f docker-compose.hermes.yml up -d

# View logs
docker-compose -f docker-compose.hermes.yml logs -f hermes
```

### 3. Run Initial Migrations

```bash
# Aegis migrations
docker-compose -f docker-compose.hermes.yml exec aegis python manage.py migrate

# Hermes migrations
docker-compose -f docker-compose.hermes.yml exec hermes python manage.py migrate
```

### 4. Create Admin Users

```bash
# Create Aegis superuser
docker-compose -f docker-compose.hermes.yml exec aegis python manage.py createsuperuser

# Create Hermes superuser
docker-compose -f docker-compose.hermes.yml exec hermes python manage.py createsuperuser
```

### 5. Verify Services

```bash
# Check service health
curl http://localhost:8000/api/v1/health/  # Aegis
curl http://localhost:8001/api/v1/integrations/healthz  # Hermes

# Check readiness (DB + dependencies)
curl http://localhost:8001/api/v1/integrations/readyz
```

---

## Production Deployment

### Prerequisites

- PostgreSQL 15+
- Redis 7+
- Python 3.9+
- Kong Gateway (optional, for API gateway)

### 1. Security Hardening

```bash
# Generate strong secret keys
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Set secure environment variables
export SECRET_KEY="<generated-secret-key>"
export AEGIS_SERVICE_SECRET="<32-character-random-string>"
export DEBUG=False
export ALLOWED_HOSTS="hermes.yourdomain.com"
```

### 2. Database Setup (Production)

```bash
# PostgreSQL with connection pooling
# Use PgBouncer or similar for production

# Create database with proper permissions
CREATE DATABASE hermes_db OWNER hermes_user;
GRANT ALL PRIVILEGES ON DATABASE hermes_db TO hermes_user;

# Enable required extensions
\c hermes_db
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

### 3. Application Server (Gunicorn)

```bash
# Install production server
pip install gunicorn

# Run with multiple workers
gunicorn hermes_service.wsgi:application \
  --bind 0.0.0.0:8001 \
  --workers 4 \
  --timeout 120 \
  --access-logfile - \
  --error-logfile - \
  --log-level info
```

### 4. Process Management (Systemd)

Create `/etc/systemd/system/hermes.service`:

```ini
[Unit]
Description=Hermes Integration Service
After=network.target postgresql.service redis.service

[Service]
Type=notify
User=hermes
Group=hermes
WorkingDirectory=/opt/hermes
Environment="PATH=/opt/hermes/venv/bin"
ExecStart=/opt/hermes/venv/bin/gunicorn hermes_service.wsgi:application --bind 0.0.0.0:8001 --workers 4
Restart=always

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/hermes-celery.service`:

```ini
[Unit]
Description=Hermes Celery Worker
After=network.target redis.service

[Service]
Type=forking
User=hermes
Group=hermes
WorkingDirectory=/opt/hermes
Environment="PATH=/opt/hermes/venv/bin"
ExecStart=/opt/hermes/venv/bin/celery -A hermes_service worker -l info
Restart=always

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/hermes-celery-beat.service`:

```ini
[Unit]
Description=Hermes Celery Beat Scheduler
After=network.target redis.service

[Service]
Type=forking
User=hermes
Group=hermes
WorkingDirectory=/opt/hermes
Environment="PATH=/opt/hermes/venv/bin"
ExecStart=/opt/hermes/venv/bin/celery -A hermes_service beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start services:

```bash
systemctl daemon-reload
systemctl enable hermes hermes-celery hermes-celery-beat
systemctl start hermes hermes-celery hermes-celery-beat
```

### 5. Reverse Proxy (Nginx)

```nginx
upstream hermes {
    server 127.0.0.1:8001;
}

server {
    listen 80;
    server_name hermes.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name hermes.yourdomain.com;

    ssl_certificate /etc/ssl/certs/hermes.crt;
    ssl_certificate_key /etc/ssl/private/hermes.key;

    client_max_body_size 50M;

    location / {
        proxy_pass http://hermes;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
        proxy_connect_timeout 75s;
    }

    location /static/ {
        alias /opt/hermes/staticfiles/;
        expires 30d;
    }
}
```

### 6. Monitoring & Observability

```bash
# Install monitoring dependencies
pip install prometheus-client opentelemetry-instrumentation-django

# Configure Prometheus metrics endpoint
# Add to urls.py:
# path('metrics/', prometheus_metrics_view)
```

### 7. Backup Strategy

```bash
# Database backup
pg_dump -U hermes_user hermes_db > hermes_backup_$(date +%Y%m%d).sql

# Automate with cron
0 2 * * * pg_dump -U hermes_user hermes_db | gzip > /backups/hermes_$(date +\%Y\%m\%d).sql.gz
```

---

## Kong Gateway Integration

### 1. Kong Configuration

Update `Project Cassini/kong/hermes-routes.yml` with production settings.

### 2. Deploy Kong

```bash
# Start Kong with Hermes routes
docker run -d --name kong \
  --network=aegis-network \
  -v $(pwd)/Project Cassini/kong:/kong:ro \
  -e "KONG_DATABASE=off" \
  -e "KONG_DECLARATIVE_CONFIG=/kong/hermes-routes.yml" \
  -p 8002:8000 \
  -p 8443:8443 \
  kong:3.4-alpine
```

### 3. Verify Routes

```bash
# Test Hermes through Kong
curl http://localhost:8002/api/v1/integrations/healthz
```

---

## Troubleshooting

### Database Connection Issues

```bash
# Check PostgreSQL is running
systemctl status postgresql

# Test connection
psql -U hermes_user -d hermes_db -h localhost
```

### Redis Connection Issues

```bash
# Check Redis is running
redis-cli ping

# Monitor Redis
redis-cli monitor
```

### Celery Tasks Not Running

```bash
# Check Celery worker status
celery -A hermes_service inspect active

# Check Celery beat schedule
celery -A hermes_service inspect scheduled
```

### Permission Errors

```bash
# Check Aegis is accessible
curl http://localhost:8000/api/v1/auth/.well-known/jwks.json

# Verify HMAC signature
# Check AEGIS_SERVICE_SECRET matches between Hermes and Aegis
```

---

## Performance Tuning

### Database

```sql
-- Add indexes for performance
CREATE INDEX idx_connector_tenant_status ON integrations_connector(tenant_id, status);
CREATE INDEX idx_finding_connector_discovered ON integrations_finding(connector_id, discovered_at DESC);
```

### Celery

```python
# Increase worker concurrency
celery -A hermes_service worker -l info --concurrency=8

# Use prefork pool for CPU-bound tasks
celery -A hermes_service worker -l info --pool=prefork
```

### Django

```python
# Enable connection pooling in settings.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'CONN_MAX_AGE': 600,  # 10 minutes
        # ... other settings
    }
}
```

---

## Security Checklist

- [ ] `DEBUG=False` in production
- [ ] Strong `SECRET_KEY` and `AEGIS_SERVICE_SECRET`
- [ ] HTTPS/TLS enabled
- [ ] Database credentials secured
- [ ] CORS configured for specific origins only
- [ ] Rate limiting enabled (via Kong or Django middleware)
- [ ] Regular security updates applied
- [ ] Logging enabled and monitored
- [ ] Backups automated and tested
- [ ] mTLS configured between services (if using Kong)

---

## Support

For issues or questions:
- Check logs: `docker-compose -f docker-compose.hermes.yml logs -f`
- Review API docs: http://localhost:8001/api/docs/
- Contact: GoSentrix Engineering Team

