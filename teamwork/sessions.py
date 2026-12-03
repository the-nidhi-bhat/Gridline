from django.utils import timezone
from .models import AccountSession

def record_login(sender, request, user, **kwargs):
    key = request.session.session_key
    if key:
        AccountSession.objects.update_or_create(session_id=key, defaults={"user":user})

def active_sessions(user):
    return AccountSession.objects.filter(user=user,session__expire_date__gt=timezone.now()).order_by("-created")
