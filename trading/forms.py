from django import forms
from django.contrib.auth.models import User
from .models import Trade, Task, Signal, UserSettings

FOREX_PAIRS = [
    ('EURUSD', 'EURUSD'),
    ('GBPUSD', 'GBPUSD'),
    ('USDJPY', 'USDJPY'),
    ('USDCHF', 'USDCHF'),
    ('AUDUSD', 'AUDUSD'),
    ('USDCAD', 'USDCAD'),
    ('NZDUSD', 'NZDUSD'),
    ('EURGBP', 'EURGBP'),
    ('EURJPY', 'EURJPY'),
    ('GBPJPY', 'GBPJPY'),
    ('AUDJPY', 'AUDJPY'),
    ('CADJPY', 'CADJPY'),
    ('CHFJPY', 'CHFJPY'),
    ('EURCHF', 'EURCHF'),
    ('GBPCHF', 'GBPCHF'),
    ('AUDNZD', 'AUDNZD'),
    ('EURAUD', 'EURAUD'),
    ('EURCAD', 'EURCAD'),
    ('GBPAUD', 'GBPAUD'),
    ('GBPCAD', 'GBPCAD'),
    ('XAUUSD', 'XAUUSD'),
    ('XAGUSD', 'XAGUSD'),
]

TIMEFRAMES = [
    ('M1', 'M1'),
    ('M5', 'M5'),
    ('M15', 'M15'),
    ('M30', 'M30'),
    ('H1', 'H1'),
    ('H4', 'H4'),
    ('D1', 'D1'),
    ('W1', 'W1'),
    ('MN', 'MN'),
]

LEVERAGE_OPTIONS = [
    (1, '1:1'),
    (5, '1:5'),
    (10, '1:10'),
    (20, '1:20'),
    (50, '1:50'),
    (100, '1:100'),
    (200, '1:200'),
    (400, '1:400'),
    (500, '1:500'),
]


class TradeForm(forms.ModelForm):
    # ... (keep existing TradeForm) ...
    pair = forms.ChoiceField(choices=FOREX_PAIRS, widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    direction = forms.ChoiceField(choices=Trade.DIRECTION_CHOICES, widget=forms.RadioSelect(attrs={
        'class': 'flex gap-4'
    }))
    entry_price = forms.DecimalField(max_digits=15, decimal_places=5, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': '1.08500',
        'step': '0.00001'
    }))
    stop_loss = forms.DecimalField(
    max_digits=15, 
    decimal_places=5, 
    widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': '1.08000',
        'step': '0.00001', 
        'min': '0.00001'
    })
)
    take_profit = forms.DecimalField(max_digits=15, decimal_places=5, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': '1.09500',
        'step': '0.00001'
    }))
    lot_size = forms.DecimalField(max_digits=10, decimal_places=2, initial=0.1, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'step': '0.01'
    }))
    leverage = forms.ChoiceField(choices=LEVERAGE_OPTIONS, initial=100, widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    strategy = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'e.g., Breakout Strategy'
    }))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'Trade analysis, emotions, lessons learned...',
        'rows': 3
    }))
    screenshot = forms.ImageField(required=False, widget=forms.FileInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg',
        'accept': 'image/*'
    }))
    
    class Meta:
        model = Trade
        fields = ['pair', 'direction', 'entry_price', 'stop_loss', 'take_profit', 
                  'lot_size', 'leverage', 'strategy', 'notes', 'screenshot']


class CloseTradeForm(forms.Form):
    exit_price = forms.DecimalField(max_digits=15, decimal_places=5, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'Enter exit price',
        'step': '0.00001'
    }))


class TaskForm(forms.ModelForm):
    title = forms.CharField(max_length=200, widget=forms.TextInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'e.g., Check economic calendar'
    }))
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'Additional details...',
        'rows': 2
    }))
    category = forms.ChoiceField(choices=Task.CATEGORY_CHOICES, widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    priority = forms.ChoiceField(choices=Task.PRIORITY_CHOICES, widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    due_date = forms.DateField(required=False, widget=forms.DateInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'type': 'date'
    }))
    reminder_time = forms.TimeField(required=False, widget=forms.TimeInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'type': 'time'
    }))
    
    class Meta:
        model = Task
        fields = ['title', 'description', 'category', 'priority', 'due_date', 'reminder_time']


class SignalForm(forms.ModelForm):
    pair = forms.ChoiceField(choices=FOREX_PAIRS, widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    direction = forms.ChoiceField(choices=Signal.DIRECTION_CHOICES, widget=forms.RadioSelect())
    entry_price = forms.DecimalField(max_digits=15, decimal_places=5, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': '1.08500',
        'step': '0.00001'
    }))
    stop_loss = forms.DecimalField(max_digits=15, decimal_places=5, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': '1.08000',
        'step': '0.00001'
    }))
    take_profit = forms.DecimalField(max_digits=15, decimal_places=5, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': '1.09500',
        'step': '0.00001'
    }))
    timeframe = forms.ChoiceField(choices=TIMEFRAMES, initial='H1', widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'Additional analysis or context...',
        'rows': 3
    }))
    
    class Meta:
        model = Signal
        fields = ['pair', 'direction', 'entry_price', 'stop_loss', 'take_profit', 'timeframe', 'notes']


class UserSettingsForm(forms.ModelForm):
    account_balance = forms.DecimalField(max_digits=15, decimal_places=2, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    currency = forms.ChoiceField(choices=UserSettings.CURRENCY_CHOICES, widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    default_risk_percent = forms.DecimalField(max_digits=4, decimal_places=1, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'step': '0.1',
        'min': '0.1',
        'max': '10'
    }))
    default_stop_loss_pips = forms.IntegerField(widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'step': '5',
        'min': '5',
        'max': '500'
    }))
    default_leverage = forms.ChoiceField(choices=LEVERAGE_OPTIONS, widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    telegram_bot_token = forms.CharField(required=False, widget=forms.PasswordInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': '123456789:ABCdefGHIjklMNOpqrSTUvwxyz'
    }))
    telegram_chat_id = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': '-1001234567890'
    }))
    notifications_enabled = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={
        'class': 'w-4 h-4'
    }))
    dark_mode = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={
        'class': 'w-4 h-4'
    }))

    # New fields for account type and real account details
    account_type = forms.ChoiceField(choices=UserSettings.ACCOUNT_TYPE_CHOICES, widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    broker_name = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'Optional: your broker name'
    }))
    account_number = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'Optional: your account number'
    }))
    
    class Meta:
        model = UserSettings
        fields = ['account_balance', 'currency', 'default_risk_percent', 'default_stop_loss_pips',
                  'default_leverage', 'telegram_bot_token', 'telegram_chat_id', 
                  'notifications_enabled', 'dark_mode', 'account_type', 'broker_name', 'account_number']


class LotSizeCalculatorForm(forms.Form):
    account_balance = forms.DecimalField(max_digits=15, decimal_places=2, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': '10000'
    }))
    risk_percent = forms.DecimalField(max_digits=4, decimal_places=1, initial=2.0, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'step': '0.1',
        'min': '0.1',
        'max': '10'
    }))
    stop_loss_pips = forms.IntegerField(initial=50, widget=forms.NumberInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'step': '5',
        'min': '5',
        'max': '500'
    }))
    leverage = forms.ChoiceField(choices=LEVERAGE_OPTIONS, initial=100, widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))
    pair = forms.ChoiceField(choices=FOREX_PAIRS, widget=forms.Select(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500'
    }))


# ===== NEW REGISTRATION FORM =====
class RegistrationForm(forms.Form):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'Choose a username'
    }))
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'Enter your email'
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'Create a password'
    }))
    password2 = forms.CharField(label='Confirm Password', widget=forms.PasswordInput(attrs={
        'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
        'placeholder': 'Confirm your password'
    }))
    account_type = forms.ChoiceField(
        choices=UserSettings.ACCOUNT_TYPE_CHOICES,
        initial='DEMO',
        widget=forms.RadioSelect(attrs={'class': 'flex gap-4'})
    )
    real_balance = forms.DecimalField(
        max_digits=15, decimal_places=2, required=False,
        widget=forms.NumberInput(attrs={
            'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
            'placeholder': 'e.g., 5000.00',
            'step': '0.01',
            'min': '0'
        }),
        help_text='Your current real account balance (required for real accounts)'
    )
    broker_name = forms.CharField(
        max_length=100, required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
            'placeholder': 'Optional: your broker name'
        }),
        help_text='Your broker (optional)'
    )
    account_number = forms.CharField(
        max_length=100, required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500',
            'placeholder': 'Optional: your account number'
        }),
        help_text='Your account number with the broker (optional)'
    )

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('Username already taken')
        return username

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Email already registered')
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password2 = cleaned_data.get('password2')
        if password and password2 and password != password2:
            raise forms.ValidationError('Passwords do not match')

        account_type = cleaned_data.get('account_type')
        real_balance = cleaned_data.get('real_balance')
        if account_type == 'REAL' and not real_balance:
            raise forms.ValidationError('Please enter your real account balance')
        return cleaned_data