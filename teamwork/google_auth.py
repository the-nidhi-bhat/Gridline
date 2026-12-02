from authlib.integrations.django_client import OAuth
from authlib.integrations.base_client.errors import OAuthError
from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.db import transaction
from django.http import HttpResponseBadRequest, HttpResponseNotFound
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from .models import GoogleIdentity

oauth = OAuth()
oauth.register(
    name="google",
    client_id=settings.GOOGLE_CLIENT_ID,
    client_secret=settings.GOOGLE_CLIENT_SECRET,
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile", "code_challenge_method": "S256"},
)

@require_POST
@never_cache
def begin(request):
    if not settings.GOOGLE_ENABLED:
        return HttpResponseNotFound()
    return oauth.google.authorize_redirect(request, request.build_absolute_uri(reverse("google_callback")))

@require_GET
@never_cache
def callback(request):
    if not settings.GOOGLE_ENABLED:
        return HttpResponseNotFound()
    try:
        token = oauth.google.authorize_access_token(request)
    except OAuthError:
        return HttpResponseBadRequest("Google sign-in expired or was cancelled. Return to the workspace and retry.")
    claims = token.get("userinfo", {})
    if claims.get("iss") != "https://accounts.google.com" or claims.get("email_verified") is not True or not claims.get("sub"):
        return HttpResponseBadRequest("A verified Google identity is required.")
    from uuid import uuid4
    with transaction.atomic():
        identity, created = GoogleIdentity.objects.get_or_create(subject=claims["sub"])
        if created:
            identity.user = User.objects.create_user("g_" + uuid4().hex, email=claims["email"], first_name=str(claims.get("given_name",""))[:150])
            identity.save(update_fields=["user"])
        if not identity.user or not identity.user.is_active:
            return HttpResponseBadRequest("Account unavailable.")
        login(request, identity.user)
    return redirect("/workspace/")
