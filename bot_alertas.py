import os, time, requests, smtplib, ssl, csv
from email.message import EmailMessage
from dotenv import load_dotenv
import yfinance as yf
from datetime import datetime
from pathlib import Path

load_dotenv()

# -------- Utilidades --------
def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def read_list(var_name, default=""):
    raw = os.getenv(var_name, default)
    return [x.strip() for x in raw.split(",") if x.strip()]

# -------- Config --------
UMBRAL = float(os.getenv("UMBRAL", "0.02"))
INTERVALO = int(os.getenv("INTERVALO", "60"))
COOLDOWN = int(os.getenv("COOLDOWN", "300"))
CHANNELS = set(x.lower() for x in read_list("CHANNELS", "discord"))

DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")

EMAIL_FROM = os.getenv("EMAIL_FROM", "")
EMAIL_TO = os.getenv("EMAIL_TO", "")
EMAIL_SUBJECT = os.getenv("EMAIL_SUBJECT", "Alerta de movimiento")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
EMAIL_USER = os.getenv("EMAIL_USER", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# -------- Tickers (CSV + ENV) --------
def load_tickers():
    tickers = set()
    # 1) Si portfolio.csv existe, cargar symbols
    csv_path = Path("portfolio.csv")
    if csv_path.exists():
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sym = (row.get("Symbol") or "").strip()
                if sym:
                    tickers.add(sym)
    # 2) TICKERS desde .env (si no usas CSV, puedes poner todo aquí)
    for t in read_list("TICKERS"):
        tickers.add(t)
    # 3) EXTRA_TICKERS siempre se suman (ej: DASH)
    for t in read_list("EXTRA_TICKERS"):
        tickers.add(t)
    return sorted(tickers)

# -------- Notificadores --------
def notify_discord(msg: str):
    if not DISCORD_WEBHOOK_URL:
        print("[WARN] Falta DISCORD_WEBHOOK_URL"); return
    try:
        r = requests.post(DISCORD_WEBHOOK_URL, json={"content": msg}, timeout=10)
        if r.status_code >= 400:
            print("Discord error:", r.status_code, r.text)
    except Exception as e:
        print("Discord ex:", e)

def notify_email(subj: str, body: str):
    if not (EMAIL_FROM and EMAIL_TO and EMAIL_USER and EMAIL_PASSWORD):
        return
    try:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = EMAIL_FROM, EMAIL_TO, subj
        msg.set_content(body)
        ctx = ssl.create_default_context()
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, context=ctx, timeout=15) as s:
            s.login(EMAIL_USER, EMAIL_PASSWORD)
            s.send_message(msg)
    except Exception as e:
        print("Email ex:", e)

def notify_telegram(msg: str):
    if not (TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID):
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        r = requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg}, timeout=10)
        if r.status_code >= 400:
            print("Telegram error:", r.status_code, r.text)
    except Exception as e:
        print("Telegram ex:", e)

def notify_all(msg: str):
    if "discord" in CHANNELS: notify_discord(msg)
    if "email" in CHANNELS:   notify_email(EMAIL_SUBJECT, msg)
    if "telegram" in CHANNELS:notify_telegram(msg)

# -------- Datos --------
def last_price(ticker):
    data = yf.download(ticker, period="1d", interval="1m", progress=False, threads=False)
    if data is None or data.empty:
        return None
    return float(data["Close"].iloc[-1])

# -------- Main loop --------
def main():
    TICKERS = load_tickers()
    if not TICKERS:
        print("No hay tickers. Configura TICKERS o portfolio.csv y/o EXTRA_TICKERS en .env")
        return

    print(f"Monitoreando: {', '.join(TICKERS)}")
    print(f"Umbral: {UMBRAL*100:.2f}% | Cada {INTERVALO}s | Cooldown {COOLDOWN}s")

    last = {t: None for t in TICKERS}
    last_alert = {t: 0 for t in TICKERS}

    while True:
        t0 = time.time()
        for t in TICKERS:
            try:
                p = last_price(t)
                if p is None:
                    print(f"[{now()}] {t}: sin datos"); continue
                if last[t] is None:
                    last[t] = p
                    print(f"[{now()}] {t}: precio inicial {p:.4f}"); continue

                chg = (p - last[t]) / last[t]
                last[t] = p

                if abs(chg) >= UMBRAL and time.time() - last_alert[t] >= COOLDOWN:
                    direction = "🚀 SUBIÓ" if chg > 0 else "📉 BAJÓ"
                    msg = f"{direction} {abs(chg)*100:.2f}% | {t}\nPrecio: {p:.4f}\nHora: {now()}"
                    print(f"[{now()}] ALERTA {t}: {direction} {abs(chg)*100:.2f}% | {p:.4f}")
                    notify_all(msg)
                    last_alert[t] = time.time()
                else:
                    print(f"[{now()}] {t}: Δ {chg*100:+.2f}% | {p:.4f}")
            except Exception as e:
                print(f"[{now()}] ERROR {t}: {e}")

        time.sleep(max(1, INTERVALO - int(time.time() - t0)))

if __name__ == "__main__":
    main()