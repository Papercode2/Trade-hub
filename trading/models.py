from django.db import models
from django.contrib.auth.models import User
import uuid
from django.urls import reverse
from django.db import models
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()

class Trade(models.Model):
    DIRECTION_CHOICES = [
        ('BUY', 'Buy'),
        ('SELL', 'Sell'),
    ]
    
    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('CLOSED', 'Closed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trades')
    pair = models.CharField(max_length=10)
    direction = models.CharField(max_length=4, choices=DIRECTION_CHOICES)
    entry_price = models.DecimalField(max_digits=15, decimal_places=5)
    exit_price = models.DecimalField(max_digits=15, decimal_places=5, null=True, blank=True)
    stop_loss = models.DecimalField(max_digits=15, decimal_places=5)
    take_profit = models.DecimalField(max_digits=15, decimal_places=5)
    lot_size = models.DecimalField(max_digits=10, decimal_places=2, default=0.1)
    leverage = models.IntegerField(default=100)
    status = models.CharField(max_length=6, choices=STATUS_CHOICES, default='OPEN')
    open_date = models.DateTimeField(auto_now_add=True)
    close_date = models.DateTimeField(null=True, blank=True)
    pnl = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    pnl_percent = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    risk_reward = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    screenshot = models.ImageField(upload_to='trade_screenshots/', null=True, blank=True)
    notes = models.TextField(blank=True)
    strategy = models.CharField(max_length=100, blank=True)
    
    class Meta:
        ordering = ['-open_date']
    
    def __str__(self):
        return f"{self.pair} {self.direction} - {self.status}"
    
    def calculate_pnl(self):
        """
        Calculates PnL in USD.
        Corrects for Gold (XAUUSD) and standard Forex pairs.
        """
        if self.exit_price is None or self.entry_price is None or self.lot_size is None:
            return None  # Ensure all needed values exist
        
        if self.exit_price and self.status == 'CLOSED':
            try:
                # Gold
                if 'XAU' in self.pair or 'GOLD' in self.pair:
                    contract_size = 100  # 1 standard lot = 100 oz
                    price_diff = float(self.exit_price - self.entry_price) if self.direction == 'BUY' else float(self.entry_price - self.exit_price)
                    pnl_usd = price_diff * float(self.lot_size) * contract_size
                else:
                    # Forex pairs
                    contract_size = 100000
                    pip_value = 0.01 if 'JPY' in self.pair else 0.0001
                    price_diff = float(self.exit_price - self.entry_price) if self.direction == 'BUY' else float(self.entry_price - self.exit_price)
                    pnl_usd = price_diff * float(self.lot_size) * contract_size
                return round(pnl_usd, 2)
            except (ValueError, TypeError) as e:
                return None  # Catch any unexpected issues in calculations
        return None
    
    def calculate_risk_reward(self):
        if self.entry_price is None or self.stop_loss is None or self.entry_price == 0:
            return 0  # Avoid division by zero
        
        try:
            risk = abs(float(self.entry_price) - float(self.stop_loss))
            reward = abs(float(self.take_profit) - float(self.entry_price))
            if risk > 0:
                return round(reward / risk, 2)
        except (ValueError, TypeError) as e:
            return 0  # Handle any unexpected conversion issues
        return 0


class Task(models.Model):
    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
    ]
    
    CATEGORY_CHOICES = [
        ('PRE_MARKET', 'Pre-Market'),
        ('LIVE_MARKET', 'Live Market'),
        ('POST_MARKET', 'Post-Market'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=11, choices=CATEGORY_CHOICES, default='PRE_MARKET')
    priority = models.CharField(max_length=6, choices=PRIORITY_CHOICES, default='MEDIUM')
    completed = models.BooleanField(default=False)
    due_date = models.DateField(null=True, blank=True)
    reminder_time = models.TimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title


class Signal(models.Model):
    DIRECTION_CHOICES = [
        ('BUY', 'Buy'),
        ('SELL', 'Sell'),
    ]
    
    TIMEFRAME_CHOICES = [
        ('M1', 'M1'), ('M5', 'M5'), ('M15', 'M15'), ('M30', 'M30'),
        ('H1', 'H1'), ('H4', 'H4'), ('D1', 'D1'), ('W1', 'W1'), ('MN', 'MN'),
    ]
    
    TRIGGER_METHOD_CHOICES = [
        ('MANUAL', 'Manual'),
        ('WEBHOOK', 'Webhook'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='signals')
    pair = models.CharField(max_length=10)
    direction = models.CharField(max_length=4, choices=DIRECTION_CHOICES)
    entry_price = models.DecimalField(max_digits=15, decimal_places=5)
    stop_loss = models.DecimalField(max_digits=15, decimal_places=5)
    take_profit = models.DecimalField(max_digits=15, decimal_places=5)
    timeframe = models.CharField(max_length=5, choices=TIMEFRAME_CHOICES, default='H1')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Trigger fields
    triggered = models.BooleanField(default=False)
    triggered_at = models.DateTimeField(null=True, blank=True)
    triggered_price = models.DecimalField(max_digits=15, decimal_places=5, null=True, blank=True)
    trigger_method = models.CharField(max_length=10, choices=TRIGGER_METHOD_CHOICES, default='MANUAL')
    
    # Webhook security
    webhook_secret = models.UUIDField(default=uuid.uuid4, editable=False)
    webhook_calls = models.IntegerField(default=0)  # Track number of webhook calls
    last_webhook_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'triggered']),
            models.Index(fields=['webhook_secret']),
        ]
    
    def __str__(self):
        return f"{self.pair} {self.direction} Signal"
    
    def get_webhook_url(self, request=None):
        """Generate the webhook URL for this signal"""
        if request:
            return request.build_absolute_uri(
                reverse('signal_webhook', args=[str(self.id), str(self.webhook_secret)])
            )
        # Return relative URL if no request object
        return reverse('signal_webhook', args=[str(self.id), str(self.webhook_secret)])
    
    def trigger(self, price, method='WEBHOOK'):
        """Trigger the signal with a price"""
        from django.utils import timezone
        from decimal import Decimal
        
        if self.triggered:
            return False, "Signal already triggered"
        
        self.triggered = True
        self.triggered_at = timezone.now()
        self.triggered_price = Decimal(str(price))
        self.trigger_method = method
        self.save()
        
        # Send notifications (you can implement this)
        self.send_notifications()
        
        return True, f"Signal triggered at {price}"
    
    def send_notifications(self):
        """Send notifications when signal is triggered"""
        # Import here to avoid circular imports
        from .utils import send_signal_notifications
        send_signal_notifications(self)
    
    def format_for_sharing(self):
        base_message = f"""🚨 *TRADING SIGNAL* 🚨

💎 Pair: {self.pair}
📈 Direction: {self.direction}
💰 Entry: {self.entry_price}
🚨 Stop Loss: {self.stop_loss}
🎯 Take Profit: {self.take_profit}
⏰ Timeframe: {self.timeframe}"""
        
        if self.notes:
            base_message += f"\n\n📝 Notes: {self.notes}"
        
        if self.triggered:
            base_message += f"\n\n✅ *TRIGGERED* at {self.triggered_price} on {self.triggered_at.strftime('%Y-%m-%d %H:%M')}"
        
        base_message += "\n\nGenerated by Trader's Hub 💪"
        
        return base_message
    
    def get_tradingview_alert_template(self):
        """Generate TradingView alert template for this signal"""
        return f'''// TradingView Alert Template for {self.pair} {self.direction}
// Copy this into your TradingView alert

{{
  "pair": "{self.pair}",
  "direction": "{self.direction}",
  "price": {{close}},
  "entry": {self.entry_price},
  "sl": {self.stop_loss},
  "tp": {self.take_profit},
  "time": "{{timenow}}",
  "signal_id": "{self.id}"
}}'''


class UserSettings(models.Model):
    ACCOUNT_TYPE_CHOICES = [
        ('DEMO', 'Demo Account'),
        ('REAL', 'Real Account'),
    ]
    
    CURRENCY_CHOICES = [
        ('USD', 'USD ($)'),
        ('EUR', 'EUR (€)'),
        ('GBP', 'GBP (£)'),
        ('JPY', 'JPY (¥)'),
        ('AUD', 'AUD (A$)'),
        ('CAD', 'CAD (C$)'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='settings')
    default_risk_percent = models.DecimalField(max_digits=4, decimal_places=1, default=2.0)
    default_leverage = models.IntegerField(default=100)
    default_stop_loss_pips = models.IntegerField(default=50)
    account_balance = models.DecimalField(max_digits=15, decimal_places=2, default=100.00)  # Changed to 100 for demo
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    telegram_bot_token = models.CharField(max_length=255, blank=True)
    telegram_chat_id = models.CharField(max_length=100, blank=True)
    notifications_enabled = models.BooleanField(default=True)
    dark_mode = models.BooleanField(default=False)
    
    # New account type fields
    account_type = models.CharField(max_length=10, choices=ACCOUNT_TYPE_CHOICES, default='DEMO')
    broker_name = models.CharField(max_length=100, blank=True, help_text='Your broker name (for real accounts)')
    account_number = models.CharField(max_length=100, blank=True, help_text='Your account number with the broker')
    
    def __str__(self):
        return f"{self.user.username} Settings"