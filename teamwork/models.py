from django.conf import settings
from django.db import models

User = settings.AUTH_USER_MODEL
STATUS = ['Not started', 'Working on it', 'Stuck', 'In review', 'Done']
PRIORITY = ['Critical', 'High', 'Medium', 'Low']


class Workspace(models.Model):
    name = models.CharField(max_length=100)
    owner = models.ForeignKey(User, on_delete=models.PROTECT)


class Membership(models.Model):
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    lead = models.ForeignKey(User, on_delete=models.PROTECT, null=True, related_name='reports')

    class Meta:
        unique_together = [('workspace', 'user')]


class Invite(models.Model):
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)
    expires = models.DateTimeField()
    used = models.BooleanField(default=False)


class Task(models.Model):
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

