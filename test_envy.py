import os
from dotenv import load_dotenv

load_dotenv()
print("DISCORD_BOT_TOKEN:", os.getenv("DISCORD_BOT_TOKEN"))
print("DISCORD_CHANNEL_ID:", os.getenv("DISCORD_CHANNEL_ID"))