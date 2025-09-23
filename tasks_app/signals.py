# tasks_app/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from .models import Task, NotificationRecipient # Import your Task and NotificationRecipient models
# REMOVED: from django_q2.tasks import async_task # No longer needed, as we're not using django-q2
# REMOVED: from django_q2.tasks import schedule, Schedule # No longer needed

# If you want to send emails asynchronously using Celery, you'd typically call
# a Celery task here. Let's assume send_notification_email is a Celery task.
from celery import shared_task # Import shared_task if you want to call it directly
from tasks_app.tasks import send_notification_email # Import your Celery task

@receiver(post_save, sender=Task)
def send_new_task_notification(sender, instance, created, **kwargs):
    """
    Sends an email notification to task owners when a new task is created.
    """
    if created: # This signal fires on both create and update. We only want it for creation.
        subject = f"New Task Assigned: {instance.abr_task}"

        # Build the context for the email template
        context = {
            'task': instance,
            'task_url': f"{settings.SITE_URL}/tasks/{instance.pk}/", # Using settings.SITE_URL from your settings.py
            'site_name': 'Calendar Task Notifier'
        }

        # Render email content from templates (ensure these template files exist!)
        # IMPORTANT: Ensure these template paths are correct relative to your TEMPLATES DIRS
        plain_message = render_to_string('tasks_app/email/new_task_notification.txt', context) # Adjusted path
        html_message = render_to_string('tasks_app/email/new_task_notification.html', context) # Adjusted path

        # Iterate through all owners of the newly created task
        for owner in instance.owner.all():
            try:
                # Ensure the owner has an email address and has opted in for notifications
                if owner.email: # Only try to send if the user has an email address
                    recipient_settings = NotificationRecipient.objects.get(user=owner)
                    if recipient_settings.receive_notifications:
                        # Call the Celery task to send email asynchronously
                        send_notification_email.delay(
                            task_id=instance.id,
                            recipient_user_id=owner.id,
                            email_address_to_send_to=owner.email,
                            notification_type='new_task_assigned' # New notification type for this signal
                        )
                        print(f"Scheduled new task notification for {owner.email} for task {instance.abr_task}")
                else:
                    print(f"User {owner.username} is an owner but has no email address configured.")
            except NotificationRecipient.DoesNotExist:
                # This means the user is an owner but hasn't visited their notification settings page yet
                print(f"User {owner.username} is an owner but has no notification settings record.")
            except Exception as e:
                print(f"Error scheduling email for {owner.email} for task {instance.abr_task}: {e}")