# tasks_app/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Count, Q
from .models import Task, Department, NotificationRecipient
from .forms import TaskForm, NotificationRecipientForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from datetime import date, timedelta
import json
from urllib.parse import unquote
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger # <-- ADD THIS IMPORT

@login_required
def home(request):
    """Landing page showing current user's tasks due in 20 days or less."""
    today = date.today()
    due_within_20_days = today + timedelta(days=20)

    my_upcoming_tasks = Task.objects.filter(
        Q(owner=request.user),
        Q(end_date__gte=today),
        Q(end_date__lte=due_within_20_days),
        ~Q(status='Completed')
    ).order_by('end_date', 'priority_level')

    return render(request, 'tasks_app/home.html', {'my_upcoming_tasks': my_upcoming_tasks})

@login_required
def dashboard_overview(request):
    """Overview of all departments with links to their dashboards."""
    departments = Department.objects.all().order_by('name')
    context = {
        'departments': departments,
    }
    return render(request, 'tasks_app/dashboard_overview.html', context)

@login_required
def department_dashboard(request, department_name_param):
    """
    Generic dashboard view for any department, displaying charts and tasks.
    """
    department_name_actual = unquote(department_name_param)

    try:
        department = get_object_or_404(Department, name=department_name_actual)
    except Exception as e:
        messages.error(request, f"Department '{department_name_actual}' not found. Error: {e}")
        return redirect('tasks_app:dashboard_overview')

    department_tasks_queryset = department.tasks.all() # Use a queryset variable for pagination

    # --- Pagination Logic for the Task Table ---
    paginator = Paginator(department_tasks_queryset.order_by('end_date', 'priority_level'), 10) # Show 10 tasks per page
    page = request.GET.get('page') # Get the page number from the URL query parameter (e.g., ?page=2)

    try:
        tasks = paginator.page(page) # Get the Page object for the requested page
    except PageNotAnInteger:
        # If page is not an integer, deliver first page.
        tasks = paginator.page(1)
    except EmptyPage:
        # If page is out of range (e.g., 9999), deliver last page of results.
        tasks = paginator.page(paginator.num_pages)
    # --- End Pagination Logic ---


    # Data for charts (using json.dumps for explicit JSON string passing)
    priority_data = list(department_tasks_queryset.values('priority_level').annotate(count=Count('priority_level')).order_by('priority_level'))
    status_data = list(department_tasks_queryset.values('status').annotate(count=Count('status')).order_by('status'))

    milestone_data = list(
        department_tasks_queryset.exclude(milestone__isnull=True)
                                 .exclude(milestone__exact='')
                                 .values('milestone')
                                 .annotate(count=Count('milestone'))
                                 .order_by('milestone')
    )

    context = {
        'department_name': department.name,
        'tasks': tasks, # Pass the paginated 'tasks' object to the template
        'priority_data_json': json.dumps(priority_data),
        'status_data_json': json.dumps(status_data),
        'milestone_data_json': json.dumps(milestone_data),
    }
    return render(request, 'tasks_app/department_dashboard.html', context)

@login_required
def task_detail(request, pk):
    """Displays details of a single task."""
    task = get_object_or_404(Task, pk=pk)
    context = {
        'task': task
    }
    return render(request, 'tasks_app/task_detail.html', context)

@login_required
def add_task(request):
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save()
            messages.success(request, f'Task "{task.abr_task}" added successfully!')
            return redirect('tasks_app:home')
        else:
            messages.error(request, 'Error adding task. Please correct the errors below.')
    else:
        form = TaskForm()
    return render(request, 'tasks_app/add_task.html', {'form': form})

@login_required
def notification_settings(request):
    recipient, created = NotificationRecipient.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = NotificationRecipientForm(request.POST, instance=recipient)
        if form.is_valid():
            form.save()
            messages.success(request, 'Notification settings updated successfully!')
            return redirect('tasks_app:home')
        else:
            messages.error(request, 'Error updating notification settings.')
    else:
        form = NotificationRecipientForm(instance=recipient)

    context = {
        'form': form,
        'current_user_email': request.user.email,
        'has_email': bool(request.user.email)
    }
    return render(request, 'tasks_app/notification_settings.html', context)