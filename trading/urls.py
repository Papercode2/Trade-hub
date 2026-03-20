from django.urls import path
from . import views

urlpatterns = [
    # Dashboard & Main Pages
    path('', views.dashboard, name='dashboard'),
    path('journal/', views.journal, name='journal'),
    path('calculator/', views.calculator, name='calculator'),
    path('analytics/', views.analytics, name='analytics'),
    path('settings/', views.settings_view, name='settings'),
    
    # Authentication
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('register/', views.register, name='register'),
    
    # Trade Management
    path('journal/close/<uuid:trade_id>/', views.close_trade, name='close_trade'),
    path('journal/delete/<uuid:trade_id>/', views.delete_trade, name='delete_trade'),
    
    # Task Management
    path('tasks/', views.tasks, name='tasks'),
    path('tasks/toggle/<uuid:task_id>/', views.toggle_task, name='toggle_task'),
    path('tasks/delete/<uuid:task_id>/', views.delete_task, name='delete_task'),
    
    # Signal Management
    path('signals/', views.signals, name='signals'),
    path('signal/<uuid:signal_id>/trigger/', views.trigger_signal, name='trigger_signal'),
    path('signal/<uuid:signal_id>/share/<str:platform>/', views.share_signal, name='share_signal'),
    path('signal/<uuid:signal_id>/delete/', views.delete_signal, name='delete_signal'),
    
    # Webhook (for automatic triggering)
    path('webhook/signal/<uuid:signal_id>/<uuid:secret>/', views.signal_webhook, name='signal_webhook'),
    
    # Export Functions
    path('export/trades/', views.export_trades, name='export_trades'),
    path('export/tasks/', views.export_tasks, name='export_tasks'),
    path('export/signals/', views.export_signals, name='export_signals'),

    path('settings/test-telegram/', views.test_telegram, name='test_telegram'),
path('settings/reset/', views.reset_settings, name='reset_settings'),
]