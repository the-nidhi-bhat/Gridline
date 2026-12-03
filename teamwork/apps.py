from django.apps import AppConfig

class TeamworkConfig(AppConfig):
    name = "teamwork"

    def ready(self):
        from django.contrib.auth.signals import user_logged_in
        from .sessions import record_login
        user_logged_in.connect(record_login, dispatch_uid="teamwork.record_login")
