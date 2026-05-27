import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rasad.settings')

app = Celery('rasad')

# Configure Celery using settings from Django settings
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks in all installed apps
app.autodiscover_tasks(['listings', 'watches','core'])

# app.conf.beat_schedule = {
#     'check-watches-every-10-seconds': {
#         'task': 'watches.tasks.check_all_watches',
#         'schedule': 10.0,
#     },
# }