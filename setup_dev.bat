@echo off
REM Development startup script for the Event Confirmation Bot (Windows)

echo 🤖 Starting Event Confirmation Bot Development Environment
echo =========================================================

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Check if .env file exists
if not exist ".env" (
    echo Creating .env file from template...
    copy .env.example .env
    echo ⚠️  Please edit .env file with your configuration before continuing!
)

REM Run migrations
echo Running database migrations...
python manage.py migrate

REM Check system status
echo Checking system status...
python manage.py status

echo.
echo 🚀 Setup complete! Next steps:
echo 1. Edit .env file with your Google Sheets and Twilio credentials
echo 2. Set up your Google Sheet with the required columns
echo 3. Test with: python manage.py start_outreach --dry-run --limit 5
echo 4. Start webhook server: python manage.py runserver 0.0.0.0:8000
echo.
echo For production, also start:
echo - Redis: redis-server
echo - Celery worker: celery -A eventbot worker --loglevel=info
echo - Celery beat: celery -A eventbot beat --loglevel=info

pause