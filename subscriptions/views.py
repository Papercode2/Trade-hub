import stripe
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from trading.models import Trade, Signal
from django.db.models import Sum
from decimal import Decimal

from .models import Plan, Subscription, Mentor, Booking
from .decorators import subscription_required

stripe.api_key = settings.STRIPE_SECRET_KEY

# ===== SUBSCRIPTION PLANS & PAYMENTS =====
@login_required
def subscription_plans(request):
    plans = Plan.objects.all().order_by('sort_order')
    current_sub = request.user.subscription if hasattr(request.user, 'subscription') else None
    return render(request, 'subscriptions/plans.html', {
        'plans': plans,
        'current_sub': current_sub,
    })

@login_required
def create_checkout_session(request, plan_id):
    plan = get_object_or_404(Plan, id=plan_id)
    try:
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price': plan.stripe_price_id,
                'quantity': 1,
            }],
            mode='subscription',
            success_url=request.build_absolute_uri('/subscriptions/success/') + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=request.build_absolute_uri('/subscriptions/cancel/'),
            client_reference_id=request.user.id,
        )
        return redirect(checkout_session.url)
    except Exception as e:
        messages.error(request, f"Could not create checkout session: {str(e)}")
        return redirect('subscription_plans')

@login_required
def payment_success(request):
    session_id = request.GET.get('session_id')
    if not session_id:
        messages.error(request, "No session ID provided.")
        return redirect('subscription_plans')
    try:
        session = stripe.checkout.Session.retrieve(session_id)
        subscription_id = session.subscription
        stripe_sub = stripe.Subscription.retrieve(subscription_id)
        price_id = stripe_sub['items']['data'][0]['price']['id']
        plan = Plan.objects.get(stripe_price_id=price_id)
        sub, created = Subscription.objects.update_or_create(
            user=request.user,
            defaults={
                'plan': plan,
                'stripe_subscription_id': subscription_id,
                'status': stripe_sub['status'],
                'end_date': timezone.datetime.fromtimestamp(stripe_sub['current_period_end']),
                'auto_renew': not stripe_sub['cancel_at_period_end'],
            }
        )
        messages.success(request, f"Welcome to the {plan.name} plan!")
    except Exception as e:
        messages.error(request, f"Error verifying payment: {str(e)}")
    return redirect('subscription_plans')

@login_required
def payment_cancel(request):
    messages.info(request, "Checkout cancelled. You can try again anytime.")
    return redirect('subscription_plans')

@login_required
def manage_subscription(request):
    try:
        subscription = request.user.subscription
    except (AttributeError, Subscription.DoesNotExist):
        messages.warning(request, "You don't have an active subscription.")
        return redirect('subscription_plans')

    if not subscription.is_active():
        messages.warning(request, "Your subscription is not active.")
        return redirect('subscription_plans')

    context = {
        'subscription': subscription,
        'plan': subscription.plan,
    }
    return render(request, 'subscriptions/manage.html', context)

@login_required
def cancel_subscription(request):
    if request.method == 'POST':
        sub = request.user.subscription
        sub.status = 'canceled'
        sub.auto_renew = False
        sub.save()
        messages.success(request, 'Your subscription has been cancelled.')
        return redirect('subscription_plans')
    else:
        return render(request, 'subscriptions/cancel_subscription.html', {
            'subscription': request.user.subscription
        })

# ===== COPY TRADING =====
@login_required
@subscription_required()
def copy_trading_dashboard(request):
    master = User.objects.filter(is_superuser=True).first() or request.user
    trades = Trade.objects.filter(user=master).order_by('-open_date')
    signals = Signal.objects.filter(user=master).order_by('-created_at')
    open_trades = trades.filter(status='OPEN')
    closed_trades = trades.filter(status='CLOSED')
    total_closed = closed_trades.count()
    winning_trades = closed_trades.filter(pnl__gt=0).count()
    losing_trades = closed_trades.filter(pnl__lte=0).count()
    win_rate = (winning_trades / total_closed * 100) if total_closed > 0 else 0
    total_pnl = closed_trades.aggregate(Sum('pnl'))['pnl__sum'] or Decimal('0.00')
    recent_trades = trades[:5]
    context = {
        'master': master,
        'trades': trades,
        'open_trades': open_trades,
        'signals': signals,
        'recent_trades': recent_trades,
        'total_trades': trades.count(),
        'open_count': open_trades.count(),
        'win_rate': win_rate,
        'total_pnl': total_pnl,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'currency': request.user.settings.currency if hasattr(request.user, 'settings') else 'USD',
    }
    return render(request, 'subscriptions/copy_trading.html', context)

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Mentor, Booking
from .decorators import subscription_required  # your custom decorator

@login_required
@subscription_required(feature='mentorship')  # requires plan with mentorship
def mentor_list(request):
    mentors = Mentor.objects.filter(is_active=True)
    return render(request, 'subscriptions/mentor_list.html', {'mentors': mentors})

@login_required
@subscription_required(feature='mentorship')
def book_session(request, mentor_id):
    mentor = get_object_or_404(Mentor, id=mentor_id, is_active=True)

    # Optional: Check remaining mentorship hours from user's subscription
    sub = request.user.subscription
    used_hours = getattr(sub, 'mentorship_hours_used', 0)  # if you added this field
    available_hours = sub.plan.mentorship_hours - used_hours
    if available_hours <= 0:
        messages.error(request, "You have used all your mentorship hours.")
        return redirect('mentor_list')

    if request.method == 'POST':
        date_str = request.POST.get('date')
        time_str = request.POST.get('start_time')
        duration = int(request.POST.get('duration', 60))

        # Validate required fields
        if not date_str or not time_str:
            messages.error(request, "Please select a date and time.")
            return redirect('book_session', mentor_id=mentor_id)

        # Parse and validate datetime
        try:
            start_datetime = timezone.make_aware(
                datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            )
        except (ValueError, TypeError):
            messages.error(request, "Invalid date or time format.")
            return redirect('book_session', mentor_id=mentor_id)

        # Ensure future booking
        if start_datetime <= timezone.now():
            messages.error(request, "Please select a future time.")
            return redirect('book_session', mentor_id=mentor_id)

        # Check if the requested duration exceeds available hours
        if duration > available_hours * 60:
            messages.error(
                request,
                f"You only have {available_hours} hours remaining. Please choose a shorter session."
            )
            return redirect('book_session', mentor_id=mentor_id)

        # Check for overlapping bookings with the same mentor
        end_datetime = start_datetime + timedelta(minutes=duration)
        conflicts = Booking.objects.filter(
            mentor=mentor,
            status__in=['pending', 'confirmed'],
            date=start_datetime.date(),
        ).exclude(
            # Exclude bookings that end before this one starts, or start after this one ends
            start_time__gte=end_datetime.time()
        ).exclude(
            # Actually, a proper overlap check is more complex.
            # Simplified: any booking that starts before this one ends AND ends after this one starts.
            # Since we only have start_time and duration, we can compute end_time in Python.
            # But for DB query, we can do:
            start_time__gte=end_datetime.time()  # bookings that start after our end -> no conflict
        ).filter(
            # And also ensure we don't conflict with bookings that end after we start
            # We need to check end_time in Python, but it's easier to loop.
        )
        # For simplicity, let's do a manual loop (acceptable for low volume)
        for booking in Booking.objects.filter(
            mentor=mentor,
            status__in=['pending', 'confirmed'],
            date=start_datetime.date(),
        ):
            booking_end = datetime.combine(booking.date, booking.start_time) + timedelta(minutes=booking.duration)
            booking_end = timezone.make_aware(booking_end)
            if not (end_datetime <= booking_end.replace(hour=0, minute=0) or start_datetime >= booking_end):
                messages.error(request, "Mentor is not available at that time.")
                return redirect('book_session', mentor_id=mentor_id)

        # Create booking
        booking = Booking.objects.create(
            student=request.user,
            mentor=mentor,
            date=start_datetime.date(),
            start_time=start_datetime.time(),
            duration=duration,
            status='pending'
        )

        messages.success(
            request,
            f"Booking request sent to {mentor.user.username}. It will be confirmed shortly."
        )
        return redirect('my_sessions')

    return render(request, 'subscriptions/book_session.html', {'mentor': mentor})

@login_required
def my_sessions(request):
    as_student = Booking.objects.filter(student=request.user).order_by('-date', '-start_time')
    if hasattr(request.user, 'mentor_profile'):
        as_mentor = Booking.objects.filter(mentor=request.user.mentor_profile).order_by('-date', '-start_time')
    else:
        as_mentor = None
    return render(request, 'subscriptions/my_sessions.html', {
        'as_student': as_student,
        'as_mentor': as_mentor,
    })

@login_required
def cancel_session(request, session_id):
    booking = get_object_or_404(Booking, id=session_id, student=request.user)
    if booking.status in ['pending', 'confirmed']:
        booking.status = 'cancelled'
        booking.save()
        messages.success(request, "Session cancelled.")
    else:
        messages.error(request, "This session cannot be cancelled.")
    return redirect('my_sessions')

# ===== PAYMENT METHOD PLACEHOLDERS =====
@login_required
def create_stripe_payment(request):
    if request.method == 'POST':
        plan_id = request.POST.get('plan_id')
        return HttpResponse(f"Stripe payment for plan {plan_id} - Under construction")
    return HttpResponse("Invalid request", status=400)

@login_required
def create_paypal_payment(request):
    if request.method == 'POST':
        plan_id = request.POST.get('plan_id')
        return HttpResponse(f"PayPal payment for plan {plan_id} - Under construction")
    return HttpResponse("Invalid request", status=400)

@login_required
def create_binance_payment(request):
    if request.method == 'POST':
        plan_id = request.POST.get('plan_id')
        crypto_currency = request.POST.get('crypto_currency')
        txid = request.POST.get('txid')
        return HttpResponse(f"Binance payment for plan {plan_id} with {crypto_currency} - Under construction")
    return HttpResponse("Invalid request", status=400)

@login_required
def create_mpesa_payment(request):
    if request.method == 'POST':
        plan_id = request.POST.get('plan_id')
        phone = request.POST.get('phone_number')
        return HttpResponse(f"M-Pesa payment for plan {plan_id} to phone {phone} - Under construction")
    return HttpResponse("Invalid request", status=400)

# ===== WEBHOOKS (placeholders) =====
@csrf_exempt
def stripe_webhook(request):
    return HttpResponse("Stripe webhook received")

@csrf_exempt
def paypal_webhook(request):
    return HttpResponse("PayPal webhook received")

@csrf_exempt
def binance_webhook(request):
    return HttpResponse("Binance webhook received")

@csrf_exempt
def mpesa_callback(request):
    return HttpResponse("M-Pesa callback received")

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Count
from .models import Bot
from .decorators import subscription_required   # your custom decorator
@login_required
@subscription_required(feature='max_bots')   # checks plan.max_bots > 0
def trending_bots(request):
    trending = Bot.objects.filter(is_active=True).order_by('-total_users')[:10]
    context = {'trending_bots': trending}
    return render(request, 'subscriptions/trending_bots.html', context)

# You can keep the bot_marketplace placeholder for future use,
# or remove it entirely if no longer needed.
@login_required
def bot_marketplace(request):
    return render(request, 'subscriptions/bot_marketplace.html')
