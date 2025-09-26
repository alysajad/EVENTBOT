"""
Django management command to check the status of the event confirmation system.
Provides a summary of registrant statuses and system health.
"""

import logging
from django.core.management.base import BaseCommand
from django.conf import settings

from bot.google_sheets import sheets_manager
from bot.models import EventLog, MessageStatus

logger = logging.getLogger('bot')


class Command(BaseCommand):
    help = 'Check the status of the event confirmation system'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--show-logs',
            action='store_true',
            help='Show recent log entries',
        )
        parser.add_argument(
            '--log-limit',
            type=int,
            default=10,
            help='Number of recent log entries to show (default: 10)',
        )
    
    def handle(self, *args, **options):
        """Main command handler."""
        try:
            self.stdout.write(
                self.style.SUCCESS('Event Confirmation System Status')
            )
            self.stdout.write('='*50)
            
            # System configuration
            self.stdout.write('\nSystem Configuration:')
            self.stdout.write(f'Event Name: {settings.EVENT_NAME}')
            self.stdout.write(f'Google Sheets ID: {settings.GOOGLE_SHEETS_SPREADSHEET_ID or "Not configured"}')
            self.stdout.write(f'Twilio WhatsApp From: {settings.TWILIO_WHATSAPP_FROM}')
            
            # Test connections
            self.stdout.write('\nConnection Tests:')
            
            # Test Google Sheets connection
            try:
                worksheet = sheets_manager.get_registrants_worksheet()
                self.stdout.write(
                    self.style.SUCCESS('✓ Google Sheets connection: OK')
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Google Sheets connection: FAILED - {str(e)}')
                )
            
            # Test Twilio connection (this would require an actual API call)
            try:
                if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN:
                    self.stdout.write(
                        self.style.SUCCESS('✓ Twilio credentials: Configured')
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR('✗ Twilio credentials: Not configured')
                    )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Twilio connection: FAILED - {str(e)}')
                )
            
            # Get registrant statistics from Google Sheets
            self.stdout.write('\nRegistrant Statistics (Google Sheets):')
            try:
                worksheet = sheets_manager.get_registrants_worksheet()
                records = worksheet.get_all_records()
                
                status_counts = {
                    'Total': len(records),
                    'Pending': 0,
                    'Contacted': 0,
                    'Confirmed': 0,
                    'Declined': 0,
                    'No Response': 0,
                    'Invalid': 0
                }
                
                for record in records:
                    status = record.get('Status', '').strip()
                    name = record.get('Name', '').strip()
                    phone = record.get('PhoneNumber', '').strip()
                    
                    if not name or not phone:
                        status_counts['Invalid'] += 1
                    elif status in status_counts:
                        status_counts[status] += 1
                    elif not status:
                        status_counts['Pending'] += 1
                    else:
                        status_counts['Pending'] += 1  # Unknown status treated as pending
                
                for status, count in status_counts.items():
                    if status == 'Total':
                        self.stdout.write(f'{status}: {count}')
                    elif count > 0:
                        if status in ['Confirmed']:
                            self.stdout.write(
                                self.style.SUCCESS(f'{status}: {count}')
                            )
                        elif status in ['Declined', 'No Response', 'Invalid']:
                            self.stdout.write(
                                self.style.ERROR(f'{status}: {count}')
                            )
                        else:
                            self.stdout.write(
                                self.style.WARNING(f'{status}: {count}')
                            )
                    else:
                        self.stdout.write(f'{status}: {count}')
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error reading registrant statistics: {str(e)}')
                )
            
            # Get local database statistics
            self.stdout.write('\nLocal Database Statistics:')
            try:
                total_messages = MessageStatus.objects.count()
                status_counts_local = {
                    'Total Messages': total_messages,
                    'Pending': MessageStatus.objects.filter(status='PENDING').count(),
                    'Contacted': MessageStatus.objects.filter(status='CONTACTED').count(),
                    'Confirmed': MessageStatus.objects.filter(status='CONFIRMED').count(),
                    'Declined': MessageStatus.objects.filter(status='DECLINED').count(),
                    'No Response': MessageStatus.objects.filter(status='NO_RESPONSE').count(),
                }
                
                for status, count in status_counts_local.items():
                    if count > 0 or status == 'Total Messages':
                        if status in ['Confirmed']:
                            self.stdout.write(
                                self.style.SUCCESS(f'{status}: {count}')
                            )
                        elif status in ['Declined', 'No Response']:
                            self.stdout.write(
                                self.style.ERROR(f'{status}: {count}')
                            )
                        else:
                            self.stdout.write(f'{status}: {count}')
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error reading local database statistics: {str(e)}')
                )
            
            # Show recent logs if requested
            if options.get('show_logs'):
                log_limit = options.get('log_limit', 10)
                self.stdout.write(f'\nRecent Log Entries (Last {log_limit}):')
                try:
                    recent_logs = EventLog.objects.order_by('-created_at')[:log_limit]
                    
                    if recent_logs:
                        for log in recent_logs:
                            timestamp = log.created_at.strftime('%Y-%m-%d %H:%M:%S')
                            if log.level == 'ERROR':
                                self.stdout.write(
                                    self.style.ERROR(f'[{timestamp}] {log.level}: {log.message}')
                                )
                            elif log.level == 'WARNING':
                                self.stdout.write(
                                    self.style.WARNING(f'[{timestamp}] {log.level}: {log.message}')
                                )
                            else:
                                self.stdout.write(f'[{timestamp}] {log.level}: {log.message}')
                    else:
                        self.stdout.write('No log entries found.')
                        
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f'Error reading log entries: {str(e)}')
                    )
            
            # Health recommendations
            self.stdout.write('\nRecommendations:')
            if not settings.GOOGLE_SHEETS_SERVICE_ACCOUNT_FILE:
                self.stdout.write(
                    self.style.ERROR('⚠ Configure GOOGLE_SHEETS_SERVICE_ACCOUNT_FILE')
                )
            if not settings.GOOGLE_SHEETS_SPREADSHEET_ID:
                self.stdout.write(
                    self.style.ERROR('⚠ Configure GOOGLE_SHEETS_SPREADSHEET_ID')
                )
            if not settings.TWILIO_ACCOUNT_SID or not settings.TWILIO_AUTH_TOKEN:
                self.stdout.write(
                    self.style.ERROR('⚠ Configure Twilio credentials')
                )
            
            self.stdout.write('\nCommands:')
            self.stdout.write('• Start outreach: python manage.py start_outreach')
            self.stdout.write('• Cleanup non-responders: python manage.py cleanup_no_response')
            self.stdout.write('• Run webhook server: python manage.py runserver 0.0.0.0:8000')
        
        except Exception as e:
            logger.error(f'Status command failed: {str(e)}')
            self.stdout.write(
                self.style.ERROR(f'Status command failed: {str(e)}')
            )