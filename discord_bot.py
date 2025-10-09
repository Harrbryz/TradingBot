import discord
from discord.ext import tasks
from tickers.stock_checker import get_price_change
import os
from dotenv import load_dotenv
import time

load_dotenv()
TOKEN = os.getenv("DISCORD_BOT_TOKEN")
CHANNEL_ID = int(os.getenv("DISCORD_CHANNEL_ID"))

# Configuración
TICKERS = ["AAPL", "AMZN", "GOOGL", "MSFT", "META", "TSLA", "NVDA", "DASH"]
UMBRAL = 0.02  # 2%
COOLDOWN = 300  # segundos
last_alert_time = {}

intents = discord.Intents.default()
client = discord.Client(intents=intents)

@client.event
async def on_ready():
    print(f"Bot conectado como {client.user}")
    send_stock_alerts.start()

@tasks.loop(minutes=30)
async def send_stock_alerts():
    channel = client.get_channel(CHANNEL_ID)
    now = time.time()
    for ticker in TICKERS:
        result = get_price_change(ticker)
        if result:
            change, price = result
            if abs(change) >= UMBRAL:
                if ticker not in last_alert_time or now - last_alert_time[ticker] > COOLDOWN:
                    direction = "📈 subió" if change > 0 else "📉 bajó"
                    percent = round(change * 100, 2)
                    await channel.send(f"🔔 {ticker} {direction} {percent}% hoy. Precio actual: ${price}")
                    last_alert_time[ticker] = now
                    