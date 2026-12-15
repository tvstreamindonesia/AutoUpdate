"""
Scraper Module for Xoilac/Vebo Football Matches and Streams.
Fetches match schedules, applies competition whitelist filtering,
and resolves HLS (.m3u8) / FLV live stream manifests.
"""

import re
import json
import datetime
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Optional, Tuple
import requests
from bs4 import BeautifulSoup
import pytz

from config import (
    DATA_SOURCES,
    DEFAULT_HEADERS,
    COMPETITION_WHITELIST,
    BASKETBALL_WHITELIST,
    DEFAULT_STANDBY_STREAM,
    CHECK_STREAM_ONLINE,
    STREAM_CHECK_TIMEOUT,
    TIMEZONE_NAME,
    TIMEZONE_OFFSET_HOURS,
    UPCOMING_DAYS_AHEAD,
    RESOLVE_MAX_WORKERS
)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

# ==============================================================================
# VIETNAMESE & INTERNATIONAL TO INDONESIAN TRANSLATION DICTIONARY
# ==============================================================================
VIETNAMESE_TO_INDONESIAN_MAP = {
    # Countries & National Teams
    "tây ban nha": "Spanyol",
    "bồ đào nha": "Portugal",
    "bờ biển ngà": "Pantai Gading",
    "ma rốc": "Maroko",
    "maroc": "Maroko",
    "morocco": "Maroko",
    "trung quốc": "China",
    "trung hoa": "China",
    "đài loan": "Taiwan",
    "đài bắc trung hoa": "Taiwan",
    "chinese taipei": "Taiwan",
    "hồng kông": "Hong Kong",
    "hong kong": "Hong Kong",
    "ma cao": "Makau",
    "macau": "Makau",
    "triều tiên": "Korea Utara",
    "bắc triều tiên": "Korea Utara",
    "north korea": "Korea Utara",
    "hàn quốc": "Korea Selatan",
    "nam triều tiên": "Korea Selatan",
    "south korea": "Korea Selatan",
    "nhật bản": "Jepang",
    "japan": "Jepang",
    "thái lan": "Thailand",
    "việt nam": "Vietnam",
    "viet nam": "Vietnam",
    "mã lai": "Malaysia",
    "sing-ga-po": "Singapura",
    "singapore": "Singapura",
    "phi-líp-pin": "Filipina",
    "philippines": "Filipina",
    "miến điện": "Myanmar",
    "campuchia": "Kamboja",
    "cambodia": "Kamboja",
    "lào": "Laos",
    "laos": "Laos",
    "đông timor": "Timor Leste",
    "timor-leste": "Timor Leste",
    "ấn độ": "India",
    "india": "India",
    "ả rập xê út": "Arab Saudi",
    "saudi arabia": "Arab Saudi",
    "các tiểu vương quốc ả rập thống nhất": "Uni Emirat Arab",
    "uae": "Uni Emirat Arab",
    "thổ nhĩ kỳ": "Turki",
    "turkey": "Turki",
    "ai cập": "Mesir",
    "egypt": "Mesir",
    "nam phi": "Afrika Selatan",
    "south africa": "Afrika Selatan",
    "cộng hòa séc": "Republik Ceko",
    "séc": "Ceko",
    "czechia": "Ceko",
    "czech republic": "Ceko",
    "bắc ireland": "Irlandia Utara",
    "northern ireland": "Irlandia Utara",
    "cộng hòa ireland": "Republik Irlandia",
    "ireland": "Irlandia",
    "xứ wales": "Wales",
    "scotland": "Skotlandia",
    "bỉ": "Belgia",
    "belgium": "Belgia",
    "đức": "Jerman",
    "germany": "Jerman",
    "hà lan": "Belanda",
    "netherlands": "Belanda",
    "holland": "Belanda",
    "pháp": "Prancis",
    "france": "Prancis",
    "anh": "Inggris",
    "england": "Inggris",
    "nga": "Rusia",
    "russia": "Rusia",
    "ukraina": "Ukraina",
    "ukraine": "Ukraina",
    "ba lan": "Polandia",
    "poland": "Polandia",
    "thụy sĩ": "Swiss",
    "switzerland": "Swiss",
    "thụy điển": "Swedia",
    "sweden": "Swedia",
    "na uy": "Norwegia",
    "norway": "Norwegia",
    "đan mạch": "Denmark",
    "denmark": "Denmark",
    "phần lan": "Finlandia",
    "finland": "Finlandia",
    "áo": "Austria",
    "austria": "Austria",
    "hung-ga-ri": "Hungaria",
    "hungary": "Hungaria",
    "hy lạp": "Yunani",
    "greece": "Yunani",
    "croatia": "Kroasia",
    "new zealand": "Selandia Baru",
    "úc": "Australia",
    "australia": "Australia",
    "fiji": "Fiji",
    "jamaica": "Jamaika",
    "cuba": "Kuba",
    "hoa kỳ": "Amerika Serikat",
    "mỹ": "Amerika Serikat",
    "usa": "Amerika Serikat",
    "brazin": "Brasil",
    "brazil": "Brasil",
    "italy": "Italia",
    "ý": "Italia",
    "algeria": "Aljazair",
    "algérie": "Aljazair",
    "morocco": "Maroko",
    "ivory coast": "Pantai Gading",
    "côte d'ivoire": "Pantai Gading",
    "colombia": "Kolombia",
    "new mexico": "New Mexico",
    "mexico": "Meksiko",
    "costa rica": "Kosta Rika",
    "chile": "Chili",
    "ecuador": "Ekuador",
    "cameroon": "Kamerun",
    "kyrgyzstan": "Kirgistan",
    "jordan": "Yordania",
    "syria": "Suriah",
    "iraq": "Irak",
    "yemen": "Yaman",
    "palestine": "Palestina",
    "bắc mariana": "Kepulauan Mariana Utara",
    "li-băng": "Lebanon",
    "lebanon": "Lebanon",
    "li băng": "Lebanon",
    "libya": "Libya",
    "bahrain": "Bahrain",
    "oman": "Oman",
    "qatar": "Qatar",
    "iran": "Iran",
    "uzbekistan": "Uzbekistan",
    "tajikistan": "Tajikistan",
    "senegal": "Senegal",
    "nigeria": "Nigeria",
    "argentina": "Argentina",
    "uruguay": "Uruguay",
    "paraguay": "Paraguay",
    "peru": "Peru",
    "venezuela": "Venezuela",
    "bolivia": "Bolivia",
    "honduras": "Honduras",
    "panama": "Panama",
    "canadian": "Kanada",
    "canada": "Kanada",
    "tunis": "Tunisia",
    "tunisia": "Tunisia",
    "mali": "Mali",
    "ghana": "Ghana",
    "angola": "Angola",
    "zambia": "Zambia",
    # Tournament / Match words
    "vòng loại": "Kualifikasi",
    "giao hữu quốc tế": "Laga Persahabatan",
    "giao hữu": "Persahabatan",
    "thế giới": "Piala Dunia",
    "châu á": "Asia",
    "châu âu": "Eropa",
    "chung kết": "Final",
    "bán kết": "Semifinal",
    "tứ kết": "Perempat Final",
    "cúp fa anh": "FA Cup",
    "cúp liên đoàn anh": "Carabao Cup",
    "cúp nhà vua tây ban nha": "Copa del Rey",
    "cúp quốc gia ý": "Coppa Italia",
    "cúp quốc gia đức": "DFB-Pokal",
    "cúp quốc gia pháp": "Coupe de France",
    "siêu cúp": "Piala Super"
}

_SORTED_TRANSLATION_KEYS = sorted(VIETNAMESE_TO_INDONESIAN_MAP.keys(), key=lambda k: len(k), reverse=True)


def translate_to_indonesian(text: str) -> str:
    """
    Translates Vietnamese/International team names, country names,
    and competition phrases to clean Bahasa Indonesia.
    """
    if not text:
        return text
    res = text
    for k in _SORTED_TRANSLATION_KEYS:
        val = VIETNAMESE_TO_INDONESIAN_MAP[k]
        pattern = r'(?i)(?<![\w\u00C0-\u024F\u1EA0-\u1EF9])' + re.escape(k) + r'(?![\w\u00C0-\u024F\u1EA0-\u1EF9])'
        res = re.sub(pattern, val, res)
    return res


class MatchScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        try:
            self.tz = pytz.timezone(TIMEZONE_NAME)
        except Exception:
            self.tz = datetime.timezone(datetime.timedelta(hours=TIMEZONE_OFFSET_HOURS))

    def filter_competition(self, league_name: str, home_team: str, away_team: str, sport: str = "football") -> Tuple[Optional[str], Optional[str]]:
        """
        Filters matches against the user-defined whitelist for football, badminton, and basketball.
        Returns:
            (category, competition_display_name) or (None, None) if not whitelisted.
        """
        league_clean = (league_name or "").strip()
        h_clean = (home_team or "").strip()
        a_clean = (away_team or "").strip()
        h_low = h_clean.lower()
        a_low = a_clean.lower()
        sport_low = (sport or "football").lower()

        if sport_low not in ("football", "badminton", "basketball"):
            return None, None

        # Badminton: accept all BWF / tournament / court matches
        if sport_low == "badminton":
            comp = translate_to_indonesian(league_clean) if league_clean else "Badminton BWF"
            return "Badminton", comp

        # Priority Check: Timnas Indonesia (Sepak Bola & Basket)
        is_indonesia = (
            "indonesia" in h_low or "indonesia" in a_low or
            re.search(r"\b(idn|ina)\b", h_low) or re.search(r"\b(idn|ina)\b", a_low)
        )
        if is_indonesia:
            team_str = h_clean if ("indonesia" in h_low or re.search(r"\b(idn|ina)\b", h_low)) else a_clean
            team_low = team_str.lower()
            league_low = (league_clean or "").lower()
            is_wc = any(w in league_low for w in ["world cup", "piala dunia", "thế giới"])

            if sport_low == "basketball":
                return "Timnas Indonesia", "Timnas Basket Indonesia"

            if "u-17" in team_low or "u17" in team_low or "u-17" in league_low or "u17" in league_low:
                if is_wc:
                    comp = "Timnas Indonesia U-17 (Piala Dunia U-17)"
                else:
                    comp = "Timnas Indonesia U-17"
            elif "u-20" in team_low or "u20" in team_low or "u-20" in league_low or "u20" in league_low:
                if is_wc:
                    comp = "Timnas Indonesia U-20 (Piala Dunia U-20)"
                else:
                    comp = "Timnas Indonesia U-20"
            elif "u-23" in team_low or "u23" in team_low or "u-23" in league_low or "u23" in league_low:
                comp = "Timnas Indonesia U-23"
            elif any(k in team_low for k in ["putri", "women", "nữ"]):
                comp = "Timnas Putri Indonesia"
            else:
                if is_wc:
                    comp = "Timnas Indonesia (Piala Dunia)"
                else:
                    comp = "Timnas Indonesia Senior"
            return "Timnas Indonesia", comp

        # Basketball Whitelist
        if sport_low == "basketball":
            for rule in BASKETBALL_WHITELIST:
                if re.search(rule["pattern"], league_clean):
                    if rule.get("exclude") and re.search(rule["exclude"], league_clean):
                        continue
                    return rule["category"], rule["competition"]
            return None, None

        # Check against Football Whitelist Competitions
        combined_teams = f"{h_clean} {a_clean}"
        is_youth_or_reserve_team = bool(
            re.search(r"(?i)\b(u-?1[5-9]|u-?2[0-3]|ii|b\s*team|reserves?)\b", combined_teams)
            or re.search(r"(?i)\s(ii|u\d+)$", h_clean)
            or re.search(r"(?i)\s(ii|u\d+)$", a_clean)
        )

        for rule in COMPETITION_WHITELIST:
            if re.search(rule["pattern"], league_clean):
                if rule.get("exclude") and re.search(rule["exclude"], league_clean):
                    continue
                # Prevent club U21/U23/Reserve matches from leaking into senior leagues
                comp_lower = rule["competition"].lower()
                is_age_comp = any(tag in comp_lower for tag in ["u-17", "u-20", "u23", "u17", "u20", "olimpiade"])
                if is_youth_or_reserve_team and not is_age_comp:
                    continue
                return rule["category"], rule["competition"]

        return None, None

    def resolve_active_domain(self, source: Dict) -> Optional[str]:
        """
        Dynamically discovers the current active domain by testing seed_url and following redirects.
        Falls back to fallback_url or base_url if needed.
        """
        candidates = [source.get("seed_url"), source.get("fallback_url"), source.get("base_url")]
        candidates = [c for c in candidates if c]

        for url in candidates:
            try:
                r = self.session.get(url, timeout=6, allow_redirects=True)
                if r.status_code == 200:
                    from urllib.parse import urlparse
                    parsed = urlparse(r.url)
                    host_lower = (parsed.netloc + parsed.path).lower()
                    if any(blk in host_lower for blk in ["blocked", "internetpositif", "trustpositif", "starlink.com"]):
                        logger.debug(f"Candidate {url} ISP-blocked ({r.url}), skipping...")
                        continue
                    active_base = f"{parsed.scheme}://{parsed.netloc}"
                    logger.info(f"[{source.get('name')}] Terhubung ke domain aktif: {active_base}")
                    return active_base
            except Exception as e:
                logger.debug(f"Candidate {url} unreachable: {e}")

        logger.warning(f"Semua domain untuk '{source.get('name')}' gagal diakses.")
        return None

    def fetch_all_matches(self) -> List[Dict]:
        """
        Scrapes football, badminton, and basketball match cards across data source endpoints.
        Automatically adapts if Xoilac rotates its domain name.
        """
        raw_items = []
        seen_fids = set()

        for source in DATA_SOURCES:
            base_url = self.resolve_active_domain(source)
            if not base_url:
                continue

            source_headers = dict(self.session.headers)
            source_headers["Referer"] = base_url + "/"
            ajax_headers = dict(source_headers)
            ajax_headers["X-Requested-With"] = "XMLHttpRequest"

            # 1. Fetch Homepage (Football, Badminton, Basketball)
            try:
                r = self.session.get(base_url + source.get("home_path", "/"), headers=source_headers, timeout=10)
                r.encoding = "utf-8"
                if r.status_code == 200:
                    soup = BeautifulSoup(r.text, "html.parser")
                    items = soup.select(
                        ".main-grid-match[data-sport='football'], "
                        ".main-grid-match[data-sport='badminton'], "
                        ".main-grid-match[data-sport='basketball'], "
                        ".main-grid-match.match-football-item"
                    )
                    for it in items:
                        fid = it.get("data-fid") or it.get("id")
                        sp = (it.get("data-sport") or "football").lower()
                        if sp not in ("football", "badminton", "basketball"):
                            continue
                        if fid and fid not in seen_fids:
                            seen_fids.add(fid)
                            raw_items.append((it, base_url, sp))
            except Exception as e:
                logger.warning(f"Error fetching home from {base_url}: {e}")

            # 2. Fetch Hot & Load-More for each of the 3 target sports
            sport_pages = {
                "football": source.get("max_pages", 4),
                "basketball": 3,
                "badminton": 2,
            }

            for sp, pages_count in sport_pages.items():
                # Hot filter
                try:
                    hot_url = f"{base_url}/sport/{sp}/filter/hot"
                    r = self.session.get(hot_url, headers=ajax_headers, timeout=8)
                    if r.status_code == 200:
                        r.encoding = "utf-8"
                        data = r.json()
                        for h in data.get("data", {}).get("htmls", []):
                            soup = BeautifulSoup(h, "html.parser")
                            it = soup.select_one(".main-grid-match")
                            if it:
                                fid = it.get("data-fid") or it.get("id")
                                if fid and fid not in seen_fids:
                                    seen_fids.add(fid)
                                    raw_items.append((it, base_url, sp))
                except Exception as e:
                    logger.debug(f"Hot filter skipped for {sp} on {base_url}: {e}")

                # Load-more pages
                for p in range(1, pages_count + 1):
                    try:
                        lm_url = f"{base_url}/sport/{sp}/load-more/home/page/{p}/per/50"
                        r = self.session.get(lm_url, headers=ajax_headers, timeout=8)
                        if r.status_code != 200:
                            break
                        r.encoding = "utf-8"
                        res = r.json()
                        html = res.get("data", {}).get("html", "")
                        if not html:
                            break
                        soup = BeautifulSoup(f"<div>{html}</div>", "html.parser")
                        for it in soup.select(".main-grid-match"):
                            fid = it.get("data-fid") or it.get("id")
                            if fid and fid not in seen_fids:
                                seen_fids.add(fid)
                                raw_items.append((it, base_url, sp))
                    except Exception as e:
                        logger.debug(f"Load-more skipped for {sp} p={p} on {base_url}: {e}")
                        break

            if raw_items:
                break  # Stop if primary source yielded matches

        # Parse collected items
        parsed_matches = []
        for item, base_url, sp_hint in raw_items:
            parsed = self._parse_match_element(item, base_url, sport_hint=sp_hint)
            if parsed:
                parsed_matches.append(parsed)

        return parsed_matches

    def _parse_match_element(self, item, base_url: str, sport_hint: str = "football") -> Optional[Dict]:
        """
        Parses a single HTML match card element into structured data.
        """
        try:
            fid = item.get("data-fid") or item.get("id") or ""
            classes = item.get("class", [])
            sport = (item.get("data-sport") or sport_hint or "football").lower()
            if sport not in ("football", "badminton", "basketball"):
                return None

            # Teams
            home_el = item.select_one(".gmd-home_team p")
            away_el = item.select_one(".gmd-away_team p")
            home_name = home_el.get_text(strip=True) if home_el else ""
            away_name = away_el.get_text(strip=True) if away_el else ""

            if not home_name or not away_name:
                # Try fallback content_match
                cm = item.select_one(".gmd-content_match")
                if cm:
                    parts = cm.get_text(strip=True).split("VS")
                    if len(parts) == 2:
                        home_name = parts[0].strip()
                        away_name = parts[1].strip()

            if not home_name or not away_name:
                return None

            # Team Logos
            home_img = item.select_one(".gmd-home_team img, .team-logo-group-home-logo img")
            away_img = item.select_one(".gmd-away_team img, .team-logo-group-away-logo img")
            home_logo = (home_img.get("src") or home_img.get("data-src") or "") if home_img else ""
            away_logo = (away_img.get("src") or away_img.get("data-src") or "") if away_img else ""

            # League Name & Logo
            league_el = item.select_one(".gmd-match-league span, .grid-match__league")
            league_name = league_el.get_text(strip=True) if league_el else item.get("data-league", "")
            league_img = item.select_one(".gmd-comp_logo, .gmd-match-league img")
            league_logo = (league_img.get("src") or league_img.get("data-src") or "") if league_img else ""

            # Kickoff Time
            runtime_str = item.get("data-runtime")
            kickoff_ts = int(runtime_str) if runtime_str and runtime_str.isdigit() else 0
            kickoff_display = ""
            if kickoff_ts > 0:
                dt = datetime.datetime.fromtimestamp(kickoff_ts, self.tz)
                kickoff_display = dt.strftime("%d/%m %H:%M WIB")
            else:
                date_el = item.select_one(".gmd-match-date, .grid-match__date")
                kickoff_display = date_el.get_text(strip=True) if date_el else ""

            # Match Status and Finished/End Check
            data_status = str(item.get("data-status", "")).strip()
            score_box = item.select_one(".gmd-score-box, .grid-match__vs")
            score = score_box.get_text(strip=True) if score_box else "VS"
            elapsed_el = item.select_one(".gmd-elapsed-time, .gmd-e_minutes, .grid-match__status")
            elapsed_txt = elapsed_el.get_text(strip=True) if elapsed_el else ""
            status_text = f"{score} {elapsed_txt}".lower()

            # 1. Finished / Ended Match Check -> Automatically dropped/deleted from playlist!
            # STATUS_END = 8, STATUS_CUT_IN_HALF = 11, STATUS_CANCEL = 12
            if data_status in ["8", "11", "12"] or any(
                k in status_text for k in ["hết giờ", "kết thúc", "ft", "full time", "ended", "finished"]
            ):
                return None  # Dropped from active playlist!

            # 2. Live Match Detection (including Extra Time & Penalty Shootout)
            # STATUS_FIRST_HALF = 2, STATUS_HALF_TIME = 3, STATUS_SECOND_HALF = 4,
            # STATUS_OVERTIME = 5, 6 (Extra Time), STATUS_PENALTY = 7 (Adu Penalti)
            is_live = False
            live_status_tag = "LIVE"

            if (
                data_status in ["2", "3", "4", "5", "6", "7"]
                or "data-live-match" in classes
                or "live" in " ".join(classes).lower()
            ):
                is_live = True

                # Detect Extra Time (Babak Tambahan)
                if data_status in ["5", "6"] or any(
                    k in status_text for k in ["hiệp phụ", "extra time", "overtime", "et", "aet", "hiệp phụ 1", "hiệp phụ 2"]
                ):
                    live_status_tag = "Babak Tambahan"
                # Detect Penalty Shootout (Adu Penalti)
                elif data_status == "7" or any(
                    k in status_text for k in ["pen", "luân lưu", "penalty", "penalties", "pk"]
                ):
                    live_status_tag = "Adu Penalti"
                elif data_status == "3" or "ht" in status_text:
                    live_status_tag = "Turun Minum"
                elif data_status == "2":
                    live_status_tag = "Babak 1"
                elif data_status == "4":
                    live_status_tag = "Babak 2"
                else:
                    live_status_tag = "LIVE"

            # 3. Date Window Filter for Upcoming Matches (e.g. Hari ini & Besok / tgl 16 & 17)
            if not is_live:
                today = datetime.datetime.now(self.tz).date()
                max_upcoming_date = today + datetime.timedelta(days=UPCOMING_DAYS_AHEAD)

                match_date = None
                if kickoff_ts > 0:
                    match_date = datetime.datetime.fromtimestamp(kickoff_ts, self.tz).date()
                elif item.get("data-day") and len(item.get("data-day")) == 8:
                    d_str = item.get("data-day")
                    match_date = datetime.date(int(d_str[:4]), int(d_str[4:6]), int(d_str[6:8]))
                else:
                    match_date = today

                # Skip past matches or matches beyond the configured date window
                if match_date < today or match_date > max_upcoming_date:
                    return None

            # Detail URL
            link_el = item.select_one("a[href*='/truc-tiep/'], .grid-match[href*='/truc-tiep/']")
            detail_path = link_el.get("href") if link_el else ""
            detail_url = ""
            if detail_path:
                detail_url = detail_path if detail_path.startswith("http") else base_url + detail_path

            # Translate team names to Indonesian
            home_team_id = translate_to_indonesian(home_name)
            away_team_id = translate_to_indonesian(away_name)

            # Whitelist match check
            category, comp_name = self.filter_competition(league_name, home_team_id, away_team_id, sport=sport)
            if not category:
                category, comp_name = self.filter_competition(league_name, home_name, away_name, sport=sport)
            if not category:
                return None  # Excluded by whitelist

            comp_display = comp_name or translate_to_indonesian(league_name)

            return {
                "match_id": fid or f"{home_team_id}_vs_{away_team_id}".replace(" ", "_"),
                "sport": sport,
                "home_team": home_team_id,
                "away_team": away_team_id,
                "home_logo": home_logo,
                "away_logo": away_logo,
                "category": category,
                "competition": comp_display,
                "league_raw": league_name,
                "league_logo": league_logo,
                "kickoff_ts": kickoff_ts,
                "kickoff_display": kickoff_display,
                "is_live": is_live,
                "live_status_tag": live_status_tag,
                "score": score,
                "detail_url": detail_url,
                "base_url": base_url
            }
        except Exception as e:
            logger.debug(f"Error parsing match element: {e}")
            return None

    def resolve_streams_for_match(self, match: Dict) -> List[str]:
        """
        Given a match dictionary, resolves direct working HLS (.m3u8) / FLV URLs.
        """
        detail_url = match.get("detail_url")
        if not detail_url:
            return []

        resolved_urls = []
        try:
            r = self.session.get(detail_url, timeout=8)
            r.encoding = "utf-8"
            if r.status_code != 200:
                return []

            # 1. Extract var list_stream = [[...], [...]]
            match_ls = re.search(r'var\s+list_stream\s*=\s*(\[[\s\S]*?\]);', r.text)
            if not match_ls:
                return []

            list_stream = json.loads(match_ls.group(1))

            for server_group in list_stream:
                for embed_url in server_group:
                    try:
                        emb_headers = dict(self.session.headers)
                        emb_headers["Referer"] = detail_url
                        emb_r = self.session.get(embed_url, headers=emb_headers, timeout=6)
                        if emb_r.status_code == 200:
                            stream_m = re.search(r'var\s+urlStream\s*=\s*[\"\']([^\"\']+)[\"\']', emb_r.text)
                            if stream_m:
                                stream_url = stream_m.group(1).replace('\\/', '/')
                                # Generate M3U8 candidate if ends with .flv
                                m3u8_url = stream_url
                                if ".flv" in stream_url:
                                    m3u8_url = stream_url.replace(".flv?", ".m3u8?").replace(".flv", ".m3u8")

                                if CHECK_STREAM_ONLINE and match.get("is_live"):
                                    # Verify connectivity for live streams
                                    if self.verify_stream(m3u8_url, emb_url=embed_url):
                                        resolved_urls.append(m3u8_url)
                                    elif self.verify_stream(stream_url, emb_url=embed_url):
                                        resolved_urls.append(stream_url)
                                else:
                                    # For upcoming matches, keep candidate M3U8
                                    resolved_urls.append(m3u8_url)
                    except Exception as e:
                        logger.debug(f"Error resolving embed {embed_url}: {e}")

        except Exception as e:
            logger.warning(f"Error resolving stream for {match.get('match_id')}: {e}")

        return list(dict.fromkeys(resolved_urls))  # Deduplicate

    def verify_stream(self, stream_url: str, emb_url: str = "") -> bool:
        """
        Quickly tests whether the HLS manifest or stream endpoint responds with HTTP 200.
        """
        try:
            headers = {"User-Agent": DEFAULT_HEADERS["User-Agent"]}
            if emb_url:
                headers["Referer"] = emb_url
            r = requests.get(stream_url, headers=headers, stream=True, timeout=STREAM_CHECK_TIMEOUT)
            status = r.status_code
            r.close()
            return status in [200, 206]
        except Exception:
            return False

    def resolve_all_streams_parallel(self, matches: List[Dict], max_workers: int = RESOLVE_MAX_WORKERS) -> List[Dict]:
        """
        Resolves stream URLs for all matches concurrently using a ThreadPoolExecutor.
        """
        if not matches:
            return matches

        def _worker(idx_match):
            idx, m = idx_match
            streams = self.resolve_streams_for_match(m)
            return idx, streams

        results = {}
        with ThreadPoolExecutor(max_workers=max(1, min(max_workers, len(matches)))) as executor:
            futures = [executor.submit(_worker, (i, m)) for i, m in enumerate(matches)]
            for future in as_completed(futures):
                try:
                    idx, streams = future.result()
                    results[idx] = streams
                except Exception as e:
                    logger.debug(f"Parallel resolve error: {e}")

        for i, m in enumerate(matches):
            m["streams"] = results.get(i, [])
        return matches
