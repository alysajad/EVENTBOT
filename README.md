# Automated Event Confirmation Bot

A Django-based WhatsApp chatbot that automates event attendance confirmation by integrating with Google Sheets and Twilio WhatsApp API.

## Features

- 🤖 **Automated WhatsApp Outreach**: Send personalized confirmation messages to event registrants
- 📊 **Google Sheets Integration**: Read registrant data and update statuses in real-time with color coding
- 🎯 **Smart Response Interpretation**: Understand various YES/NO responses (yes, y, confirm, no, nope, etc.)
- 🔄 **Automatic Cleanup**: Mark non-responders as "No Response" after 24 hours
- 📈 **Status Tracking**: Web-based status dashboard and detailed logging
- 🚀 **Scalable**: Built with Django and Celery for production deployment

## System Requirements

- Python 3.8+
- Redis (for Celery task queue)
- Google Cloud Platform account with Sheets API enabled
- Twilio account with WhatsApp API access
- A publicly accessible URL for webhooks (production)

## Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd eventbot
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Environment Configuration

Copy the example environment file:
```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```bash
# Django Configuration
DJANGO_SECRET_KEY=your-super-secret-django-key-here
DEBUG=True

# Google Sheets Configuration
GOOGLE_SHEETS_SERVICE_ACCOUNT_FILE=path/to/your/service-account-key.json
GOOGLE_SHEETS_SPREADSHEET_ID=your_google_sheets_spreadsheet_id_here

# Twilio WhatsApp Configuration
TWILIO_ACCOUNT_SID=your_twilio_account_sid_here
TWILIO_AUTH_TOKEN=your_twilio_auth_token_here
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886

# Event Configuration
EVENT_NAME=Your Amazing Tech Event
WHATSAPP_MESSAGE_TEMPLATE=Hi {name}! 👋 This is a confirmation request for "{event_name}". Please reply with YES to confirm your attendance or NO if you cannot make it. Thank you!
```

### 3. Google Sheets Setup

1. **Create a Google Cloud Project** and enable the Google Sheets API
2. **Create a Service Account** and download the JSON key file
3. **Share your Google Sheet** with the service account email
4. **Set up your spreadsheet** with these columns in the "Registrants" sheet:
   - `Name` (Column A)
   - `PhoneNumber` (Column B) - Must include country code (e.g., +1234567890)
   - `Status` (Column C) - Leave empty initially
   - `MessageSentTimestamp` (Column D) - Leave empty initially
   - `ResponseReceivedTimestamp` (Column E) - Leave empty initially

### 4. Twilio WhatsApp Setup

1. **Create a Twilio account** and get your Account SID and Auth Token
2. **Set up WhatsApp Sandbox** for testing (or get approved for production)
3. **Configure webhook URL**: `https://yourdomain.com/bot/webhook/`

### 5. Database Setup

```bash
python manage.py migrate
python manage.py createsuperuser  # Optional: for admin access
```

### 6. Test the System

Check system status:
```bash
python manage.py status
```

Run a dry-run of the outreach:
```bash
python manage.py start_outreach --dry-run --limit 5
```

## Usage

### Starting an Outreach Campaign

```bash
# Send messages to all valid registrants
python manage.py start_outreach

# Send to specific event name
python manage.py start_outreach --event-name "Python Workshop"

# Limit the number of messages (for testing)
python manage.py start_outreach --limit 10

# Dry run (don't actually send messages)
python manage.py start_outreach --dry-run
```

### Running the Webhook Server

For development:
```bash
python manage.py runserver 0.0.0.0:8000
```

For production, use gunicorn or similar:
```bash
gunicorn eventbot.wsgi:application --bind 0.0.0.0:8000
```

### Processing Non-Responders

```bash
# Mark registrants as "No Response" after 24 hours
python manage.py cleanup_no_response

# Custom time threshold
python manage.py cleanup_no_response --hours 48

# Dry run
python manage.py cleanup_no_response --dry-run
```

### Checking System Status

```bash
# Basic status
python manage.py status

# Include recent logs
python manage.py status --show-logs
```

### Background Tasks (Optional)

Start Redis:
```bash
redis-server
```

Start Celery worker:
```bash
celery -A eventbot worker --loglevel=info
```

Start Celery beat (for scheduled tasks):
```bash
celery -A eventbot beat --loglevel=info
```

## API Endpoints

### Webhook Endpoint
- **URL**: `/bot/webhook/`
- **Method**: POST
- **Purpose**: Receives WhatsApp messages from Twilio
- **Authentication**: None (but signature validation recommended)

### Status Endpoint
- **URL**: `/bot/status/`
- **Method**: GET
- **Purpose**: System status and statistics
- **Formats**: HTML (default) or JSON (`?format=json`)

## Project Structure

```
eventbot/
├── manage.py                    # Django management script
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variables template
├── .gitignore                   # Git ignore rules
├── eventbot/                    # Django project
│   ├── __init__.py
│   ├── settings.py              # Django settings
│   ├── urls.py                  # URL routing
│   ├── wsgi.py                  # WSGI application
│   ├── asgi.py                  # ASGI application
│   └── celery.py                # Celery configuration
└── bot/                         # Main application
    ├── __init__.py
    ├── apps.py                  # App configuration
    ├── models.py                # Database models
    ├── admin.py                 # Admin interface
    ├── views.py                 # Web views
    ├── urls.py                  # App URL routing
    ├── google_sheets.py         # Google Sheets utilities
    ├── twilio_utils.py          # Twilio utilities
    ├── tasks.py                 # Celery tasks
    └── management/
        └── commands/
            ├── start_outreach.py      # Outreach command
            ├── cleanup_no_response.py # Cleanup command
            └── status.py              # Status command
```

## Response Interpretation

The bot understands various forms of YES/NO responses:

**Positive responses (YES):**
- yes, y, yep, yeah, ok, okay, sure, confirm, confirmed
- attending, attend, coming, count me in
- si, sí, oui, ja, da (international)

**Negative responses (NO):**
- no, n, nope, nah, cancel, cancelled, not coming
- can't make it, unable, decline, declined
- non, nein, nie, não (international)

**Ambiguous responses** are ignored and logged.

## Google Sheets Color Coding

- 🟢 **Green**: Confirmed attendance
- 🔴 **Red**: Declined attendance  
- 🟡 **Yellow**: No response after 24 hours
- 🔵 **Blue**: Contacted (message sent)

## Production Deployment

### Environment Variables
```bash
DEBUG=False
DJANGO_SECRET_KEY=your-production-secret-key
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
CELERY_BROKER_URL=redis://your-redis-host:6379/0
CELERY_RESULT_BACKEND=redis://your-redis-host:6379/0
```

### Recommended Stack
- **Web Server**: Gunicorn + Nginx
- **Database**: PostgreSQL (optional, SQLite works for small events)
- **Task Queue**: Redis + Celery
- **Process Management**: Supervisor or systemd
- **Monitoring**: Sentry for error tracking

### Security Considerations
- Use HTTPS for all endpoints
- Implement Twilio webhook signature validation
- Restrict Google Sheets API permissions
- Use environment variables for all secrets
- Regular backup of Google Sheets data

## Troubleshooting

### Common Issues

1. **Google Sheets Connection Failed**
   - Verify service account JSON file path
   - Check if sheet is shared with service account email
   - Ensure Google Sheets API is enabled

2. **Twilio Messages Not Sending**
   - Verify Twilio credentials
   - Check phone number format (+1234567890)
   - Ensure WhatsApp Business API access

3. **Webhook Not Receiving Messages**
   - Verify webhook URL is publicly accessible
   - Check Twilio webhook configuration
   - Look for CSRF/CORS issues

### Logs and Debugging

Check application logs:
```bash
tail -f eventbot.log
```

Enable debug mode:
```bash
DEBUG=True python manage.py runserver
```

Check Django admin:
```bash
python manage.py createsuperuser
# Visit http://localhost:8000/admin/
```

## Future Enhancements

- 📱 Web dashboard for non-technical organizers
- 🔔 Event reminder functionality
- 📝 Post-event feedback collection
- 🌐 Multi-language support
- 📊 Advanced analytics and reporting
- 🤖 Enhanced NLP for better response interpretation

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

[Add your license information here]

## Support

For support, please:
1. Check the troubleshooting section
2. Review the logs for error details
3. Open an issue on GitHub with detailed information

---

Built with ❤️ using Django, Google Sheets API, and Twilio WhatsApp API.