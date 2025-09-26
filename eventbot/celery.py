"""
Celery configuration for the Event Confirmation Bot.
This enables scheduled tasks for cleanup operations.
"""

import os
from celery import Celery
from django.conf import settings

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'eventbot.settings')

app = Celery('eventbot')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Celery Beat Schedule for periodic tasks
app.conf.beat_schedule = {
    'cleanup-no-response-hourly': {
        'task': 'bot.tasks.cleanup_no_response_task',
        'schedule': 3600.0,  # Run every hour (3600 seconds)
    },
}

app.conf.timezone = 'UTC'