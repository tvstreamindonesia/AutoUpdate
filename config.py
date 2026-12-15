"""
Configuration Module for Automated Xoilac M3U8 Playlist Generator.
Defines data sources, competition whitelist rules, headers, and output parameters.
"""

import os

# Base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Output playlist file names and paths
OUTPUT_FILE = os.path.join(BASE_DIR, "xoilac.m3u")
LIVE_ONLY_FILE = os.path.join(BASE_DIR, "live_only.m3u")
LIVESPORTS_FILE = os.path.join(BASE_DIR, "livesports.m3u")
LIVESPORTS_DATA_FILE = os.path.join(BASE_DIR, "livesports_data.json")

# Timezone setting for kick-off display (UTC+7 / WIB)
TIMEZONE_NAME = "Asia/Jakarta"
TIMEZONE_OFFSET_HOURS = 7

# Request headers to mimic standard browser
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
}

# Data source URLs with Dynamic Seed Domain Resolution and Mirror Fallbacks
# When Xoilac/Vebo rotates domains, the seed URLs automatically redirect to the new active domain.
DATA_SOURCES = [
    {
        "name": "Vebo/Xoilac Live Seed",
        "seed_url": "https://vebo.live",
        "fallback_url": "https://vebozch.cc",
        "base_url": "https://vebozbr.cc",
        "home_path": "/",
        "hot_path": "/sport/football/filter/hot",
        "live_path": "/sport/football/filter/live",
        "load_more_path": "/sport/football/load-more/home/page/{page}/per/50",
        "max_pages": 5
    },
    {
        "name": "Vebo TV Network Mirror",
        "seed_url": "https://vebotv.net",
        "fallback_url": "https://www.vebotv.net",
        "base_url": "https://vebozbw.cc",
        "home_path": "/",
        "hot_path": "/sport/football/filter/hot",
        "live_path": "/sport/football/filter/live",
        "load_more_path": "/sport/football/load-more/home/page/{page}/per/50",
        "max_pages": 4
    },
    {
        "name": "Xoilac Fun/Club Seed",
        "seed_url": "https://xoilac66.fun",
        "fallback_url": "https://xoilac66.club",
        "base_url": "https://xoilaczz.tv",
        "home_path": "/",
        "hot_path": "/sport/football/filter/hot",
        "live_path": "/sport/football/filter/live",
        "load_more_path": "/sport/football/load-more/home/page/{page}/per/50",
        "max_pages": 3
    }
]

# Stream verification & concurrency
RESOLVE_MAX_WORKERS = 10         # Parallel stream resolver threads for Xoilac

# Fallback stream when an upcoming match does not yet have an active live stream
DEFAULT_STANDBY_STREAM = "https://live3979.zundrixmediapipeline.com/live/channel1.m3u8"

# Maximum time (seconds) to verify stream connectivity
STREAM_CHECK_TIMEOUT = 3.0

# Playlist generation options
CHECK_STREAM_ONLINE = True       # Test whether stream responds before adding
INCLUDE_UPCOMING_MATCHES = True  # Include upcoming whitelisted matches
UPCOMING_DAYS_AHEAD = 1          # Window for upcoming matches: 1 = Hari ini & Besok (misal tgl 16 & 17)
USE_COMPETITION_LOGO = True      # Gunakan Logo Kompetisi/Liga (bukan logo klub) untuk tvg-logo
# Custom manual channels (digabung otomatis ke xoilac.m3u tanpa terhapus saat auto-update)
CUSTOM_CHANNELS_FILE = "custom_channels.m3u"
CUSTOM_CHANNELS_POSITION = "top"  # Pilihan: "top" (di atas jadwal bola) atau "bottom" (di bawah)

# Group title / Kategori untuk semua pertandingan Xoilac di IPTV player
# Jika USE_SMART_CATEGORY_GROUPS = True, playlist dibagi rapi per grup olahraga:
# "TIMNAS INDONESIA", "SEPAK BOLA LIVE", "BADMINTON LIVE", "BASKET & VOLI LIVE", dll.
USE_SMART_CATEGORY_GROUPS = True
XOILAC_GROUP_TITLE = "LIVE EVENT"

SPLIT_SERVERS_INTO_ITEMS = False # If True, creates separate items for Server 1, Server 2
UPDATE_INTERVAL_SECONDS = 300   # 5 minutes for daemon / watch mode
LOCAL_SERVER_PORT = 8080         # Port for built-in HTTP server

# ==============================================================================
# WHITELIST COMPETITIONS CONFIGURATION
# ==============================================================================
# Categories strictly aligned with user requirements:
# 1. Top European Leagues & Domestic Cups (EPL, La Liga, Serie A, Bundesliga, Ligue 1, Eredivisie, Portugal, FA Cup, Carabao, Copa del Rey, Coppa Italia, DFB-Pokal, Coupe de France)
# 2. Kompetisi Eropa (UEFA Champions League, Europa League, Conference League, Super Cup, Nations League)
# 3. Liga Indonesia & ASEAN (Liga 1, Liga 2, Piala Presiden, Piala Indonesia, Piala AFF, ASEAN Club Championship, SEA Games)
# 4. MLS & Liga Top Dunia (Major League Soccer, Saudi Pro League, Copa Libertadores)
# 5. Kompetisi Asia (AFC Champions League Elite, ACL Two, ACGL, AFC Asian Cup, Kualifikasi Piala Asia, AFC U23/U20/U17)
# 6. Timnas Indonesia (Senior putra, U-23, U-20, U-17, putri, futsal)
# 7. Turnamen Bergengsi (FIFA World Cup, Kualifikasi Piala Dunia, Piala Dunia U-17/U-20, EURO, Copa América, AFCON, Gold Cup, Club World Cup, Olimpiade)
# ==============================================================================

_NON_EPL_PREMIER_EXCLUDE = (
    r"(?i)(bahrain|mizoram|israel|kuwait|egypt|ai\s*cập|russia|nga|"
    r"leban|li[\s-]*băng|libya|jamaica|iraq|syria|armenia|belarus|"
    r"kazakh|ukrain|malta|maltese|bosnia|kenya|ghana|uganda|tanzania|"
    r"ethiopia|rwanda|nigeria|bangladesh|thailand|thái|hong\s*kong|"
    r"singapor|india|cambod|vietnam|scott|wales|welsh|northern\s*ireland|"
    r"canad|crimea|azerbaijan|barbados|bermuda|belize|botswana|"
    r"burundi|eswatini|fiji|gambia|lesotho|liberia|malawi|namibia|"
    r"oman|qatar|yemen|jordan|palestin|south\s*africa|sudan|"
    r"international\s*cup|premier\s*league\s*cup|premier\s*league\s*2|"
    r"pl2|reserve|youth|u\d+|women|nữ|futsal|masters|esports|dota|gaming)"
)

COMPETITION_WHITELIST = [
    # ---------------- 1. Top European Leagues & Cups ----------------
    {
        "category": "Top European Leagues",
        "competition": "Premier League",
        "pattern": r"(?i)\b(english\s*premier\s*league|ngoại\s*hạng\s*anh|epl\b|premier\s*league)\b",
        "exclude": _NON_EPL_PREMIER_EXCLUDE
    },
    {
        "category": "Top European Leagues",
        "competition": "FA Cup",
        "pattern": r"(?i)\b(emirates\s*fa\s*cup|english\s*fa\s*cup|cúp\s*fa\s*anh|\bfa\s*cup\b)\b",
        "exclude": r"(?i)(thai|thái|korea|hàn|china|trung|hong\s*kong|singapore|malaysia|women|nữ|youth|u\d+|futsal)"
    },
    {
        "category": "Top European Leagues",
        "competition": "Carabao Cup",
        "pattern": r"(?i)\b(carabao\s*cup|efl\s*cup|english\s*league\s*cup|cúp\s*liên\s*đoàn\s*anh)\b",
        "exclude": r"(?i)(women|nữ|u\d+)"
    },
    {
        "category": "Top European Leagues",
        "competition": "La Liga",
        "pattern": r"(?i)\b(la\s*liga|laliga|vđqg\s*tây\s*ban\s*nha|primera\s*divisi[oó]n)\b",
        "exclude": r"(?i)(la\s*liga\s*2|segunda|women|nữ|u\d+|futsal|argentina|chile|paraguay|uruguay|costa\s*rica)"
    },
    {
        "category": "Top European Leagues",
        "competition": "Copa del Rey",
        "pattern": r"(?i)\b(copa\s*del\s*rey|cúp\s*nhà\s*vua\s*tây\s*ban\s*nha)\b",
        "exclude": r"(?i)(women|nữ|futsal|basketball)"
    },
    {
        "category": "Top European Leagues",
        "competition": "Serie A Italia",
        "pattern": r"(?i)\b(serie\s*a|vđqg\s*ý|vđqg\s*italia|italian\s*serie\s*a)\b",
        "exclude": r"(?i)(serie\s*a2|serie\s*b|serie\s*c|women|nữ|u\d+|brazil|ecuador|futsal)"
    },
    {
        "category": "Top European Leagues",
        "competition": "Coppa Italia",
        "pattern": r"(?i)\b(coppa\s*italia|cúp\s*quốc\s*gia\s*ý)\b",
        "exclude": r"(?i)(serie\s*c|women|nữ|primavera|u\d+)"
    },
    {
        "category": "Top European Leagues",
        "competition": "Bundesliga",
        "pattern": r"(?i)\b(bundesliga|vđqg\s*đức|german\s*bundesliga)\b",
        "exclude": r"(?i)(bundesliga\s*2|2\.\s*bundesliga|3\.\s*liga|frauen|women|nữ|u\d+|austria|áo|futsal)"
    },
    {
        "category": "Top European Leagues",
        "competition": "DFB-Pokal",
        "pattern": r"(?i)\b(dfb[\s-]*pokal|cúp\s*quốc\s*gia\s*đức)\b",
        "exclude": r"(?i)(frauen|women|nữ|u\d+)"
    },
    {
        "category": "Top European Leagues",
        "competition": "Ligue 1",
        "pattern": r"(?i)\b(ligue\s*1|vđqg\s*pháp|french\s*ligue\s*1)\b",
        "exclude": r"(?i)(ligue\s*2|women|nữ|u\d+|futsal|algeria|morocco|tunisia|senegal|guinea|ivory)"
    },
    {
        "category": "Top European Leagues",
        "competition": "Coupe de France",
        "pattern": r"(?i)\b(coupe\s*de\s*france|cúp\s*quốc\s*gia\s*pháp)\b",
        "exclude": r"(?i)(women|nữ|u\d+)"
    },
    {
        "category": "Top European Leagues",
        "competition": "Eredivisie",
        "pattern": r"(?i)\b(eredivisie|vđqg\s*hà\s*lan|dutch\s*eredivisie)\b",
        "exclude": r"(?i)(eerste|women|nữ|u\d+|futsal)"
    },
    {
        "category": "Top European Leagues",
        "competition": "Primeira Liga Portugal",
        "pattern": r"(?i)\b(primeira\s*liga|liga\s*portugal|vđqg\s*bồ\s*đào\s*nha)\b",
        "exclude": r"(?i)(liga\s*2|segunda|women|nữ|u\d+|futsal)"
    },

    # ---------------- 2. Kompetisi Eropa ----------------
    {
        "category": "Kompetisi Eropa",
        "competition": "UEFA Champions League",
        "pattern": r"(?i)\b(uefa\s*champions\s*league|champions\s*league|cúp\s*c1\b|ucl\b)\b",
        "exclude": r"(?i)(caf|afc|ofc|concacaf|women|nữ|youth|u\d+|futsal)"
    },
    {
        "category": "Kompetisi Eropa",
        "competition": "UEFA Europa League",
        "pattern": r"(?i)\b(uefa\s*europa\s*league|europa\s*league|cúp\s*c2\b|uel\b)\b",
        "exclude": r"(?i)(caf|afc|women|nữ|youth|u\d+|futsal)"
    },
    {
        "category": "Kompetisi Eropa",
        "competition": "UEFA Conference League",
        "pattern": r"(?i)\b(uefa\s*conference\s*league|conference\s*league|cúp\s*c3\b|uecl\b)\b",
        "exclude": r"(?i)(caf|afc|women|nữ|youth|u\d+|futsal)"
    },
    {
        "category": "Kompetisi Eropa",
        "competition": "UEFA Super Cup",
        "pattern": r"(?i)\b(uefa\s*super\s*cup|siêu\s*cúp\s*châu\s*âu)\b",
        "exclude": None
    },
    {
        "category": "Kompetisi Eropa",
        "competition": "UEFA Nations League",
        "pattern": r"(?i)\b(uefa\s*nations\s*league|nations\s*league)\b",
        "exclude": r"(?i)(concacaf|women|nữ|u\d+)"
    },

    # ---------------- 3. Liga Indonesia & ASEAN ----------------
    {
        "category": "Liga Indonesia",
        "competition": "Liga 1 Indonesia",
        "pattern": r"(?i)\b(bri\s*liga\s*1|super\s*league\s*indonesia|vđqg\s*indonesia|liga\s*1\s*indonesia|\bliga\s*1\b)\b",
        "exclude": r"(?i)(thái|thai|pháp|nga|ba\s*lan|peru|hàn|korea|la\s*liga|romania|saudi)"
    },
    {
        "category": "Liga Indonesia",
        "competition": "Liga 2 Indonesia",
        "pattern": r"(?i)\b(pegadaian\s*liga\s*2|hạng\s*2\s*indonesia|liga\s*2\s*indonesia|\bliga\s*2\b)\b",
        "exclude": r"(?i)(la\s*liga|spanyol|spain|bồ\s*đào\s*nha|israel|nhật|japan|thai|thái)"
    },
    {
        "category": "Liga Indonesia",
        "competition": "Piala Presiden",
        "pattern": r"(?i)\b(piala\s*presiden|presiden\s*cup)\b",
        "exclude": None
    },
    {
        "category": "Liga Indonesia",
        "competition": "Piala Indonesia",
        "pattern": r"(?i)\b(piala\s*indonesia|indonesia\s*cup)\b",
        "exclude": None
    },
    {
        "category": "Kompetisi Asia",
        "competition": "Piala AFF (ASEAN Championship)",
        "pattern": r"(?i)\b(asean\s*championship|aff\s*cup|aff\s*championship|mitsubishi\s*electric\s*cup|piala\s*aff|đông\s*nam\s*á)\b",
        "exclude": r"(?i)(futsal|club|clb)"
    },
    {
        "category": "Kompetisi Asia",
        "competition": "ASEAN Club Championship (Shopee Cup)",
        "pattern": r"(?i)\b(asean\s*club\s*championship|shopee\s*cup|cúp\s*c1\s*đông\s*nam\s*á)\b",
        "exclude": None
    },
    {
        "category": "Kompetisi Asia",
        "competition": "SEA Games Sepak Bola",
        "pattern": r"(?i)\b(sea\s*games)\b",
        "exclude": None
    },

    # ---------------- 4. MLS & Liga Top Dunia ----------------
    {
        "category": "MLS & Liga Dunia",
        "competition": "Major League Soccer",
        "pattern": r"(?i)\b(mls\s*cup\s*playoffs|mls\s*cup|leagues\s*cup|major\s*league\s*soccer|nhà\s*nghề\s*mỹ|\bmls\b)\b",
        "exclude": r"(?i)(next\s*pro|u\d+)"
    },
    {
        "category": "MLS & Liga Dunia",
        "competition": "Saudi Pro League",
        "pattern": r"(?i)\b(saudi\s*pro\s*league|saudi\s*arabia\s*pro\s*league|liga\s*profesional\s*saudi|vđqg\s*ả\s*rập\s*xê\s*út|roshn\s*saudi\s*league)\b",
        "exclude": r"(?i)(division\s*1|u\d+|women|nữ)"
    },
    {
        "category": "MLS & Liga Dunia",
        "competition": "Copa Libertadores",
        "pattern": r"(?i)\b(copa\s*libertadores|conmebol\s*libertadores)\b",
        "exclude": r"(?i)(women|nữ|u\d+|futsal)"
    },

    # ---------------- 5. Kompetisi Asia ----------------
    {
        "category": "Kompetisi Asia",
        "competition": "AFC Champions League Elite",
        "pattern": r"(?i)\b(afc\s*champions\s*league\s*elite|acl\s*elite|cúp\s*c1\s*châu\s*á\s*elite)\b",
        "exclude": None
    },
    {
        "category": "Kompetisi Asia",
        "competition": "AFC Champions League Two",
        "pattern": r"(?i)\b(afc\s*champions\s*league\s*two|acl\s*two|cúp\s*c2\s*châu\s*á)\b",
        "exclude": None
    },
    {
        "category": "Kompetisi Asia",
        "competition": "AFC Challenge League",
        "pattern": r"(?i)\b(afc\s*challenge\s*league|acgl)\b",
        "exclude": None
    },
    {
        "category": "Kompetisi Asia",
        "competition": "AFC Asian Cup",
        "pattern": r"(?i)\b(afc\s*asian\s*cup|asian\s*cup|cúp\s*châu\s*á|piala\s*asia)\b",
        "exclude": r"(?i)(kualifikasi|qualification|vòng\s*loại|u23|u20|u17)"
    },
    {
        "category": "Kompetisi Asia",
        "competition": "Kualifikasi Piala Asia",
        "pattern": r"(?i)\b(kualifikasi\s*piala\s*asia|asian\s*cup\s*qualif|vòng\s*loại\s*asian\s*cup)\b",
        "exclude": None
    },
    {
        "category": "Kompetisi Asia",
        "competition": "AFC U23 Asian Cup",
        "pattern": r"(?i)\b(afc\s*u23|afc\s*u-23|u23\s*asian\s*cup)\b",
        "exclude": None
    },
    {
        "category": "Kompetisi Asia",
        "competition": "Kompetisi Resmi AFC",
        "pattern": r"(?i)\b(afc\s*champions\s*league|cúp\s*c1\s*châu\s*á|afc\s*cup|afc\s*u20|afc\s*u17)\b",
        "exclude": None
    },

    # ---------------- 6. Turnamen Bergengsi ----------------
    {
        "category": "Turnamen Bergengsi",
        "competition": "Piala Dunia U-17",
        "pattern": r"(?i)\b(fifa\s*u-?17\s*world\s*cup|u-?17\s*world\s*cup|world\s*cup\s*u-?17|piala\s*dunia\s*u-?17|piala\s*dunia\s*u17|u-?17\s*thế\s*giới|u17\s*world\s*cup)\b",
        "exclude": r"(?i)(women|nữ|futsal|club)"
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "Kualifikasi Piala Dunia U-17",
        "pattern": r"(?i)\b(kualifikasi\s*piala\s*dunia\s*u-?17|vòng\s*loại\s*(?:u-?17\s*world\s*cup|u-?17\s*thế\s*giới)|u-?17\s*world\s*cup\s*qualif)\b",
        "exclude": r"(?i)(women|nữ|futsal)"
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "Piala Dunia U-20",
        "pattern": r"(?i)\b(fifa\s*u-?20\s*world\s*cup|u-?20\s*world\s*cup|world\s*cup\s*u-?20|piala\s*dunia\s*u-?20|piala\s*dunia\s*u20|u-?20\s*thế\s*giới|u20\s*world\s*cup)\b",
        "exclude": r"(?i)(women|nữ|futsal|club)"
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "FIFA World Cup",
        "pattern": r"(?i)\b(fifa\s*world\s*cup|world\s*cup|piala\s*dunia)\b",
        "exclude": r"(?i)(kualifikasi|qualification|vòng\s*loại|u20|u17|club)"
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "Kualifikasi Piala Dunia",
        "pattern": r"(?i)\b(kualifikasi\s*piala\s*dunia|world\s*cup\s*qualif|vòng\s*loại\s*world\s*cup|wc\s*qualif)\b",
        "exclude": None
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "EURO",
        "pattern": r"(?i)\b(uefa\s*euro|euro\s*20\d\d|\beuro\b|european\s*championship)\b",
        "exclude": r"(?i)(u\d+|women|nữ)"
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "Copa América",
        "pattern": r"(?i)\b(copa\s*am[eé]rica)\b",
        "exclude": None
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "Africa Cup of Nations",
        "pattern": r"(?i)\b(africa\s*cup\s*of\s*nations|afcon|\bcan\b)\b",
        "exclude": r"(?i)(u\d+|women|nữ)"
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "CONCACAF Gold Cup",
        "pattern": r"(?i)\b(concacaf\s*gold\s*cup|gold\s*cup)\b",
        "exclude": None
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "FIFA Club World Cup",
        "pattern": r"(?i)\b(fifa\s*club\s*world\s*cup|club\s*world\s*cup|fifa\s*cwc)\b",
        "exclude": None
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "FIFA Intercontinental Cup",
        "pattern": r"(?i)\b(fifa\s*intercontinental\s*cup|intercontinental\s*cup)\b",
        "exclude": None
    },
    {
        "category": "Turnamen Bergengsi",
        "competition": "Olimpiade Sepak Bola",
        "pattern": r"(?i)\b(olimpiade\s*sepak\s*bola|olympic\s*games\s*football|olympic\s*football|\bolympic\b)\b",
        "exclude": None
    }
]

# ==============================================================================
# BASKETBALL & BADMINTON WHITELIST (SPORT: BASKETBALL & BADMINTON)
# ==============================================================================
BASKETBALL_WHITELIST = [
    {
        "category": "Bola Basket",
        "competition": "NBA",
        "pattern": r"(?i)\b(nba|national\s*basketball\s*association|nba\s*cup|nba\s*playoffs)\b",
        "exclude": r"(?i)(g\s*league|2k|esports)"
    },
    {
        "category": "Bola Basket",
        "competition": "IBL Indonesia",
        "pattern": r"(?i)\b(ibl\s*indonesia|indonesian\s*basketball\s*league|\bibl\b)\b",
        "exclude": None
    },
    {
        "category": "Bola Basket",
        "competition": "EuroLeague",
        "pattern": r"(?i)\b(euroleague|euro\s*league|turkish\s*airlines\s*euroleague)\b",
        "exclude": r"(?i)(women|nữ|u\d+)"
    },
    {
        "category": "Bola Basket",
        "competition": "EuroCup & FIBA",
        "pattern": r"(?i)\b(eurocup|fiba\s*world\s*cup|fiba\s*asia|fiba\s*europe|fiba\s*champions|fiba|olympic)\b",
        "exclude": r"(?i)(u\d+)"
    },
    {
        "category": "Bola Basket",
        "competition": "ASEAN & Asia Basket",
        "pattern": r"(?i)\b(asean\s*basketball|abl\b|easl|east\s*asia\s*super\s*league|kbl|korean\s*basketball\s*league|cba\b|b\.?\s*league|pba\b|ncaa\b|national\s*collegiate\s*athletic|nbl\b|liga\s*acb|lega\s*a)\b",
        "exclude": r"(?i)(women|nữ|u\d+)"
    },
]
