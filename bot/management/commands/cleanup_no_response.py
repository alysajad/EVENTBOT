"""
Django management command to process non-responsive registrants.
This command marks registrants as "No Response" if they haven't replied after 24 hours.
"""

import logging
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta

from bot.google_sheets import sheets_manager
from bot.models import EventLog, MessageStatus

logger = logging.getLogger('bot')


class Command(BaseCommand):
    help = 'Mark non-responsive registrants as "No Response" after 24 hours'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Perform a dry run without actually updating statuses',
        )
        parser.add_argument(
            '--hours',
            type=int,
            default=24,
            help='Number of hours to wait before marking as "No Response" (default: 24)',
        )
    
    def handle(self, *args, **options):
        """Main command handler."""
        try:
            self.stdout.write(
                self.style.SUCCESS('Processing Non-Responsive Registrants')
            )
            
            dry_run = options.get('dry_run', False)
            hours_threshold = options.get('hours', 24)
            
            if dry_run:
                self.stdout.write(
                    self.style.WARNING('DRY RUN MODE: No statuses will be updated')
                )
            
            self.stdout.write(f'Checking for contacts older than {hours_threshold} hours')
            
            # Get registrants who were contacted more than the threshold hours ago
            old_contacts = sheets_manager.get_contacted_registrants_older_than_24h()
            
            if not old_contacts:
                self.stdout.write(
                    self.style.SUCCESS('No non-responsive registrants found.')
                )
                return
            
            self.stdout.write(f'Found {len(old_contacts)} non-responsive registrants')
            
            # Process each non-responsive registrant
            updated_count = 0
            failed_count = 0
            
            for row, registrant in old_contacts:
                name = registrant.get('Name', '').strip()
                phone_number = registrant.get('PhoneNumber', '').strip()
                
                self.stdout.write(f'Processing: {name} ({phone_number})')
                
                try:
                    if not dry_run:
                        # Update status in Google Sheets
                        sheets_manager.update_registrant_status(row, 'No Response')
                        
                        # Update local database
                        try:
                            message_status = MessageStatus.objects.get(
                                phone_number=phone_number,
                                name=name
                            )
                            message_status.status = 'NO_RESPONSE'
                            message_status.save()
                        except MessageStatus.DoesNotExist:
                            # Create a new record if it doesn't exist
                            MessageStatus.objects.create(
                                phone_number=phone_number,
                                name=name,
                                status='NO_RESPONSE'
                            )
                        
                        # Log the update
                        EventLog.objects.create(
                            level='INFO',
                            message=f'Marked as "No Response" due to no reply after {hours_threshold} hours',
                            phone_number=phone_number,
                            name=name,
                            operation='cleanup_no_response'
                        )
                        
                        sheets_manager.log_info(
                            f'Marked as "No Response" - no reply after {hours_threshold} hours',
                            name=name,
                            phone_number=phone_number,
                            operation='cleanup_no_response'
                        )
                        
                        updated_count += 1
                        self.stdout.write(
                            self.style.SUCCESS(f'  ✓ Updated {name} to "No Response"')
                        )
                    else:
                        # Dry run mode
                        self.stdout.write(
                            self.style.SUCCESS(f'  ✓ Would update {name} to "No Response"')
                        )
                        updated_count += 1
                
                except Exception as e:
                    logger.error(f'Error processing {name} ({phone_number}): {str(e)}')
                    
                    # Log the error
                    EventLog.objects.create(
                        level='ERROR',
                        message=f'Error updating status to "No Response": {str(e)}',
                        phone_number=phone_number,
                        name=name,
                        operation='cleanup_no_response'
                    )
                    
                    sheets_manager.log_error(
                        f'Error updating status to "No Response": {str(e)}',
                        name=name,
                        phone_number=phone_number,
                        operation='cleanup_no_response'
                    )
                    
                    failed_count += 1
                    self.stdout.write(
                        self.style.ERROR(f'  ✗ Error processing {name}: {str(e)}')
                    )
            
            # Summary
            self.stdout.write('\n' + '='*50)
            self.stdout.write(
                self.style.SUCCESS('Non-response cleanup completed!')
            )
            self.stdout.write(f'Registrants updated: {updated_count}')
            self.stdout.write(f'Failures: {failed_count}')
            self.stdout.write(f'Total processed: {updated_count + failed_count}')
            
            if not dry_run and updated_count > 0:
                self.stdout.write('\nThese registrants have been marked as "No Response" (Yellow)')
        
        except Exception as e:
            logger.error(f'Command failed: {str(e)}')
            self.stdout.write(
                self.style.ERROR(f'Command failed: {str(e)}')
            )