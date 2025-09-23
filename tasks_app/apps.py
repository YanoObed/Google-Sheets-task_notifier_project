# tasks_app/apps.py
from django.apps import AppConfig

class TasksAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tasks_app'

    def ready(self):
        # No explicit signal import here for django-q2.
        # Django-Q2 handles its own signals, and your app's signals
        # should be fine as long as the signal receiver is defined.
        pass # Or remove the ready method entirely if it does nothing else