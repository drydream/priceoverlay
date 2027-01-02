<div align="center">

# Price Overlay

**ป้ายราคาตลาดทับไอเทมใน Path of Exile 2**

Ritual · Expedition · Stash · กระเป๋า · Currency Exchange · Island Rumours

ไม่ต้องล็อกอิน · ไม่แตะไฟล์เกม · ใช้ฟรี

<a href="https://github.com/drydream/priceoverlay/releases/latest/download/PriceOverlay.exe"><img src="developer/docs/download.svg" width="420" alt="ดาวน์โหลด PriceOverlay.exe"></a>

[มีอะไรใหม่](https://github.com/drydream/priceoverlay/releases/latest) · [ภาพตัวอย่าง](#ภาพตัวอย่าง) · [วิธีใช้](#วิธีใช้) · [เปิดไม่ได้?](#เปิดไม่ได้) · [English](#english)

<img src="developer/src/example-exchange.png" width="480" alt="ตัวอย่างป้ายราคาใน Currency Exchange">

</div>

## ขึ้นราคาที่ไหนบ้าง

| หน้าต่างในเกม | รายละเอียด | เมาส์+คีย์บอร์ด | จอย |
|---|---|:---:|:---:|
| **Currency Exchange** | รายการไอเทมทุกหมวด ป้ายซ่อนตอนเลื่อน แล้วขึ้นใหม่เมื่อหยุด | ✅ | ยังไม่ได้ |
| **Ritual** | หน้าต่าง Favours พร้อมรายการเรียงจากแพงสุดข้างหน้าต่าง | ✅ | ✅ |
| **Expedition** | สมุด Runeshape Combinations | ✅ | ✅ |
| **Tooltip ใน Inventory** | ชี้ไอเทมชิ้นไหน ราคาต่อชิ้นขึ้นในหัว tooltip (ไม่รวม rare, Uncut Gem, Waystone และของที่สวมอยู่) | ✅ | ยังไม่ได้ |
| **แท็บพิเศษใน Stash** | Abyss, Ritual, Essence, Delirium, Expedition, Fragment, Rune (ตั้งชื่ออะไรก็ได้ อยู่ในโฟลเดอร์ก็ได้) | ✅ | ✅ |
| **กระเป๋าทุกชิ้น (Inventory)** | ราคาขึ้นบนทุกชิ้น ขึ้นพร้อมหน้าต่างอื่นได้ | ✅ | ✅ |
| **แท็บธรรมดาใน Stash** | แท็บ 12x12 ช่อง ยังไม่รองรับ quad tab | ✅ | ยังไม่ได้ทดสอบ |
| **Island Rumours** | ชี้ไอคอนเรือบน Atlas แล้วบอกว่าแต่ละข่าวลือคือเกาะไหน มีอะไร และเกรด S-F (เกมภาษาอังกฤษ) | ✅ | ยังไม่ได้ทดสอบ |

## ภาพตัวอย่าง

กดที่ภาพเพื่อดูขนาดเต็ม ราคาในภาพเป็นของวันที่ถ่าย ภาพ Currency Exchange อยู่ด้านบนสุด

<table>
<tr>
<td align="center" valign="top" width="50%"><b>Ritual: Favours</b><br><img src="developer/src/example-favours.png" width="400" alt="ตัวอย่างป้ายราคา Ritual: Favours"></td>
<td align="center" valign="top" width="50%"><b>Expedition: สมุด Runeshape Combinations</b><br><img src="developer/src/example-expedition.png" width="400" alt="ตัวอย่างป้ายราคา Expedition: สมุด Runeshape Combinations"></td>
</tr>
<tr>
<td align="center" valign="top" width="50%"><b>Stash: Abyss</b><br><img src="developer/src/example-abyss.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Abyss"></td>
<td align="center" valign="top" width="50%"><b>Stash: Ritual</b><br><img src="developer/src/example-ritual_tab.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Ritual"></td>
</tr>
<tr>
<td align="center" valign="top" width="50%"><b>Stash: Essence</b><br><img src="developer/src/example-essence.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Essence"></td>
<td align="center" valign="top" width="50%"><b>Stash: Delirium</b><br><img src="developer/src/example-delirium.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Delirium"></td>
</tr>
<tr>
<td align="center" valign="top" width="50%"><b>Stash: Expedition</b><br><img src="developer/src/example-expedition_tab.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Expedition"></td>
<td align="center" valign="top" width="50%"><b>Stash: Fragment</b><br><img src="developer/src/example-fragment.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Fragment"></td>
</tr>
<tr>
<td align="center" valign="top" width="50%"><b>Stash: Rune</b><br><img src="developer/src/example-rune.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Rune"></td>
<td align="center" valign="top" width="50%"><b>กระเป๋า (Inventory)</b><br><img src="developer/src/example-bag.png" width="400" alt="ตัวอย่างป้ายราคา กระเป๋า"></td>
</tr>
<tr>
<td align="center" valign="top" width="50%"><b>Island Rumours</b><br><img src="developer/src/example-rumours.png" width="400" alt="ตัวอย่าง Island Rumours"></td>
</tr>
</table>

<details>
<summary><b>ภาพตัวอย่างแบบจอย (กดเพื่อเปิดดู)</b></summary>

<table>
<tr>
<td align="center" valign="top" width="50%"><b>Ritual: Favours</b><br><img src="developer/src/example-favours-pad.png" width="400" alt="ตัวอย่างป้ายราคา Ritual: Favours"></td>
<td align="center" valign="top" width="50%"><b>Expedition: สมุด Runeshape Combinations</b><br><img src="developer/src/example-expedition-pad.png" width="400" alt="ตัวอย่างป้ายราคา Expedition: สมุด Runeshape Combinations"></td>
</tr>
<tr>
<td align="center" valign="top" width="50%"><b>Stash: Abyss</b><br><img src="developer/src/example-abyss-pad.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Abyss"></td>
<td align="center" valign="top" width="50%"><b>Stash: Ritual</b><br><img src="developer/src/example-ritual_tab-pad.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Ritual"></td>
</tr>
<tr>
<td align="center" valign="top" width="50%"><b>Stash: Essence</b><br><img src="developer/src/example-essence-pad.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Essence"></td>
<td align="center" valign="top" width="50%"><b>Stash: Delirium</b><br><img src="developer/src/example-delirium-pad.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Delirium"></td>
</tr>
<tr>
<td align="center" valign="top" width="50%"><b>Stash: Expedition</b><br><img src="developer/src/example-expedition_tab-pad.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Expedition"></td>
<td align="center" valign="top" width="50%"><b>Stash: Fragment</b><br><img src="developer/src/example-fragment-pad.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Fragment"></td>
</tr>
<tr>
<td align="center" valign="top" width="50%"><b>Stash: Rune</b><br><img src="developer/src/example-rune-pad.png" width="400" alt="ตัวอย่างป้ายราคา Stash: Rune"></td>
</tr>
</table>

</details>

## วิธีใช้

1. เปิด `PriceOverlay.exe` ครั้งแรกจะโหลดรูปไอเทมราว 1,100 รูป รอจนขึ้นว่า "พร้อม"
2. ตั้งเกมเป็น **Windowed Fullscreen**
3. เปิดหน้าต่างในตารางด้านบน ป้ายราคาจะขึ้นเอง

<img src="developer/docs/screenshot.png" width="320" alt="หน้าต่างโปรแกรม"> <img src="developer/docs/finder.png" width="350" alt="หน้าต่างค้นหา Tablet / Waystone">

- **เปิด/ปิดป้าย**: กด `F6` (เปลี่ยนปุ่มได้ใน "ตั้งค่าป้ายราคา")
- **เลือกที่ขึ้นราคา**: ติ๊กในโปรแกรม ปุ่ม "ดูตัวอย่าง" โชว์หน้าตาป้ายของแต่ละอัน
- **หา Tablet / Waystone ดี ๆ ใน Stash**: กด "ค้นหา Tablet / Waystone" ติ๊ก mod ที่อยากได้ ใส่ค่าขั้นต่ำ กด "ก๊อป" แล้ววางในช่องค้นหาของ Stash เกมจะไฮไลต์ใบที่ตรงทุกใบ (เกมภาษาอังกฤษ)
- **อัปเดต**: มีเวอร์ชันใหม่ ปุ่มล่างสุดจะเป็นสีทอง กดแล้วเห็นว่ามีอะไรใหม่ และถามก่อนติดตั้ง
- **ราคาไม่ขึ้น**: กด "แจ้งปัญหา" จะได้ไฟล์ .zip (ภาพหน้าจอเกมกับข้อมูลโปรแกรม) และเปิดโฟลเดอร์ `%LOCALAPPDATA%\PriceOverlay\reports` ให้ ไว้ส่งให้คนที่ช่วยดูปัญหา โปรแกรมไม่ส่งเอง
- **เลิกใช้**: ปิดหน้าต่างโปรแกรม

## เปิดไม่ได้?

- **ขึ้น "Windows protected your PC"**: ไฟล์ไม่มีลายเซ็นดิจิทัล กด More info แล้ว Run anyway ถ้าไม่มั่นใจ ดูโค้ดทั้งหมดหรือสร้างไฟล์เองได้ในโฟลเดอร์ [developer](developer)
- **ขึ้น `Failed to start embedded python interpreter` หรือไม่เปิดเลย**: โหลด [PriceOverlay-folder.zip](https://github.com/drydream/priceoverlay/releases/latest/download/PriceOverlay-folder.zip) แตก zip ทั้งโฟลเดอร์ แล้วเปิด `PriceOverlay.exe` ข้างใน (แบบนี้ปุ่มอัปเดตจะพาไปหน้าดาวน์โหลดแทน)

## ความปลอดภัย

- **ไม่มีการล็อกอิน** ไม่ขอรหัสผ่าน ไม่ขอข้อมูลบัญชีเกมหรือ Steam
- **เป็นแค่ overlay** ดูภาพหน้าจอเกม (ทั้งจอตอนหาหน้าต่าง Island Rumours นอกนั้นเฉพาะบริเวณหน้าต่างที่ติ๊กไว้) แล้ววางป้ายราคาทับ ภาพไม่ถูกส่งออกไปไหน และไม่ถูกบันทึก ยกเว้นตอนกด "แจ้งปัญหา" ซึ่งบันทึกภาพหน้าจอเกมไว้ในเครื่องที่ `%LOCALAPPDATA%\PriceOverlay\reports`
- ไม่อ่านหน่วยความจำเกม ไม่แก้ไฟล์เกม ไม่แทรกโค้ดเข้าเกม
- ไม่กดปุ่มหรือคลิกแทนผู้เล่น
- ไม่ต้องใช้สิทธิ์ Administrator
- ต่ออินเทอร์เน็ตแค่ 4 ที่ ผ่าน HTTPS เพื่อดาวน์โหลดอย่างเดียว: `api.poe2scout.com` (ราคา), `poe.ninja` (ราคาและรูปของไอเทมที่ poe2scout ไม่มี), `web.poecdn.com` (รูปไอเทม) และ GitHub (เช็กเวอร์ชันใหม่)
- ไม่อัปเดตตัวเองโดยไม่ถาม: ต้องกดปุ่มก่อน และตรวจ SHA256 ของไฟล์ก่อนติดตั้ง

โปรแกรมนี้ทำโดยผู้เล่น ไม่เกี่ยวข้องกับ Grinding Gear Games และ GGG ไม่ได้ตรวจหรือรับรอง

## อ่านป้าย

| ป้าย | ความหมาย |
|---|---|
| `1.5d` `12c` `8ex` | Divine, Chaos, Exalted รวมทั้งกอง ส่วนใน Currency Exchange เป็นราคาต่อ 1 ชิ้น |
| `+` ต่อท้าย | อ่านจำนวนในกองไม่ออก: เป็นราคาต่อ 1 ชิ้น ของจริงอาจมากกว่านี้ |
| `รวม 12.4d` | ราคารวมของทุกชิ้นที่มีป้ายในแท็บหรือกระเป๋า มี `+` ต่อท้ายถ้ามีกองที่อ่านจำนวนไม่ออก |
| รูปเหรียญหน้าราคา | ราคาต่อ 1 ชิ้นใน tooltip ของ Inventory: Divine, Chaos หรือ Exalted ตามหน่วยของราคา |
| `~` นำหน้า | Unique: เป็นราคากลาง ไม่ได้ดู mod |
| `?` ต่อท้าย | รูปคล้ายไอเทมอื่นที่ราคาต่างกันมาก ให้เช็กเอง |
| `A  The Fractured Lake: ...` | Island Rumours: เกรด ชื่อเกาะ และของที่ได้ เกรดเป็นความเห็นของผู้เล่น ไม่ใช่ราคาตลาด |
| กรอบทอง `#1` | Ritual: ชิ้นที่แพงสุดในหน้าต่าง |
| กรอบขาว | Ritual: ราคาตั้งแต่ 5 chaos ขึ้นไป |
| รายการข้างหน้าต่าง | Ritual: โปร่งแสง และจางลงอีกตอนชี้ไอเทม เพื่อให้อ่าน tooltip ได้ เรียงจากแพงสุด ชื่อและราคาเดียวกันรวมเป็นแถวเดียว (`×2`) ราคาเป็นทั้งกอง มีเกิน 10 แบบขึ้น `+` ตามจำนวนที่เหลือ จอแคบกว่า 16:9 ไม่ขึ้นรายการ เพราะจะทับ Inventory |
| ไม่มีป้าย | ไม่รู้จัก, เป็น rare, หรือ defer/ซื้อไปแล้ว |
| `5.8c (2.9c)  Runic Alloy` | Expedition: ราคารวม (ราคาต่อชิ้น) และชื่อที่อ่านได้ ไว้เทียบกับชื่อในสมุด |
| `-` | Expedition: ไม่มีราคาใน poe2scout และ poe.ninja หรือบอกราคาเดียวไม่ได้ เช่น สกิล หรือ unique แบบสุ่ม |
| มี `/` คั่น | Expedition: สองรางวัลใช้ rune ชุดเดียวกัน ให้ดูชื่อในสมุดว่าเป็นอันไหน |

ปุ่ม **ตั้งค่าป้ายราคา** เปลี่ยนหน่วยเงิน, ราคาทั้งกองหรือต่อชิ้น, ขนาดตัวหนังสือ, ความทึบ และปุ่มเปิด/ปิด (F1-F12)

ราคาอัปเดตเองทุก 30 นาที ถ้าโหลดไม่ได้จะใช้ราคาชุดล่าสุดและขึ้นเตือนสีแดง

ต้องใช้ Windows 10 (2004) ขึ้นไป ทดสอบกับจอ 16:9 ขนาด 1600x900 ถึง 3840x2160 หน้าต่าง Ritual แบบใช้จอยใช้กับจอ 16:10 ได้ด้วย

ลบโปรแกรม: ลบไฟล์ .exe และโฟลเดอร์ `%LOCALAPPDATA%\PriceOverlay`

## English

**[Download PriceOverlay.exe](https://github.com/drydream/priceoverlay/releases/latest/download/PriceOverlay.exe)**: one file, no installation. If it does not start, use [PriceOverlay-folder.zip](https://github.com/drydream/priceoverlay/releases/latest/download/PriceOverlay-folder.zip): extract it and run the .exe inside.

Shows market prices over items in the game. Supported now: the Ritual Favours window, the Expedition Runeshape Combinations book (read from the runes, so it does not depend on the game language) and the Abyss, Ritual, Essence, Delirium, Expedition, Fragment and Rune stash tabs (any tab name, also in a folder), with keyboard or controller UI, the whole inventory and ordinary 12x12 stash tabs (no quad tabs yet), and the item list of the Currency Exchange and the tooltip of the item under the mouse in your inventory (keyboard UI only for now). Labels show the worth of the whole stack, with a total beside each tab; a `+` means the stack count could not be read and the price is for one. Hover a ship icon on the Atlas to see which island each Island Rumour means and how good it is (English client). Currency unit, stack or single price, text size, opacity and the on/off key can be changed. "ค้นหา Tablet / Waystone" makes a text for the stash search box from the mods and lowest rolls you pick. Tick which ones show prices; "ดูตัวอย่าง" shows a sample picture of each. **No login, no account data. It is only an overlay**: it looks at screen pixels and draws labels on top. Pictures are never sent anywhere, and only saved on your PC when you click "แจ้งปัญหา" (report a problem). It does not read game memory, change game files, or send clicks or keys. It only downloads from `api.poe2scout.com` (prices), `poe.ninja` (prices and icons of items poe2scout lacks), `web.poecdn.com` (item icons) and GitHub (new versions, installed only when you click the button). Run the game in Windowed Fullscreen; `F6` turns the labels on and off.

Digit shapes for the stack counts and the ratings of the Island Rumours are from [Path Of Everything](https://github.com/xXN01RB1ANCXx/path-of-everything), a modified [PoE Price Check](https://github.com/nokranger/poe-price-check) by nokranger (MIT).

This product isn't affiliated with or endorsed by Grinding Gear Games in any way. Item icons and game art belong to Grinding Gear Games.

## License

[MIT](LICENSE) ครอบคลุมเฉพาะโค้ด / covers the code only. ภาพจากเกม (รูปใน `developer/src/` และ `developer/tests/samples/`) เป็นของ Grinding Gear Games / game images belong to Grinding Gear Games.
