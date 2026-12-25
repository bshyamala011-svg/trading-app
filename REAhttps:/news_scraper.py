from bs4 import BeautifulSoup
import requests


def fetch_market_news_sentiment(symbol):
    try:
        query = f"{symbol} crypto market news"
        url = "https://html.duckduckgo.com/html/"
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, params={"q": query}, headers=headers, timeout=4)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")
            snippets = [
                a.get_text(" ", strip=True).lower()
                for a in soup.find_all("a", class_="result__snippet")
            ]
            full_text = " ".join(snippets)

            bullish_words = ["bullish", "surge", "buy", "growth", "gain", "high", "breakout"]
            bearish_words = ["bearish", "drop", "sell", "crash", "loss", "down", "fall", "ban"]

            bull_count = sum(full_text.count(w) for w in bullish_words)
            bear_count = sum(full_text.count(w) for w in bearish_words)

            if bull_count > bear_count:
                return "POSITIVE (BULLISH)", 1
            if bear_count > bull_count:
                return "NEGATIVE (BEARISH)", -1
        return "NEUTRAL", 0
    except Exception:
        return "NEUTRAL (Fallback)", 0
      
