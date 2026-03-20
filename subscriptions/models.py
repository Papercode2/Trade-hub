from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Plan(models.Model):
    """
    Subscription plans available for users.
    """
    name = models.CharField(max_length=50, help_text="Plan name (e.g., Silver, Gold, Platinum)")
    # Payment gateway specific IDs (optional – you may not need them for all gateways)
    stripe_price_id = models.CharField(max_length=100, blank=True, help_text="Stripe Price ID for recurring payment")
    paypal_plan_id = models.CharField(max_length=100, blank=True, help_text="PayPal Plan ID for recurring payment")

    price_monthly = models.DecimalField(max_digits=10, decimal_places=2, help_text="Monthly price in USD")
    price_yearly = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Yearly price in USD (optional)")
    features = models.JSONField(default=list, help_text="List of feature descriptions")
    max_signals = models.IntegerField(default=0, help_text="Maximum number of active signals allowed")
    max_copy_accounts = models.IntegerField(default=0, help_text="Maximum number of copy trading accounts")
    max_bots = models.IntegerField(default=0, help_text="Maximum number of trading bots")
    mentorship_hours = models.IntegerField(default=0, help_text="Hours of mentorship included")
    sort_order = models.IntegerField(default=0, help_text="Order to display plans (lower first)")

    class Meta:
        ordering = ['sort_order']

    def __str__(self):
        return self.name


class Subscription(models.Model):
    """
    Links a user to a plan with active dates and status.
    """
    PAYMENT_METHOD_CHOICES = [
        ('stripe', 'Stripe'),
        ('paypal', 'PayPal'),
        ('binance', 'Binance'),
        ('mpesa', 'M-Pesa'),
    ]

    STATUS_CHOICES = [
        ('active', 'Active'),
        ('past_due', 'Past Due'),
        ('canceled', 'Canceled'),
        ('incomplete', 'Incomplete'),
        ('trialing', 'Trialing'),
        ('inactive', 'Inactive'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='incomplete')

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='subscription')
    plan = models.ForeignKey(Plan, on_delete=models.SET_NULL, null=True, blank=True)

    # Payment method used for this subscription
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, blank=True)

    # Gateway-specific identifiers – only one will be used depending on payment_method
    stripe_subscription_id = models.CharField(max_length=100, blank=True, help_text="Stripe subscription ID")
    paypal_subscription_id = models.CharField(max_length=100, blank=True, help_text="PayPal subscription ID")
    binance_txid = models.CharField(max_length=100, blank=True, help_text="Binance transaction ID (crypto)")
    mpesa_txid = models.CharField(max_length=100, blank=True, help_text="M-Pesa transaction ID")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='inactive')
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField(null=True, blank=True)
    auto_renew = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['user', 'status']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.plan.name if self.plan else 'No Plan'}"

    def is_active(self):
        """
        Returns True if the subscription is active and not expired.
        """
        return self.status == 'active' and (self.end_date is None or self.end_date > timezone.now())
    




class MasterTrader(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='master_profile')
    strategy_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    profit_share_percent = models.DecimalField(max_digits=5, decimal_places=2, default=20.0)
    min_copy_amount = models.DecimalField(max_digits=15, decimal_places=2, default=100)
    total_copiers = models.IntegerField(default=0)
    total_aum = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    win_rate_30d = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

class CopyRelation(models.Model):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='copying')
    master = models.ForeignKey(MasterTrader, on_delete=models.CASCADE)
    copy_amount = models.DecimalField(max_digits=15, decimal_places=2)
    lot_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=1.0)
    max_drawdown = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    daily_loss_limit = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    stop_on_disconnect = models.BooleanField(default=True)
    started_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

class CopiedTrade(models.Model):
    copy_relation = models.ForeignKey(CopyRelation, on_delete=models.CASCADE)
    master_trade_id = models.CharField(max_length=100)  # Reference to original trade
    pair = models.CharField(max_length=20)
    direction = models.CharField(max_length=4)
    entry_price = models.DecimalField(max_digits=15, decimal_places=5)
    current_price = models.DecimalField(max_digits=15, decimal_places=5, null=True)
    exit_price = models.DecimalField(max_digits=15, decimal_places=5, null=True)
    lot_size = models.DecimalField(max_digits=10, decimal_places=2)
    pnl = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    status = models.CharField(max_length=20, default='open')  # open, closed
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)    



from django.db import models
from django.contrib.auth.models import User

class Mentor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='mentor_profile')
    bio = models.TextField(blank=True)
    expertise = models.CharField(max_length=100)
    hourly_rate = models.DecimalField(max_digits=6, decimal_places=2)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username} – {self.expertise}"

class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings_as_student')
    mentor = models.ForeignKey(Mentor, on_delete=models.CASCADE, related_name='bookings')
    date = models.DateField()
    start_time = models.TimeField()
    duration = models.PositiveIntegerField(help_text="Duration in minutes")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student} with {self.mentor.user.username} on {self.date}"   

from django.db import models
from django.contrib.auth.models import User

class Bot(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_bots')
    price_monthly = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    performance_30d = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    total_users = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name