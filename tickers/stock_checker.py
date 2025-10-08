import yfinance as yf

def get_price_change(ticker):
    try:
        stock = yf.Ticker(ticker)
        data = stock.history(period="2d")
        if len(data) < 2:
            return None
        yesterday_close = data["Close"].iloc[0]
        today_close = data["Close"].iloc[1]
        change = (today_close - yesterday_close) / yesterday_close
        return round(change, 4), round(today_close, 2)
    except Exception as e:
        print(f"Error al consultar {ticker}: {e}")
        return None