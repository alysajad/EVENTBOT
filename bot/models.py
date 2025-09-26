from django.db import models
from django.utils import timezone


class EventLog(models.Model):
    """
    Model to store logs for events and errors during bot operations.
    This provides a local backup/audit trail alongside Google Sheets.
    """
    LEVEL_CHOICES = [
        ('INFO', 'Info'),
        ('WARNING', 'Warning'),
        ('ERROR', 'Error'),
    ]
    
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, default='INFO')
    message = models.TextField()
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    name = models.CharField(max_length=255, blank=True, null=True)
    operation = models.CharField(max_length=50, blank=True, null=True)  # e.g., 'send_message', 'webhook_response'
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"[{self.level}] {self.message[:50]}..."


class MessageStatus(models.Model):
    """
    Model to track message statuses locally (optional backup to Google Sheets)
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('CONTACTED', 'Contacted'),
        ('CONFIRMED', 'Confirmed'),
        ('DECLINED', 'Declined'),
        ('NO_RESPONSE', 'No Response'),
    ]
    
    phone_number = models.CharField(max_length=20)
    name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    message_sent_at = models.DateTimeField(blank=True, null=True)
    response_received_at = models.DateTimeField(blank=True, null=True)
    response_text = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['phone_number', 'name']
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.name} ({self.phone_number}) - {self.status}"