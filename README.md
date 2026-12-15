# Playlist Otomatis Super Lengkap — Olahraga Dunia & TV 24/7 (100% Gratis)

Sistem otomatisasi playlist IPTV profesional (`M3U / M3U8`) yang berjalan otomatis **24/7 setiap 15 menit** di GitHub Actions maupun server lokal, menggabungkan pertandingan olahraga **LIVE**, jadwal resmi WIB, dan saluran **TV Nasional Indonesia & TV Olahraga Dunia** yang sudah terverifikasi aktif.

---

## 1. Daftar File Playlist yang Dihasilkan Otomatis

Gunakan tautan **GitHub Raw URL** sesuai kebutuhan Anda di **TiviMate, OTT Navigator, Televizo, IPTV Smarters, Kodi, atau VLC**:

| File Playlist | Fungsi | URL GitHub Raw |
| :--- | :--- | :--- |
| **`xoilac.m3u`** | **Master All-in-One (Rekomendasi Utama)**: Gabungan Timnas Indonesia, Sepak Bola Live, Badminton Live, Basket & Voli Live, Motorsport, Jadwal WIB, TV Nasional ID & TV Olahraga 24/7 + `custom_channels.m3u` | `https://raw.githubusercontent.com/tvstreamindonesia/AutoUpdate/main/xoilac.m3u` |
| **`live_only.m3u`** | **Khusus Siaran SEDANG LIVE Sekarang**: Hanya pertandingan yang sedang tayang saat ini | `https://raw.githubusercontent.com/tvstreamindonesia/AutoUpdate/main/live_only.m3u` |
| **`livesports.m3u`** | **LiveSports808 Multi-Sport**: Sepak Bola, Badminton, Basket, Voli, Tenis & Motorsport lengkap dengan token `HTTP-Referer` & `User-Agent` | `https://raw.githubusercontent.com/tvstreamindonesia/AutoUpdate/main/livesports.m3u` |
| **`sports_tv.m3u`** | **TV Nasional & TV Olahraga 24/7**: Saluran TV Indonesia dan Sports TV dunia yang lolos verifikasi stream `.m3u8` | `https://raw.githubusercontent.com/tvstreamindonesia/AutoUpdate/main/sports_tv.m3u` |

---

## 2. Kategori Grup Rapi di Smart TV Player

Di dalam playlist master (`xoilac.m3u`), siaran otomatis dikelompokkan berdasarkan prioritas:
1. **`⭐ TIMNAS INDONESIA`** — Prioritas teratas (Senior, U-23, U-20, U-17, Timnas Putri)
2. **`⚽ LIVE SEPAK BOLA`** — Gabungan siaran langsung dari jaringan Xoilac/Vebo & LiveSports808
3. **`🏸 BADMINTON LIVE`** — BWF World Tour, Masters, Thomas/Uber/Sudirman Cup
4. **`🏀 BASKET & VOLI LIVE`** — NBA, EuroLeague, NCAA, Korean V-League, Proliga, VNL
5. **`🏎️ MOTORSPORT & LAINNYA`** — MotoGP, Formula 1, Tenis ATP/WTA, UFC/Tinju
6. **`📅 JADWAL SEPAK BOLA`** — Jadwal pertandingan hari ini & besok (WIB) lengkap dengan logo liga
7. **`📺 TV NASIONAL INDONESIA`** — Saluran TV Indonesia aktif 24/7 (terverifikasi HTTP 200 `#EXTM3U`)
8. **`🏆 TV OLAHRAGA DUNIA`** — Saluran TV Olahraga Internasional aktif 24/7 (terverifikasi HTTP 200 `#EXTM3U`)

---

## 3. Cakupan Kompetisi Sepak Bola (Whitelist Ketat)

Filter regex dilengkapi aturan eksklusi ketat agar liga asing/U-21 tidak salah masuk ke liga utama:
- **Top European Leagues & Cups**: Premier League (Inggris), FA Cup, Carabao Cup, La Liga, Copa del Rey, Serie A Italia, Coppa Italia, Bundesliga, DFB-Pokal, Ligue 1, Coupe de France, Eredivisie, Primeira Liga Portugal
- **Kompetisi Eropa**: UEFA Champions League, UEFA Europa League, UEFA Conference League, UEFA Super Cup, UEFA Nations League
- **Liga Indonesia & ASEAN**: BRI Liga 1 / Super League Indonesia, Pegadaian Liga 2, Piala Presiden, Piala Indonesia, Piala AFF (ASEAN Championship), ASEAN Club Championship (Shopee Cup), SEA Games
- **Liga Top Dunia**: Major League Soccer (MLS), Saudi Pro League, Copa Libertadores
- **Kompetisi Asia**: AFC Champions League Elite, ACL Two, AFC Challenge League, AFC Asian Cup & Kualifikasi, AFC U23 Asian Cup
- **Turnamen Bergengsi**: FIFA World Cup & Kualifikasi, Piala Dunia U-17 & U-20, EURO, Copa América, AFCON, Gold Cup, FIFA Club World Cup, Olimpiade

---

## 4. Fitur Teknis Unggulan

- **Pembaruan Paralel Super Cepat**: Resolusi stream Xoilac (`ThreadPoolExecutor`), ekstraksi Chrome DevTools/Puppeteer paralel (`scraper_livesport.js`), dan verifikasi 24/7 TV (`tv_channels.py`).
- **Normalisasi Bahasa Indonesia**: Nama negara, tahapan turnamen (*Babak 32 Besar*, *Semifinal*, *Final*), dan status live (*Babak 1*, *Turun Minum*, *Babak 2*, *Babak Tambahan*, *Adu Penalti*) otomatis diterjemahkan ke Bahasa Indonesia.
- **Perlindungan Token & Anti-403**: Menyertakan `#EXTVLCOPT:http-referrer` dan `#EXTVLCOPT:http-user-agent`, serta membuang otomatis token kedaluwarsa (>2 jam).
- **Dashboard Web Server Lokal (`server.py`)**: Akses `http://IP-KOMPUTER:8080/` untuk melihat status jumlah channel serta menyalin link ke Smart TV di jaringan Wi-Fi lokal.

---

## 5. Menjalankan di Komputer Lokal

```bash
pip install -r requirements.txt
npm install
node scraper_livesport.js
python main.py --serve
```
Atau jalankan mode auto-refresh setiap 5 menit:
```bash
python main.py --watch --serve --interval 300 --port 8080
```
