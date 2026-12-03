import base64
import hmac
import secrets
import time

import pyotp
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .models import Authenticator
from .sessions import record_login
from .throttle import allowed


def cipher():
    # A deployment can supply a separate stable encryption key.
    key = salted_hmac("gridline-authenticator-encryption","v1",secret=settings.MFA_SECRET,algorithm="sha256").digest()
    return Fernet(base64.urlsafe_b64encode(key))


def step_for(seed, code):
    if len(code) != 6 or not code.isascii() or not code.isdigit():
        return None
    clock = pyotp.TOTP(seed)
    now = int(time.time()) // clock.interval
    for step in (now, now-1, now+1):
        if hmac.compare_digest(clock.at(step*clock.interval),code):
            return step
    return None


def proof(request, factor):
    request.session.cycle_key()
    request.session["gridline_factor"] = factor.pk
    record_login(None, request, request.user)


class RequireAuthenticator:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and request.path != "/auth/challenge/":
            factor = Authenticator.objects.filter(user=request.user).values_list("pk",flat=True).first()
            if factor and request.session.get("gridline_factor") != factor:
                return redirect("/auth/challenge/")
        return self.get_response(request)


@login_required(login_url="/workspace/")
@never_cache
@require_http_methods(["GET","POST"])
def enroll(request):
    existing = Authenticator.objects.filter(user=request.user).first()
    replacement = bool(existing and request.session.get("replace_factor") == existing.pk)
    if existing and not replacement:
        return redirect("/account/")
    error = ""
    pending = request.session.get("factor_setup")
    if request.method == "POST":
        if not allowed(request):
            return HttpResponse("Try again later.",status=429)
        if not pending:
            if request.user.check_password(request.POST.get("password","")):
                seed = pyotp.random_base32()
                pending = cipher().encrypt(seed.encode()).decode()
                request.session["factor_setup"] = pending
            else:
                error = "Check your current password."
        else:
            try:
                seed = cipher().decrypt(pending.encode(),ttl=600).decode()
            except InvalidToken:
                request.session.pop("factor_setup",None)
                return redirect("/auth/enroll/")
            step = step_for(seed,request.POST.get("code",""))
            if step is not None:
                recovery = secrets.token_urlsafe(24)
                try:
                    with transaction.atomic():
                        if replacement:
                            removed, _ = Authenticator.objects.filter(user=request.user,pk=existing.pk,recovery_hash="").delete()
                            if not removed:
                                return redirect("/auth/challenge/")
                        request.session.pop("replace_factor",None)
                        factor = Authenticator.objects.create(user=request.user,ciphertext=cipher().encrypt(seed.encode()),last_step=step,recovery_hash=salted_hmac("gridline-recovery",recovery,algorithm="sha256").hexdigest())
                        request.session.pop("factor_setup",None)
                        proof(request,factor)
                except IntegrityError:
                    return redirect("/auth/challenge/")
                return render(request,"mfa.html",{"recovery":recovery})
            error = "Enter a current six-digit code."
    seed = None
    if pending:
        try:
            seed = cipher().decrypt(pending.encode(),ttl=600).decode()
        except InvalidToken:
            request.session.pop("factor_setup",None)
            return redirect("/auth/enroll/")
    return render(request,"mfa.html",{"seed":seed,"error":error})


@login_required(login_url="/workspace/")
@never_cache
@require_http_methods(["GET","POST"])
def challenge(request):
    error = ""
    if request.method == "POST":
        if request.POST.get("action") == "logout":
            from django.contrib.auth import logout
            logout(request)
            return redirect("/workspace/")
        if not allowed(request):
            return HttpResponse("Try again later.",status=429)
        with transaction.atomic():
            factor = Authenticator.objects.select_for_update().filter(user=request.user).first()
            if not factor:
                return redirect("/workspace/")
            code = request.POST.get("code","").strip()
            step = step_for(cipher().decrypt(bytes(factor.ciphertext)).decode(),code)
            digest = salted_hmac("gridline-recovery",code,algorithm="sha256").hexdigest()
            if step is not None and step > factor.last_step:
                factor.last_step = step
            elif factor.recovery_hash and hmac.compare_digest(factor.recovery_hash,digest):
                factor.recovery_hash = ""
                request.session["replace_factor"] = factor.pk
            else:
                error = "The code is invalid or already used."
            if not error:
                factor.save()
                proof(request,factor)
                return redirect("/auth/enroll/" if request.session.get("replace_factor") else "/workspace/")
    return render(request,"mfa.html",{"challenge":True,"error":error})
