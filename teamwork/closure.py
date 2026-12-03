from secrets import token_hex
from django.contrib.auth import logout
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import redirect
from .models import (AccountSession, Authenticator, EmailChallenge, GoogleIdentity, Invite, Membership,
                     Notice, PersonalTask, Profile, RecoveryAddress, Task, Workspace)
from .throttle import allowed


def close_account(request):
    if not allowed(request):
        return HttpResponse("Try again later.",status=429)
    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=request.user.pk)
        if request.POST.get("confirm_username") != user.username or not user.check_password(request.POST.get("current_password","")):
            return HttpResponse("Confirm your username and password.",status=400)
        if Workspace.objects.filter(owner=user).exists():
            return HttpResponse("Transfer ownership of every workspace before closing this account.",status=409)
        for model in (Authenticator, Profile, RecoveryAddress, EmailChallenge, GoogleIdentity, Notice):
            model.objects.filter(user=user).delete()
        PersonalTask.objects.filter(owner=user).delete()
        Membership.objects.filter(lead=user).update(lead=None)
        Membership.objects.filter(user=user).delete()
        Invite.objects.filter(recipient=user).delete()
        sessions = AccountSession.objects.filter(user=user).values_list("session_id",flat=True)
        Session.objects.filter(pk__in=sessions).delete()
        if Task.objects.filter(owner=user).exists() or Task.objects.filter(reviewer=user).exists():
            user.username = "closed_" + token_hex(16)
            user.email = user.first_name = user.last_name = ""
            user.is_active = False
            user.set_unusable_password()
            user.save()
        else:
            user.delete()
    logout(request)
    return redirect("/")
