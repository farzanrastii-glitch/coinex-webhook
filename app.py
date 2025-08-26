from flask import Flask, request, jsonify
import time, hmac, hashlib, requests, os

ACCESS_KEY = "9EF70B07308F48D0B0221EAAA48FC75A"
SECRET_KEY = "309ADA11E9B3DD8D48DDDE8EEBD0595D110F1C37BC0D9844"

app = Flask(__name__)

def coinex_request(method, path, params=None):
    url = f"https://api.coinex.com/v1{path}"
    if not params:
        params = {}
    params["access_id"] = ACCESS_KEY
    params["tonce"] = int(time.time() * 1000)

    # ساختن کوئری‌استرینگ برای امضا
    query_string = '&'.join([f"{key}={params[key]}" for key in sorted(params)])
    to_sign = query_string + f"&secret_key={SECRET_KEY}"
    signature = hashlib.md5(to_sign.encode('utf-8')).hexdigest().upper()
    headers = {"Content-Type": "application/json"}
    params["sign"] = signature

    if method == "GET":
        return requests.get(url, params=params, headers=headers).json()
    else:
        return requests.post(url, json=params, headers=headers).json()

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    if not data or "action" not in data:
        return jsonify({"status": "error", "message": "Invalid data"}), 400

    market = data["market"]
    amount = data["amount"]

    side = 1 if data["action"] == "buy" else 2

    order = coinex_request("POST", "/order/market", {
        "market": market,
        "type": side,
        "amount": amount
    })
    return jsonify(order)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
