import hashlib
import secrets
from datetime import date, timedelta
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction, IntegrityError
from django.http import HttpResponse
from .planning import add_dependency
from .throttle import allowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .models import SavedFilter, Project, Milestone, Comment, AccessEvent, Invite, Membership, Notice, PRIORITY, Review, STATUS, Submission, Task, Workspace


def field(request, name, limit):
    value = request.POST.get(name, '').strip()
    if not value or len(value) > limit:
        raise ValueError(name)
    return value


@never_cache
@require_http_methods(['GET', 'POST'])
def workspace(request):
    user = request.user
    error = link = ''
    memberships = Membership.objects.filter(user=user).select_related('workspace') if user.is_authenticated else Membership.objects.none()
    membership = memberships.filter(workspace_id=request.session.get('workspace')).first() or memberships.first()
    ws = membership.workspace if membership else None
    owner = bool(ws and ws.owner_id == user.pk)
    admin = owner or bool(membership and membership.role == Membership.Role.ADMIN)
    read_only = bool(membership and membership.role in (Membership.Role.VIEWER, Membership.Role.GUEST) and not owner)
    members = Membership.objects.filter(workspace=ws).select_related('user')
    scope = members if admin else members.filter(lead_id=user.pk)
    tasks = Task.objects.filter(workspace=ws).select_related('owner','reviewer')
    if not admin:
        from django.db.models import Q
        tasks = tasks.filter(Q(owner_id=user.pk) | Q(reviewer_id=user.pk))
    if request.method == 'POST':
        action = request.POST.get('action')
        if action in ("register","login","join") and not allowed(request):
            return HttpResponse("Too many attempts. Try again in ten minutes.", status=429, headers={"Retry-After":"600"})
        try:
            with transaction.atomic():
                if ws and action in ('dependency','comment','project','milestone','role','remove','invite','revoke','transfer','delegate','assign','approve','changes','submit','progress'):
                    current = Workspace.objects.select_for_update().get(pk=ws.pk)
                    if current.owner_id != ws.owner_id or not Membership.objects.filter(workspace=current, user=user, role=membership.role).exists():
                        raise PermissionDenied
                if read_only and action in ('dependency','comment','assign','progress','submit','approve','changes'):
                    raise PermissionDenied
                if action in ('register','login'):
                    name = field(request,'username',100)
                    password = field(request,'password',512)
                    if action == 'register':
                        validate_password(password)
                        User.objects.create_user(username=name,password=password)
                    identity = authenticate(request,username=name,password=password)
                    if not identity:
                        raise ValueError('Sign-in failed')
                    login(request,identity)
                elif not user.is_authenticated:
                    raise PermissionDenied
                elif action == 'logout':
                    logout(request)
                elif action == 'create':
                    new = Workspace.objects.create(name=field(request,'name',100),owner=user)
                    Membership.objects.create(workspace=new,user=user)
                    request.session['workspace'] = new.pk
                elif action == 'switch':
                    request.session['workspace'] = get_object_or_404(memberships,workspace_id=request.POST['workspace']).workspace_id
                elif action == 'join':
                    digest = hashlib.sha256(field(request,'token',100).encode()).hexdigest()
                    invite = get_object_or_404(Invite.objects.select_for_update(),digest=digest,recipient=user,used=False,expires__gt=timezone.now())
                    Membership.objects.create(workspace=invite.workspace,user=user)
                    invite.used = True
                    invite.save(update_fields=['used'])
                    AccessEvent.objects.create(workspace=invite.workspace,actor=user,subject=user,action='Member joined')
                    request.session['workspace'] = invite.workspace_id
                elif not ws:
                    raise PermissionDenied
                elif action == 'invite' and admin:
                    target = get_object_or_404(User, username=field(request,'recipient',150), is_active=True)
                    link = secrets.token_urlsafe(32)
                    AccessEvent.objects.create(workspace=ws,actor=user,subject=target,action='Invitation issued')
                    Invite.objects.create(workspace=ws,recipient=target,digest=hashlib.sha256(link.encode()).hexdigest(),expires=timezone.now()+timedelta(days=2))
                elif action == 'revoke' and admin:
                    get_object_or_404(Invite.objects.select_for_update(),workspace=ws,pk=request.POST['invite'],used=False)
                    Invite.objects.filter(workspace=ws,pk=request.POST['invite']).update(used=True)
                    AccessEvent.objects.create(workspace=ws,actor=user,subject=None,action="Invitation revoked")
                elif action == 'role' and owner:
                    target = get_object_or_404(members,user_id=request.POST["member"])
                    role = field(request,"role",10)
                    if target.user_id == ws.owner_id or role not in Membership.Role.values:
                        raise PermissionDenied
                    target.role = role
                    target.save(update_fields=["role"])
                    if role in (Membership.Role.VIEWER,Membership.Role.GUEST):
                        members.filter(lead=target.user).update(lead=None)
                    AccessEvent.objects.create(workspace=ws,actor=user,subject=target.user,action="Role changed to "+role)
                elif action == 'remove' and admin:
                    target = get_object_or_404(members, user_id=request.POST["member"])
                    if target.user_id == ws.owner_id or (target.role == Membership.Role.ADMIN and not owner):
                        raise PermissionDenied
                    if request.POST.get("confirmation") != target.user.username:
                        raise ValueError("Confirm member username")
                    Invite.objects.filter(workspace=ws,recipient=target.user,used=False).update(used=True)
                    members.filter(lead=target.user).update(lead=None)
                    AccessEvent.objects.create(workspace=ws,actor=user,subject=target.user,action="Member removed")
                    target.delete()
                elif action == 'transfer' and owner:
                    locked = get_object_or_404(Workspace.objects.select_for_update(),pk=ws.pk,owner=user)
                    target = get_object_or_404(members,user_id=request.POST['member'])
                    if request.POST.get('confirmation') != ws.name or target.user_id == user.pk:
                        raise ValueError('Confirm workspace name')
                    AccessEvent.objects.create(workspace=ws,actor=user,subject=target.user,action="Ownership transferred")
                    locked.owner = target.user
                    locked.save(update_fields=['owner'])
                    target.lead = None
                    target.save(update_fields=['lead'])
                elif action == 'delegate' and admin:
                    member = get_object_or_404(members,user_id=request.POST['member'])
                    lead = get_object_or_404(members,user_id=request.POST['lead'])
                    if lead.role in (Membership.Role.VIEWER,Membership.Role.GUEST) or member.user_id == ws.owner_id or member.user_id == lead.user_id or lead.lead_id or members.filter(lead=member.user).exists():
                        raise ValueError('Choose an independent lead and member')
                    member.lead = lead.user
                    member.save()
                elif action == 'capacity':
                    capacity = int(request.POST["capacity"])
                    if not 0 <= capacity <= 1000:
                        raise ValueError("Invalid capacity")
                    if not Membership.objects.filter(pk=membership.pk,user=user).update(weekly_capacity=capacity):
                        raise PermissionDenied
                elif action == 'filter':
                    status = request.POST.get("status","")
                    if status and status not in STATUS:
                        raise ValueError("Invalid status")
                    SavedFilter.objects.update_or_create(workspace=ws,user=user,name=field(request,"name",80),defaults={"status":status,"query":request.POST.get("query","")[:100]})
                elif action == 'project' and admin:
                    Project.objects.create(workspace=ws,name=field(request,"name",120))
                elif action == 'milestone' and admin:
                    project = get_object_or_404(Project,workspace=ws,pk=request.POST["project"])
                    Milestone.objects.create(project=project,title=field(request,"title",160),due=date.fromisoformat(request.POST["due"]))
                elif action == 'dependency':
                    task = get_object_or_404(tasks,pk=request.POST["task"])
                    if not admin and task.reviewer_id != user.pk:
                        raise PermissionDenied
                    prerequisite = get_object_or_404(tasks,pk=request.POST["prerequisite"])
                    add_dependency(task,prerequisite)
                elif action == 'comment':
                    task = get_object_or_404(tasks,pk=request.POST["task"])
                    Comment.objects.create(task=task,author=user,body=field(request,"body",4000))
                    for recipient_id in {task.owner_id, task.reviewer_id} - {user.pk}:
                        if members.filter(user_id=recipient_id).exists():
                            Notice.objects.create(workspace=ws,user_id=recipient_id,message="Comment: "+task.title)
                elif action == 'assign':
                    target = get_object_or_404(scope,user_id=request.POST['member'])
                    if target.user_id == user.pk:
                        raise ValueError('Choose an independent assignee')
                    milestone = None
                    if request.POST.get("milestone"):
                        options = Milestone.objects.filter(project__workspace=ws)
                        if not admin:
                            options = options.filter(task__reviewer=user)
                        milestone = get_object_or_404(options.distinct(),pk=request.POST["milestone"])
                    task = Task.objects.create(workspace=ws,milestone=milestone,owner=target.user,reviewer=user,title=field(request,'title',200),criteria=field(request,'criteria',2000),due=date.fromisoformat(request.POST['due']))
                    Notice.objects.create(workspace=ws,user=target.user,message='Assigned: '+task.title)
                elif action in ('progress','submit','approve','changes'):
                    task = get_object_or_404(tasks.select_for_update(),pk=request.POST['task'])
                    if action in ('progress','submit'):
                        if task.owner_id != user.pk or task.status in STATUS[3:]:
                            raise PermissionDenied
                        if action == 'submit':
                            Submission.objects.create(task=task,evidence=field(request,'evidence',4000))
                            task.status = 'In review'
                        else:
                            task.status = field(request,'status',20)
                            if task.status not in STATUS[:3]:
                                raise ValueError('Invalid progress')
                        recipient = task.reviewer
                    else:
                        if task.reviewer_id != user.pk or task.status != 'In review':
                            raise PermissionDenied
                        if action == "approve" and task.prerequisites.exclude(prerequisite__status="Done").exists():
                            raise ValueError("Complete prerequisites before approval")
                        latest = task.submission_set.latest('pk')
                        if str(latest.pk) != request.POST['submission']:
                            raise ValueError('Submission changed')
                        Review.objects.create(submission=latest,approved=action=='approve',feedback=field(request,'feedback',2000))
                        task.status = 'Done' if action=='approve' else 'Working on it'
                        recipient = task.owner
                    task.save(update_fields=['status'])
                    Notice.objects.create(workspace=ws,user=recipient,message=task.title+' — '+task.status)
                elif action == 'read':
                    Notice.objects.filter(workspace=ws,user=user).update(read=True)
                else:
                    raise PermissionDenied
            if not link:
                return redirect('/workspace/')
        except (ValueError,KeyError,ValidationError,IntegrityError) as exc:
            error = 'Check the submitted fields. Names must be unique and passwords at least 12 characters.'
            if str(exc) in ("Dependency cycle","Invalid dependency","Complete prerequisites before approval"):
                error = str(exc)
    notices = Notice.objects.filter(workspace=ws,user_id=user.pk).order_by('-pk')[:20]
    saved_filters = SavedFilter.objects.filter(user_id=user.pk,workspace=ws)
    filter_id = request.GET.get("filter","")
    if filter_id.isdecimal():
        selected = get_object_or_404(saved_filters,pk=filter_id)
        if selected.status:
            tasks = tasks.filter(status=selected.status)
        if selected.query:
            tasks = tasks.filter(title__icontains=selected.query)
    workload = []
    if ws:
        from django.db.models import Sum
        today_local = timezone.localdate()
        monday = today_local - timedelta(days=today_local.weekday())
        visible_members = members if admin else members.filter(Q(lead=user)|Q(user=user))
        visible_members = list(visible_members.exclude(weekly_capacity=None))
        assigned = Task.objects.filter(workspace=ws, owner_id__in=[m.user_id for m in visible_members], due__range=(monday,monday+timedelta(days=6))).exclude(status="Done").values("owner_id").annotate(points=Sum("effort"))
        if not admin:
            assigned = assigned.filter(Q(reviewer=user)|Q(owner=user))
        totals = {row["owner_id"]:row["points"] for row in assigned}
        workload = [(m.user.username,totals.get(m.user_id,0),m.weekly_capacity) for m in visible_members]
    tasks = tasks.select_related("milestone__project").prefetch_related("submission_set__review","comment_set__author")
    today = timezone.localdate()
    live_rows = [dict(id=t.pk, title=t.title, owner=t.owner.username, status=t.status,
                      group=ws.name, priority=t.priority, effort=t.effort,
                      start=(t.due-today).days, due=(t.due-today).days) for t in tasks]
    return render(request,'workspace.html',dict(workload=workload,saved_filters=saved_filters,all_statuses=STATUS,membership=membership,projects=Project.objects.filter(workspace=ws).prefetch_related("milestone_set") if admin else [],milestones=Milestone.objects.filter(project__workspace=ws) if admin else Milestone.objects.filter(project__workspace=ws,task__reviewer=user.pk).distinct(),owner=owner,read_only=read_only,roles=Membership.Role.choices,mail_enabled=settings.MAIL_ENABLED,access_events=AccessEvent.objects.filter(workspace=ws).select_related("actor","subject").order_by("-pk")[:30] if admin else [],active_invites=Invite.objects.filter(workspace=ws,recipient__isnull=False,used=False,expires__gt=timezone.now()).order_by("-pk") if admin else [],google_enabled=settings.GOOGLE_ENABLED,live_rows=live_rows,ws=ws,admin=admin,members=members,scope=scope,tasks=tasks,memberships=memberships,notices=notices,error=error,token=link,statuses=STATUS[:3]))

