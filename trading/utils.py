# trading/utils.py

from .models import UserSettings


def get_or_create_settings(user):
    """
    Get the user's settings.
    If they don't exist yet, create them automatically.
    """
    settings, created = UserSettings.objects.get_or_create(user=user)
    return settings


def calculate_position_size(balance, risk_percent, stop_loss_pips, pip_value_per_lot=10):
    """
    Calculate lot size based on:
    - account balance
    - risk percentage
    - stop loss in pips
    - pip value per standard lot (default = $10 for most USD pairs)

    Returns lot size.
    """
    if stop_loss_pips <= 0:
        return 0

    risk_amount = (float(balance) * float(risk_percent)) / 100
    lot_size = risk_amount / (stop_loss_pips * pip_value_per_lot)

    return round(lot_size, 2)


def calculate_risk_amount(balance, risk_percent):
    """
    Calculate how much money is being risked.
    """
    return round((float(balance) * float(risk_percent)) / 100, 2)



# utils.py
import requests
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

def send_signal_notifications(signal):
    """Send notifications when a signal is triggered"""
    
    # Get user settings
    try:
        from .models import UserSettings
        user_settings = UserSettings.objects.get(user=signal.user)
    except:
        logger.warning(f"No settings found for user {signal.user}")
        return
    
    # Send Telegram notification
    if user_settings.telegram_bot_token and user_settings.telegram_chat_id:
        send_telegram_notification(signal, user_settings)
    
    # You can add more notification methods here (email, push, etc.)

def send_telegram_notification(signal, settings):
    """Send Telegram notification"""
    message = f"""🚨 *SIGNAL TRIGGERED!* 🚨

💎 Pair: {signal.pair}
📈 Direction: {signal.direction}
💰 Entry: {signal.entry_price}
🎯 Triggered at: {signal.triggered_price}
⏰ Time: {signal.triggered_at.strftime('%H:%M %d/%m/%Y')}
🔔 Method: {signal.get_trigger_method_display()}

Good luck! 🍀"""

    try:
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
        data = {
            'chat_id': settings.telegram_chat_id,
            'text': message,
            'parse_mode': 'Markdown'
        }
        response = requests.post(url, json=data, timeout=10)
        
        if response.status_code == 200:
            logger.info(f"Telegram notification sent for signal {signal.id}")
        else:
            logger.error(f"Telegram error: {response.text}")
            
    except Exception as e:
        logger.error(f"Failed to send Telegram notification: {e}")