"""
Twilio WhatsApp utilities for the Event Confirmation Bot.
Handles sending WhatsApp messages and processing incoming responses.
"""

import re
import logging
from typing import Optional

from twilio.rest import Client
from twilio.base.exceptions import TwilioException
from django.conf import settings

logger = logging.getLogger('bot')


class TwilioWhatsAppManager:
    """
    Manages all Twilio WhatsApp operations for the event bot.
    """
    
    def __init__(self):
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Twilio client with account credentials."""
        try:
            if not settings.TWILIO_ACCOUNT_SID:
                raise ValueError("TWILIO_ACCOUNT_SID not configured")
            
            if not settings.TWILIO_AUTH_TOKEN:
                raise ValueError("TWILIO_AUTH_TOKEN not configured")
            
            self.client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            
            logger.info("Twilio WhatsApp client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Twilio client: {str(e)}")
            raise
    
    def send_confirmation_message(self, to_phone: str, name: str, event_name: str = None) -> bool:
        """
        Send a WhatsApp confirmation message to a registrant.
        
        Args:
            to_phone: The recipient's phone number (with country code)
            name: The recipient's name
            event_name: The event name (defaults to settings.EVENT_NAME)
        
        Returns:
            bool: True if message was sent successfully, False otherwise
        """
        if not event_name:
            event_name = settings.EVENT_NAME
        
        try:
            # Format the message using the template
            message_body = settings.WHATSAPP_MESSAGE_TEMPLATE.format(
                name=name,
                event_name=event_name
            )
            
            # Ensure phone number is in WhatsApp format
            if not to_phone.startswith('whatsapp:'):
                to_phone = f'whatsapp:{to_phone}'
            
            # Send the message
            message = self.client.messages.create(
                body=message_body,
                from_=settings.TWILIO_WHATSAPP_FROM,
                to=to_phone
            )
            
            logger.info(f"Message sent successfully to {to_phone}. Message SID: {message.sid}")
            return True
            
        except TwilioException as e:
            logger.error(f"Twilio error sending message to {to_phone}: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending message to {to_phone}: {str(e)}")
            return False
    
    def interpret_response(self, message_body: str) -> Optional[str]:
        """
        Interpret a WhatsApp response message to determine YES/NO.
        
        Args:
            message_body: The text content of the received message
        
        Returns:
            str: 'YES', 'NO', or None if ambiguous
        """
        if not message_body:
            return None
        
        # Clean up the message
        message = message_body.strip().lower()
        
        # Define positive responses
        positive_patterns = [
            r'^(yes|y|yep|yeah|ok|okay|sure|confirm|confirmed|attending|attend|coming|count me in)$',
            r'^(si|sí|oui|ja|da)$',  # Some international variations
        ]
        
        # Define negative responses
        negative_patterns = [
            r'^(no|n|nope|nah|cancel|cancelled|not coming|can\'?t make it|unable|decline|declined)$',
            r'^(non|nein|nie|não)$',  # Some international variations
        ]
        
        # Check for positive responses
        for pattern in positive_patterns:
            if re.match(pattern, message):
                return 'YES'
        
        # Check for negative responses
        for pattern in negative_patterns:
            if re.match(pattern, message):
                return 'NO'
        
        # If no clear match, return None (ambiguous)
        logger.info(f"Ambiguous response received: '{message_body}'")
        return None
    
    def extract_phone_from_webhook(self, webhook_data: dict) -> Optional[str]:
        """
        Extract the sender's phone number from Twilio webhook data.
        
        Args:
            webhook_data: The webhook data from Twilio
        
        Returns:
            str: The phone number without 'whatsapp:' prefix, or None if not found
        """
        try:
            from_number = webhook_data.get('From', '')
            
            if from_number.startswith('whatsapp:'):
                # Remove the 'whatsapp:' prefix
                return from_number[9:]
            
            return from_number if from_number else None
            
        except Exception as e:
            logger.error(f"Error extracting phone from webhook: {str(e)}")
            return None
    
    def validate_webhook_signature(self, request_data: dict, signature: str, url: str) -> bool:
        """
        Validate that the webhook request is actually from Twilio.
        
        Args:
            request_data: The POST data from the webhook
            signature: The X-Twilio-Signature header value
            url: The full URL of the webhook endpoint
        
        Returns:
            bool: True if signature is valid, False otherwise
        """
        try:
            from twilio.request_validator import RequestValidator
            
            validator = RequestValidator(settings.TWILIO_AUTH_TOKEN)
            return validator.validate(url, request_data, signature)
            
        except Exception as e:
            logger.error(f"Error validating webhook signature: {str(e)}")
            return False
    
    def get_message_status(self, message_sid: str) -> Optional[str]:
        """
        Get the delivery status of a sent message.
        
        Args:
            message_sid: The Twilio message SID
        
        Returns:
            str: The message status ('delivered', 'failed', etc.) or None
        """
        try:
            message = self.client.messages(message_sid).fetch()
            return message.status
            
        except TwilioException as e:
            logger.error(f"Error fetching message status for SID {message_sid}: {str(e)}")
            return None


# Global instance to be used across the application
twilio_manager = TwilioWhatsAppManager()