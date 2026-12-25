from datetime import datetime
import sqlite3

DB_PATH = "trading_app.db"


def get_db_connection():
    return sqlite3.connect(DB_PATH, timeout=10)


def init_db():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS master_trade_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                symbol TEXT,
                price REAL,
                position TEXT,
                news_sentiment TEXT,
                algo_signals TEXT,
                status TEXT,
                mode TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_api_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key_name TEXT UNIQUE,
                api_key TEXT,
                secret_key TEXT
            )
            """
        )
        conn.commit()


def save_trade_log(symbol, price, pos, news, algos, status, mode):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute(
                """
                INSERT INTO master_trade_history (
                    timestamp, symbol, price, position, news_sentiment, algo_signals, status, mode
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (now, symbol, price, pos, news, algos, status, mode),
            )
            conn.commit()
    except Exception as e:
        print("Save Trade Error:", e)


def get_history(limit=15):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM master_trade_history ORDER BY id DESC LIMIT ?",
                (limit,),
            )
            return cursor.fetchall()
    except Exception as e:
        print("Get History Error:", e)
        return []


def get_saved_keys():
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, key_name, api_key, secret_key FROM saved_api_keys")
            return cursor.fetchall()
    except Exception as e:
        print("Get Keys Error:", e)
        return []


def add_api_key(name, key, secret):
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO saved_api_keys (key_name, api_key, secret_key)
                VALUES (?, ?, ?)
                """,
                (name, key, secret),
            )
            conn.commit()
    except Exception as e:
        print("Add Key Error:", e)
      
