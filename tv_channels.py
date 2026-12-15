"""
24/7 Verified TV Nasional Indonesia & Global Sports TV Channel Fetcher.
Fetches publicly available FTA streams from iptv-org, filters out offline/geo-blocked feeds,
live-verifies HLS connectivity concurrently, and categorizes cleanly for Smart TV IPTV players.
"""

import os
import re
import json
import time
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Tuple
import requests

from config import (
    DEFAULT_HEADERS,
    TV_CACHE_FILE,
    TV_VERIFY_MAX_WORKERS,
    TV_MAX_ID_CHANNELS,
    TV_MAX_SPORTS_CHANNELS,
)

logger = logging.getLogger(__name__)

IPTV_ORG_ID_URL = "https://iptv-org.github.io/iptv/countries/id.m3u"
IPTV_ORG_SPORTS_URL = "https://iptv-org.github.io/iptv/categories/sports.m3u"

# Priority keywords to rank popular Indonesian & Sports channels first
ID_PRIORITY_KEYWORDS = [
    "tvri nasional", "tvri sport", "kompas", "cnbc", "cnn indonesia",
    "metro", "jawa pos", "bn channel", "indonesiana", "daai",
    "btv", "beritasatu", "inews", "rcti", "sctv", "indosiar",
    "trans", "net.", "net ", "tvone", "antv", "mnctv", "gtv",
    "rtv", "magna", "nusantara", "garuda", "jak tv", "tvri"
]

SPORTS_PRIORITY_KEYWORDS = [
    "fifa", "red bull", "tvri sport", "bwf", "olympic", "motorsport",
    "moto", "racing", "bein sports extra", "bein sports xtra", "bein sports",
    "espn", "fox sports", "cbs sports", "nbc sports", "sky sports",
    "dazn", "eurosport", "alkass", "dubai sports", "abu dhabi sports",
    "real madrid", "barca", "milan", "combat", "ufc", "boxing",
    "tennis", "golf", "trace sport"
]


def _parse_m3u_channels(raw_text: str, max_candidates: int = 150, skip_unstable: bool = True) -> List[Dict]:
    """Parses raw M3U text into channel dictionaries cleanly handling quoted commas."""
    channels = []
    cur_meta = None
    cur_vlc = []

    for line in raw_text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#EXTINF:"):
            # Split at commas outside double quotes to avoid breaking on User-Agent "(KHTML, like Gecko)"
            parts = re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', s)
            name = parts[-1].strip() if len(parts) > 1 else "Channel"
            if skip_unstable and ("[not 24/7]" in name.lower() or "[geo-blocked]" in name.lower()):
                cur_meta = None
                cur_vlc = []
                continue

            tvg_id_m = re.search(r'tvg-id="([^"]*)"', s)
            tvg_logo_m = re.search(r'tvg-logo="([^"]*)"', s)
            ua_m = re.search(r'http-user-agent="([^"]*)"|\buser-agent="([^"]*)"', s, re.IGNORECASE)
            ref_m = re.search(r'http-referrer="([^"]*)"|\breferrer="([^"]*)"', s, re.IGNORECASE)

            cur_meta = {
                "tvg_id": tvg_id_m.group(1) if tvg_id_m else "",
                "logo": tvg_logo_m.group(1) if tvg_logo_m else "",
                "name": re.sub(r"\s*\[[^\]]+\]\s*", " ", name).strip() or name,
            }
            cur_vlc = []
            if ref_m:
                ref_val = ref_m.group(1) or ref_m.group(2)
                if ref_val:
                    cur_vlc.append(f"#EXTVLCOPT:http-referrer={ref_val}")
            if ua_m:
                ua_val = ua_m.group(1) or ua_m.group(2)
                if ua_val:
                    cur_vlc.append(f"#EXTVLCOPT:http-user-agent={ua_val}")
        elif s.startswith("#EXTVLCOPT:"):
            if cur_meta and s not in cur_vlc:
                cur_vlc.append(s)
        elif s.startswith("http://") or s.startswith("https://"):
            if cur_meta:
                cur_meta["url"] = s
                cur_meta["vlc_opts"] = list(cur_vlc)
                channels.append(cur_meta)
                cur_meta = None
                cur_vlc = []
                if len(channels) >= max_candidates:
                    break

    return channels


def _priority_score(name: str, keywords: List[str]) -> Tuple[int, str]:
    low = name.lower()
    for idx, kw in enumerate(keywords):
        if kw in low:
            return (0, f"{idx:03d}_{low}")
    return (1, low)


def _check_channel_online(ch: Dict) -> Tuple[bool, Dict]:
    """Verifies that a channel's HLS/stream endpoint responds HTTP 200/206 with a valid #EXTM3U manifest."""
    url = ch["url"]
    if "play.php" in url.lower():
        return False, ch

    headers = {"User-Agent": DEFAULT_HEADERS["User-Agent"]}
    for opt in ch.get("vlc_opts", []):
        if opt.lower().startswith("#extvlcopt:http-referrer="):
            headers["Referer"] = opt.split("=", 1)[1].strip()
        elif opt.lower().startswith("#extvlcopt:http-user-agent="):
            headers["User-Agent"] = opt.split("=", 1)[1].strip()

    try:
        r = requests.get(url, headers=headers, timeout=4.5, stream=True)
        code = r.status_code
        chunk = next(r.iter_content(512), b"") if code in (200, 206) else b""
        r.close()
        is_valid = code in (200, 206) and b"#EXTM3U" in chunk
        return is_valid, ch
    except Exception:
        return False, ch


def _fetch_and_verify_category(
    source_url: str,
    priority_keywords: List[str],
    group_title: str,
    country_code: str,
    max_keep: int,
    scan_limit: int = 250,
    max_regional_tvri: int = 5
) -> List[Dict]:
    try:
        r = requests.get(source_url, headers=DEFAULT_HEADERS, timeout=15)
        r.raise_for_status()
        candidates = _parse_m3u_channels(r.text, max_candidates=scan_limit, skip_unstable=True)
        # Sort so high-priority national/popular channels are checked first
        candidates.sort(key=lambda c: _priority_score(c["name"], priority_keywords))

        # Avoid filling the candidate queue with 30 regional TVRI stations
        filtered_candidates = []
        regional_tvri_count = 0
        for c in candidates:
            low = c["name"].lower()
            is_regional_tvri = low.startswith("tvri ") and "nasional" not in low and "sport" not in low and "world" not in low
            if is_regional_tvri:
                if regional_tvri_count >= max_regional_tvri:
                    continue
                regional_tvri_count += 1
            filtered_candidates.append(c)

        candidates = filtered_candidates[:min(len(filtered_candidates), max_keep * 3)]
    except Exception as e:
        logger.warning(f"Gagal mengambil daftar TV dari {source_url}: {e}")
        return []

    verified = []
    seen_names = set()

    with ThreadPoolExecutor(max_workers=TV_VERIFY_MAX_WORKERS) as executor:
        futures = [executor.submit(_check_channel_online, c) for c in candidates]
        for fut in as_completed(futures):
            ok, ch = fut.result()
            if ok:
                norm_name = ch["name"].lower()
                if norm_name in seen_names:
                    continue
                seen_names.add(norm_name)
                ch["group_title"] = group_title
                ch["country"] = country_code
                verified.append(ch)

    verified.sort(key=lambda c: _priority_score(c["name"], priority_keywords))
    return verified[:max_keep]


def fetch_verified_tv_channels(use_cache_ttl_sec: int = 3600) -> Dict[str, List[Dict]]:
    """
    Returns {'id_channels': [...], 'sports_channels': [...]}.
    Uses fresh cache (< 1h) if available to keep runs super fast, otherwise checks live.
    """
    if os.path.exists(TV_CACHE_FILE):
        try:
            age = time.time() - os.path.getmtime(TV_CACHE_FILE)
            if age < use_cache_ttl_sec:
                with open(TV_CACHE_FILE, "r", encoding="utf-8") as f:
                    cached = json.load(f)
                if cached.get("id_channels") or cached.get("sports_channels"):
                    logger.info(
                        f"Menggunakan cache TV 24/7 (<1 jam): {len(cached.get('id_channels', []))} TV ID, "
                        f"{len(cached.get('sports_channels', []))} TV Olahraga."
                    )
                    return cached
        except Exception:
            pass

    logger.info("Memverifikasi saluran TV Nasional Indonesia & TV Olahraga Dunia secara paralel...")
    id_channels = _fetch_and_verify_category(
        IPTV_ORG_ID_URL,
        ID_PRIORITY_KEYWORDS,
        group_title="📺 TV NASIONAL INDONESIA",
        country_code="ID",
        max_keep=TV_MAX_ID_CHANNELS,
        scan_limit=250
    )
    sports_channels = _fetch_and_verify_category(
        IPTV_ORG_SPORTS_URL,
        SPORTS_PRIORITY_KEYWORDS,
        group_title="🏆 TV OLAHRAGA DUNIA",
        country_code="INT",
        max_keep=TV_MAX_SPORTS_CHANNELS,
        scan_limit=600
    )

    result = {
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "id_channels": id_channels,
        "sports_channels": sports_channels
    }

    if id_channels or sports_channels:
        try:
            with open(TV_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.debug(f"Gagal menyimpan TV cache: {e}")

    logger.info(
        f"TV 24/7 Terverifikasi: {len(id_channels)} TV Nasional ID, {len(sports_channels)} TV Olahraga Dunia."
    )
    return result
