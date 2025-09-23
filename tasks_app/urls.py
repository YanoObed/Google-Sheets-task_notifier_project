# tasks_app/urls.py
from django.urls import path
from . import views

app_name = 'tasks_app'  # IMPORTANT: This defines the namespace for {% url %} tags

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/overview/', views.dashboard_overview, name='dashboard_overview'),
    # This path matches the 'department_name_param' in your views.py
    path('dashboard/<path:department_name_param>/', views.department_dashboard, name='department_dashboard'),
    path('add/', views.add_task, name='add_task'),
    path('settings/', views.notification_settings, name='notification_settings'),

    # IMPORTANT: This is the URL pattern for task_detail that was missing
    path('tasks/<int:pk>/', views.task_detail, name='task_detail'),
]