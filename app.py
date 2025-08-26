from flask import Flask, request, jsonify

import os

import time

import hashlib

import hmac

import requests

app = Flask(name)

COINEX_API_URL = “https://api.coinex.com/v1” # نقطه پایه API

def get_env_keys():

access = os.environ.get("9EF70B07308F48D0B0221EAAA48FC75A")
secret = os.environ.get("309ADA11E9B3DD8D48DDDE8EEBD0595D110F1C37BC0D9844")
if not access or not secret:
raise EnvironmentError("COINEX_ACCESS_KEY or COINEX_SECRET_KEY not set in environment")
return access, secret
def coinex_signature(params: dict, secret_key: str) -> str:

"""
ساده‌ترین روش تولید signature مطابق مستندات CoinEx (HMAC-SHA256 روی query string).
توجه: اگر مستندات CoinEx تغییر کند باید مطابق آن به‌روزرسانی شود.
"""
# مرتب‌سازی پارامترها براساس کلیدشان و ساخت query string
query = "&".join(f"{k}={params[k]}" for k in sorted(params))
return hmac.new(secret_key.encode(), query.encode(), hashlib.sha256).hexdigest()
def place_market_order(symbol: str, side: str, amount: float):

"""
ارسال سفارش Market به CoinEx.
side: "buy" یا "sell"
amount: برای بازار اسپات معمولاً مقدار دارایی پایه یا مقدار ارز را می‌دهیم (مطابق مستندات API)
"""
access, secret = get_env_keys()

path = "/order/market"  # مسیر عمومی، اگر API تو متفاوت است باید اصلاح شود
ts = int(time.time())
params = {
"access_id": access,
"market": symbol.lower(),   # coinex اغلب نمادها را با حروف کوچک می‌پذیرد، مثل btcusdt
"type": side.lower(),       # buy یا sell
"amount": str(amount),
"tonce": str(int(time.time() * 1000)),  # nonce/tonce معمولاً لازم است
}

# signature
sign = coinex_signature(params, secret)
params["sign"] = sign

url = COINEX_API_URL + path
try:
resp = requests.post(url, data=params, timeout=10)
except Exception as e:
app.logger.error(f"HTTP error when calling CoinEx: {e}")
return {"success": False, "error": str(e)}

try:
j = resp.json()
except Exception:
app.logger.error(f"Non-JSON response from CoinEx: {resp.text}")
return {"success": False, "error": "Non-JSON response", "raw": resp.text}

if resp.status_code != 200 or not j.get("code", 0) == 0:
# CoinEx معمولاً یک فیلد code و message برمی‌گرداند؛ بررسی کن
app.logger.error(f"CoinEx API error: status={resp.status_code} body={j}")
return {"success": False, "error": j}

return {"success": True, "data": j}
@app.route(“/”, methods=[“GET”])

def index():

return "Webhook server is running", 200
@app.route(“/webhook”, methods=[“POST”])

def webhook():

data = request.get_json(silent=True)
if not data:
return jsonify({"error": "Invalid or missing JSON"}), 400

app.logger.info(f"Received webhook: {data}")

# انتظار ورودی ساده: {"action":"BUY","symbol":"BTCUSDT","amount":0.001}
action = str(data.get("action", "")).upper()
symbol = data.get("symbol")
amount = data.get("amount")

if action not in ("BUY", "SELL"):
return jsonify({"error": "action must be BUY or SELL"}), 400
if not symbol or not amount:
return jsonify({"error": "symbol and amount are required"}), 400

# تبدیل ورودی به فرمت مورد نیاز
side = "buy" if action == "BUY" else "sell"
try:
amount_f = float(amount)
except Exception:
return jsonify({"error": "amount must be a number"}), 400

# ارسال سفارش به CoinEx
result = place_market_order(symbol, side, amount_f)
if not result.get("success"):
return jsonify({"status": "error", "detail": result.get("error")}), 500

return jsonify({"status": "ok", "coinex_response": result.get("data")}), 200
if name == “main”:

port = int(os.environ.get("PORT", 5000))
app.run(host="0.0.0.0", port=port)
