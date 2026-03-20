from django.contrib import admin
from .models import Trade, Task, Signal, UserSettings

@admin.register(Trade)
class TradeAdmin(admin.ModelAdmin):
    list_display = ['pair', 'direction', 'entry_price', 'exit_price', 'status', 'pnl', 'user', 'open_date']
    list_filter = ['status', 'direction', 'pair', 'open_date']
    search_fields = ['pair', 'strategy', 'notes', 'user__username']
    date_hierarchy = 'open_date'

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'priority', 'completed', 'user', 'created_at']
    list_filter = ['category', 'priority', 'completed']
    search_fields = ['title', 'description', 'user__username']

@admin.register(Signal)
class SignalAdmin(admin.ModelAdmin):
    list_display = ['pair', 'direction', 'entry_price', 'timeframe', 'triggered', 'user', 'created_at']
    list_filter = ['direction', 'timeframe', 'triggered']
    search_fields = ['pair', 'notes', 'user__username']

@admin.register(UserSettings)
class UserSettingsAdmin(admin.ModelAdmin):
    list_display = ['user', 'account_balance', 'currency', 'default_risk_percent', 'notifications_enabled']
    search_fields = ['user__username']