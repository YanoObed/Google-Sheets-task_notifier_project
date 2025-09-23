from django import forms
from .models import Task, NotificationRecipient, Department
from django.contrib.auth.models import User

class TaskForm(forms.ModelForm):
    # This allows multiple users to be selected for a task.
    # The `widget` makes it a multi-select dropdown, which is generally better
    # for ManyToMany fields than CheckboxSelectMultiple if there are many users.
    owner = forms.ModelMultipleChoiceField(
        queryset=User.objects.all().order_by('username'), # Get all users, ordered by username
        widget=forms.SelectMultiple(attrs={'class': 'form-control'}), # Bootstrap class for styling
        required=False, # Make it optional to assign an owner initially
        help_text="Select one or more owners for this task."
    )

    class Meta:
        model = Task # Associate this form with the Task model
        # Define the fields from the Task model that will appear in the form
        fields = [
            'abr_task', 'department', 'priority_level', 'task_unit',
            'owner', 'status', 'start_date', 'frequency', 'end_date',
            'milestone', 'deliverable', 'notes'
        ]
        # Widgets allow you to customize the HTML input type and add CSS classes
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'end_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'abr_task': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'priority_level': forms.Select(attrs={'class': 'form-control'}),
            'task_unit': forms.TextInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'frequency': forms.Select(attrs={'class': 'form-control'}),
            'milestone': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}), # Textarea for longer text
            'deliverable': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
        # Custom labels for form fields (optional)
        labels = {
            'abr_task': 'ABR Task',
            'task_unit': 'Task Unit (if different)',
        }

    # You can add custom validation methods here if needed, e.g., to ensure start_date <= end_date

class NotificationRecipientForm(forms.ModelForm):
    class Meta:
        model = NotificationRecipient # Associate with NotificationRecipient model
        fields = ['receive_notifications'] # Only one field for this form
        widgets = {
            'receive_notifications': forms.CheckboxInput(attrs={'class': 'form-check-input'}) # Bootstrap class
        }
        labels = {
            'receive_notifications': 'Receive email notifications for your tasks'
        }