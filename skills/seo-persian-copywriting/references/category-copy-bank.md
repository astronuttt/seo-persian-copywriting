## 14. Classification / naming traps (Persian catalogs)

- `سیم‌دار` (wired earphones, ZWNJ) vs Bluetooth — normalize before classifying.
- Check `باتری` before `قلم` so `باتری قلمی`/`نیم‌قلمی` never become styluses.
- Strip standalone lengths/digits from model regex (`1`, `1.2m`, `25 3 1`) so focus keywords stay
  natural («مدل 25 3 1» is not a keyword).
- Avoid long focus keywords: exact-match breaks readability and title length. Trim to
  `<نوع محصول> <برند/نوع> مدل <مدل/سری>` and put the phone model in title + first paragraph.
- Full models: name = `<type> <brand> مدل <MODEL> [specs]`; model = SKU minus color code; SKU field
  holds manufacturer only, numeric storage in `storage_code` meta.

## 15. Category-specific Persian copy angles (quick reference)

- **پاوربانک:** nominal vs real capacity (Wh, 3.7V), Li-Polymer, cycle count, aviation limit
  (100Wh / 27,000mAh), multi-device charging math.
- **هندزفری/ایرپاد:** TWS (ANC/ENC, touch, latency), bone conduction (open-ear, titanium frame),
  neckband («هندزفری گردنی»), wired (zero latency, 3.5mm/Type-C/Lightning).
- **آداپتور/شارژر:** GaN, Samsung PPS 45W/25W, Apple PD 20W, desktop hubs, E-Marker 3A/5A cables.
- **شارژر فندکی:** 12–24V surge protection, retractable cables, parking tracker.
- **هولدر خودرو:** MagSafe N52, gravity/mechanical clamps, nano-gel suction, 360° ball joint.
- **ساعت/دستبند:** AMOLED/AOD, Bluetooth calling + noise-reducing mic, Persian RTL notifications,
  SpO2/HR/sleep, IP68.
- **اسپیکر:** passive radiators, DSP, TWS pairing, IPX5/IP67, AUX/USB/MicroSD, karaoke mics.
- **کابل/تبدیل:** PD 60–240W, E-Marker, OFC copper, 24K gold AUX, HDMI 4K/8K, SR neck
  (10,000+ bends), braided nylon.
- **گلس/محافظ لنز:** 9H tempered, privacy 28°/360°, ESD anti-static, full-glue big-curve,
  0.18–0.33mm ultra-thin + ultrasonic fingerprint support, metal ring with AR plating, one-piece
  lens glass + Easy Tray; document ultrasonic fingerprint compatibility on Samsung Ultra.
- **کمپینگ/جت فن:** brushless turbo (up to 130,000 RPM), windproof jet lighter, COB LED lumens,
  vacuum tumbler 304/316 steel, portable blender, multi-tool.
- **چندراهی/برق:** fireproof PC 750°C, child shutters, surge/overload, PD 33–67W GaN, 3500W load,
  3-to-2 adapter phosphor bronze contacts, smart stylus palm rejection, alkaline batteries.
- **کامپیوتر/ذخیره‌سازی/گیمینگ:** USB flash & microSD (4K, X-ray proof), 4G LTE Wi-Fi 6 modem,
  Peltier MagSafe phone coolers, DPI mice, wireless lavalier mics with DSP, OTG adapters.

---
