from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .models import PersonalTask,Task


@never_cache
@login_required(login_url="/workspace/")
@require_GET
def my_work(request):
    assignments = Task.objects.filter(workspace__membership__user=request.user).filter(
        Q(owner=request.user)|Q(reviewer=request.user)
    ).select_related("workspace","owner","reviewer","milestone__project").order_by("due","pk")
    return render(request,"my_work.html",{"assignments":assignments,"personal":PersonalTask.objects.filter(owner=request.user).order_by("done","pk")})
def add_dependency(task, prerequisite):
    # Caller holds the workspace row lock. This serializes edits to the graph.
    from .models import TaskDependency
    if task.status == "Done" or task.workspace_id != prerequisite.workspace_id:
        raise ValueError("Invalid dependency")
    edges = {}
    for source, target in TaskDependency.objects.filter(task__workspace_id=task.workspace_id).values_list("task_id","prerequisite_id"):
        edges.setdefault(source,[]).append(target)
    pending, visited = [prerequisite.pk], set()
    while pending:
        item = pending.pop()
        if item == task.pk:
            raise ValueError("Dependency cycle")
        if item not in visited:
            visited.add(item)
            pending.extend(edges.get(item,[]))
    TaskDependency.objects.get_or_create(task=task,prerequisite=prerequisite)
