from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError
from .models import Plan, Subscription

class SubscriptionForm(forms.ModelForm):
    class Meta:
        model = Subscription
        fields = '__all__'

    def clean_user(self):
        user = self.cleaned_data.get('user')
        # When creating a new subscription, check if the user already has one
        if not self.instance.pk and Subscription.objects.filter(user=user).exists():
            raise ValidationError("This user already has a subscription. Edit the existing one instead.")
        return user

@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'price_monthly', 'price_yearly', 'max_signals', 'max_copy_accounts', 'max_bots', 'mentorship_hours', 'sort_order')
    list_editable = ('sort_order', 'price_monthly', 'price_yearly')
    search_fields = ('name',)
    list_filter = ('max_signals', 'max_copy_accounts', 'mentorship_hours')
    ordering = ('sort_order',)
    fieldsets = (
        (None, {
            'fields': ('name', 'stripe_price_id', 'sort_order')
        }),
        ('Pricing', {
            'fields': ('price_monthly', 'price_yearly')
        }),
        ('Features', {
            'fields': ('features', 'max_signals', 'max_copy_accounts', 'max_bots', 'mentorship_hours')
        }),
    )

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    form = SubscriptionForm
    list_display = ('user', 'plan', 'payment_method', 'status', 'start_date', 'end_date', 'auto_renew', 'is_active')
    list_filter = ('status', 'plan', 'payment_method', 'auto_renew')
    search_fields = ('user__username', 'user__email', 'stripe_subscription_id', 'paypal_subscription_id', 'binance_txid', 'mpesa_txid')
    readonly_fields = ('created_at', 'updated_at')
    raw_id_fields = ('user',)  # Keeps the user lookup efficient, even with many users
    date_hierarchy = 'start_date'
    ordering = ('-start_date',)
    fieldsets = (
        (None, {
            'fields': ('user', 'plan', 'payment_method')
        }),
        ('Gateway Identifiers', {
            'fields': ('stripe_subscription_id', 'paypal_subscription_id', 'binance_txid', 'mpesa_txid')
        }),
        ('Status & Dates', {
            'fields': ('status', 'start_date', 'end_date', 'auto_renew')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def is_active(self, obj):
        return obj.is_active()
    is_active.boolean = True
    is_active.short_description = 'Active'

from django.contrib import admin
from .models import Mentor, Booking

@admin.register(Mentor)
class MentorAdmin(admin.ModelAdmin):
    list_display = ('user', 'expertise', 'hourly_rate', 'is_active')
    list_filter = ('is_active', 'expertise')
    search_fields = ('user__username', 'bio')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('student', 'mentor', 'date', 'start_time', 'status')
    list_filter = ('status', 'date')
    search_fields = ('student__username', 'mentor__user__username')

from .models import Bot   # at the top

@admin.register(Bot)
class BotAdmin(admin.ModelAdmin):
    list_display = ('name', 'creator', 'total_users', 'performance_30d', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'creator__username')