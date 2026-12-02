from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from .models import AuthWindow


def allowed(request):
    # The platform supplies the verified client address in this header.
    address = request.META.get("HTTP_X_VERCEL_FORWARDED_FOR") if settings.PRODUCTION else None
    address = (address or request.META.get("REMOTE_ADDR", "unknown")).split(",")[0].strip()
    key = salted_hmac("gridline-auth", address, algorithm="sha256").hexdigest()
    now = timezone.now()
    with transaction.atomic():
        AuthWindow.objects.filter(started__lt=now-timedelta(days=1)).delete()
        row, _ = AuthWindow.objects.select_for_update().get_or_create(key=key, defaults={"started": now})
        if row.started <= now - timedelta(minutes=10):
            row.started, row.attempts = now, 0
        if row.attempts >= 30:
            return False
        row.attempts += 1
        row.save()
    return True
