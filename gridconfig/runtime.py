import os
from pathlib import Path
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
PRODUCTION = os.getenv('GRIDLINE_PRODUCTION') == '1' or os.getenv('VERCEL') == '1'
DEBUG = False
if PRODUCTION:
    SECRET_KEY = os.environ['SECRET_KEY']
    ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', 'gridline-team-workspace.vercel.app').split(',') + [h for h in [os.getenv('VERCEL_URL')] if h]
else:
    key = BASE_DIR / '.local-key'
    if not key.exists():
        try:
            with key.open('x') as target:
                target.write(get_random_secret_key())
        except FileExistsError:
            pass
    SECRET_KEY = key.read_text()
    ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']
INSTALLED_APPS = ['django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','teamwork']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware','whitenoise.middleware.WhiteNoiseMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'gridconfig.urls'
TEMPLATES = [{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[BASE_DIR/'templates'],'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.template.context_processors.csrf']}}]
DATABASES = {'default':{'ENGINE':'django.db.backends.sqlite3','NAME':os.getenv('GRIDLINE_DB',str(BASE_DIR/'gridline.sqlite3')),'OPTIONS':{'transaction_mode':'IMMEDIATE','timeout':10}}}
WHITENOISE_ROOT = BASE_DIR/'public'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
USE_TZ = True
TIME_ZONE = 'Asia/Kolkata'
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT = PRODUCTION
SECURE_HSTS_SECONDS = 86400 if PRODUCTION else 0
SESSION_COOKIE_AGE = 604800
AUTH_PASSWORD_VALIDATORS = [{'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator','OPTIONS':{'min_length':12}},{'NAME':'django.contrib.auth.password_validation.CommonPasswordValidator'}]

STATIC_URL = '/static/'

import dj_database_url
if PRODUCTION or os.getenv('DATABASE_URL'):
    DATABASES = {'default': dj_database_url.parse(os.environ['DATABASE_URL'], conn_max_age=0, ssl_require=True)}
    DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True
if os.getenv('VERCEL'):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID', '')
GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET', '')
GOOGLE_ENABLED = bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET)
EMAIL_HOST = os.getenv("GRIDLINE_SMTP_HOST", "")
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 8
EMAIL_HOST_USER = os.getenv("GRIDLINE_SMTP_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("GRIDLINE_SMTP_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.getenv("GRIDLINE_FROM_EMAIL", "")
MAIL_ENABLED = bool(EMAIL_HOST and DEFAULT_FROM_EMAIL and EMAIL_HOST_USER and EMAIL_HOST_PASSWORD)
PASSWORD_RESET_TIMEOUT = 1800

MFA_SECRET = os.getenv("GRIDLINE_MFA_SECRET") or SECRET_KEY
MIDDLEWARE.append("teamwork.mfa.RequireAuthenticator")
