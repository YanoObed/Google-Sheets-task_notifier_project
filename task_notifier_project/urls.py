# task_notifier_project/urls.py
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views # For login/logout

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('tasks_app.urls')), # This line includes your app's URLs
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    # ... other project-level URLs if you have them
]