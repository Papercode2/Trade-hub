from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Sum, Count, Q, Avg
from django.utils import timezone
from datetime import datetime, timedelta
import csv
import json
import requests
from django.contrib.auth.models import User
from decimal import Decimal
from django.core.exceptions import PermissionDenied


from .models import Trade, Task, Signal, UserSettings
from .forms import (
    TradeForm, CloseTradeForm, TaskForm, SignalForm, 
    UserSettingsForm, LotSizeCalculatorForm
)

# ===== ADMIN DECORATOR =====
def admin_required(view_func):
    """Decorator to restrict views to superusers only"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not request.user.is_superuser:
            messages.warning(request, "You don't have permission to access that page.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper

def get_or_create_settings(user):
    settings, created = UserSettings.objects.get_or_create(user=user)
    return settings

from django.db.models import Avg
from django.utils import timezone
from .models import Trade, Task, Signal
from .utils import get_or_create_settings

@login_required
def dashboard(request):
    settings = get_or_create_settings(request.user)
    
    # Get trades data
    trades = Trade.objects.filter(user=request.user)
    open_trades = trades.filter(status='OPEN')
    closed_trades = trades.filter(status='CLOSED')
    
    # Today's trades
    today = timezone.now().date()
    todays_trades = trades.filter(open_date__date=today)
    todays_pnl = sum(Decimal(t.pnl or 0) for t in todays_trades if t.pnl)
    
    # Calculate stats
    total_trades = closed_trades.count()
    winning_trades = closed_trades.filter(pnl__gt=0)
    losing_trades = closed_trades.filter(pnl__lte=0)
    
    win_rate = (winning_trades.count() / total_trades * 100) if total_trades > 0 else 0
    total_pnl = sum(Decimal(t.pnl or 0) for t in closed_trades)
    
    total_profit = sum(Decimal(t.pnl or 0) for t in winning_trades)
    total_loss = abs(sum(Decimal(t.pnl or 0) for t in losing_trades))
    profit_factor = total_profit / total_loss if total_loss > 0 else (total_profit if total_profit > 0 else 0)
    
    avg_risk_reward = closed_trades.aggregate(Avg('risk_reward'))['risk_reward__avg'] or 0
    
    # Correct Equity calculation (Account Balance + Total P&L from ALL trades)
    # Note: This should include both open and closed trades if you want current equity
    # If you want equity including open trades (unrealized P&L), you'd need current prices
    equity = Decimal(settings.account_balance) + total_pnl
    
    # Add per-trade calculations for template
    for trade in trades:
        # Make sure risk is positive (handle both BUY and SELL directions)
        if trade.direction == 'BUY':
            trade.risk = abs(trade.entry_price - trade.stop_loss) if trade.stop_loss else 0
            trade.potential_profit = abs(trade.take_profit - trade.entry_price) if trade.take_profit else 0
        else:  # SELL
            trade.risk = abs(trade.stop_loss - trade.entry_price) if trade.stop_loss else 0
            trade.potential_profit = abs(trade.entry_price - trade.take_profit) if trade.take_profit else 0
        
        trade.rr_ratio = (trade.potential_profit / trade.risk) if trade.risk != 0 else 0
    
    # Tasks
    tasks = Task.objects.filter(user=request.user)
    pending_tasks = tasks.filter(completed=False)
    
    # Signals
    signals = Signal.objects.filter(user=request.user)
    active_signals = signals.filter(triggered=False)
    
    # Get current equity including open positions (if you have current prices)
    # This would require a more complex calculation with current market prices
    
    context = {
        'settings': settings,
        'account_balance': settings.account_balance,
        'equity': equity,  # Updated equity (balance + closed P&L)
        'current_equity': equity,  # Alternative name for clarity
        'total_pnl': total_pnl,  # Total P&L from closed trades
        'todays_pnl': todays_pnl,
        'open_trades_count': open_trades.count(),
        'open_trades': open_trades,  # Add this if needed
        'win_rate': win_rate,
        'avg_risk_reward': avg_risk_reward,
        'profit_factor': profit_factor,
        'todays_trades': todays_trades[:3],
        'pending_tasks': pending_tasks,
        'pending_tasks_count': pending_tasks.count(),
        'tasks_count': tasks.count(),
        'active_signals': active_signals[:3],
        'active_signals_count': active_signals.count(),
        'total_trades': total_trades,
        'winning_trades': winning_trades.count(),
        'losing_trades': losing_trades.count(),
        'trades': trades,  # send all trades with risk & rr_ratio
    }
    return render(request, 'trading/dashboard.html', context)
from django.db import connection
from django.core.exceptions import ValidationError
from decimal import Decimal, InvalidOperation

@login_required
def journal(request):
    settings = get_or_create_settings(request.user)
    trades = Trade.objects.filter(user=request.user)

    # Filter by status
    status_filter = request.GET.get('status', 'ALL')
    if status_filter != 'ALL':
        trades = trades.filter(status=status_filter)

    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        trades = trades.filter(
            Q(pair__icontains=search_query) | 
            Q(strategy__icontains=search_query)
        )

    try:
        # Attempt to fetch trades and access them safely
        trades = list(trades)  # Force evaluation here to catch issues early
    except InvalidOperation as e:
        trades = []  # If an error occurs, fallback to an empty list
        messages.error(request, f"Error loading trades: {str(e)}")

    if request.method == 'POST':
        form = TradeForm(request.POST, request.FILES)
        if form.is_valid():
            trade = form.save(commit=False)
            trade.user = request.user
            trade.risk_reward = trade.calculate_risk_reward()
            trade.save()
            messages.success(request, 'Trade added successfully!')
            return redirect('journal')
    else:
        form = TradeForm()

    context = {
        'trades': trades,
        'form': form,
        'settings': settings,
        'status_filter': status_filter,
        'search_query': search_query,
    }
    return render(request, 'trading/journal.html', context)

@login_required
def close_trade(request, trade_id):
    trade = get_object_or_404(Trade, id=trade_id, user=request.user)
    
    if request.method == 'POST':
        form = CloseTradeForm(request.POST)
        if form.is_valid():
            trade.exit_price = form.cleaned_data['exit_price']
            trade.status = 'CLOSED'
            trade.close_date = timezone.now()
            trade.pnl = trade.calculate_pnl()
            trade.save()
            messages.success(request, 'Trade closed successfully!')
            return redirect('journal')
    else:
        form = CloseTradeForm()
    
    return render(request, 'trading/close_trade.html', {'form': form, 'trade': trade})


@login_required
def delete_trade(request, trade_id):
    trade = get_object_or_404(Trade, id=trade_id, user=request.user)
    trade.delete()
    messages.success(request, 'Trade deleted!')
    return redirect('journal')

from decimal import Decimal, InvalidOperation
from django.core.exceptions import ValidationError

@login_required
def calculator(request):
    settings = get_or_create_settings(request.user)
    result = None

    if request.method == 'POST':
        form = LotSizeCalculatorForm(request.POST)
        if form.is_valid():
            try:
                data = form.cleaned_data
                account_balance = Decimal(data['account_balance'])
                risk_percent = Decimal(data['risk_percent'])
                stop_loss_pips = Decimal(data['stop_loss_pips'])
                pair = data['pair']

                # Validation: Ensure stop_loss_pips is not zero
                if stop_loss_pips == 0:
                    form.add_error('stop_loss_pips', 'Stop loss pips cannot be zero.')
                else:
                    # Risk amount in account currency
                    risk_amount = account_balance * (risk_percent / Decimal('100'))

                    # Determine pip/point value
                    if pair == 'XAUUSD':  # Gold
                        pip_value = Decimal('1.0')  # Each point = $1 per 0.01 lot
                    elif 'JPY' in pair:  # JPY pairs
                        pip_value = Decimal('0.01')
                    else:  # Major/Minor Forex pairs
                        pip_value = Decimal('0.0001')

                    # Units calculation
                    risk_per_pip = risk_amount / stop_loss_pips
                    units = risk_per_pip / pip_value

                    # Lot size (standard lot = 100,000 units for Forex)
                    if pair == 'XAUUSD':
                        lot_size = units / Decimal('100')  # 1 lot = 100 oz
                    else:
                        lot_size = units / Decimal('100000')

                    result = {
                        'lot_size': round(lot_size, 2),
                        'units': round(units),
                        'risk_amount': round(risk_amount, 2),
                    }

            except (InvalidOperation, ValueError, ZeroDivisionError) as e:
                form.add_error(None, 'Error in calculation: ' + str(e))
                result = None

    else:
        initial_data = {
            'account_balance': settings.account_balance,
            'risk_percent': settings.default_risk_percent,
            'stop_loss_pips': settings.default_stop_loss_pips,
            'leverage': settings.default_leverage,
        }
        form = LotSizeCalculatorForm(initial=initial_data)

    context = {
        'form': form,
        'result': result,
        'settings': settings,
    }
    return render(request, 'trading/calculator.html', context)

@login_required
def tasks(request):
    settings = get_or_create_settings(request.user)
    tasks = Task.objects.filter(user=request.user)
    
    # Filter by category
    category_filter = request.GET.get('category', 'ALL')
    if category_filter != 'ALL':
        tasks = tasks.filter(category=category_filter)
    
    pending_tasks = tasks.filter(completed=False)
    completed_tasks = tasks.filter(completed=True)
    
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.save()
            messages.success(request, 'Task added successfully!')
            return redirect('tasks')
    else:
        form = TaskForm()
    
    context = {
        'tasks': tasks,
        'pending_tasks': pending_tasks,
        'completed_tasks': completed_tasks,
        'form': form,
        'settings': settings,
        'category_filter': category_filter,
        'pending_count': pending_tasks.count(),
        'completed_count': completed_tasks.count(),
        'total_count': tasks.count(),
    }
    return render(request, 'trading/tasks.html', context)


@login_required
def toggle_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.completed = not task.completed
    task.save()
    return redirect('tasks')


@login_required
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.delete()
    messages.success(request, 'Task deleted!')
    return redirect('tasks')


# ===== ADMIN-ONLY VIEWS =====
@login_required
@admin_required
def signals(request):
    settings = get_or_create_settings(request.user)
    signals = Signal.objects.all()  # Admin sees ALL signals, not just their own
    
    active_signals = signals.filter(triggered=False)
    triggered_signals = signals.filter(triggered=True)
    
    if request.method == 'POST':
        form = SignalForm(request.POST)
        if form.is_valid():
            signal = form.save(commit=False)
            signal.user = request.user
            signal.save()
            messages.success(request, 'Signal created successfully!')
            return redirect('signals')
    else:
        form = SignalForm()
    
    context = {
        'signals': signals,
        'active_signals': active_signals,
        'triggered_signals': triggered_signals,
        'form': form,
        'settings': settings,
    }
    return render(request, 'trading/signals.html', context)


@login_required
@admin_required
def delete_signal(request, signal_id):
    signal = get_object_or_404(Signal, id=signal_id)
    signal.delete()
    messages.success(request, 'Signal deleted!')
    return redirect('signals')

import requests
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.http import JsonResponse
from django.views.decorators.http import require_POST
import json
from urllib.parse import quote

@login_required
@admin_required
def share_signal(request, signal_id, platform):
    signal = get_object_or_404(Signal, id=signal_id)
    settings = get_or_create_settings(request.user)
    
    message = signal.format_for_sharing()
    
    if platform == 'telegram':
        # Check if Telegram is configured
        if not settings.telegram_bot_token or not settings.telegram_chat_id:
            messages.warning(request, 'Please configure Telegram bot token and chat ID in settings first.')
            return redirect('signals')
            
        try:
            url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
            data = {
                'chat_id': settings.telegram_chat_id,
                'text': message,
                'parse_mode': 'Markdown',
            }
            response = requests.post(url, json=data, timeout=10)
            
            if response.status_code == 200:
                messages.success(request, '✅ Signal shared to Telegram successfully!')
            else:
                error_data = response.json()
                error_msg = error_data.get('description', 'Unknown error')
                messages.error(request, f'❌ Telegram error: {error_msg}')
                
        except requests.exceptions.ConnectionError:
            messages.error(request, '❌ Failed to connect to Telegram. Please check your internet connection.')
        except requests.exceptions.Timeout:
            messages.error(request, '❌ Telegram request timed out. Please try again.')
        except Exception as e:
            messages.error(request, f'❌ Failed to share: {str(e)}')
    
    elif platform == 'whatsapp':
        # Encode message for WhatsApp URL
        encoded_message = quote(message)
        whatsapp_url = f'https://wa.me/?text={encoded_message}'
        return redirect(whatsapp_url)
    
    elif platform == 'copy':
        # For copy, we'll return JSON response for AJAX or store in session
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': message,
                'signal_id': signal.id
            })
        else:
            # Store in session for non-AJAX requests
            request.session['copied_signal'] = {
                'id': signal.id,
                'message': message
            }
            messages.success(request, '📋 Signal ready to copy! Check the copy button.')
    
    return redirect('signals')

@login_required
@admin_required
@require_POST
def trigger_signal(request, signal_id):
    """Mark a signal as triggered (reached entry)"""
    signal = get_object_or_404(Signal, id=signal_id)
    signal.triggered = True
    signal.triggered_at = timezone.now()
    signal.save()
    
    messages.success(request, f'Signal for {signal.pair} marked as triggered!')
    return redirect('signals')

@login_required
@admin_required
@require_POST
def bulk_share_signals(request):
    """Share multiple signals at once"""
    signal_ids = request.POST.getlist('signal_ids')
    platform = request.POST.get('platform')
    settings = get_or_create_settings(request.user)
    
    signals = Signal.objects.filter(id__in=signal_ids)
    
    if not signals.exists():
        messages.error(request, 'No signals selected.')
        return redirect('signals')
    
    # Combine all signals into one message
    combined_message = "📊 *MULTIPLE TRADING SIGNALS* 📊\n\n"
    for signal in signals:
        combined_message += signal.format_for_sharing(include_header=False) + "\n---\n"
    
    if platform == 'telegram':
        # Similar Telegram sending logic
        pass
    
    return redirect('signals')

@login_required
def analytics(request):
    settings = get_or_create_settings(request.user)
    trades = Trade.objects.filter(user=request.user)
    tasks = Task.objects.filter(user=request.user)
    
    closed_trades = trades.filter(status='CLOSED')
    
    # Calculate stats
    total_trades = closed_trades.count()
    winning_trades = closed_trades.filter(pnl__gt=0)
    losing_trades = closed_trades.filter(pnl__lte=0)
    
    win_count = winning_trades.count()
    loss_count = losing_trades.count()
    win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0
    
    # Calculate percentages for pie chart
    win_pct = (win_count / total_trades * 100) if total_trades > 0 else 0
    loss_pct = (loss_count / total_trades * 100) if total_trades > 0 else 0
    
    # Handle Decimal values properly
    total_pnl = sum(Decimal(str(t.pnl or 0)) for t in closed_trades)
    
    total_profit = sum(Decimal(str(t.pnl or 0)) for t in winning_trades)
    total_loss = abs(sum(Decimal(str(t.pnl or 0)) for t in losing_trades))
    profit_factor = (total_profit / total_loss) if total_loss > 0 else (total_profit if total_profit > 0 else 0)
    
    avg_risk_reward = closed_trades.aggregate(Avg('risk_reward'))['risk_reward__avg'] or 0
    avg_profit = winning_trades.aggregate(Avg('pnl'))['pnl__avg'] or 0
    avg_loss = losing_trades.aggregate(Avg('pnl'))['pnl__avg'] or 0
    
    # Daily stats for chart (last 30 days)
    daily_stats = []
    chart_data = []
    for i in range(29, -1, -1):
        date = timezone.now().date() - timedelta(days=i)
        day_trades = closed_trades.filter(close_date__date=date)
        day_pnl = sum(Decimal(str(t.pnl or 0)) for t in day_trades)
        
        # Find max absolute P&L for scaling
        daily_stats.append({
            'date': date.strftime('%b %d'),
            'pnl': float(day_pnl),  # Convert to float for JSON/JS
            'trades': day_trades.count(),
        })
        
        # Add to chart data if there are trades
        if day_trades.exists():
            chart_data.append({
                'date': date.strftime('%b %d'),
                'pnl': float(day_pnl),
            })
    
    # Calculate max P&L for chart scaling
    max_pnl = max([abs(d['pnl']) for d in daily_stats]) if daily_stats else 1
    
    # Pair performance
    pair_stats = {}
    for trade in closed_trades:
        if trade.pair not in pair_stats:
            pair_stats[trade.pair] = {'trades': 0, 'pnl': Decimal('0'), 'wins': 0}
        pair_stats[trade.pair]['trades'] += 1
        if trade.pnl:
            pair_stats[trade.pair]['pnl'] += Decimal(str(trade.pnl))
            if trade.pnl > 0:
                pair_stats[trade.pair]['wins'] += 1
    
    pair_performance = [
        {
            'pair': pair,
            'trades': stats['trades'],
            'pnl': stats['pnl'],
            'win_rate': (stats['wins'] / stats['trades'] * 100) if stats['trades'] > 0 else 0,
        }
        for pair, stats in sorted(pair_stats.items(), key=lambda x: x[1]['pnl'], reverse=True)
    ]
    
    # Task completion
    tasks_total = tasks.count()
    tasks_completed = tasks.filter(completed=True).count()
    tasks_pending = tasks.filter(completed=False).count()
    task_completion_rate = (tasks_completed / tasks_total * 100) if tasks_total > 0 else 0
    
    # Best and worst trades
    best_trade = winning_trades.order_by('-pnl').first()
    worst_trade = losing_trades.order_by('pnl').first()
    
    # Calculate expectancy
    avg_win = float(avg_profit) if avg_profit else 0
    avg_loss = float(avg_loss) if avg_loss else 0
    expectancy = (win_rate/100 * avg_win) - ((1 - win_rate/100) * abs(avg_loss)) if total_trades > 0 else 0
    
    # Largest win/loss streaks
    streaks = []
    current_streak = {'type': None, 'count': 0}
    for trade in closed_trades.order_by('close_date'):
        is_win = trade.pnl and trade.pnl > 0
        if current_streak['type'] == is_win:
            current_streak['count'] += 1
        else:
            if current_streak['type'] is not None:
                streaks.append(current_streak.copy())
            current_streak = {'type': is_win, 'count': 1}
    if current_streak['type'] is not None:
        streaks.append(current_streak)
    
    max_win_streak = max([s['count'] for s in streaks if s['type']], default=0)
    max_loss_streak = max([s['count'] for s in streaks if not s['type']], default=0)
    
    context = {
        'settings': settings,
        'total_trades': total_trades,
        'winning_trades': win_count,
        'losing_trades': loss_count,
        'win_rate': win_rate,
        'win_pct': win_pct,  # Added for pie chart
        'loss_pct': loss_pct,  # Added for pie chart
        'total_pnl': total_pnl,
        'profit_factor': profit_factor,
        'avg_risk_reward': avg_risk_reward,
        'avg_profit': avg_profit,
        'avg_loss': avg_loss,
        'daily_stats': daily_stats,
        'chart_data': json.dumps(chart_data),  # For JavaScript chart
        'max_pnl': max_pnl,  # For chart scaling
        'pair_performance': pair_performance,
        'task_completion_rate': task_completion_rate,
        'tasks_total': tasks_total,
        'tasks_completed': tasks_completed,
        'tasks_pending': tasks_pending,
        'best_trade': best_trade,
        'worst_trade': worst_trade,
        'open_trades': trades.filter(status='OPEN').count(),
        'expectancy': expectancy,  # Added
        'max_win_streak': max_win_streak,  # Added
        'max_loss_streak': max_loss_streak,  # Added
    }
    return render(request, 'trading/analytics.html', context)

# ===== SETTINGS VIEW =====
@login_required
def settings_view(request):
    settings = get_or_create_settings(request.user)
    
    if request.method == 'POST':
        form = UserSettingsForm(request.POST, instance=settings)
        if form.is_valid():
            # If user is not admin, prevent changing admin-only fields
            if not request.user.is_superuser:
                # Reset Telegram fields to their original values
                original_settings = UserSettings.objects.get(user=request.user)
                form.instance.telegram_bot_token = original_settings.telegram_bot_token
                form.instance.telegram_chat_id = original_settings.telegram_chat_id
            
            form.save()
            messages.success(request, 'Settings saved successfully!')
            return redirect('settings')
    else:
        form = UserSettingsForm(instance=settings)
    
    # Get data counts
    trades_count = Trade.objects.filter(user=request.user).count()
    tasks_count = Task.objects.filter(user=request.user).count()
    signals_count = Signal.objects.filter(user=request.user).count()
    
    context = {
        'form': form,
        'settings': settings,
        'is_admin': request.user.is_superuser,  # Pass this to template
        'trades_count': trades_count,
        'tasks_count': tasks_count,
        'signals_count': signals_count,
    }
    return render(request, 'trading/settings.html', context)


@login_required
def export_trades(request):
    trades = Trade.objects.filter(user=request.user)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="trades_{timezone.now().date()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Pair', 'Direction', 'Entry Price', 'Exit Price', 'Stop Loss', 'Take Profit',
                     'Lot Size', 'Status', 'Open Date', 'Close Date', 'P&L', 'R:R', 'Strategy', 'Notes'])
    
    for trade in trades:
        writer.writerow([
            trade.pair, trade.direction, trade.entry_price, trade.exit_price or '',
            trade.stop_loss, trade.take_profit, trade.lot_size, trade.status,
            trade.open_date, trade.close_date or '', trade.pnl or 0,
            trade.risk_reward or 0, trade.strategy, trade.notes
        ])
    
    return response


@login_required
def export_tasks(request):
    tasks = Task.objects.filter(user=request.user)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="tasks_{timezone.now().date()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Title', 'Description', 'Category', 'Priority', 'Completed', 'Due Date', 'Created At'])
    
    for task in tasks:
        writer.writerow([
            task.title, task.description, task.category, task.priority,
            task.completed, task.due_date or '', task.created_at
        ])
    
    return response


@login_required
def export_signals(request):
    signals = Signal.objects.filter(user=request.user)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="signals_{timezone.now().date()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Pair', 'Direction', 'Entry Price', 'Stop Loss', 'Take Profit',
                     'Timeframe', 'Notes', 'Created At', 'Triggered'])
    
    for signal in signals:
        writer.writerow([
            signal.pair, signal.direction, signal.entry_price, signal.stop_loss,
            signal.take_profit, signal.timeframe, signal.notes,
            signal.created_at, signal.triggered
        ])
    
    return response


def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid credentials')
    return render(request, 'trading/login.html')


def user_logout(request):
    logout(request)
    return redirect('login')


# views.py (replace the existing register function)

from .forms import RegistrationForm
from django.contrib.auth import login
from django.contrib import messages
from django.shortcuts import render, redirect

def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            # Create user
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password']
            )
            # Create user settings
            account_type = form.cleaned_data['account_type']
            if account_type == 'DEMO':
                initial_balance = 100  # default demo balance
            else:
                initial_balance = form.cleaned_data['real_balance']

            settings = UserSettings.objects.create(
                user=user,
                account_balance=initial_balance,
                account_type=account_type,
                broker_name=form.cleaned_data.get('broker_name', ''),
                account_number=form.cleaned_data.get('account_number', ''),
                # other fields will take default values from the model
            )
            # Log the user in
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('dashboard')
    else:
        form = RegistrationForm()

    return render(request, 'trading/register.html', {'form': form})

# views.py
import json
import logging
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from decimal import Decimal, InvalidOperation

logger = logging.getLogger(__name__)

@csrf_exempt
@require_POST
def signal_webhook(request, signal_id, secret):
    """
    Webhook endpoint for receiving price alerts
    URL: /webhook/signal/<signal_id>/<secret>/
    """
    try:
        # Get the signal
        from .models import Signal
        signal = get_object_or_404(Signal, id=signal_id, webhook_secret=secret)
        
        # Update webhook stats
        signal.webhook_calls += 1
        signal.last_webhook_at = timezone.now()
        signal.save(update_fields=['webhook_calls', 'last_webhook_at'])
        
        # Check if already triggered
        if signal.triggered:
            return JsonResponse({
                'status': 'already_triggered',
                'message': f'Signal for {signal.pair} was already triggered at {signal.triggered_price}',
                'signal_id': str(signal.id)
            }, status=200)  # Return 200 so TradingView doesn't retry
        
        # Parse the webhook data
        try:
            data = json.loads(request.body.decode('utf-8'))
        except json.JSONDecodeError:
            # Try to parse as form data
            data = request.POST.dict()
        
        logger.info(f"Webhook received for {signal.pair} (Signal: {signal.id}): {data}")
        
        # Extract price from webhook data
        price = extract_price_from_webhook(data, signal)
        
        if not price:
            return JsonResponse({
                'status': 'error',
                'message': 'Could not extract price from webhook data. Expected fields: price, close, last, current, value',
                'received_data': data
            }, status=400)
        
        # Trigger the signal
        success, message = signal.trigger(price, method='WEBHOOK')
        
        if success:
            return JsonResponse({
                'status': 'success',
                'message': message,
                'signal': {
                    'id': str(signal.id),
                    'pair': signal.pair,
                    'direction': signal.direction,
                    'entry': float(signal.entry_price),
                    'triggered_at': signal.triggered_at.isoformat(),
                    'triggered_price': float(signal.triggered_price)
                }
            })
        else:
            return JsonResponse({
                'status': 'error',
                'message': message
            }, status=400)
        
    except Exception as e:
        logger.error(f"Webhook error for signal {signal_id}: {str(e)}")
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

def extract_price_from_webhook(data, signal):
    """Extract price from various webhook formats"""
    
    # Common price field names
    price_fields = [
        'price', 'close', 'last', 'current', 'value', 
        'entry', 'bid', 'ask', 'rate', 'Price', 'Close'
    ]
    
    # Check direct fields
    for field in price_fields:
        if field in data:
            try:
                return Decimal(str(data[field]))
            except (ValueError, TypeError, InvalidOperation):
                continue
    
    # Check nested data
    if isinstance(data, dict):
        # TradingView format
        if 'ticker' in data and 'close' in data:
            try:
                return Decimal(str(data['close']))
            except (ValueError, TypeError, InvalidOperation):
                pass
        
        # Pineconnector format
        if 'Symbol' in data and 'Bid' in data:
            try:
                return Decimal(str(data['Bid']))
            except (ValueError, TypeError, InvalidOperation):
                pass
        
        # MetaTrader format
        if 'Symbol' in data and 'Price' in data:
            try:
                return Decimal(str(data['Price']))
            except (ValueError, TypeError, InvalidOperation):
                pass
        
        # Check all values for decimal-like strings
        for key, value in data.items():
            if isinstance(value, (int, float)) or (isinstance(value, str) and value.replace('.', '').replace('-', '').isdigit()):
                try:
                    return Decimal(str(value))
                except (ValueError, TypeError, InvalidOperation):
                    continue
    
    return None



@login_required
@require_POST
def test_telegram(request):
    """Test Telegram integration"""
    settings = get_or_create_settings(request.user)
    
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return JsonResponse({
            'success': False,
            'message': 'Telegram not configured'
        })
    
    # Send test message
    message = "🔔 *Test Notification* 🔔\n\nYour Telegram integration is working!"
    
    try:
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
        data = {
            'chat_id': settings.telegram_chat_id,
            'text': message,
            'parse_mode': 'Markdown'
        }
        response = requests.post(url, json=data)
        
        if response.status_code == 200:
            return JsonResponse({'success': True, 'message': 'Test message sent!'})
        else:
            return JsonResponse({'success': False, 'message': 'Telegram error'})
    except:
        return JsonResponse({'success': False, 'message': 'Connection error'})
    

@login_required
@require_POST
def reset_settings(request):
    """Reset all user settings to defaults"""
    settings = get_or_create_settings(request.user)
    
    # Reset to default values
    settings.account_balance = 10000.00
    settings.currency = 'USD'
    settings.dark_mode = False
    settings.notifications_enabled = True
    settings.default_risk_percent = 2.0
    settings.default_stop_loss_pips = 30
    settings.default_leverage = 100
    settings.telegram_bot_token = ''
    settings.telegram_chat_id = ''
    settings.save()
    
    messages.success(request, 'Settings reset to defaults successfully!')
    return redirect('settings')