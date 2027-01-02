# สำหรับคนเขียนโค้ด / for developers

ถ้าแค่อยากใช้โปรแกรม ไม่ต้องใช้โฟลเดอร์นี้ [โหลด PriceOverlay.exe](https://github.com/drydream/priceoverlay/releases/latest/download/PriceOverlay.exe) ได้เลย

ต้องมี Python 3.12 ขึ้นไป รันคำสั่งในโฟลเดอร์ `developer`

- **สร้าง exe**: ดับเบิลคลิก `build.bat` ได้ `PriceOverlay.exe` ที่โฟลเดอร์นอกสุด พร้อมค่า SHA256
- **เปิดจากโค้ด**: `pip install -r src/requirements.txt` แล้ว `python src/app.py`
- **หลังแพตช์เกม**: `python tools/expedition.py <โฟลเดอร์ game-data>` สร้าง `src/runes.png` กับ `src/recipes.json` ใหม่ (ต้องมี node กับตารางที่ส่งออกด้วย pathofexile-dat)
- **Island Rumours ใหม่หลังแพตช์**: เพิ่มบรรทัดใน `src/rumours.py` แล้ว `python tools/rumours.py <quikhand.ttf>` (ฟอนต์ `art/2dart/fonts/quikhand.ttf` ในไฟล์เกม)
- **ภาพตัวอย่าง** (ปุ่ม "ดูตัวอย่าง"): `python tools/examples.py` สร้าง `src/example-*.png` จากภาพใน `tests/samples` พร้อมป้ายราคาปัจจุบัน
- **เทสต์**: `python src/prices.py` หนึ่งครั้ง แล้ว `python tests/test_match.py`
