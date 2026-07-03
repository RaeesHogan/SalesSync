import customtkinter as ctk
from typing import Dict, Any, Callable, Optional
import threading

class PreviewWindow:
    def __init__(self, order_data: Dict[str, Any], validation_errors: list,
                 on_confirm: Callable, on_cancel: Callable):
        self.order_data = order_data
        self.validation_errors = validation_errors
        self.on_confirm = on_confirm
        self.on_cancel = on_cancel
        self.result = None
        
        # Setup window
        self.root = ctk.CTk()
        self.root.title("UAPOS - Order Preview")
        self.root.geometry("600x700")
        self.root.resizable(False, False)
        
        # Keep window on top
        self.root.attributes('-topmost', True)
        
        self._build_ui()
    
    def _build_ui(self):
        """Build the preview UI"""
        # Main frame
        main_frame = ctk.CTkFrame(self.root, padding=20)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title = ctk.CTkLabel(
            main_frame, 
            text="📋 Order Preview - Confirm Before Filling",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        title.pack(pady=(0, 20))
        
        # Validation errors (if any)
        if self.validation_errors:
            error_frame = ctk.CTkFrame(main_frame, fg_color="#ffcccc")
            error_frame.pack(fill="x", pady=(0, 15))
            
            error_title = ctk.CTkLabel(
                error_frame,
                text="⚠️ Validation Errors:",
                font=ctk.CTkFont(weight="bold"),
                text_color="#cc0000"
            )
            error_title.pack(padx=10, pady=(10, 5), anchor="w")
            
            for error in self.validation_errors:
                error_label = ctk.CTkLabel(
                    error_frame,
                    text=f"• {error}",
                    text_color="#cc0000",
                    justify="left"
                )
                error_label.pack(padx=20, pady=(0, 5), anchor="w")
        
        # Order data fields
        fields_frame = ctk.CTkFrame(main_frame)
        fields_frame.pack(fill="both", expand=True, pady=(0, 20))
        
        # Create editable fields
        self.field_entries = {}
        field_configs = [
            ('customer_name', 'Customer Name:', True),
            ('address', 'Address:', True),
            ('postcode', 'Postcode:', False),
            ('phone', 'Phone:', True),
            ('product_info', 'Product:', False),
            ('cod_amount', 'COD Amount:', False),
            ('sales_person', 'Sales Person:', False)
        ]
        
        for field_key, label_text, is_critical in field_configs:
            field_frame = ctk.CTkFrame(fields_frame, fg_color="transparent")
            field_frame.pack(fill="x", pady=5)
            
            # Label
            label = ctk.CTkLabel(
                field_frame,
                text=label_text,
                width=120,
                anchor="w",
                font=ctk.CTkFont(weight="bold" if is_critical else "normal")
            )
            label.pack(side="left", padx=(0, 10))
            
            # Entry/Textbox
            value = str(self.order_data.get(field_key, '') or '')
            
            if field_key in ['address', 'product_info']:
                # Multi-line text
                entry = ctk.CTkTextbox(field_frame, height=60, wrap="word")
                entry.pack(side="right", fill="x", expand=True)
                entry.insert("0.0", value)
            else:
                # Single line
                entry = ctk.CTkEntry(field_frame, width=350)
                entry.pack(side="right", fill="x", expand=True)
                entry.insert(0, value)
            
            self.field_entries[field_key] = entry
        
        # Status info
        method = self.order_data.get('parsing_method', 'unknown')
        method_text = "AI Parsing" if method == 'ai' else "Regex Parsing"
        status_label = ctk.CTkLabel(
            main_frame,
            text=f"Method: {method_text}",
            text_color="gray",
            font=ctk.CTkFont(size=12)
        )
        status_label.pack(pady=(0, 10))
        
        # Buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(fill="x", pady=(10, 0))
        
        # Cancel button
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="❌ Cancel",
            command=self._on_cancel,
            fg_color="#cc0000",
            hover_color="#990000",
            width=120
        )
        cancel_btn.pack(side="left", padx=(0, 10))
        
        # Edit note
        edit_note = ctk.CTkLabel(
            button_frame,
            text="💡 You can edit fields above before confirming",
            text_color="gray",
            font=ctk.CTkFont(size=11)
        )
        edit_note.pack(side="left", padx=10)
        
        # Confirm button
        confirm_btn = ctk.CTkButton(
            button_frame,
            text="✅ Confirm & Fill Odoo",
            command=self._on_confirm,
            fg_color="#00aa00",
            hover_color="#008800",
            width=150
        )
        confirm_btn.pack(side="right")
        
        # Disable confirm if there are critical errors
        critical_errors = [e for e in self.validation_errors 
                          if 'missing' in e.lower() or 'name' in e.lower() or 'phone' in e.lower()]
        if critical_errors:
            confirm_btn.configure(state="disabled", fg_color="#666666")
    
    def _on_confirm(self):
        """Handle confirm button click"""
        # Collect updated values from fields
        updated_data = {}
        for key, entry in self.field_entries.items():
            if isinstance(entry, ctk.CTkTextbox):
                value = entry.get("0.0", "end").strip()
            else:
                value = entry.get().strip()
            updated_data[key] = value if value else None
        
        self.result = {'confirmed': True, 'data': updated_data}
        self.root.destroy()
        if self.on_confirm:
            self.on_confirm(updated_data)
    
    def _on_cancel(self):
        """Handle cancel button click"""
        self.result = {'confirmed': False, 'data': None}
        self.root.destroy()
        if self.on_cancel:
            self.on_cancel()
    
    def run(self):
        """Start the preview window event loop"""
        self.root.mainloop()
        return self.result


def show_preview(order_data: Dict[str, Any], validation_errors: list,
                on_confirm: Callable, on_cancel: Callable) -> Optional[Dict]:
    """
    Show preview window and wait for user action
    This should be called in a separate thread to not block the main app
    """
    window = PreviewWindow(order_data, validation_errors, on_confirm, on_cancel)
    window.run()
    return window.result
