from django.contrib import admin
from .models import EventLog, MessageStatus


@admin.register(EventLog)
class EventLogAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'level', 'message', 'name', 'phone_number', 'operation']
    list_filter = ['level', 'operation', 'created_at']
    search_fields = ['name', 'phone_number', 'message']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    
    def has_add_permission(self, request):
        return False  # Prevent manual addition of logs
    
    def has_change_permission(self, request, obj=None):
        return False  # Prevent editing of logs


@admin.register(MessageStatus)
class MessageStatusAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone_number', 'status', 'message_sent_at', 'response_received_at', 'updated_at']
    list_filter = ['status', 'message_sent_at', 'response_received_at']
    search_fields = ['name', 'phone_number', 'response_text']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-updated_at']