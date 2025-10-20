"""
Django settings for hermes_service project.
"""

from pathlib import Path
from decouple import config as env

BASE_DIR = Path(__file__).resolve().parent.parent

# Security
SECRET_KEY = env('SECRET_KEY', default='hermes-production-secret-key-50-chars-long-random-string-12345678901234567890')
DEBUG = env('DEBUG', default=True, cast=bool)  # Enabled for development
ALLOWED_HOSTS = env('ALLOWED_HOSTS', default='localhost,hermes,127.0.0.1').split(',')

# Security Headers (CRITICAL SECURITY FIXES)
SECURE_SSL_REDIRECT = env('SECURE_SSL_REDIRECT', default=False, cast=bool)
SECURE_HSTS_SECONDS = env('SECURE_HSTS_SECONDS', default=31536000, cast=int)  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'

# Session Security
SESSION_COOKIE_SECURE = env('SESSION_COOKIE_SECURE', default=False, cast=bool)
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Strict'
SESSION_COOKIE_AGE = 3600  # 1 hour

# CSRF Security
CSRF_COOKIE_SECURE = env('CSRF_COOKIE_SECURE', default=False, cast=bool)
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Strict'
CSRF_TRUSTED_ORIGINS = env('CSRF_TRUSTED_ORIGINS', default='https://gosentrix.io,https://www.gosentrix.io').split(',')

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'django_fsm',
    'drf_spectacular',
    'django_celery_beat',
    'corsheaders',
    'integrations',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'integrations.middleware.RateLimitMiddleware',
    'integrations.middleware.SecurityHeadersMiddleware',
    'integrations.middleware.InputValidationMiddleware',
]

ROOT_URLCONF = 'hermes_service.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'hermes_service.wsgi.application'

# Database
# For local development, you can use SQLite (comment out PostgreSQL config)
# For production, use PostgreSQL

# Database Configuration - Use DATABASE_URL from environment via dj-database-url
import dj_database_url

DATABASES = {
    'default': dj_database_url.config(
        default=f'sqlite:///{BASE_DIR / "db.sqlite3"}',  # Fallback for local dev
        conn_max_age=600,
        conn_health_checks=True,
    )
}

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# DRF Configuration - NO auth middleware, use DRF authentication classes
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'integrations.authentication.InternalTokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        # Use AllowAny as default, views will specify IsAuthenticated where needed
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 50,
    'MAX_PAGE_SIZE': 200,  # Allow fetching all providers in one request
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle'
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour'
    }
}

# OpenAPI / Swagger
SPECTACULAR_SETTINGS = {
    'TITLE': 'Hermes Integration API',
    'DESCRIPTION': 'Integration lifecycle management for security tools',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'TAGS': [
        {'name': 'Hermes / Integrations', 'description': 'Integration connector management'},
    ],
    'COMPONENT_SPLIT_REQUEST': True,
    'SCHEMA_PATH_PREFIX': r'/api/v1/integrations',
}

# Aegis Integration (JWKS-based authentication)
AEGIS_API_URL = env('AEGIS_API_URL', default='http://localhost:8000')
AEGIS_SERVICE_SECRET = env('AEGIS_SERVICE_SECRET', default='change-me-in-production')
AEGIS_JWT_AUDIENCE = env('AEGIS_JWT_AUDIENCE', default='gosentrix-api')

# Pioneer Integration (Data Ingestion)
PIONEER_API_URL = env('PIONEER_API_URL', default='http://localhost:8030')
HERMES_WEBHOOK_SECRET = env('HERMES_WEBHOOK_SECRET', default='hermes-webhook-secret-change-in-production')
HERMES_SERVICE_TOKEN = env('HERMES_SERVICE_TOKEN', default='hermes-service-token-change-in-production')

# Magellan Integration (Compliance Workflow)
MAGELLAN_API_URL = env('MAGELLAN_API_URL', default='http://localhost:8020')
MAGELLAN_SERVICE_TOKEN = env('MAGELLAN_SERVICE_TOKEN', default='hermes-magellan-service-token')
COMPLIANCE_WORKFLOW_ENABLED = env('COMPLIANCE_WORKFLOW_ENABLED', default=False, cast=bool)
COMPLIANCE_SCAN_TIMEOUT = env('COMPLIANCE_SCAN_TIMEOUT', default=3600, cast=int)

# Internal Context Token Signing Key (CRITICAL SECURITY FIX)
# This key must be shared with Kong Gateway and Aegis for token exchange
INTERNAL_CONTEXT_SIGNING_KEY = env(
    'INTERNAL_CONTEXT_SIGNING_KEY', 
    default='change-me'  # Use same key as Aegis for development
)

# Celery Configuration
CELERY_BROKER_URL = env('CELERY_BROKER_URL', default='redis://localhost:6379/1')
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND', default='redis://localhost:6379/1')
CELERY_TASK_ALWAYS_EAGER = False
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 30 minutes
CELERY_TASK_SOFT_TIME_LIMIT = 25 * 60  # 25 minutes

# CORS (only GoSentrix .io domains + localhost for development)
CORS_ALLOWED_ORIGINS = env(
    'CORS_ALLOWED_ORIGINS', 
    default='https://gosentrix.io,https://www.gosentrix.io,https://community.gosentrix.io,http://localhost:3000,http://127.0.0.1:3000'
).split(',')
CORS_ALLOWED_ORIGIN_REGEXES = [
    r'^https://.*\.gosentrix\.io$',  # All gosentrix.io subdomains
    r'^https://community\.gosentrix\.io$',  # Community/Freemium domain
    r'^http://localhost:\d+$',  # Localhost development
    r'^http://127\.0\.0\.1:\d+$',  # 127.0.0.1 development
]
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]

# Logging (JSON structured logs - simplified for local dev)
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': env('LOG_LEVEL', default='INFO'),
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'integrations': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}
