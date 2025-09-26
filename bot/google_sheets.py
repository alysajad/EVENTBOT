"""
Google Sheets utilities for the Event Confirmation Bot.
Handles all interactions with Google Sheets including reading registrants,
updating statuses, and logging errors.
"""

import re
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timezone

import gspread
from google.auth.service_account import Credentials
from django.conf import settings

logger = logging.getLogger('bot')


class GoogleSheetsManager:
    """
    Manages all Google Sheets operations for the event bot.
    """
    
    def __init__(self):
        self.client = None
        self.spreadsheet = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Google Sheets client with service account credentials."""
        try:
            if not settings.GOOGLE_SHEETS_SERVICE_ACCOUNT_FILE:
                raise ValueError("GOOGLE_SHEETS_SERVICE_ACCOUNT_FILE not configured")
            
            if not settings.GOOGLE_SHEETS_SPREADSHEET_ID:
                raise ValueError("GOOGLE_SHEETS_SPREADSHEET_ID not configured")
            
            # Define the scope for Google Sheets API
            scope = [
                'https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive'
            ]
            
            # Load credentials from service account file
            creds = Credentials.from_service_account_file(
                settings.GOOGLE_SHEETS_SERVICE_ACCOUNT_FILE,
                scopes=scope
            )
            
            # Initialize the client
            self.client = gspread.authorize(creds)
            self.spreadsheet = self.client.open_by_key(settings.GOOGLE_SHEETS_SPREADSHEET_ID)
            
            logger.info("Google Sheets client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Google Sheets client: {str(e)}")
            raise
    
    def get_registrants_worksheet(self):
        """Get or create the 'Registrants' worksheet."""
        try:
            worksheet = self.spreadsheet.worksheet('Registrants')
        except gspread.WorksheetNotFound:
            # Create the worksheet if it doesn't exist
            worksheet = self.spreadsheet.add_worksheet(title='Registrants', rows=1000, cols=10)
            # Add headers
            headers = ['Name', 'PhoneNumber', 'Status', 'MessageSentTimestamp', 'ResponseReceivedTimestamp']
            worksheet.append_row(headers)
            logger.info("Created 'Registrants' worksheet with headers")
        
        return worksheet
    
    def get_logs_worksheet(self):
        """Get or create the 'Logs' worksheet."""
        try:
            worksheet = self.spreadsheet.worksheet('Logs')
        except gspread.WorksheetNotFound:
            # Create the worksheet if it doesn't exist
            worksheet = self.spreadsheet.add_worksheet(title='Logs', rows=1000, cols=10)
            # Add headers
            headers = ['Timestamp', 'Level', 'Message', 'Name', 'PhoneNumber', 'Operation']
            worksheet.append_row(headers)
            logger.info("Created 'Logs' worksheet with headers")
        
        return worksheet
    
    def validate_phone_number(self, phone_number: str) -> bool:
        """
        Validate phone number format.
        Must match international format: +[country code][number]
        """
        if not phone_number:
            return False
        
        # Remove any whitespace
        phone_number = phone_number.strip()
        
        # Check if it matches the international format
        pattern = r'^\+[1-9]\d{1,14}$'
        return bool(re.match(pattern, phone_number))
    
    def get_valid_registrants(self) -> List[Dict]:
        """
        Get all valid registrants from the Google Sheet.
        Returns a list of dictionaries with registrant data.
        """
        worksheet = self.get_registrants_worksheet()
        
        try:
            # Get all records (excluding header row)
            records = worksheet.get_all_records()
            valid_registrants = []
            
            for i, record in enumerate(records, start=2):  # Start at row 2 (after header)
                name = record.get('Name', '').strip()
                phone_number = record.get('PhoneNumber', '').strip()
                status = record.get('Status', '').strip()
                
                # Skip if already processed
                if status in ['Confirmed', 'Declined', 'No Response']:
                    continue
                
                # Validate required fields
                if not name:
                    self.log_error(f"Row {i}: Missing name", name, phone_number, 'validation')
                    continue
                
                if not phone_number:
                    self.log_error(f"Row {i}: Missing phone number", name, phone_number, 'validation')
                    continue
                
                if not self.validate_phone_number(phone_number):
                    self.log_error(f"Row {i}: Invalid phone number format", name, phone_number, 'validation')
                    continue
                
                valid_registrants.append({
                    'row': i,
                    'name': name,
                    'phone_number': phone_number,
                    'status': status
                })
            
            logger.info(f"Found {len(valid_registrants)} valid registrants")
            return valid_registrants
            
        except Exception as e:
            logger.error(f"Error reading registrants: {str(e)}")
            raise
    
    def update_registrant_status(self, row: int, status: str, timestamp_column: str = 'MessageSentTimestamp'):
        """
        Update the status and timestamp for a specific registrant.
        """
        worksheet = self.get_registrants_worksheet()
        
        try:
            # Get current timestamp
            current_time = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
            
            # Update status (column C)
            worksheet.update_cell(row, 3, status)
            
            # Update timestamp (column D for MessageSentTimestamp, E for ResponseReceivedTimestamp)
            timestamp_col = 4 if timestamp_column == 'MessageSentTimestamp' else 5
            worksheet.update_cell(row, timestamp_col, current_time)
            
            # Apply color coding
            self._apply_color_coding(worksheet, row, status)
            
            logger.info(f"Updated row {row}: status='{status}', timestamp='{current_time}'")
            
        except Exception as e:
            logger.error(f"Error updating registrant status: {str(e)}")
            raise
    
    def _apply_color_coding(self, worksheet, row: int, status: str):
        """Apply color coding to the row based on status."""
        try:
            # Define colors based on status
            color_map = {
                'Confirmed': {'red': 0.8, 'green': 1.0, 'blue': 0.8},  # Light green
                'Declined': {'red': 1.0, 'green': 0.8, 'blue': 0.8},   # Light red
                'No Response': {'red': 1.0, 'green': 1.0, 'blue': 0.8}, # Light yellow
                'Contacted': {'red': 0.9, 'green': 0.9, 'blue': 1.0},  # Light blue
            }
            
            if status in color_map:
                color = color_map[status]
                # Apply color to the entire row
                worksheet.format(f"{row}:{row}", {
                    "backgroundColor": color
                })
                
        except Exception as e:
            logger.warning(f"Could not apply color coding: {str(e)}")
    
    def find_registrant_by_phone(self, phone_number: str) -> Optional[Tuple[int, Dict]]:
        """
        Find a registrant by phone number.
        Returns (row_number, registrant_data) if found, None otherwise.
        """
        worksheet = self.get_registrants_worksheet()
        
        try:
            records = worksheet.get_all_records()
            
            for i, record in enumerate(records, start=2):  # Start at row 2 (after header)
                if record.get('PhoneNumber', '').strip() == phone_number.strip():
                    return i, record
            
            return None
            
        except Exception as e:
            logger.error(f"Error finding registrant by phone: {str(e)}")
            return None
    
    def get_contacted_registrants_older_than_24h(self) -> List[Tuple[int, Dict]]:
        """
        Get registrants who were contacted more than 24 hours ago but haven't responded.
        """
        worksheet = self.get_registrants_worksheet()
        
        try:
            records = worksheet.get_all_records()
            old_contacts = []
            current_time = datetime.now(timezone.utc)
            
            for i, record in enumerate(records, start=2):  # Start at row 2 (after header)
                status = record.get('Status', '').strip()
                message_sent_timestamp = record.get('MessageSentTimestamp', '').strip()
                
                if status == 'Contacted' and message_sent_timestamp:
                    try:
                        # Parse the timestamp
                        sent_time = datetime.strptime(
                            message_sent_timestamp.replace(' UTC', ''),
                            '%Y-%m-%d %H:%M:%S'
                        ).replace(tzinfo=timezone.utc)
                        
                        # Check if more than 24 hours have passed
                        time_diff = current_time - sent_time
                        if time_diff.total_seconds() > 24 * 3600:  # 24 hours in seconds
                            old_contacts.append((i, record))
                            
                    except ValueError as e:
                        logger.warning(f"Could not parse timestamp '{message_sent_timestamp}': {str(e)}")
            
            logger.info(f"Found {len(old_contacts)} registrants contacted >24h ago")
            return old_contacts
            
        except Exception as e:
            logger.error(f"Error getting old contacted registrants: {str(e)}")
            return []
    
    def log_error(self, message: str, name: str = '', phone_number: str = '', operation: str = ''):
        """Log an error to the 'Logs' worksheet."""
        logs_worksheet = self.get_logs_worksheet()
        
        try:
            timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
            logs_worksheet.append_row([timestamp, 'ERROR', message, name, phone_number, operation])
            logger.error(f"Logged error: {message}")
            
        except Exception as e:
            logger.error(f"Failed to log error to Google Sheets: {str(e)}")
    
    def log_info(self, message: str, name: str = '', phone_number: str = '', operation: str = ''):
        """Log an info message to the 'Logs' worksheet."""
        logs_worksheet = self.get_logs_worksheet()
        
        try:
            timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
            logs_worksheet.append_row([timestamp, 'INFO', message, name, phone_number, operation])
            logger.info(f"Logged info: {message}")
            
        except Exception as e:
            logger.warning(f"Failed to log info to Google Sheets: {str(e)}")


# Global instance to be used across the application
sheets_manager = GoogleSheetsManager()