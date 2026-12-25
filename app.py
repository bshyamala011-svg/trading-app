from flask import Flask, redirect, render_template, request, url_for

from db import add_api_key, get_history, get_saved_keys, init_db
from trading_engine import get_bot_state, set_bot_config_and_start, stop_bot

app = Flask(__name__)
init_db()


@app.route("/")
def home():
    history = get_history()
    saved_keys = get_saved_keys()
    is_running, cfg = get_bot_state()
    return render_template(
        "index.html",
        is_running=is_running,
        config=cfg,
        history=history,
        saved_keys=saved_keys,
    )


@app.route("/save_key", methods=["POST"])
def save_key():
    name = (request.form.get("key_name") or "").strip()
    key = (request.form.get("api_key") or "").strip()
    secret = (request.form.get("secret_key") or "").strip()
    if name and key and secret:
        add_api_key(name, key, secret)
    return redirect(url_for("home"))


@app.route("/control", methods=["POST"])
def control():
    action = request.form.get("action")

    if action == "start":
        try:
            key_id = int(request.form.get("selected_key_id", 0))
        except ValueError:
            key_id = 0
        leverage = request.form.get("leverage", "1x")
        symbol = (request.form.get("symbol") or "BTC/USDT").strip()

        new_key_name = "Paper Trading"
        new_api_key = ""
        new_secret_key = ""

        if key_id != 0:
            for k in get_saved_keys():
                if k[0] == key_id:
                    new_key_name = k[1]
                    new_api_key = k[2]
                    new_secret_key = k[3]
                    break

        set_bot_config_and_start(
            symbol=symbol,
            api_key=new_api_key,
            secret_key=new_secret_key,
            leverage=leverage,
            key_name=new_key_name,
        )

    elif action == "stop":
        stop_bot()

    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
