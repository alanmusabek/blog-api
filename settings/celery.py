import os

from celery import Celery

from settings.conf import ENV_ID

assert ENV_ID, "Environmental value is not set"

os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"settings.env.{ENV_ID}")

app = Celery("settings")
# Read every Django setting that starts with CELERY_
app.config_from_object("django.conf:settings", namespace="CELERY")
# Find tasks.py in every app from INSTALLED_APPS
app.autodiscover_tasks()
