# Price Overlay (Path of Exile 2)

วางป้ายราคาตลาดทับไอเทมในเกม · ไม่มีการล็อกอิน เป็นแค่ overlay

ตอนนี้รองรับ

- **Ritual**: หน้าต่าง Favours
- **Expedition**: สมุด Runeshape Combinations
- **แท็บพิเศษใน Stash**: Abyss, Ritual, Essence, Delirium, Expedition, Fragment, Rune (ตั้งชื่อแท็บอะไรก็ได้ อยู่ในโฟลเดอร์ก็ได้)
- **Currency Exchange**: รายการไอเทมทุกหมวด ป้ายซ่อนตอนเลื่อน แล้วขึ้นใหม่เมื่อหยุด (ตอนนี้เฉพาะ UI คีย์บอร์ด)

ใช้ได้ทั้งเมาส์+คีย์บอร์ดและจอย

## [⬇ ดาวน์โหลด PriceOverlay.exe](https://github.com/drydream/priceoverlay/releases/latest/download/PriceOverlay.exe)

โหลดไฟล์เดียว ดับเบิลคลิก ใช้ได้เลย ไม่ต้องติดตั้ง

![หน้าต่างโปรแกรม](developer/docs/screenshot.png)

## วิธีใช้

1. เปิด `PriceOverlay.exe` ครั้งแรกจะโหลดรูปไอเทมราว 1,100 รูป รอจนขึ้นว่า "พร้อม"
2. ตั้งเกมเป็น **Windowed Fullscreen**
3. เปิดหน้าต่าง Favours, สมุด Runeshape Combinations, แท็บพิเศษใน Stash หรือ Currency Exchange ในเกม ป้ายราคาจะขึ้นเอง

กด `F6` เพื่อเปิด/ปิดป้าย ติ๊กเลือกได้ว่าจะให้ขึ้นราคาที่ไหนบ้าง ปุ่ม "ดูตัวอย่าง" ข้างแต่ละอันโชว์ภาพว่าป้ายขึ้นหน้าตาแบบไหน ปิดหน้าต่างโปรแกรมคือเลิกใช้

มีเวอร์ชันใหม่: ปุ่มล่างสุดจะเป็นสีทอง กดแล้วจะเห็นว่ามีอะไรใหม่ แล้วถามก่อนดาวน์โหลดและเปิดใหม่เอง

Windows อาจขึ้น "Windows protected your PC" เพราะไฟล์ไม่มีลายเซ็นดิจิทัล กด More info แล้ว Run anyway ถ้าไม่มั่นใจ ดูโค้ดทั้งหมดหรือสร้างไฟล์เองได้ในโฟลเดอร์ [developer](developer)

เปิดไม่ได้ หรือขึ้น `Failed to start embedded python interpreter`: โหลด [PriceOverlay-folder.zip](https://github.com/drydream/priceoverlay/releases/latest/download/PriceOverlay-folder.zip) แทน แตก zip ทั้งโฟลเดอร์ แล้วเปิด `PriceOverlay.exe` ข้างใน (แบบนี้ปุ่มอัปเดตจะพาไปหน้าดาวน์โหลดแทน)

## ความปลอดภัย

- **ไม่มีการล็อกอิน** ไม่ขอรหัสผ่าน ไม่ขอข้อมูลบัญชีเกมหรือ Steam
- **เป็นแค่ overlay** ดูภาพหน้าจอบริเวณหน้าต่าง Favours, สมุด rune, Stash และ Currency Exchange แล้ววางป้ายราคาทับ ภาพไม่ถูกบันทึกหรือส่งออกไปไหน
- ไม่อ่านหน่วยความจำเกม ไม่แก้ไฟล์เกม ไม่แทรกโค้ดเข้าเกม
- ไม่กดปุ่มหรือคลิกแทนผู้เล่น
- ไม่ต้องใช้สิทธิ์ Administrator
- ต่ออินเทอร์เน็ตแค่ 4 ที่ ผ่าน HTTPS เพื่อดาวน์โหลดอย่างเดียว: `api.poe2scout.com` (ราคา), `poe.ninja` (ราคาและรูปของไอเทมที่ poe2scout ไม่มี), `web.poecdn.com` (รูปไอเทม) และ GitHub (เช็กเวอร์ชันใหม่)
- ไม่อัปเดตตัวเองโดยไม่ถาม: ต้องกดปุ่มก่อน และตรวจ SHA256 ของไฟล์ก่อนติดตั้ง

โปรแกรมนี้ทำโดยผู้เล่น ไม่เกี่ยวข้องกับ Grinding Gear Games และ GGG ไม่ได้ตรวจหรือรับรอง

## อ่านป้าย

| ป้าย | ความหมาย |
|---|---|
| `1.5d` `12c` `8ex` | Divine, Chaos, Exalted ต่อ 1 ชิ้น (ไม่คูณจำนวนในกอง) |
| `~` นำหน้า | Unique: เป็นราคากลาง ไม่ได้ดู mod |
| `?` ต่อท้าย | รูปคล้ายไอเทมอื่นที่ราคาต่างกันมาก ให้เช็กเอง |
| ไม่มีป้าย | ไม่รู้จัก, เป็น rare, หรือ defer/ซื้อไปแล้ว |
| `5.8c (2.9c)  Runic Alloy` | Expedition: ราคารวม (ราคาต่อชิ้น) และชื่อที่อ่านได้ ไว้เทียบกับชื่อในสมุด |
| `-` | Expedition: ไม่มีราคาใน poe2scout และ poe.ninja หรือบอกราคาเดียวไม่ได้ เช่น สกิล หรือ unique แบบสุ่ม |
| มี `/` คั่น | Expedition: สองรางวัลใช้ rune ชุดเดียวกัน ให้ดูชื่อในสมุดว่าเป็นอันไหน |

ราคาอัปเดตเองทุก 30 นาที ถ้าโหลดไม่ได้จะใช้ราคาชุดล่าสุดและขึ้นเตือนสีแดง

ต้องใช้ Windows 10 (2004) ขึ้นไป ทดสอบกับจอ 16:9 ขนาด 1600x900 ถึง 3840x2160

ลบโปรแกรม: ลบไฟล์ .exe และโฟลเดอร์ `%LOCALAPPDATA%\PriceOverlay`

## English

**[Download PriceOverlay.exe](https://github.com/drydream/priceoverlay/releases/latest/download/PriceOverlay.exe)**: one file, no installation. If it does not start, use [PriceOverlay-folder.zip](https://github.com/drydream/priceoverlay/releases/latest/download/PriceOverlay-folder.zip): extract it and run the .exe inside.

Shows market prices over items in the game. Supported now: the Ritual Favours window, the Expedition Runeshape Combinations book (read from the runes, so it does not depend on the game language) and the Abyss, Ritual, Essence, Delirium, Expedition, Fragment and Rune stash tabs (any tab name, also in a folder), with keyboard or controller UI, and the item list of the Currency Exchange (keyboard UI only for now). Tick which ones show prices; "ดูตัวอย่าง" shows a sample picture of each. **No login, no account data. It is only an overlay**: it looks at screen pixels and draws labels on top. It does not read game memory, change game files, or send clicks or keys. It only downloads from `api.poe2scout.com` (prices), `poe.ninja` (prices and icons of items poe2scout lacks), `web.poecdn.com` (item icons) and GitHub (new versions, installed only when you click the button). Run the game in Windowed Fullscreen; `F6` turns the labels on and off.

This product isn't affiliated with or endorsed by Grinding Gear Games in any way. Item icons and game art belong to Grinding Gear Games.

## License

[MIT](LICENSE) ครอบคลุมเฉพาะโค้ด / covers the code only. ภาพจากเกม (รูปใน `developer/src/` และ `developer/tests/samples/`) เป็นของ Grinding Gear Games / game images belong to Grinding Gear Games.
