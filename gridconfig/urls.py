from django.urls import path
from django.http import FileResponse
from django.conf import settings
from teamwork.views import workspace

def home(request):
    return FileResponse(open(settings.BASE_DIR / 'public' / 'index.html','rb'), content_type='text/html')

from teamwork.digest import scheduled_digest
from teamwork.account import account
from teamwork import google_auth

urlpatterns = [path("jobs/overdue/",scheduled_digest),path("account/",account),path("auth/google/",google_auth.begin),path("auth/google/callback/",google_auth.callback,name="google_callback"),path('',home),path('app',home),path('workspace/',workspace)]
