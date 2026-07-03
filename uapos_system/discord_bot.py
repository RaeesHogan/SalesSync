import asyncio
import discord
from discord.ext import commands
from database import Database
from parser_hybrid import HybridParser
import yaml

class DiscordBot:
    def __init__(self, config: dict, db: Database, parser: HybridParser):
        self.config = config
        self.db = db
        self.parser = parser
        
        # Setup intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.messages = True
        
        self.bot = commands.Bot(command_prefix='!', intents=intents)
        
        # Register event handlers
        @self.bot.event
        async def on_ready():
            print(f"[Discord] Logged in as {self.bot.user}")
            print(f"[Discord] Bot is in {len(self.bot.guilds)} server(s)")
            
        @self.bot.event
        async def on_message(message):
            # Ignore bot's own messages
            if message.author == self.bot.user:
                return
            
            # Ignore messages without content
            if not message.content or len(message.content.strip()) < 10:
                return
            
            # Check channel filter if configured
            allowed_channels = self.config.get('discord', {}).get('channel_ids', [])
            if allowed_channels and str(message.channel.id) not in allowed_channels:
                return
            
            print(f"[Discord] Message received from {message.author} in channel {message.channel}")
            
            # Process the message
            await self.process_message(message)
            
            # Allow other commands to be processed
            await self.bot.process_commands(message)
    
    async def process_message(self, message: discord.Message):
        """Process a Discord message through the parsing pipeline"""
        try:
            # Save raw message
            raw_id = self.db.save_raw_message(
                message_id=str(message.id),
                channel_id=str(message.channel.id),
                author_name=message.author.name,
                content=message.content
            )
            
            if raw_id < 0:
                print("[Discord] Failed to save raw message")
                return
            
            print(f"[Discord] Saved raw message ID: {raw_id}")
            
            # Parse the message
            parsed_data, method = self.parser.parse(message.content)
            
            # Validate before saving
            is_valid, errors = self.parser.validate_order(parsed_data)
            
            if not is_valid:
                print(f"[Discord] Validation warnings: {errors}")
                # Still save but mark for review
            
            # Save parsed order
            order_id = self.db.save_parsed_order(
                raw_message_id=raw_id,
                parsed_data=parsed_data,
                parsing_method=method,
                status='pending'
            )
            
            if order_id > 0:
                print(f"[Discord] Order saved with ID: {order_id} (Method: {method})")
                
                # Optionally send confirmation to Discord
                # await message.channel.send(f"✅ Order #{order_id} received and queued for processing")
            else:
                print("[Discord] Failed to save parsed order")
                
        except Exception as e:
            print(f"[Discord] Error processing message: {e}")
    
    def run(self, token: str):
        """Start the Discord bot"""
        if not token or token == "YOUR_DISCORD_BOT_TOKEN_HERE":
            print("[Discord] ERROR: Bot token not configured. Please update config.yaml")
            return
        
        print("[Discord] Starting bot...")
        self.bot.run(token)
