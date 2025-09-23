# tasks_app/tasks.py
import logging
from django.utils import timezone
from datetime import timedelta
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from celery import shared_task
from django.db.models import Q

from django.contrib.auth import get_user_model

User = get_user_model()

from .models import Task, NotificationRecipient, Department

logger = logging.getLogger(__name__)


@shared_task
def send_notification_email(task_id, recipient_user_id, email_address_to_send_to, notification_type):
    """
    Sends a notification email for a specific task to a specific recipient.
    notification_type can be '20_days_out', '7_days_out', etc. for future expansion.
    """
    try:
        task = Task.objects.get(id=task_id)
        user = User.objects.get(id=recipient_user_id)

        notification_pref = NotificationRecipient.objects.filter(user=user).first()

        if not notification_pref or not notification_pref.receive_notifications:
            logger.info(
                f"Skipping email to {email_address_to_send_to} for task '{task.abr_task}' "
                f"as notifications are disabled for user {user.username}."
            )
            return False

        subject = f"Task Reminder: '{task.abr_task}' - Due {task.end_date.strftime('%Y-%m-%d')} ({notification_type.replace('_', ' ').title()} Reminder)"

        message_html = render_to_string('tasks_app/email/task_notification_email.html', {
            'task': task,
            'user': user,
            'site_url': settings.SITE_URL,
            'notification_type': notification_type,
            'days_remaining': (task.end_date - timezone.localdate()).days
        })

        from_email = settings.DEFAULT_FROM_EMAIL
        recipient_list = [email_address_to_send_to]

        send_mail(
            subject,
            '',
            from_email,
            recipient_list,
            html_message=message_html,
            fail_silently=False,
        )
        logger.info(
            f"Successfully sent email for task '{task.abr_task}' to {email_address_to_send_to} ({email_address_to_send_to}) ({notification_type})")
        return True
    except Task.DoesNotExist:
        logger.error(f"Task with ID {task_id} not found. Skipping email.")
        return False
    except User.DoesNotExist:
        logger.error(
            f"User with ID {recipient_user_id} not found for email {email_address_to_send_to}. Skipping email.")
        return False
    except Exception as e:
        logger.error(f"Error sending email for task {task_id} to {email_address_to_send_to}: {e}", exc_info=True)
        return False


@shared_task
def check_and_send_due_date_notifications_20_days_out():
    """
    Celery periodic task to check for tasks due in exactly 20 days and schedule email notifications.
    This task also marks the task as notified to prevent duplicate emails for this specific reminder.
    """
    logger.info(f"Running check_and_send_due_date_notifications_20_days_out at {timezone.now()}...")

    today = timezone.localdate()
    # Target date: exactly 20 days from today
    target_end_date = today + timedelta(days=20)

    tasks_to_notify = Task.objects.filter(
        status__in=['Not Started', 'In Progress', 'On Hold'],
        end_date=target_end_date,
        notified_20_days_out=False
    ).select_related('department').prefetch_related('owner')

    if not tasks_to_notify.exists():
        logger.info("No tasks found due in exactly 20 days that require notification.")
        return

    logger.info(f"Found {tasks_to_notify.count()} task(s) due in exactly 20 days for notification.")

    for task in tasks_to_notify:
        eligible_owners = task.owner.all()

        if not eligible_owners.exists():
            logger.warning(f"No owners found for task '{task.abr_task}' to send notifications to.")
            continue

        for owner in eligible_owners:
            notification_pref = NotificationRecipient.objects.filter(user=owner, receive_notifications=True).first()

            email_to_send_to = None
            if notification_pref and notification_pref.recipient_email:
                email_to_send_to = notification_pref.recipient_email
            elif owner.email:
                email_to_send_to = owner.email

            if email_to_send_to:
                # Using Celery's .delay() for async execution
                send_notification_email.delay(
                    task.id,
                    owner.id,
                    email_to_send_to,
                    '20_days_out'
                )
                logger.info(
                    f"Scheduled 20-day email for task '{task.abr_task}' to {email_to_send_to} (Owner: {owner.username})")
            else:
                logger.warning(
                    f"Skipping 20-day notification for task '{task.abr_task}' (Owner: {owner.username}) - no valid email address found in NotificationRecipient or User model.")

        task.notified_20_days_out = True
        task.save(update_fields=['notified_20_days_out'])

    logger.info("Finished scheduling 20-day notifications.")


def setup_periodic_tasks():
    """
    Sets up or updates the periodic task for daily 20-day notifications using django-celery-beat.
    """
    from django_celery_beat.models import PeriodicTask, CrontabSchedule
    import json

    schedule, created = CrontabSchedule.objects.get_or_create(
        minute='0',
        hour='8',  # Runs daily at 8:00 AM
        day_of_week='*',
        day_of_month='*',
        month_of_year='*',
    )

    task_name = 'Check and Send Due Date Notifications - 20 Days Out'
    periodic_task, created = PeriodicTask.objects.get_or_create(
        name=task_name,
        defaults={
            'task': 'tasks_app.tasks.check_and_send_due_date_notifications_20_days_out',
            'crontab': schedule,
            'enabled': True,
            'args': json.dumps([]),
            'kwargs': json.dumps({}),
            'one_off': False,
        }
    )

    if not created:
        periodic_task.crontab = schedule
        periodic_task.task = 'tasks_app.tasks.check_and_send_due_date_notifications_20_days_out'
        periodic_task.enabled = True
        periodic_task.save()
        logger.info(f"Updated existing periodic task: '{task_name}'")
    else:
        logger.info(f"Created new periodic task: '{task_name}'")