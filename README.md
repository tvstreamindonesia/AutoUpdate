# Playlist Live Event Otomatis — Sepak Bola, Badminton & Bola Basket

Sistem otomatisasi playlist IPTV (`M3U / M3U8`) yang khusus menyajikan pertandingan olahraga **LIVE** dan **UPCOMING (Jadwal Mendatang WIB)** untuk 3 cabang olahraga utama: **Sepak Bola**, **Badminton**, dan **Bola Basket**. Berjalan otomatis setiap **15 menit** di GitHub Actions.

---

## 1. Daftar File Playlist

| File Playlist | Kegunaan | URL GitHub Raw |
| :--- | :--- | :--- |
| **`xoilac.m3u`** *(Utama)* | **Live Event (Live & Upcoming)**: Gabungan lengkap Sepak Bola, Badminton, dan Bola Basket (Live sekarang + Jadwal WIB hari ini & besok) | `https://raw.githubusercontent.com/tvstreamindonesia/AutoUpdate/main/xoilac.m3u` |
| **`live_only.m3u`** | **Khusus Sedang LIVE Sekarang**: Hanya pertandingan Sepak Bola, Badminton & Basket yang sedang berlangsung saat ini | `https://raw.githubusercontent.com/tvstreamindonesia/AutoUpdate/main/live_only.m3u` |
| **`livesports.m3u`** | **LiveSports808 (Live & Upcoming)**: Siaran Sepak Bola, Badminton & Basket dari LiveSports808 lengkap dengan token `HTTP-Referer` & `User-Agent` | `https://raw.githubusercontent.com/tvstreamindonesia/AutoUpdate/main/livesports.m3u` |

---

## 2. Kategori Grup di Smart TV Player

1. **`⭐ TIMNAS INDONESIA`** — Prioritas tertinggi (Sepak Bola & Basket)
2. **`⚽ LIVE SEPAK BOLA`** — Pertandingan sepak bola yang sedang berlangsung
3. **`🏸 LIVE BADMINTON`** — Pertandingan bulu tangkis (BWF, Masters, Open, Cup) yang sedang live
4. **`🏀 LIVE BASKET`** — Pertandingan bola basket (NBA, EuroLeague, FIBA, IBL, KBL, CBA, NCAA) yang sedang live
5. **`📅 JADWAL SEPAK BOLA`** — Jadwal sepak bola mendatang (WIB)
6. **`📅 JADWAL BADMINTON`** — Jadwal badminton mendatang (WIB)
7. **`📅 JADWAL BASKET`** — Jadwal bola basket mendatang (WIB)

---

## 3. Cakupan Kompetisi

- **Sepak Bola**: Premier League, FA Cup, Carabao Cup, La Liga, Copa del Rey, Serie A Italia, Coppa Italia, Bundesliga, DFB-Pokal, Ligue 1, Coupe de France, Eredivisie, Primeira Liga Portugal, UCL, UEL, UECL, UEFA Super Cup, UEFA Nations League, BRI Liga 1, Liga 2 Indonesia, Piala Presiden, Piala Indonesia, Piala AFF, Shopee Cup, SEA Games, MLS, Saudi Pro League, Copa Libertadores, AFC Champions League Elite/Two/ACGL, Asian Cup, FIFA World Cup, Piala Dunia U-17 & U-20, EURO, Copa América, AFCON, CONCACAF Gold Cup, Club World Cup, Intercontinental Cup, Olimpiade.
- **Badminton**: BWF World Tour (Super 1000/750/500/300), Indonesia Open/Masters, All England, Thomas/Uber/Sudirman Cup, Kejuaraan Dunia, Olimpiade.
- **Bola Basket**: NBA, NBA Cup & Playoffs, IBL Indonesia, EuroLeague, EuroCup, FIBA World/Asia/Europe Cup, ABL, EASL, KBL, CBA, B.League Japan, PBA, NCAA, NBL, Liga ACB.

---

## 4. Menjalankan Secara Lokal

```bash
pip install -r requirements.txt
npm install
node scraper_livesport.js
python main.py --serve
```
