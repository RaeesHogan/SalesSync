# UAPOS - Discord to Odoo Auto Fill System

ระบบอัตโนมัติสำหรับรับออเดอร์จาก Discord → แยกข้อมูลด้วย AI/Regex → แสดง Preview → กรอกลง Odoo อัตโนมัติ

## 🎯 ฟีเจอร์หลัก

- **Discord Bot**: รับข้อความออเดอร์จาก Discord แบบเรียลไทม์
- **Hybrid Parser**: ใช้ Regex + AI (Hermes/OpenRouter) ในการแยกข้อมูล
- **Preview Window**: แสดงข้อมูลก่อนกรอก พร้อมแก้ไขได้
- **Hotkey Control**: กด F1 เพื่อเริ่มกระบวนการ
- **Browser Automation**: ใช้ Playwright กรอกลง Odoo แบบ Label Matching
- **Persistent Session**: จำการล็อกอิน Odoo ไม่ต้องล็อกใหม่ทุกครั้ง

## 📁 โครงสร้างไฟล์

```
uapos_system/
├── main.py                 # ไฟล์หลักในการรันระบบ
├── config.yaml.example     # ตัวอย่างไฟล์คอนฟิก
├── requirements.txt        # Dependencies
├── database.py             # จัดการ SQLite Database
├── parser_hybrid.py        # Hybrid Parser (Regex + AI)
├── discord_bot.py          # Discord Bot
├── automation_core.py      # Playwright Odoo Automation
├── hotkey_listener.py      # F1 Hotkey Listener
└── gui_preview.py          # Preview Window GUI
```

## 🚀 การติดตั้ง

### 1. ติดตั้ง Python Dependencies

```bash
cd uapos_system
pip install -r requirements.txt
```

### 2. ติดตั้ง Playwright Browsers

```bash
playwright install
```

### 3. ตั้งค่า Config

```bash
copy config.yaml.example config.yaml
```

แก้ไข `config.yaml`:
- ใส่ Discord Bot Token
- ใส่ OpenRouter API Key
- ปรับแต่ง Selectors ของ Odoo (ถ้าจำเป็น)

### 4. รันระบบ

```bash
python main.py
```

## 📝 วิธีใช้งาน

### ขั้นตอนที่ 1: เริ่มต้นระบบ
1. รัน `python main.py`
2. ระบบจะเปิด Discord Bot และรอรับข้อความ
3. ระบบจะเปิดรอให้กด F1

### ขั้นตอนที่ 2: รับออเดอร์จาก Discord
1. ส่งข้อความออเดอร์ใน Discord Channel ที่บอทฟังอยู่
2. บอทจะแยกข้อมูลและบันทึกลง Database อัตโนมัติ

**ตัวอย่างข้อความ:**
```
03.TP450 TG3/ฟรีRF

คุณ สงัด แป้นทะเล
799 ม.8 ต.หนองบัวศาลา อ.เมือง จ.นครราชสีมา(เบอร์ติดต่อสำรอง 0655303885พี่จีรนันท์)
30000
0924856717

COD: 450
Telesale  : ทิว
รูปแบบขาย : Call Out CRM
```

### ขั้นตอนที่ 3: ประมวลผลด้วย F1
1. เปิดหน้า Odoo Form (สร้าง/แก้ไข ลูกค้า) ในเบราว์เซอร์
2. กดปุ่ม **F1**
3. หน้าต่าง Preview จะแสดงข้อมูลที่แยกได้
4. ตรวจสอบและแก้ไขข้อมูลหากจำเป็น
5. กด **"Confirm & Fill"**

### ขั้นตอนที่ 4: ยืนยันใน Odoo
1. ระบบจะสลับมาที่หน้า Odoo และกรอกข้อมูลอัตโนมัติ
2. ตรวจสอบข้อมูลที่กรอก
3. กด Save ด้วยตนเอง (เพื่อความปลอดภัย)

## ⚙️ การปรับแต่ง

### เปลี่ยน Hotkey
แก้ไขใน `config.yaml`:
```yaml
odoo:
  hotkey: "f6"  # หรือ "ctrl+shift+f1"
```

### ปรับ Selectors ของ Odoo
หาก Label Matching ไม่ทำงาน ให้ระบุ Selector โดยตรง:
```yaml
odoo:
  selectors:
    customer_name:
      label: "ลูกค้า"
      fallback_selector: "input[name='name']"
```

### ปิด AI ใช้เฉพาะ Regex
ลบหรือคอมเมนต์ API Key ใน `config.yaml`:
```yaml
ai:
  openrouter_api_key: ""  # ว่างไว้เพื่อใช้เฉพาะ Regex
```

## 🔧 Troubleshooting

### F1 ไม่ทำงาน
- บางโปรแกรมอาจแย่งใช้ F1 (เช่น Browser Help)
- แก้ไข: เปลี่ยนเป็น `f6` หรือ `ctrl+shift+f1` ใน config

### Odoo ไม่กรอกข้อมูล
- ตรวจสอบว่าเปิดหน้า Form ไว้แล้ว
- ตรวจสอบว่า Label ใน Odoo ตรงกับใน config
- ลองใช้ `fallback_selector` ระบุ ID โดยตรง

### Discord Bot ไม่เชื่อมต่อ
- ตรวจสอบ Bot Token
- ตรวจสอบว่าเปิด Message Content Intent ใน Discord Developer Portal

### AI ไม่ทำงาน
- ตรวจสอบ OpenRouter API Key
- ตรวจสอบว่ามีเครดิตเหลือ

## 📊 Database Schema

### raw_messages
- เก็บข้อความดิบจาก Discord

### parsed_orders
- เก็บข้อมูลที่แยกแล้ว
- สถานะ: pending, confirmed, completed, failed

## ⚠️ ข้อควรระวัง

1. **Human-in-the-loop**: ระบบออกแบบมาให้มนุษย์ตรวจสอบก่อนเสมอ
2. **ไม่มีการ Save อัตโนมัติ**: ต้องกด Save ใน Odoo เองเพื่อความปลอดภัย
3. **Session Lapse**: หาก Odoo ล็อกเอาท์ ให้ล็อกอินใหม่ผ่านเบราว์เซอร์ที่บอทเปิด
4. **API Costs**: การใช้ AI มีค่าใช้จ่าย ตรวจสอบเครดิตเป็นประจำ

## 📄 License

MIT License - ใช้ได้อย่างอิสระ

## 🤝 Support

หากมีปัญหาหรือต้องการคำแนะนำเพิ่มเติม กรุณาแจ้งใน Issue
