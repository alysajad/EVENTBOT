"""
Django management command to start the WhatsApp outreach process.
This command reads registrants from Google Sheets and sends confirmation messages.
"""

import logging
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from bot.google_sheets import sheets_manager
from bot.twilio_utils import twilio_manager
from bot.models import EventLog, MessageStatus

logger = logging.getLogger('bot')


class Command(BaseCommand):
    help = 'Start WhatsApp outreach to event registrants'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--event-name',
            type=str,
            help='Name of the event (overrides settings.EVENT_NAME)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Perform a dry run without actually sending messages',
        )
        parser.add_argument(
            '--limit',
            type=int,
            help='Limit the number of messages to send (for testing)',
        )
    
    def handle(self, *args, **options):
        """Main command handler."""
        try:
            self.stdout.write(
                self.style.SUCCESS('Starting WhatsApp Event Confirmation Outreach')
            )
            
            # Get event name
            event_name = options.get('event_name') or settings.EVENT_NAME
            dry_run = options.get('dry_run', False)
            limit = options.get('limit')
            
            if dry_run:
                self.stdout.write(
                    self.style.WARNING('DRY RUN MODE: No messages will be sent')
                )
            
            self.stdout.write(f'Event: {event_name}')
            
            # Get valid registrants from Google Sheets
            self.stdout.write('Fetching registrants from Google Sheets...')
            registrants = sheets_manager.get_valid_registrants()
            
            if not registrants:
                self.stdout.write(
                    self.style.WARNING('No valid registrants found to contact.')
                )
                return
            
            # Apply limit if specified
            if limit and limit > 0:
                registrants = registrants[:limit]
                self.stdout.write(f'Limited to first {limit} registrants')
            
            self.stdout.write(f'Found {len(registrants)} registrants to contact')
            
            # Send messages
            sent_count = 0
            failed_count = 0
            
            for registrant in registrants:
                row = registrant['row']
                name = registrant['name']
                phone_number = registrant['phone_number']
                
                self.stdout.write(f'Processing: {name} ({phone_number})')
                
                try:
                    if not dry_run:
                        # Send WhatsApp message
                        success = twilio_manager.send_confirmation_message(
                            phone_number, name, event_name
                        )
                        
                        if success:
                            # Update Google Sheets status
                            sheets_manager.update_registrant_status(row, 'Contacted')
                            
                            # Update local database
                            message_status, created = MessageStatus.objects.update_or_create(
                                phone_number=phone_number,
                                name=name,
                                defaults={
                                    'status': 'CONTACTED',
                                    'message_sent_at': None  # Will be set by Django
                                }
                            )
                            
                            # Log success
                            EventLog.objects.create(
                                level='INFO',
                                message=f'Message sent successfully to {name}',
                                phone_number=phone_number,
                                name=name,
                                operation='send_message'
                            )
                            
                            sheets_manager.log_info(
                                f'Message sent successfully',
                                name=name,
                                phone_number=phone_number,
                                operation='send_message'
                            )
                            
                            sent_count += 1
                            self.stdout.write(
                                self.style.SUCCESS(f'  ✓ Message sent to {name}')
                            )
                        else:
                            # Log failure
                            EventLog.objects.create(
                                level='ERROR',
                                message=f'Failed to send message to {name}',
                                phone_number=phone_number,
                                name=name,
                                operation='send_message'
                            )
                            
                            sheets_manager.log_error(
                                f'Failed to send message',
                                name=name,
                                phone_number=phone_number,
                                operation='send_message'
                            )
                            
                            failed_count += 1
                            self.stdout.write(
                                self.style.ERROR(f'  ✗ Failed to send message to {name}')
                            )
                    else:
                        # Dry run mode
                        self.stdout.write(
                            self.style.SUCCESS(f'  ✓ Would send message to {name}')
                        )
                        sent_count += 1
                
                except Exception as e:
                    logger.error(f'Error processing {name} ({phone_number}): {str(e)}')
                    
                    # Log the error
                    EventLog.objects.create(
                        level='ERROR',
                        message=f'Error processing registrant: {str(e)}',
                        phone_number=phone_number,
                        name=name,
                        operation='send_message'
                    )
                    
                    sheets_manager.log_error(
                        f'Error processing registrant: {str(e)}',
                        name=name,
                        phone_number=phone_number,
                        operation='send_message'
                    )
                    
                    failed_count += 1
                    self.stdout.write(
                        self.style.ERROR(f'  ✗ Error processing {name}: {str(e)}')
                    )
            
            # Summary
            self.stdout.write('\n' + '='*50)
            self.stdout.write(
                self.style.SUCCESS(f'Outreach completed!')
            )
            self.stdout.write(f'Messages sent: {sent_count}')
            self.stdout.write(f'Failures: {failed_count}')
            self.stdout.write(f'Total processed: {sent_count + failed_count}')
            
            if not dry_run:
                self.stdout.write('\nNext steps:')
                self.stdout.write('1. Ensure your webhook server is running to receive responses')
                self.stdout.write('2. Monitor the Google Sheets for response updates')
                self.stdout.write('3. Run the cleanup command after 24 hours to mark non-responders')
        
        except Exception as e:
            logger.error(f'Command failed: {str(e)}')
            raise CommandError(f'Command failed: {str(e)}')