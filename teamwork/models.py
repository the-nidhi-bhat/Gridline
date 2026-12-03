from django.conf import settings
from django.db import models

User = settings.AUTH_USER_MODEL
STATUS = ['Not started', 'Working on it', 'Stuck', 'In review', 'Done']
PRIORITY = ['Critical', 'High', 'Medium', 'Low']


class Workspace(models.Model):
    name = models.CharField(max_length=100)
    owner = models.ForeignKey(User, on_delete=models.PROTECT)


class Membership(models.Model):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        MEMBER = "member", "Member"
        VIEWER = "viewer", "Viewer"
        GUEST = "guest", "Restricted guest"

    weekly_capacity = models.PositiveSmallIntegerField(null=True,blank=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.MEMBER)
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    lead = models.ForeignKey(User, on_delete=models.PROTECT, null=True, related_name='reports')

    class Meta:
        unique_together = [('workspace', 'user')]


class Invite(models.Model):
    recipient = models.ForeignKey(User, null=True, on_delete=models.CASCADE, related_name="workspace_invitations")
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)
    expires = models.DateTimeField()
    used = models.BooleanField(default=False)


class Task(models.Model):
    milestone = models.ForeignKey('Milestone',null=True,on_delete=models.SET_NULL)
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    owner = models.ForeignKey(User, on_delete=models.PROTECT)
    reviewer = models.ForeignKey(User, on_delete=models.PROTECT, related_name='assigned_reviews')
    title = models.CharField(max_length=200)
    criteria = models.TextField()
    status = models.CharField(max_length=20, default=STATUS[0])
    priority = models.CharField(max_length=12, default='Medium')
    due = models.DateField()
    effort = models.PositiveSmallIntegerField(default=1)


class Submission(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE)
    evidence = models.TextField()
    created = models.DateTimeField(auto_now_add=True)


class Review(models.Model):
    submission = models.OneToOneField(Submission, on_delete=models.PROTECT)
    approved = models.BooleanField()
    feedback = models.TextField()
    created = models.DateTimeField(auto_now_add=True)


class Notice(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    message = models.CharField(max_length=300)
    read = models.BooleanField(default=False)

class GoogleIdentity(models.Model):
    subject = models.CharField(max_length=255, unique=True)
    user = models.OneToOneField(User, null=True, on_delete=models.CASCADE)
class AuthWindow(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    started = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    designation = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)
    timezone = models.CharField(max_length=64, default="Asia/Kolkata")
class DigestReceipt(models.Model):
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    day = models.DateField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["workspace","user","day"], name="unique_daily_overdue_digest")]


class AccessEvent(models.Model):
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="+")
    subject = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="+")
    action = models.CharField(max_length=32)
    created = models.DateTimeField(auto_now_add=True)


class AccountSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    session = models.OneToOneField("sessions.Session", on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)


class PersonalTask(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    done = models.BooleanField(default=False)
class RecoveryAddress(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    email = models.EmailField(unique=True)


class EmailChallenge(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    email = models.EmailField()
    digest = models.CharField(max_length=64, unique=True)
    expires = models.DateTimeField()
class Authenticator(models.Model):
    user = models.OneToOneField(User,on_delete=models.CASCADE)
    ciphertext = models.BinaryField()
    last_step = models.BigIntegerField(default=-1)
    recovery_hash = models.CharField(max_length=64,blank=True)
class Project(models.Model):
    workspace = models.ForeignKey(Workspace,on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["workspace","name"],name="unique_workspace_project")]


class Milestone(models.Model):
    project = models.ForeignKey(Project,on_delete=models.CASCADE)
    title = models.CharField(max_length=160)
    due = models.DateField()


class Comment(models.Model):
    task = models.ForeignKey(Task,on_delete=models.CASCADE)
    author = models.ForeignKey(User,null=True,on_delete=models.SET_NULL)
    body = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
class TaskDependency(models.Model):
    task = models.ForeignKey(Task,on_delete=models.CASCADE,related_name="prerequisites")
    prerequisite = models.ForeignKey(Task,on_delete=models.CASCADE,related_name="dependents")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["task","prerequisite"],name="unique_task_prerequisite"),
            models.CheckConstraint(condition=~models.Q(task=models.F("prerequisite")),name="no_self_dependency"),
        ]
class SavedFilter(models.Model):
    workspace = models.ForeignKey(Workspace,on_delete=models.CASCADE)
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    name = models.CharField(max_length=80)
    status = models.CharField(max_length=20,blank=True)
    query = models.CharField(max_length=100,blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["workspace","user","name"],name="unique_personal_workspace_filter")]
