# tasks_app/models.py
from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone # Import timezone for potential default values or future use

# Department Model
class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

# Task Model
class Task(models.Model):
    PRIORITY_CHOICES = [
        ('Critical', 'Critical'), ('High', 'High'), ('Medium', 'Medium'), ('Low', 'Low'),
    ]
    STATUS_CHOICES = [
        ('Not Started', 'Not Started'), ('In Progress', 'In Progress'),
        ('Completed', 'Completed'), ('On Hold', 'On Hold'),
        # Added 'Cancelled' for completeness, as it's a common status and was in prior discussions
        ('Cancelled', 'Cancelled')
    ]
    FREQUENCY_CHOICES = [
        ('N/A', 'N/A'), ('Daily', 'Daily'), ('Weekly', 'Weekly'), ('Monthly', 'Monthly'),
        ('Quarterly', 'Quarterly'), ('Annual', 'Annual'), ('Semi-Annual', 'Semi-Annual'),
        ('Interim', 'Interim'), ('Final', 'Final'),
    ]

    abr_task = models.CharField(max_length=255)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='tasks')
    priority_level = models.CharField(max_length=20, choices=PRIORITY_CHOICES)
    task_unit = models.CharField(max_length=255, blank=True, null=True)
    owner = models.ManyToManyField(User, related_name='owned_tasks')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Not Started')
    start_date = models.DateField()
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default='N/A')
    end_date = models.DateField()
    milestone = models.TextField(blank=True, null=True)
    deliverable = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    # NEW FIELD FOR 20-DAY NOTIFICATION TRACKING
    notified_20_days_out = models.BooleanField(default=False)

    class Meta:
        ordering = ['end_date', 'priority_level']
        # IMPORTANT: If 'ABR Task' combined with 'Department' is truly unique
        # uncomment the line below to prevent duplicates when importing data.
        # unique_together = ('abr_task', 'department')


    def __str__(self):
        return f"{self.abr_task} ({self.department.name})"

    def get_absolute_url(self):
        return reverse('tasks_app:task_detail', args=[str(self.id)])


# NotificationRecipient Model
class NotificationRecipient(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_recipient')
    receive_notifications = models.BooleanField(default=True) # User can opt-in/out

    # NEW FIELD TO STORE THE SPECIFIC NOTIFICATION EMAIL ADDRESS
    # This is HIGHLY RECOMMENDED as it allows the notification email to be
    # different from the user's primary login email.
    recipient_email = models.EmailField(max_length=254, blank=True, null=True)

    def save(self, *args, **kwargs):
        # If recipient_email is not explicitly set, try to use the user's primary email
        if not self.recipient_email and self.user and self.user.email:
            self.recipient_email = self.user.email
        super().save(*args, **kwargs)

    def __str__(self):
        # Includes recipient email for easier debugging in admin
        return f"{self.user.username} - {'Receiving' if self.receive_notifications else 'Not Receiving'} Notifications ({self.recipient_email or 'No Email Set'})"