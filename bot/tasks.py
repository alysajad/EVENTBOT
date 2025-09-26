"""
Celery tasks for the Event Confirmation Bot.
Contains periodic tasks and background operations.
"""

import logging
from celery import shared_task
from django.core.management import call_command

logger = logging.getLogger('bot')


@shared_task
def cleanup_no_response_task():
    """
    Periodic task to mark non-responsive registrants as "No Response".
    This task is scheduled to run every hour via Celery Beat.
    """
    try:
        logger.info("Starting scheduled cleanup of non-responsive registrants")
        
        # Call the Django management command
        call_command('cleanup_no_response')
        
        logger.info("Scheduled cleanup completed successfully")
        return "Cleanup task completed successfully"
        
    except Exception as e:
        logger.error(f"Scheduled cleanup task failed: {str(e)}")
        return f"Cleanup task failed: {str(e)}"


@shared_task
def send_outreach_messages_task(event_name=None, limit=None):
    """
    Background task to send outreach messages.
    This can be used to send messages asynchronously.
    """
    try:
        logger.info("Starting background outreach task")
        
        # Build command arguments
        args = ['start_outreach']
        if event_name:
            args.extend(['--event-name', event_name])
        if limit:
            args.extend(['--limit', str(limit)])
        
        # Call the Django management command
        call_command(*args)
        
        logger.info("Background outreach task completed successfully")
        return "Outreach task completed successfully"
        
    except Exception as e:
        logger.error(f"Background outreach task failed: {str(e)}")
        return f"Outreach task failed: {str(e)}"