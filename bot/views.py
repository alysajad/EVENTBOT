"""
Django views for the Event Confirmation Bot.
Handles Twilio webhook events and provides status endpoints.
"""

import json
import logging
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.shortcuts import render

from bot.google_sheets import sheets_manager
from bot.twilio_utils import twilio_manager
from bot.models import EventLog, MessageStatus

logger = logging.getLogger('bot')


@csrf_exempt
@require_http_methods(["POST"])
def twilio_webhook(request):
    """
    Handle incoming WhatsApp messages from Twilio webhook.
    This endpoint processes user responses and updates Google Sheets accordingly.
    """
    try:
        # Extract data from the webhook
        message_body = request.POST.get('Body', '').strip()
        from_phone = request.POST.get('From', '')
        to_phone = request.POST.get('To', '')
        message_sid = request.POST.get('MessageSid', '')
        
        # Log the incoming webhook
        logger.info(f"Webhook received: From={from_phone}, Body='{message_body}', SID={message_sid}")
        
        # Validate webhook signature (optional but recommended for production)
        # signature = request.META.get('HTTP_X_TWILIO_SIGNATURE', '')
        # if not twilio_manager.validate_webhook_signature(request.POST.dict(), signature, request.build_absolute_uri()):
        #     logger.warning(f"Invalid webhook signature from {from_phone}")
        #     return HttpResponse(status=403)
        
        # Extract phone number (remove whatsapp: prefix)
        phone_number = twilio_manager.extract_phone_from_webhook(request.POST.dict())
        
        if not phone_number:
            logger.error("Could not extract phone number from webhook")
            return HttpResponse(status=400)
        
        # Find the registrant in Google Sheets
        registrant_data = sheets_manager.find_registrant_by_phone(phone_number)
        
        if not registrant_data:
            logger.warning(f"Received message from unknown phone number: {phone_number}")
            
            # Log this event
            EventLog.objects.create(
                level='WARNING',
                message=f'Received message from unknown phone number',
                phone_number=phone_number,
                operation='webhook_response'
            )
            
            # Respond politely but don't process
            return HttpResponse('<Response></Response>', content_type='application/xml')
        
        row, registrant = registrant_data
        name = registrant.get('Name', '').strip()
        current_status = registrant.get('Status', '').strip()
        
        # Interpret the response
        response_interpretation = twilio_manager.interpret_response(message_body)
        
        if response_interpretation is None:
            # Ambiguous response - log but don't update status
            logger.info(f"Ambiguous response from {name} ({phone_number}): '{message_body}'")
            
            EventLog.objects.create(
                level='INFO',
                message=f'Ambiguous response received: "{message_body}"',
                phone_number=phone_number,
                name=name,
                operation='webhook_response'
            )
            
            sheets_manager.log_info(
                f'Ambiguous response received: "{message_body}"',
                name=name,
                phone_number=phone_number,
                operation='webhook_response'
            )
            
            return HttpResponse('<Response></Response>', content_type='application/xml')
        
        # Process the clear YES/NO response
        if response_interpretation == 'YES':
            new_status = 'Confirmed'
            log_message = f'Confirmed attendance via WhatsApp'
            success_message = f'{name} confirmed attendance'
        else:  # 'NO'
            new_status = 'Declined'
            log_message = f'Declined attendance via WhatsApp'
            success_message = f'{name} declined attendance'
        
        # Update Google Sheets
        try:
            sheets_manager.update_registrant_status(
                row, 
                new_status, 
                timestamp_column='ResponseReceivedTimestamp'
            )
            
            # Update local database
            message_status, created = MessageStatus.objects.update_or_create(
                phone_number=phone_number,
                name=name,
                defaults={
                    'status': 'CONFIRMED' if response_interpretation == 'YES' else 'DECLINED',
                    'response_text': message_body
                }
            )
            
            # Log the successful update
            EventLog.objects.create(
                level='INFO',
                message=log_message,
                phone_number=phone_number,
                name=name,
                operation='webhook_response'
            )
            
            sheets_manager.log_info(
                log_message,
                name=name,
                phone_number=phone_number,
                operation='webhook_response'
            )
            
            logger.info(success_message)
            
        except Exception as e:
            error_message = f'Failed to update status for {name}: {str(e)}'
            logger.error(error_message)
            
            # Log the error
            EventLog.objects.create(
                level='ERROR',
                message=error_message,
                phone_number=phone_number,
                name=name,
                operation='webhook_response'
            )
            
            sheets_manager.log_error(
                error_message,
                name=name,
                phone_number=phone_number,
                operation='webhook_response'
            )
        
        # Return empty TwiML response (no auto-reply needed)
        return HttpResponse('<Response></Response>', content_type='application/xml')
    
    except Exception as e:
        logger.error(f'Webhook processing failed: {str(e)}')
        
        # Log the general error
        EventLog.objects.create(
            level='ERROR',
            message=f'Webhook processing failed: {str(e)}',
            operation='webhook_response'
        )
        
        return HttpResponse(status=500)


def status_view(request):
    """
    Provide a simple status page showing system health and statistics.
    """
    try:
        # Get basic statistics from local database
        stats = {
            'total_messages': MessageStatus.objects.count(),
            'pending': MessageStatus.objects.filter(status='PENDING').count(),
            'contacted': MessageStatus.objects.filter(status='CONTACTED').count(),
            'confirmed': MessageStatus.objects.filter(status='CONFIRMED').count(),
            'declined': MessageStatus.objects.filter(status='DECLINED').count(),
            'no_response': MessageStatus.objects.filter(status='NO_RESPONSE').count(),
        }
        
        # Get recent logs
        recent_logs = EventLog.objects.order_by('-created_at')[:10]
        
        # Check system health
        health_checks = {
            'google_sheets': False,
            'twilio': False,
        }
        
        # Test Google Sheets connection
        try:
            sheets_manager.get_registrants_worksheet()
            health_checks['google_sheets'] = True
        except Exception:
            pass
        
        # Test Twilio configuration
        try:
            from django.conf import settings
            if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN:
                health_checks['twilio'] = True
        except Exception:
            pass
        
        context = {
            'stats': stats,
            'recent_logs': recent_logs,
            'health_checks': health_checks,
        }
        
        # Return JSON response for API-like access
        if request.GET.get('format') == 'json':
            return JsonResponse(context, safe=False)
        
        # Return simple HTML response
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Event Confirmation Bot Status</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .stats {{ background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 10px 0; }}
                .health {{ background: #e8f5e8; padding: 15px; border-radius: 5px; margin: 10px 0; }}
                .error {{ background: #ffe8e8; }}
                .logs {{ background: #f0f8ff; padding: 15px; border-radius: 5px; margin: 10px 0; }}
                .log-entry {{ margin: 5px 0; padding: 5px; border-left: 3px solid #ccc; }}
                .log-error {{ border-left-color: #ff6b6b; }}
                .log-warning {{ border-left-color: #ffa500; }}
                .log-info {{ border-left-color: #4dabf7; }}
            </style>
        </head>
        <body>
            <h1>Event Confirmation Bot Status</h1>
            
            <div class="stats">
                <h2>Message Statistics</h2>
                <p><strong>Total Messages:</strong> {stats['total_messages']}</p>
                <p><strong>Pending:</strong> {stats['pending']}</p>
                <p><strong>Contacted:</strong> {stats['contacted']}</p>
                <p><strong>Confirmed:</strong> {stats['confirmed']}</p>
                <p><strong>Declined:</strong> {stats['declined']}</p>
                <p><strong>No Response:</strong> {stats['no_response']}</p>
            </div>
            
            <div class="health {'error' if not all(health_checks.values()) else ''}">
                <h2>System Health</h2>
                <p><strong>Google Sheets:</strong> {'✓ OK' if health_checks['google_sheets'] else '✗ FAILED'}</p>
                <p><strong>Twilio:</strong> {'✓ OK' if health_checks['twilio'] else '✗ FAILED'}</p>
            </div>
            
            <div class="logs">
                <h2>Recent Activity</h2>
                {''.join([f'<div class="log-entry log-{log.level.lower()}"><strong>{log.created_at.strftime("%Y-%m-%d %H:%M:%S")}</strong> [{log.level}] {log.message}</div>' for log in recent_logs]) or '<p>No recent activity.</p>'}
            </div>
            
            <p><em>Last updated: {recent_logs[0].created_at.strftime("%Y-%m-%d %H:%M:%S") if recent_logs else 'N/A'}</em></p>
        </body>
        </html>
        """
        
        return HttpResponse(html_content)
    
    except Exception as e:
        logger.error(f'Status view failed: {str(e)}')
        return JsonResponse({'error': str(e)}, status=500)