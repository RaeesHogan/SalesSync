#!/usr/bin/env python3
"""
UAPOS Main Application
Discord → AI Parse → F1 → Odoo Auto Fill System

Usage:
    python main.py
    
Before running:
    1. Copy config.yaml.example to config.yaml
    2. Fill in your Discord bot token and OpenRouter API key
    3. Install dependencies: pip install -r requirements.txt
    4. Install Playwright browsers: playwright install
"""

import asyncio
import yaml
import threading
import sys
from pathlib import Path

# Import local modules
from database import Database
from parser_hybrid import HybridParser
from discord_bot import DiscordBot
from automation_core import OdooAutomation
from hotkey_listener import HotkeyListener
from gui_preview import show_preview


class UAPOSApplication:
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the UAPOS application"""
        self.config = self._load_config(config_path)
        self.db = None
        self.parser = None
        self.discord_bot = None
        self.odoo_automation = None
        self.hotkey_listener = None
        
        print("=" * 60)
        print("🧠 UAPOS - Discord to Odoo Auto Fill System")
        print("=" * 60)
    
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            print(f"[Main] Configuration loaded from {config_path}")
            return config
        except FileNotFoundError:
            print(f"[Main] ERROR: Config file '{config_path}' not found!")
            print("[Main] Please copy config.yaml.example to config.yaml and configure it.")
            sys.exit(1)
        except Exception as e:
            print(f"[Main] ERROR loading config: {e}")
            sys.exit(1)
    
    def initialize(self):
        """Initialize all components"""
        db_path = self.config.get('database', {}).get('path', 'uapos_data.db')
        
        # Initialize Database
        print("\n[Main] Initializing Database...")
        self.db = Database(db_path)
        
        # Initialize Parser
        print("[Main] Initializing Hybrid Parser (Regex + AI)...")
        self.parser = HybridParser(self.config)
        
        # Initialize Discord Bot
        print("[Main] Initializing Discord Bot...")
        discord_token = self.config.get('discord', {}).get('token', '')
        self.discord_bot = DiscordBot(self.config, self.db, self.parser)
        
        # Initialize Odoo Automation
        print("[Main] Initializing Odoo Automation...")
        self.odoo_automation = OdooAutomation(self.config)
        
        print("\n[Main] All components initialized successfully!")
    
    def handle_hotkey_press(self):
        """Callback function when F1 is pressed"""
        print("\n" + "=" * 60)
        print("⌨️  F1 PRESSED - Fetching latest pending order...")
        print("=" * 60)
        
        try:
            # Get latest pending order
            order = self.db.get_latest_pending_order()
            
            if not order:
                print("[Main] No pending orders found!")
                print("[Main] Waiting for Discord messages...")
                return
            
            print(f"[Main] Found Order #{order['id']}")
            
            # Prepare order data for preview
            order_data = {
                'id': order['id'],
                'customer_name': order['customer_name'],
                'address': order['address'],
                'postcode': order['postcode'],
                'phone': order['phone'],
                'product_info': order['product_info'],
                'cod_amount': order['cod_amount'],
                'sales_person': order['sales_person'],
                'parsing_method': order['parsing_method']
            }
            
            # Validate order data
            is_valid, errors = self.parser.validate_order(order_data)
            
            if errors:
                print(f"[Main] Validation warnings: {errors}")
            
            # Show preview window (this will block until user responds)
            print("[Main] Opening preview window...")
            
            # Run GUI in a separate thread but wait for result
            result_container = {'result': None}
            
            def run_preview():
                result = show_preview(
                    order_data=order_data,
                    validation_errors=errors,
                    on_confirm=lambda data: setattr(result_container, 'result', {'confirmed': True, 'data': data}),
                    on_cancel=lambda: setattr(result_container, 'result', {'confirmed': False, 'data': None})
                )
                result_container['result'] = result
            
            preview_thread = threading.Thread(target=run_preview, daemon=True)
            preview_thread.start()
            preview_thread.join()  # Wait for preview to close
            
            result = result_container['result']
            
            if result and result.get('confirmed'):
                print("\n[Main] ✅ User confirmed - Starting Odoo automation...")
                
                # Update data if user edited it
                final_data = result.get('data', order_data)
                if final_data:
                    order_data.update(final_data)
                
                # Run automation
                asyncio.run(self._execute_automation(order_data, order['id']))
            else:
                print("\n[Main] ❌ User cancelled operation")
                
        except Exception as e:
            print(f"[Main] ERROR handling hotkey: {e}")
            import traceback
            traceback.print_exc()
    
    async def _execute_automation(self, order_data: dict, order_id: int):
        """Execute Odoo automation"""
        try:
            # Initialize browser (if not already done)
            await self.odoo_automation.initialize()
            
            # Fill the form
            success = await self.odoo_automation.fill_order_form(order_data)
            
            if success:
                print("[Main] Form filled successfully!")
                
                # Ask user if they want to click save
                print("[Main] 💡 Please review the filled data in Odoo")
                print("[Main] 💡 Click Save manually or press Enter to attempt auto-save...")
                
                # Optional: Auto-click save (can be enabled/disabled)
                # await self.odoo_automation.click_save_button()
                
                # Update order status
                self.db.update_order_status(order_id, 'completed')
                print(f"[Main] ✅ Order #{order_id} marked as completed")
            else:
                print("[Main] ⚠️ Form filling had issues - please check manually")
                self.db.update_order_status(order_id, 'failed')
            
        except Exception as e:
            print(f"[Main] ERROR in automation: {e}")
            self.db.update_order_status(order_id, 'failed')
        finally:
            # Keep browser open for user to verify
            print("[Main] Browser kept open for verification")
            # Don't close browser immediately - let user verify
    
    def start_discord_bot(self):
        """Start Discord bot in background thread"""
        discord_token = self.config.get('discord', {}).get('token', '')
        
        if not discord_token or discord_token == "YOUR_DISCORD_BOT_TOKEN_HERE":
            print("\n[Main] ⚠️ Discord bot token not configured")
            print("[Main] Skipping Discord bot startup")
            print("[Main] You can still use F1 with manually entered data (future feature)")
            return
        
        print("\n[Main] Starting Discord bot in background...")
        bot_thread = threading.Thread(
            target=self.discord_bot.run,
            args=(discord_token,),
            daemon=True
        )
        bot_thread.start()
        print("[Main] Discord bot started")
    
    def start_hotkey_listener(self):
        """Start F1 hotkey listener"""
        hotkey = self.config.get('odoo', {}).get('hotkey', 'f1')
        
        print(f"\n[Main] Starting hotkey listener for: {hotkey}")
        self.hotkey_listener = HotkeyListener(hotkey, self.handle_hotkey_press)
        self.hotkey_listener.start()
    
    def run(self):
        """Main application entry point"""
        print("\n📋 SYSTEM STATUS:")
        print("-" * 60)
        
        # Initialize components
        self.initialize()
        
        # Start Discord bot
        self.start_discord_bot()
        
        # Start hotkey listener
        self.start_hotkey_listener()
        
        print("\n" + "=" * 60)
        print("✅ UAPOS IS READY!")
        print("=" * 60)
        print("\n📝 INSTRUCTIONS:")
        print("1. Make sure you're logged into Odoo in your browser")
        print("2. Open the Odoo form page (Create/Edit Customer)")
        print("3. Wait for Discord messages to arrive (they'll be parsed automatically)")
        print(f"4. Press {self.config.get('odoo', {}).get('hotkey', 'F1')} to process the latest order")
        print("5. Review the preview window and click 'Confirm & Fill'")
        print("6. Verify the data in Odoo and save manually")
        print("\n⚠️  Press Ctrl+C to exit\n")
        
        try:
            # Keep main thread alive
            while True:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n[Main] Shutting down UAPOS...")
            if self.hotkey_listener:
                self.hotkey_listener.stop()
            print("[Main] Goodbye! 👋")


def main():
    """Entry point"""
    app = UAPOSApplication()
    app.run()


if __name__ == "__main__":
    main()
