import asyncio
from playwright.async_api import async_playwright, Page, BrowserContext
from typing import Dict, Any, Optional
import time

class OdooAutomation:
    def __init__(self, config: dict):
        self.config = config
        self.selectors = config.get('odoo', {}).get('selectors', {})
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
    
    async def initialize(self):
        """Initialize Playwright with persistent context"""
        playwright = await async_playwright().start()
        
        # Use persistent context to save login session
        self.context = await playwright.chromium.launch_persistent_context(
            user_data_dir="./uapos_browser_data",
            headless=False,  # Must be visible for user to see Odoo
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox'
            ]
        )
        
        # Get the first page or create new one
        if self.context.pages:
            self.page = self.context.pages[0]
        else:
            self.page = await self.context.new_page()
        
        print("[Odoo] Browser initialized with persistent context")
    
    async def fill_order_form(self, order_data: Dict[str, Any]) -> bool:
        """
        Fill Odoo form with order data
        Uses label matching strategy as fallback
        """
        if not self.page:
            print("[Odoo] ERROR: Browser not initialized")
            return False
        
        try:
            # Wait for page to be ready
            await self.page.wait_for_load_state('networkidle')
            await asyncio.sleep(1)  # Extra wait for dynamic content
            
            print("[Odoo] Starting to fill form...")
            
            # Fill Customer Name
            if order_data.get('customer_name'):
                success = await self._fill_field_by_label(
                    self.selectors.get('customer_name', {}),
                    order_data['customer_name']
                )
                if not success:
                    print("[Odoo] Warning: Could not fill customer name")
            
            # Fill Address
            if order_data.get('address'):
                success = await self._fill_field_by_label(
                    self.selectors.get('address', {}),
                    order_data['address']
                )
                if not success:
                    print("[Odoo] Warning: Could not fill address")
            
            # Fill Postcode
            if order_data.get('postcode'):
                success = await self._fill_field_by_label(
                    self.selectors.get('postcode', {}),
                    order_data['postcode']
                )
                if not success:
                    print("[Odoo] Warning: Could not fill postcode")
            
            # Fill Phone
            if order_data.get('phone'):
                success = await self._fill_field_by_label(
                    self.selectors.get('phone', {}),
                    order_data['phone']
                )
                if not success:
                    print("[Odoo] Warning: Could not fill phone")
            
            # Fill COD Amount (if applicable)
            if order_data.get('cod_amount'):
                success = await self._fill_field_by_label(
                    self.selectors.get('cod_amount', {}),
                    str(order_data['cod_amount'])
                )
                if not success:
                    print("[Odoo] Warning: Could not fill COD amount")
            
            # Fill Sales Person (if applicable)
            if order_data.get('sales_person'):
                success = await self._fill_field_by_label(
                    self.selectors.get('sales_person', {}),
                    order_data['sales_person']
                )
                if not success:
                    print("[Odoo] Warning: Could not fill sales person")
            
            print("[Odoo] Form filling completed")
            return True
            
        except Exception as e:
            print(f"[Odoo] Error filling form: {e}")
            return False
    
    async def _fill_field_by_label(self, selector_config: dict, value: str) -> bool:
        """
        Fill a field by finding its label first, then the associated input
        Strategy:
        1. Try to find element by label text
        2. Fallback to direct selector
        """
        if not self.page:
            return False
        
        label_text = selector_config.get('label')
        fallback_selector = selector_config.get('fallback_selector')
        
        try:
            input_element = None
            
            # Strategy 1: Find by label
            if label_text:
                # Look for label containing the text
                label_locator = self.page.locator(f'label:has-text("{label_text}")').first
                
                if await label_locator.count() > 0:
                    # Found label, now find the associated input
                    # Try to find input in the same field/container
                    parent = label_locator.locator('xpath=..')
                    
                    # Look for input/textarea in the parent or next sibling
                    input_element = parent.locator('input, textarea').first
                    
                    if await input_element.count() == 0:
                        # Try looking in next sibling containers
                        for i in range(1, 4):
                            sibling = parent.locator(f'xpath=following-sibling::*[{i}]')
                            input_element = sibling.locator('input, textarea').first
                            if await input_element.count() > 0:
                                break
            
            # Strategy 2: Use fallback selector
            if not input_element or await input_element.count() == 0:
                if fallback_selector:
                    input_element = self.page.locator(fallback_selector).first
            
            # Fill the field if found
            if input_element and await input_element.count() > 0:
                await input_element.scroll_into_view_if_needed()
                await input_element.click()
                await input_element.fill(value)
                await asyncio.sleep(0.3)  # Small delay for UI update
                print(f"[Odoo] Successfully filled field with value: {value[:20]}...")
                return True
            else:
                print(f"[Odoo] Could not find input field for label: {label_text}")
                return False
                
        except Exception as e:
            print(f"[Odoo] Error filling field '{label_text}': {e}")
            return False
    
    async def click_save_button(self) -> bool:
        """Try to click save/confirm button"""
        if not self.page:
            return False
        
        try:
            # Common save button selectors
            save_selectors = [
                'button:has-text("Save"), button:has-text("บันทึก"), button:has-text("Confirm"), button:has-text("ยืนยัน")',
                '.o_form_button_save',
                '[data-hotkey="s"]',
                'button.o_form_button_create'
            ]
            
            for selector in save_selectors:
                button = self.page.locator(selector).first
                if await button.count() > 0:
                    await button.scroll_into_view_if_needed()
                    await button.click()
                    print("[Odoo] Save button clicked")
                    await asyncio.sleep(2)  # Wait for save operation
                    return True
            
            print("[Odoo] Save button not found - manual save required")
            return False
            
        except Exception as e:
            print(f"[Odoo] Error clicking save: {e}")
            return False
    
    async def close(self):
        """Close browser context"""
        if self.context:
            await self.context.close()
            print("[Odoo] Browser closed")
