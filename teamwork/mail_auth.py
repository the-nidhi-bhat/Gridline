import hashlib
import secrets
from datetime import timedelta
from smtplib import SMTPException
from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import PasswordResetConfirmView
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.http import HttpResponse, Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .models import EmailChallenge, RecoveryAddress
from .throttle import allowed


class AddressForm(forms.Form):
    email = forms.EmailField(max_length=254)


class VerifyForm(AddressForm):
    password = forms.CharField(strip=False, widget=forms.PasswordInput)


def deliver(request, address, subject, path):
    origin = "https://gridline-team-workspace.vercel.app" if settings.PRODUCTION else request.build_absolute_uri("/").rstrip("/")
    send_mail(subject, "Open this private link within 30 minutes:\n"+origin+path, settings.DEFAULT_FROM_EMAIL,[address])


def screen(request, title, form=None, message="", submit="Continue"):
    return render(request,"mail_action.html",dict(title=title,form=form,message=message,submit=submit))


@never_cache
@login_required(login_url="/workspace/")
@require_http_methods(["GET","POST"])
def verify_start(request):
    if not settings.MAIL_ENABLED:
        raise Http404
    form = VerifyForm(request.POST or None)
    if request.method == "POST":
        if not allowed(request):
            return HttpResponse("Try again later.", status=429)
        if form.is_valid() and request.user.check_password(form.cleaned_data["password"]):
            email = form.cleaned_data["email"].strip().lower()
            raw = secrets.token_urlsafe(32)
            EmailChallenge.objects.update_or_create(user=request.user, defaults=dict(email=email,digest=hashlib.sha256(raw.encode()).hexdigest(),expires=timezone.now()+timedelta(minutes=30)))
            try:
                deliver(request,email,"Verify your GRIDLINE recovery address",reverse("verify_finish",args=[raw]))
            except (SMTPException,OSError):
                return HttpResponse("Mail delivery is unavailable. Please retry.",status=503)
            return screen(request,"Check your inbox",message="Sign in to this account before confirming the recovery address.")
        form.add_error(None,"Check the email and current password.")
    return screen(request,"Verify recovery email",form)


@never_cache
@login_required(login_url="/workspace/")
@require_http_methods(["GET","POST"])
def verify_finish(request, token):
    if not settings.MAIL_ENABLED:
        raise Http404
    if request.method == "GET":
        return screen(request,"Confirm recovery address",forms.Form(),submit="Confirm email")
    try:
        with transaction.atomic():
            challenge = EmailChallenge.objects.select_for_update().get(user=request.user,digest=hashlib.sha256(token.encode()).hexdigest(),expires__gt=timezone.now())
            RecoveryAddress.objects.update_or_create(user=request.user,defaults={"email":challenge.email})
            request.user.email = challenge.email
            request.user.save(update_fields=["email"])
            challenge.delete()
    except (EmailChallenge.DoesNotExist,IntegrityError):
        return HttpResponse("The address could not be confirmed. Request a new link.",status=400)
    return redirect("/account/?saved=1")


@never_cache
@require_http_methods(["GET","POST"])
def recover(request):
    if not settings.MAIL_ENABLED:
        raise Http404
    form = AddressForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if not allowed(request):
            return HttpResponse("Try again later.",status=429)
        address = RecoveryAddress.objects.select_related("user").filter(email=form.cleaned_data["email"].strip().lower(),user__is_active=True).first()
        if address and address.user.has_usable_password():
            user = address.user
            path = reverse("recover_finish",args=[urlsafe_base64_encode(force_bytes(user.pk)),default_token_generator.make_token(user)])
            try:
                deliver(request,address.email,"Reset your GRIDLINE password",path)
            except (SMTPException,OSError):
                pass
        return screen(request,"Password recovery",message="If this address is eligible, you will receive a reset link.")
    return screen(request,"Recover your account",form)


class ResetConfirm(PasswordResetConfirmView):
    template_name = "mail_action.html"
    success_url = "/workspace/"
    def dispatch(self, request, *args, **kwargs):
        if not settings.MAIL_ENABLED:
            raise Http404
        return super().dispatch(request,*args,**kwargs)
