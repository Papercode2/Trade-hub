# test_webhook.py
import requests
import json

# Your webhook URL (copy from your signals page)
webhook_url = "http://127.0.0.1:8000/webhook/signal/b0cacae7-14c0-4ac9-8554-41c98162dd8d/25d38aa4-53eb-4b70-87d6-628eaf7f51d2/"

# Test data (simulating TradingView alert)
test_data = {
    "pair": "XAUUSD",
    "price": 5000.00,
    "close": 5000.00,
    "time": "2024-02-25T12:00:00Z"
}

print("=" * 50)
print("📤 TESTING WEBHOOK")
print("=" * 50)
print(f"URL: {webhook_url}")
print(f"\n📦 Sending data:")
print(json.dumps(test_data, indent=2))
print("-" * 50)

# Send the request
try:
    response = requests.post(
        webhook_url,
        json=test_data,
        headers={'Content-Type': 'application/json'},
        timeout=10
    )
    
    print(f"\n📥 Response (Status {response.status_code}):")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
        print("\n✅ SUCCESS! Signal should be triggered.")
        print("👉 Go to http://127.0.0.1:8000/signals/ and click the 'Triggered' tab")
    else:
        print(f"Error: {response.text}")
        
except requests.exceptions.ConnectionError:
    print("\n❌ ERROR: Cannot connect to Django server!")
    print("👉 Make sure your Django server is running: python manage.py runserver")
except Exception as e:
    print(f"\n❌ ERROR: {str(e)}")

print("\n" + "=" * 50)