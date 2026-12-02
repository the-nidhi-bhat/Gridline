from django.urls import path
from django.http import FileResponse
from django.conf import settings
from teamwork.views import workspace

def home(request):
    return FileResponse(open(settings.BASE_DIR / 'public' / 'index.html','rb'), content_type='text/html')

urlpatterns = [path('',home),path('app',home),path('workspace/',workspace)]
