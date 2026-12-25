import threading
import time
import ccxt

from db import save_trade_log
from news_scraper import fetch_market_news_sentiment

state_lock = threading.Lock()
bot_running = False
bot_thread = None
active_config = {
    "symbol": "BTC/USDT",
    "api_key": "",
    "secret_key": "",
    "leverage": "1x",
    "key_name": "Paper Trading (Default)",
}


def get_bot_state():
    with state_lock:
        return bot_running, dict(active_config)


def set_bot_config_and_start(symbol, api_key, secret_key, leverage, key_name):
    global bot_running, bot_thread
    with state_lock:
        active_config["symbol"] = symbol
        active_config["api_key"] = api_key
        active_config["secret_key"] = secret_key
        active_config["leverage"] = leverage
        active_config["key_name"] = key_name
        bot_running = True

        if bot_thread is None or not bot_thread.is_alive():
            bot_thread = threading.Thread(target=auto_trading_loop, daemon=True)
            bot_thread.start()


def stop_bot():
    global bot_running
    with state_lock:
        bot_running = False


def sleep_interruptibly(seconds):
    end_time = time.time() + seconds
    while time.time() < end_time:
        with state_lock:
            if not bot_running:
                return False
        time.sleep(0.5)
    return True


def compute_technical_score(price):
    ema_signal = 1 if price > 60000 else -1
    rsi_signal = 1 if price > 50000 else -1
    bollinger_signal = 0
    macd_signal = 0
    supertrend_signal = 0
    return ema_signal + rsi_signal + bollinger_signal + macd_signal + supertrend_signal


def execute_master_trade():
    with state_lock:
        if not bot_running:
            return
        symbol = active_config["symbol"]
        api_key = active_config["api_key"]
        secret_key = active_config["secret_key"]
        leverage = active_config["leverage"]
        key_name = active_config["key_name"]

    exchange_mode = "PAPER TRADING"
    default_price = 65000.00 if "BTC" in symbol.upper() else 3500.00
    entry_price = None
    exchange = None

    if api_key and secret_key:
        exchange_mode = f"API: {key_name}"
        try:
            exchange = ccxt.delta(
                {
                    "apiKey": api_key.strip(),
                    "secret": secret_key.strip(),
                    "enableRateLimit": True,
                }
            )
            exchange.set_sandbox_mode(True)
            ticker = exchange.fetch_ticker(symbol)
            last_val = ticker.get("last")
            if isinstance(last_val, (int, float)):
                entry_price = float(last_val)
        except Exception as e:
            print("API Connection Error:", e)

    if entry_price is None:
        entry_price = default_price

    news_status, news_score = fetch_market_news_sentiment(symbol)
    technical_score = compute_technical_score(entry_price)
    algo_details = f"Score: {technical_score}/5 | News: {news_status}"

    pos_type = "NO TRADE (HOLD)"
    status = "AUTO WAITING: Neutral Signals"

    if technical_score >= 3 and news_score >= 0:
        pos_type = "LONG (BUY)"
        status = f"AUTO OPEN: Long Position ({leverage})"
    elif technical_score <= -3 and news_score <= 0:
        pos_type = "SHORT (SELL)"
        status = f"AUTO OPEN: Short Position ({leverage})"

    save_trade_log(symbol, entry_price, pos_type, news_status, algo_details, status, exchange_mode)

    if "NO TRADE" in pos_type:
        return

    target_profit_percent = 0.005  # 0.5%
    stop_loss_percent = 0.003  # 0.3%
    start_time = time.time()

    while time.time() - start_time < 300:
        with state_lock:
            if not bot_running:
                break

        current_price = entry_price
        if exchange:
            try:
                ticker = exchange.fetch_ticker(symbol)
                last_val = ticker.get("last")
                if isinstance(last_val, (int, float)):
                    current_price = float(last_val)
            except Exception:
                pass

        if pos_type.startswith("LONG"):
            price_diff = (current_price - entry_price) / entry_price
        else:
            price_diff = (entry_price - current_price) / entry_price

        if price_diff >= target_profit_percent:
            exit_status = f"AUTO CLOSE: Profit Target Hit (+{round(price_diff * 100, 2)}%)"
            save_trade_log(
                symbol,
                current_price,
                f"CLOSED ({pos_type.split()[0]})",
                news_status,
                algo_details,
                exit_status,
                exchange_mode,
            )
            return

        if price_diff <= -stop_loss_percent:
            exit_status = f"AUTO CLOSE: Stop Loss Hit ({round(price_diff * 100, 2)}%)"
            save_trade_log(
                symbol,
                current_price,
                f"CLOSED ({pos_type.split()[0]})",
                news_status,
                algo_details,
                exit_status,
                exchange_mode,
            )
            return

        if not sleep_interruptibly(10):
            break

    exit_status = "AUTO CLOSE: 5 Min Limit Reached"
    save_trade_log(
        symbol,
        entry_price,
        f"CLOSED ({pos_type.split()[0]})",
        news_status,
        algo_details,
        exit_status,
        exchange_mode,
    )


def auto_trading_loop():
    while True:
        with state_lock:
            if not bot_running:
                break
        try:
            execute_master_trade()
        except Exception as e:
            print("Auto Loop Error:", e)
        if not sleep_interruptibly(2):
            break
