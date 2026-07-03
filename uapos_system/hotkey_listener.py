import keyboard
import threading
from typing import Callable, Optional
import time

class HotkeyListener:
    def __init__(self, hotkey: str, callback: Callable):
        """
        Initialize hotkey listener
        :param hotkey: Key combination (e.g., 'f1', 'ctrl+shift+f1')
        :param callback: Function to call when hotkey is pressed
        """
        self.hotkey = hotkey
        self.callback = callback
        self.is_listening = False
        self.listener_thread: Optional[threading.Thread] = None
    
    def start(self):
        """Start listening for hotkey in background thread"""
        if self.is_listening:
            print(f"[Hotkey] Already listening for {self.hotkey}")
            return
        
        print(f"[Hotkey] Starting listener for: {self.hotkey}")
        self.is_listening = True
        
        # Register the hotkey
        try:
            keyboard.add_hotkey(self.hotkey, self._on_hotkey_pressed)
            print(f"[Hotkey] Successfully registered '{self.hotkey}'")
        except Exception as e:
            print(f"[Hotkey] Error registering hotkey: {e}")
            print("[Hotkey] Trying alternative registration...")
            
            # Fallback: Try with different key if F1 is blocked
            if self.hotkey == 'f1':
                print("[Hotkey] F1 might be blocked by system. Try 'f6' or 'ctrl+shift+f1' in config.")
            return
        
        # Keep the listener running
        self.listener_thread = threading.Thread(target=self._keep_alive, daemon=True)
        self.listener_thread.start()
    
    def _on_hotkey_pressed(self):
        """Internal handler for hotkey press"""
        print(f"\n[Hotkey] {self.hotkey} pressed!")
        
        # Execute callback in a separate thread to not block hotkey listener
        callback_thread = threading.Thread(target=self.callback, daemon=True)
        callback_thread.start()
    
    def _keep_alive(self):
        """Keep the listener thread alive"""
        while self.is_listening:
            time.sleep(0.1)
    
    def stop(self):
        """Stop listening for hotkey"""
        print("[Hotkey] Stopping listener...")
        self.is_listening = False
        
        try:
            keyboard.remove_hotkey(self.hotkey)
        except:
            pass
        
        print("[Hotkey] Listener stopped")
    
    def wait(self):
        """Block until listener is stopped"""
        if self.listener_thread:
            self.listener_thread.join()
