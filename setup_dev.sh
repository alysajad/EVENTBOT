#!/bin/bash
# Development startup script for the Event Confirmation Bot

echo "🤖 Starting Event Confirmation Bot Development Environment"
echo "========================================================="

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration before continuing!"
fi

# Run migrations
echo "Running database migrations..."
python manage.py migrate

# Check system status
echo "Checking system status..."
python manage.py status

echo ""
echo "🚀 Setup complete! Next steps:"
echo "1. Edit .env file with your Google Sheets and Twilio credentials"
echo "2. Set up your Google Sheet with the required columns"
echo "3. Test with: python manage.py start_outreach --dry-run --limit 5"
echo "4. Start webhook server: python manage.py runserver 0.0.0.0:8000"
echo ""
echo "For production, also start:"
echo "- Redis: redis-server"
echo "- Celery worker: celery -A eventbot worker --loglevel=info"
echo "- Celery beat: celery -A eventbot beat --loglevel=info"