from django.urls import path
from . import views

app_name = 'bot'

urlpatterns = [
    path('webhook/', views.twilio_webhook, name='twilio_webhook'),
    path('status/', views.status_view, name='status'),
]