from django.conf import settings
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.http import JsonResponse
from django.db import transaction
from django.shortcuts import render, redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .closure import close_account
from .sessions import active_sessions, record_login
from .models import Profile, PersonalTask
from django.shortcuts import get_object_or_404


@never_cache
@login_required(login_url="/workspace/")
@require_http_methods(["GET","POST"])
def account(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    record_login(None, request, request.user)
    password_form = PasswordChangeForm(request.user)
    error = ""
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "close_account":
            return close_account(request)
        if action == "revoke_session":
            record = get_object_or_404(active_sessions(request.user),pk=request.POST.get("record"))
            if record.session_id == request.session.session_key:
                from django.contrib.auth import logout
                logout(request)
                return redirect("/workspace/")
            record.session.delete()
            return redirect("/account/")
        if action == "export":
            result = JsonResponse({"username":request.user.username,"name":request.user.first_name,
                                   "email":request.user.email,"designation":profile.designation,
                                   "bio":profile.bio,"timezone":profile.timezone,
                                   "personal_tasks":list(PersonalTask.objects.filter(owner=request.user).values("title","done"))})
            result["Content-Disposition"] = 'attachment; filename="gridline-personal-data.json"'
            return result
        if action == "personal_add":
            title = request.POST.get("title","").strip()
            if title and len(title) <= 200:
                PersonalTask.objects.create(owner=request.user,title=title)
                return redirect("/account/")
            error = "Enter a task title of up to 200 characters."
        elif action == "personal_done":
            task = get_object_or_404(PersonalTask, owner=request.user, pk=request.POST.get("task"))
            task.done = True
            task.save(update_fields=["done"])
            return redirect("/account/")
        elif action == "password":
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                password_form.save()
                update_session_auth_hash(request, request.user)
                return redirect("/account/?saved=1")
        else:
            name = request.POST.get("name","").strip()
            role = request.POST.get("designation","").strip()
            bio = request.POST.get("bio","").strip()
            zone = request.POST.get("timezone","").strip()
            try:
                ZoneInfo(zone)
                if len(name)>150 or len(role)>100 or len(bio)>2000 or len(zone)>64:
                    raise ValueError()
            except (ValueError, ZoneInfoNotFoundError):
                error = "Check the field lengths and enter a valid time zone."
            else:
                with transaction.atomic():
                    request.user.first_name = name
                    request.user.save(update_fields=["first_name"])
                    profile.designation,profile.bio,profile.timezone = role,bio,zone
                    profile.save()
                return redirect("/account/?saved=1")
    return render(request,"account.html",{"mail_enabled":settings.MAIL_ENABLED,"sessions":active_sessions(request.user),"personal":PersonalTask.objects.filter(owner=request.user).order_by("done","-pk"),"profile":profile,"password_form":password_form,"error":error})
