from django.urls import path
from . import views

urlpatterns = [
    # Subscription & payment URLs
    path('plans/', views.subscription_plans, name='subscription_plans'),
    path('checkout/<int:plan_id>/', views.create_checkout_session, name='checkout'),
    path('success/', views.payment_success, name='payment_success'),
    path('cancel/', views.payment_cancel, name='payment_cancel'),
    path('manage/', views.manage_subscription, name='manage_subscription'),
    path('cancel-subscription/', views.cancel_subscription, name='cancel_subscription'),

    # Copy trading
    path('copy-trading/', views.copy_trading_dashboard, name='copy_trading_dashboard'),

    # Bot marketplace (placeholder)
   path('bots/trending/', views.trending_bots, name='trending_bots'),
path('bots/', views.bot_marketplace, name='bot_marketplace'),
    # Mentorship (real views)
    path('mentorship/', views.mentor_list, name='mentor_list'),
    path('mentorship/book/<int:mentor_id>/', views.book_session, name='book_session'),
    path('mentorship/my-sessions/', views.my_sessions, name='my_sessions'),
    path('mentorship/cancel/<int:session_id>/', views.cancel_session, name='cancel_session'),

    # Payment method placeholders (for future integration)
    path('create-stripe-payment/', views.create_stripe_payment, name='create_stripe_payment'),
    path('create-paypal-payment/', views.create_paypal_payment, name='create_paypal_payment'),
    path('create-binance-payment/', views.create_binance_payment, name='create_binance_payment'),
    path('create-mpesa-payment/', views.create_mpesa_payment, name='create_mpesa_payment'),

    # Webhook endpoints
    path('stripe-webhook/', views.stripe_webhook, name='stripe_webhook'),
    path('paypal-webhook/', views.paypal_webhook, name='paypal_webhook'),
    path('binance-webhook/', views.binance_webhook, name='binance_webhook'),
    path('mpesa-callback/', views.mpesa_callback, name='mpesa_callback'),
]