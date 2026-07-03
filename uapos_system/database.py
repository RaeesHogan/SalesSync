import sqlite3
import json
from datetime import datetime
from typing import Optional, Dict, Any, List

class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_tables()
    
    def init_tables(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Table for raw Discord messages
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS raw_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_id TEXT UNIQUE,
                channel_id TEXT,
                author_name TEXT,
                content TEXT,
                received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Table for parsed orders
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS parsed_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                raw_message_id INTEGER,
                customer_name TEXT,
                address TEXT,
                postcode TEXT,
                phone TEXT,
                product_info TEXT,
                cod_amount REAL,
                sales_person TEXT,
                order_source TEXT,
                parsing_method TEXT, -- 'regex' or 'ai'
                status TEXT DEFAULT 'pending', -- pending, confirmed, completed, failed
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                processed_at TIMESTAMP,
                FOREIGN KEY (raw_message_id) REFERENCES raw_messages(id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def save_raw_message(self, message_id: str, channel_id: str, author_name: str, content: str) -> int:
        """Save raw Discord message"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO raw_messages 
                (message_id, channel_id, author_name, content)
                VALUES (?, ?, ?, ?)
            ''', (message_id, channel_id, author_name, content))
            conn.commit()
            
            # Get the ID
            cursor.execute('SELECT id FROM raw_messages WHERE message_id = ?', (message_id,))
            result = cursor.fetchone()
            return result[0] if result else -1
        except Exception as e:
            print(f"Error saving raw message: {e}")
            return -1
        finally:
            conn.close()
    
    def save_parsed_order(self, raw_message_id: int, parsed_data: Dict[str, Any], 
                         parsing_method: str, status: str = 'pending') -> int:
        """Save parsed order data"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO parsed_orders 
                (raw_message_id, customer_name, address, postcode, phone, 
                 product_info, cod_amount, sales_person, order_source, 
                 parsing_method, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                raw_message_id,
                parsed_data.get('customer_name'),
                parsed_data.get('address'),
                parsed_data.get('postcode'),
                parsed_data.get('phone'),
                parsed_data.get('product_info'),
                parsed_data.get('cod_amount'),
                parsed_data.get('sales_person'),
                parsed_data.get('order_source', 'Discord'),
                parsing_method,
                status
            ))
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"Error saving parsed order: {e}")
            return -1
        finally:
            conn.close()
    
    def get_latest_pending_order(self) -> Optional[Dict[str, Any]]:
        """Get the latest order with 'pending' status"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT * FROM parsed_orders 
                WHERE status = 'pending' 
                ORDER BY created_at DESC 
                LIMIT 1
            ''')
            row = cursor.fetchone()
            
            if row:
                return dict(row)
            return None
        except Exception as e:
            print(f"Error fetching pending order: {e}")
            return None
        finally:
            conn.close()
    
    def update_order_status(self, order_id: int, status: str) -> bool:
        """Update order status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            if status == 'completed':
                cursor.execute('''
                    UPDATE parsed_orders 
                    SET status = ?, processed_at = CURRENT_TIMESTAMP 
                    WHERE id = ?
                ''', (status, order_id))
            else:
                cursor.execute('''
                    UPDATE parsed_orders 
                    SET status = ? 
                    WHERE id = ?
                ''', (status, order_id))
            
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Error updating order status: {e}")
            return False
        finally:
            conn.close()
    
    def get_all_pending_orders(self) -> List[Dict[str, Any]]:
        """Get all pending orders"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT * FROM parsed_orders 
                WHERE status = 'pending' 
                ORDER BY created_at ASC
            ''')
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"Error fetching pending orders: {e}")
            return []
        finally:
            conn.close()
