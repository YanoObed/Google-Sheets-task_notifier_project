from django.contrib import admin
from .models import Department, Task, NotificationRecipient


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('abr_task', 'department', 'priority_level', 'status', 'end_date', 'display_owners')
    list_filter = ('department', 'priority_level', 'status', 'frequency', 'owner')
    search_fields = ('abr_task', 'milestone', 'deliverable', 'notes')
    date_hierarchy = 'end_date'
    filter_horizontal = ('owner',)  # Improves multi-select for ManyToMany

    def display_owners(self, obj):
        return ", ".join([owner.username for owner in obj.owner.all()])

    display_owners.short_description = 'Owners'


@admin.register(NotificationRecipient)
class NotificationRecipientAdmin(admin.ModelAdmin):
    list_display = ('user', 'receive_notifications')
    list_filter = ('receive_notifications',)
    search_fields = ('user__username', 'user__email')


from django.contrib import admin

# Register your models here.
