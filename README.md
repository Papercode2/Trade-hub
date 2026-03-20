# Trader's Hub - Django Trading Toolkit

A comprehensive trading toolkit built with Django, featuring a trading journal, lot size calculator, task planner, signals sharing, and analytics dashboard.

## Features

- **Dashboard**: Overview of account balance, today's P&L, win rate, and quick stats
- **Trading Journal**: Log trades with screenshots, track P&L, and manage open/closed positions
- **Lot Size Calculator**: Risk-based position sizing with real-time calculations
- **Tasks & Planner**: Organize pre-market, live-market, and post-market tasks
- **Signals & Alerts**: Create and share trading signals to Telegram/WhatsApp
- **Analytics**: Performance charts, win/loss distribution, pair analysis
- **Settings**: Customizable risk parameters, Telegram bot integration, data export

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd django_traders_hub
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run migrations:
```bash
python manage.py migrate
```

5. Create a superuser:
```bash
python manage.py createsuperuser
```

6. Run the development server:
```bash
python manage.py runserver
```

7. Access the application at `http://127.0.0.1:8000/`

## Production Deployment

1. Set environment variables:
```bash
export DEBUG=False
export SECRET_KEY=your-secret-key
export ALLOWED_HOSTS=your-domain.com
```

2. Collect static files:
```bash
python manage.py collectstatic
```

3. Run with Gunicorn:
```bash
gunicorn traders_hub.wsgi:application
```

## Project Structure

```
django_traders_hub/
├── traders_hub/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── trading/              # Main Django app
│   ├── models.py         # Data models
│   ├── views.py          # View logic
│   ├── forms.py          # Forms
│   ├── urls.py           # URL routing
│   ├── admin.py          # Admin configuration
│   └── templates/        # HTML templates
│       └── trading/
│           ├── base.html
│           ├── dashboard.html
│           ├── journal.html
│           ├── calculator.html
│           ├── tasks.html
│           ├── signals.html
│           ├── analytics.html
│           ├── settings.html
│           ├── login.html
│           └── register.html
├── media/                # User uploads
├── staticfiles/          # Collected static files
├── db.sqlite3            # SQLite database
├── requirements.txt
└── manage.py
```

## Technology Stack

- **Backend**: Django 5.0+
- **Database**: SQLite (default), can be configured for PostgreSQL/MySQL
- **Frontend**: Tailwind CSS (via CDN), vanilla JavaScript
- **Authentication**: Django built-in auth
- **Styling**: Tailwind CSS with dark mode support

## License

MIT License
"# Trade-hub" 
