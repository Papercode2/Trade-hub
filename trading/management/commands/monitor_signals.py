# trading/management/commands/monitor_signals.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings
from trading.models import Signal, UserSettings
import requests
import time
import logging
from decimal import Decimal
from datetime import datetime
import os

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Monitor active signals and trigger them automatically when price conditions are met'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--interval',
            type=int,
            default=60,
            help='Check interval in seconds (default: 60)'
        )
        parser.add_argument(
            '--run-once',
            action='store_true',
            help='Run once and exit (for testing)'
        )
    
    def handle(self, *args, **options):
        interval = options['interval']
        run_once = options['run_once']
        
        self.stdout.write(self.style.SUCCESS(f'🚀 Starting signal monitor (interval: {interval}s)'))
        
        # Get API key from environment
        self.twelvedata_key = os.environ.get('TWELVEDATA_API_KEY')
        if not self.twelvedata_key:
            self.stdout.write(self.style.ERROR('❌ TWELVEDATA_API_KEY environment variable not set!'))
            return
        
        self.monitor = PriceMonitor(self.twelvedata_key)
        
        if run_once:
            # Run once and exit
            self.check_all_signals()
        else:
            # Run continuously
            self.run_continuous(interval)
    
    def check_all_signals(self):
        """Check all active signals for trigger conditions"""
        # Get all active (not triggered) signals
        active_signals = Signal.objects.filter(triggered=False)
        
        if not active_signals.exists():
            self.stdout.write(self.style.WARNING('📭 No active signals to monitor'))
            return
        
        self.stdout.write(self.style.SUCCESS(f'📊 Monitoring {active_signals.count()} active signals'))
        
        # Group signals by pair to minimize API calls
        signals_by_pair = {}
        for signal in active_signals:
            if signal.pair not in signals_by_pair:
                signals_by_pair[signal.pair] = []
            signals_by_pair[signal.pair].append(signal)
        
        # Check each pair
        for pair, signals in signals_by_pair.items():
            self.stdout.write(f"🔍 Checking {pair}...")
            
            # Get current price from Twelve Data
            price_data = self.monitor.get_price(pair)
            
            if not price_data:
                self.stdout.write(self.style.WARNING(f"⚠️ Could not fetch price for {pair}"))
                continue
            
            current_price = price_data['price']
            self.stdout.write(f"💰 Current {pair}: {current_price}")
            
            # Check each signal for this pair
            for signal in signals:
                if self.should_trigger(signal, current_price):
                    self.trigger_signal(signal, current_price, price_data)
    
    def should_trigger(self, signal, current_price):
        """Check if signal should be triggered based on current price"""
        if signal.direction == 'BUY':
            return current_price >= signal.entry_price
        else:  # SELL
            return current_price <= signal.entry_price
    
    def trigger_signal(self, signal, price, price_data):
        """Trigger a signal"""
        from django.core.mail import send_mail
        
        signal.triggered = True
        signal.triggered_at = timezone.now()
        signal.triggered_price = price
        signal.trigger_method = 'AUTO'
        signal.save()
        
        self.stdout.write(self.style.SUCCESS(f"""
🎯 SIGNAL TRIGGERED!
━━━━━━━━━━━━━━━━━━
Pair: {signal.pair}
Direction: {signal.direction}
Entry: {signal.entry_price}
Triggered at: {price}
Time: {signal.triggered_at.strftime('%Y-%m-%d %H:%M:%S')}
User: {signal.user.username}
━━━━━━━━━━━━━━━━━━
        """))
        
        # Send notifications
        self.send_notifications(signal, price)
    
    def send_notifications(self, signal, price):
        """Send notifications when signal triggers"""
        try:
            # Get user settings
            user_settings = UserSettings.objects.get(user=signal.user)
            
            # Telegram notification
            if user_settings.telegram_bot_token and user_settings.telegram_chat_id:
                self.send_telegram(signal, price, user_settings)
            
            # Email notification (optional)
            if signal.user.email:
                self.send_email(signal, price, signal.user.email)
                
        except UserSettings.DoesNotExist:
            logger.warning(f"No settings found for user {signal.user}")
    
    def send_telegram(self, signal, price, settings):
        """Send Telegram notification"""
        message = f"""🚨 *SIGNAL TRIGGERED - AUTO MONITOR!* 🚨

💎 Pair: {signal.pair}
📈 Direction: {signal.direction}
💰 Entry: {signal.entry_price}
🎯 Triggered at: {price}
⏰ Time: {signal.triggered_at.strftime('%H:%M %d/%m/%Y')}
🔔 Method: Auto Price Monitor

Good luck! 🍀"""

        try:
            url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
            data = {
                'chat_id': settings.telegram_chat_id,
                'text': message,
                'parse_mode': 'Markdown'
            }
            requests.post(url, json=data, timeout=5)
        except Exception as e:
            logger.error(f"Telegram error: {e}")
    
    def send_email(self, signal, price, email):
        """Send email notification"""
        from django.core.mail import send_mail
        
        subject = f"🚨 Signal Triggered: {signal.pair} {signal.direction}"
        message = f"""
Your signal has been automatically triggered!

Pair: {signal.pair}
Direction: {signal.direction}
Entry Price: {signal.entry_price}
Triggered at: {price}
Time: {signal.triggered_at.strftime('%Y-%m-%d %H:%M:%S')}

Good luck with your trade!
        """
        
        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [email],
                fail_silently=True,
            )
        except Exception as e:
            logger.error(f"Email error: {e}")
    
    def run_continuous(self, interval):
        """Run continuously with specified interval"""
        self.stdout.write(self.style.SUCCESS(f'⏱️  Checking every {interval} seconds'))
        
        cycle = 0
        while True:
            try:
                cycle += 1
                self.stdout.write(f"\n{'='*50}")
                self.stdout.write(f"Cycle #{cycle} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                self.stdout.write(f"{'='*50}")
                
                self.check_all_signals()
                
                self.stdout.write(f"\n💤 Sleeping for {interval} seconds...")
                time.sleep(interval)
                
            except KeyboardInterrupt:
                self.stdout.write(self.style.SUCCESS('\n👋 Monitor stopped by user'))
                break
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'❌ Error: {e}'))
                time.sleep(interval)

class PriceMonitor:
    """Handle price fetching from Twelve Data API"""
    
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.twelvedata.com"
        self.calls_today = 0
        self.last_reset = datetime.now().date()
        
        # Symbol mapping for common pairs
        self.symbol_map = {
            'XAUUSD': 'XAU/USD',
            'XAGUSD': 'XAG/USD',
            'EURUSD': 'EUR/USD',
            'GBPUSD': 'GBP/USD',
            'USDJPY': 'USD/JPY',
            'AUDUSD': 'AUD/USD',
            'USDCAD': 'USD/CAD',
            'NZDUSD': 'NZD/USD',
            'BTCUSD': 'BTC/USD',
            'ETHUSD': 'ETH/USD',
        }
    
    def format_symbol(self, symbol):
        """Format symbol correctly for Twelve Data API"""
        # Check if symbol needs mapping
        if symbol in self.symbol_map:
            formatted = self.symbol_map[symbol]
            logger.info(f"📝 Mapped {symbol} → {formatted}")
            return formatted
        
        # If it's already formatted with slash, return as is
        if '/' in symbol:
            return symbol
        
        # For other symbols, try common formats
        if symbol.endswith('USD') and len(symbol) == 6:
            # Try inserting slash (EURUSD → EUR/USD)
            return f"{symbol[:3]}/{symbol[3:]}"
        
        return symbol
    
    def get_price(self, symbol):
        """Get current price for a symbol"""
        formatted_symbol = self.format_symbol(symbol)
        
        url = f"{self.base_url}/price"
        params = {
            'symbol': formatted_symbol,
            'apikey': self.api_key,
            'format': 'JSON'
        }
        
        logger.info(f"📡 Fetching {formatted_symbol} from Twelve Data...")
        
        try:
            response = requests.get(url, params=params, timeout=10)
            self.calls_today += 1
            
            if response.status_code == 200:
                data = response.json()
                
                # Check for price in response
                if 'price' in data:
                    price = Decimal(str(data['price']))
                    logger.info(f"✅ Got price for {symbol}: {price}")
                    return {
                        'price': price,
                        'timestamp': datetime.now(),
                        'source': 'twelvedata'
                    }
                elif 'code' in data and data['code'] == 404:
                    # Symbol not found, try alternative format
                    logger.warning(f"Symbol {formatted_symbol} not found, trying alternatives...")
                    
                    # Try without slash
                    if '/' in formatted_symbol:
                        alt_symbol = formatted_symbol.replace('/', '')
                        return self.get_price_alternative(alt_symbol)
                    
                    return None
                elif 'code' in data and data['code'] == 429:
                    logger.warning("⚠️ Rate limit hit (429), waiting...")
                    time.sleep(60)  # Wait a minute
                    return None
                else:
                    logger.error(f"Unexpected response: {data}")
                    return None
            else:
                logger.error(f"API error {response.status_code}: {response.text}")
                return None
                
        except requests.exceptions.Timeout:
            logger.error("⏰ API timeout")
            return None
        except requests.exceptions.ConnectionError:
            logger.error("🔌 Connection error")
            return None
        except Exception as e:
            logger.error(f"❌ Price fetch error: {e}")
            return None
    
    def get_price_alternative(self, symbol):
        """Try alternative endpoint or format"""
        # Try quote endpoint
        url = f"{self.base_url}/quote"
        params = {
            'symbol': symbol,
            'apikey': self.api_key,
            'format': 'JSON'
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if 'close' in data:
                    price = Decimal(str(data['close']))
                    logger.info(f"✅ Got price from quote endpoint: {price}")
                    return {
                        'price': price,
                        'timestamp': datetime.now(),
                        'source': 'twelvedata_quote'
                    }
        except Exception as e:
            logger.error(f"Alternative fetch error: {e}")
        
        return None
    
    def get_quote(self, symbol):
        """Get detailed quote (optional)"""
        formatted_symbol = self.format_symbol(symbol)
        
        url = f"{self.base_url}/quote"
        params = {
            'symbol': formatted_symbol,
            'apikey': self.api_key,
            'format': 'JSON'
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return {
                    'price': Decimal(str(data.get('close', 0))),
                    'bid': Decimal(str(data.get('bid', 0))),
                    'ask': Decimal(str(data.get('ask', 0))),
                    'high': Decimal(str(data.get('high', 0))),
                    'low': Decimal(str(data.get('low', 0))),
                    'volume': data.get('volume', 0),
                    'timestamp': datetime.now()
                }
        except Exception as e:
            logger.error(f"Quote fetch error: {e}")
        return None