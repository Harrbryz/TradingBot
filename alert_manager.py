from tickers.stock_checker import get_stock_price

WATCHLIST = {
    "AAPL": 170.00,
    "AMZN": 130.00,
    "GOOGL": 140.00
}

def check_alerts():
    alerts = []
    for ticker, threshold in WATCHLIST.items():
        price = get_stock_price(ticker) 
        if price < threshold:
            alerts.append(f"🔔 {ticker} bajó a ${price:.2f} (umbral: ${threshold})")
    return alerts
