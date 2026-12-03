from django.urls import path
from django.http import FileResponse
from django.conf import settings
from teamwork.views import workspace

def home(request):
    return FileResponse(open(settings.BASE_DIR / 'public' / 'index.html','rb'), content_type='text/html')

from teamwork.planning import my_work
from teamwork.digest import scheduled_digest
from teamwork.account import account
from teamwork import google_auth, mail_auth, mfa

urlpatterns = [path("my-work/",my_work),path("auth/challenge/",mfa.challenge),path("auth/enroll/",mfa.enroll),path("auth/verify/",mail_auth.verify_start),path("auth/verify/<slug:token>/",mail_auth.verify_finish,name="verify_finish"),path("auth/recover/",mail_auth.recover),path("auth/reset/<uidb64>/<token>/",mail_auth.ResetConfirm.as_view(),name="recover_finish"),path("jobs/overdue/",scheduled_digest),path("account/",account),path("auth/google/",google_auth.begin),path("auth/google/callback/",google_auth.callback,name="google_callback"),path('',home),path('app',home),path('workspace/',workspace)]
