import discord
import asyncio
import json

TOKEN = "YOUR_BOT_TOKEN"
CHANNEL_ID = 123456789012345678  # replace with real channel ID

intents = discord.Intents.default()
intents.message_content = True  # if you enabled the privileged intent

client = discord.Client(intents=intents)

@client.event
async def on_ready():
    channel = client.get_channel(CHANNEL_ID)
    messages = []
    async for msg in channel.history(limit=None):  # limit=None = all reachable history
        messages.append({
            "id": str(msg.id),
            "author": str(msg.author),
            "content": msg.content,
            "timestamp": msg.created_at.isoformat(),
            "attachments": [a.url for a in msg.attachments]
        })
    
    # Save for your AI agent
    with open("bittensor_chat.json", "w", encoding="utf-8") as f:
        json.dump(messages[::-1], f, indent=2)  # reverse so oldest first
    
    print(f"Fetched {len(messages)} messages")
    await client.close()

client.run(TOKEN)