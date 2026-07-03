import re
import json
from typing import Dict, Any, Optional, Tuple
from openai import OpenAI

class HybridParser:
    def __init__(self, config: dict):
        self.config = config
        self.ai_enabled = bool(config.get('ai', {}).get('openrouter_api_key'))
        
        if self.ai_enabled:
            api_key = config['ai']['openrouter_api_key']
            self.client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=api_key,
                default_headers={
                    "HTTP-Referer": config['ai'].get('openrouter_site_url', 'http://localhost'),
                    "X-Title": config['ai'].get('openrouter_app_name', 'UAPOS'),
                }
            )
            self.model = config['ai'].get('model', 'nousresearch/nous-hermes-2-mistral-7b-dpo')
    
    def parse(self, message_content: str) -> Tuple[Dict[str, Any], str]:
        """
        Parse message using Hybrid approach:
        1. Try Regex first for speed and cost saving
        2. If regex fails to extract critical fields, use AI
        Returns: (parsed_data, method_used)
        """
        # Step 1: Try Regex extraction
        regex_data = self._extract_with_regex(message_content)
        
        # Check if regex got all critical fields
        critical_fields = ['customer_name', 'phone', 'address']
        has_all_critical = all(regex_data.get(field) for field in critical_fields)
        
        if has_all_critical:
            print("[Parser] Using REGEX method - all critical fields found")
            return regex_data, 'regex'
        
        # Step 2: Fallback to AI if critical fields missing
        if self.ai_enabled:
            print("[Parser] Using AI method - regex incomplete")
            ai_data = self._extract_with_ai(message_content)
            
            # Merge: Keep regex findings, fill gaps with AI
            merged_data = {**regex_data, **ai_data}
            return merged_data, 'ai'
        else:
            print("[Parser] AI disabled, returning regex results (may be incomplete)")
            return regex_data, 'regex'
    
    def _extract_with_regex(self, text: str) -> Dict[str, Any]:
        """Extract data using regular expressions"""
        data = {
            'customer_name': None,
            'address': None,
            'postcode': None,
            'phone': None,
            'product_info': None,
            'cod_amount': None,
            'sales_person': None,
            'order_source': 'Discord'
        }
        
        lines = text.strip().split('\n')
        
        # Phone: Look for standalone 10-digit numbers starting with 0
        # Also check for phones in parentheses like (เบอร์ติดต่อสำรอง 0655303885พี่จีรนันท์)
        phone_matches = []
        for line in lines:
            # Find all 10-digit numbers starting with 0
            found = re.findall(r'(0\d{9})', line.replace('-', '').replace(' ', ''))
            if found:
                phone_matches.extend(found)
        
        if phone_matches:
            # Take the last valid phone number
            data['phone'] = phone_matches[-1]
        
        # COD: Look for COD followed by number
        cod_pattern = r'COD[:\s]*([\d,]+)'
        cod_match = re.search(cod_pattern, text, re.IGNORECASE)
        if cod_match:
            cod_str = cod_match.group(1).replace(',', '')
            data['cod_amount'] = float(cod_str)
        
        # Postcode: 5 digits (Thai format) - usually on its own line
        postcode_pattern = r'^(\d{5})$'
        for line in lines:
            line = line.strip()
            if re.match(postcode_pattern, line):
                data['postcode'] = line
                break
        
        # Sales Person: Look for Telesale or similar
        sales_pattern = r'(?:Telesale|Sales|พนักงาน)[:\s]*([^\n\r]+)'
        sales_match = re.search(sales_pattern, text, re.IGNORECASE)
        if sales_match:
            data['sales_person'] = sales_match.group(1).strip()
        
        # Product Info: First line if it's short and looks like product code
        if lines and len(lines[0]) < 50:
            if not any(keyword in lines[0].lower() for keyword in ['คุณ', 'ที่อยู่', 'โทร', 'cod']):
                data['product_info'] = lines[0]
        
        # Customer Name & Address: Find line starting with "คุณ"
        name_line_idx = -1
        for i, line in enumerate(lines):
            if line.strip().startswith('คุณ'):
                name_line_idx = i
                # Extract name (everything after "คุณ " until end of line)
                name_text = line.strip()[2:].strip()  # Remove "คุณ"
                # Clean up - remove parenthetical content first
                name_text = re.split(r'\(', name_text)[0].strip()
                # Remove Thai prefix particles like "ณ ", "นาย ", "นาง ", "ด.ญ ", etc.
                name_text = re.sub(r'^(?:ณ|นาย|นาง|นางสาว|ด\.ช|ด\.ญ|เด็กชาย|เด็กหญิง)\s+', '', name_text).strip()
                # Remove any leading/trailing numbers
                name_text = re.sub(r'^\d+', '', name_text).strip()
                name_text = re.sub(r'\d+$', '', name_text).strip()
                # Clean up extra spaces
                name_text = ' '.join(name_text.split())
                data['customer_name'] = name_text
                break
        
        # Address: Lines between name and postcode/phone/COD
        if name_line_idx >= 0:
            address_lines = []
            for i in range(name_line_idx + 1, len(lines)):
                line = lines[i].strip()
                
                # Skip empty lines
                if not line:
                    continue
                
                # Stop at postcode (5 digits alone)
                if re.match(r'^\d{5}$', line):
                    break
                
                # Stop at standalone 10-digit phone
                if re.match(r'^0\d{9}$', line.replace('-', '').replace(' ', '')):
                    break
                
                # Stop at COD
                if 'cod' in line.lower():
                    break
                
                # Stop at Telesale/Sales
                if any(kw in line.lower() for kw in ['telesale', 'sales', 'รูปแบบขาย', 'พนักงาน']):
                    break
                
                # Clean the address line - remove parenthetical phone numbers
                # e.g., "(...เบอร์ติดต่อสำรอง 0655303885พี่จีรนันท์)" -> remove entire parenthesis
                clean_line = re.sub(r'\([^)]*0\d{9}[^)]*\)', '', line).strip()
                
                # If line still has content, add it
                if clean_line:
                    address_lines.append(clean_line)
            
            if address_lines:
                data['address'] = ' '.join(address_lines)
        
        return data
    
    def _extract_with_ai(self, text: str) -> Dict[str, Any]:
        """Extract data using AI (Hermes via OpenRouter)"""
        prompt = f"""You are a data extraction assistant for a sales order system.
Extract the following fields from this Thai sales message. 
If a field cannot be found, return null for that field.
Do NOT hallucinate data. Return ONLY valid JSON.

Message:
{text}

Expected JSON format:
{{
    "customer_name": "string or null",
    "address": "string or null",
    "postcode": "string or null (5 digits)",
    "phone": "string or null (numeric only)",
    "product_info": "string or null",
    "cod_amount": number or null,
    "sales_person": "string or null",
    "order_source": "Discord"
}}

Return ONLY the JSON object, no other text."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that extracts structured data from Thai sales messages. Output ONLY valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            
            content = response.choices[0].message.content.strip()
            
            # Remove markdown code blocks if present
            if content.startswith('```json'):
                content = content[7:]
            if content.endswith('```'):
                content = content[:-3]
            content = content.strip()
            
            parsed = json.loads(content)
            
            # Validate and clean data
            cleaned = {
                'customer_name': parsed.get('customer_name'),
                'address': parsed.get('address'),
                'postcode': parsed.get('postcode'),
                'phone': self._clean_phone(parsed.get('phone')),
                'product_info': parsed.get('product_info'),
                'cod_amount': parsed.get('cod_amount'),
                'sales_person': parsed.get('sales_person'),
                'order_source': 'Discord'
            }
            
            return cleaned
            
        except Exception as e:
            print(f"[Parser] AI extraction error: {e}")
            return {}
    
    def _clean_phone(self, phone: Optional[str]) -> Optional[str]:
        """Clean phone number to numeric only"""
        if not phone:
            return None
        cleaned = re.sub(r'\D', '', str(phone))
        if len(cleaned) >= 9 and len(cleaned) <= 10:
            return cleaned
        return None
    
    def validate_order(self, data: Dict[str, Any]) -> Tuple[bool, list]:
        """
        Validate extracted data before sending to Odoo
        Returns: (is_valid, list_of_errors)
        """
        errors = []
        
        # Customer name must not be empty
        if not data.get('customer_name'):
            errors.append("Customer name is missing")
        
        # Phone must be numeric and valid length
        phone = data.get('phone')
        if phone:
            if not phone.isdigit():
                errors.append(f"Phone must be numeric: {phone}")
            elif len(phone) < 9 or len(phone) > 10:
                errors.append(f"Invalid phone length: {phone}")
        else:
            errors.append("Phone number is missing")
        
        # Postcode should be 5 digits (Thailand)
        postcode = data.get('postcode')
        if postcode:
            if not postcode.isdigit() or len(postcode) != 5:
                errors.append(f"Postcode must be 5 digits: {postcode}")
        
        # COD must be numeric if present
        cod = data.get('cod_amount')
        if cod is not None:
            try:
                float(cod)
            except (ValueError, TypeError):
                errors.append(f"COD must be numeric: {cod}")
        
        is_valid = len(errors) == 0
        return is_valid, errors
