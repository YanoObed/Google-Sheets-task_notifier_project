# tasks_app/management/commands/setup_notifications.py
from django.core.management.base import BaseCommand
from tasks_app.tasks import setup_periodic_tasks # Import the function

class Command(BaseCommand):
    help = 'Sets up the initial Celery Beat periodic tasks for notifications.'

    def handle(self, *args, **options):
        setup_periodic_tasks()
        self.stdout.write(self.style.SUCCESS('Successfully set up periodic tasks for notifications.'))