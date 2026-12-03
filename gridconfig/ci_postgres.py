# Isolated CI configuration. The production settings module never imports this file.
from .runtime import *

DATABASES = {"default":{"ENGINE":"django.db.backends.postgresql","HOST":"127.0.0.1","PORT":"5432","NAME":"gridline_ci","USER":"postgres","PASSWORD":os.environ["PGPASSWORD"]}}
