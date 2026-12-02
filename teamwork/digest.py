import os
import secrets
from zoneinfo import ZoneInfo
from django.db import transaction
from django.db.models import Count
from django.http import JsonResponse, HttpResponseForbidden
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .models import DigestReceipt, Notice, Task


def emit_overdue(today):
    rows = Task.objects.filter(due__lt=today).exclude(status="Done").values("workspace_id","owner_id").annotate(total=Count("pk"))
    sent = 0
    for row in rows.iterator(chunk_size=100):
        with transaction.atomic():
            _, created = DigestReceipt.objects.get_or_create(workspace_id=row["workspace_id"],user_id=row["owner_id"],day=today)
            if created:
                Notice.objects.create(workspace_id=row["workspace_id"], user_id=row["owner_id"], message=f"Daily digest · {row['total']} overdue assignment(s)")
                sent += 1
    return sent


@require_GET
@never_cache
def scheduled_digest(request):
    secret = os.getenv("CRON_SECRET")
    if not secret or not secrets.compare_digest(request.headers.get("Authorization",""), "Bearer "+secret.strip()):
        return HttpResponseForbidden()
    today = timezone.localdate(timezone=ZoneInfo("Asia/Singapore"))
    return JsonResponse({"delivered":emit_overdue(today)})
