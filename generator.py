"""
Playlist Generator Module (Super Complete World-Class IPTV Edition).
Generates multiple clean, standard M3U/M3U8 playlists compatible with
TiviMate, OTT Navigator, IPTV Smarters, Televizo, Kodi, and VLC:
  1. xoilac.m3u    -> Master All-in-One Playlist (Live Sports + Jadwal + TV Nasional & Sports 24/7)
  2. live_only.m3u -> Live Sports Only (Sepak Bola, Badminton, Basket, Voli, Motorsport)
  3. sports_tv.m3u -> 24/7 Verified TV Nasional Indonesia & TV Olahraga Dunia
"""

import os
import re
import json
import time
import logging
from typing import List, Dict, Optional

from config import (
    DEFAULT_STANDBY_STREAM,
    USE_COMPETITION_LOGO,
    SPLIT_SERVERS_INTO_ITEMS,
    CUSTOM_CHANNELS_FILE,
    CUSTOM_CHANNELS_POSITION,
    XOILAC_GROUP_TITLE,
    USE_SMART_CATEGORY_GROUPS,
    LIVESPORTS_FILE,
    LIVESPORTS_DATA_FILE,
)

logger = logging.getLogger(__name__)

LIVESPORTS_MAX_AGE_SEC = 2 * 3600  # 2 hours max freshness for tokenized auth streams


class PlaylistGenerator:
    def __init__(self, output_path: str):
        self.output_path = output_path
        self.base_dir = os.path.dirname(os.path.abspath(output_path))

    def _load_custom_channels(self) -> List[str]:
        """
        Loads manual/custom M3U channel entries from CUSTOM_CHANNELS_FILE if present.
        """
        if not CUSTOM_CHANNELS_FILE:
            return []

        custom_path = CUSTOM_CHANNELS_FILE if os.path.isabs(CUSTOM_CHANNELS_FILE) else os.path.join(self.base_dir, CUSTOM_CHANNELS_FILE)
        if not os.path.exists(custom_path):
            return []

        try:
            with open(custom_path, "r", encoding="utf-8-sig", errors="ignore") as f:
                content = f.read()

            raw_lines = content.splitlines()
            valid_entries = []
            channel_props_before = []
            current_channel_lines = []
            in_channel = False

            for line in raw_lines:
                s = line.strip()
                if not s or s.startswith("#EXTM3U"):
                    continue

                if s.startswith("<") or s.startswith("="):
                    if not in_channel:
                        valid_entries.append(f"## {line}")
                    continue

                if s.startswith("#KODIPROP:") or s.startswith("#EXTVLCOPT:") or s.startswith("#EXTHTTP:"):
                    if in_channel:
                        current_channel_lines.append(line)
                    else:
                        channel_props_before.append(line)
                    continue

                if s.startswith("#EXTINF:"):
                    current_channel_lines = channel_props_before + [line]
                    channel_props_before = []
                    in_channel = True
                    continue

                if s.startswith(("http://", "https://", "rtmp://", "rtsp://")):
                    if in_channel:
                        current_channel_lines.append(line)
                        valid_entries.extend(current_channel_lines)
                        valid_entries.append("")
                        current_channel_lines = []
                        channel_props_before = []
                        in_channel = False
                    continue

                if s.startswith("#") and not in_channel:
                    valid_entries.append(line)

            if valid_entries:
                logger.info(f"Loaded manual channels from {custom_path} ({len(valid_entries)} clean lines)")
            return valid_entries
        except Exception as e:
            logger.warning(f"Gagal membaca file custom channels {custom_path}: {e}")
            return []

    def load_livesports_items(self) -> List[Dict]:
        """
        Loads structured LiveSports808 live streams from livesports_data.json
        (or falls back to parsing livesports.m3u), ignoring stale expired tokens (>2 hours).
        """
        data_file = LIVESPORTS_DATA_FILE if os.path.isabs(LIVESPORTS_DATA_FILE) else os.path.join(self.base_dir, LIVESPORTS_DATA_FILE)
        if os.path.exists(data_file):
            try:
                age = time.time() - os.path.getmtime(data_file)
                if age <= LIVESPORTS_MAX_AGE_SEC:
                    with open(data_file, "r", encoding="utf-8") as f:
                        payload = json.load(f)
                    items = payload.get("live_matches", [])
                    if items:
                        logger.info(f"Loaded {len(items)} structured LiveSports808 live items")
                        return items
            except Exception as e:
                logger.debug(f"Gagal membaca livesports_data.json: {e}")

        # Fallback: parse livesports.m3u
        ls_path = LIVESPORTS_FILE if os.path.isabs(LIVESPORTS_FILE) else os.path.join(self.base_dir, LIVESPORTS_FILE)
        if not os.path.exists(ls_path):
            return []

        try:
            age = time.time() - os.path.getmtime(ls_path)
            if age > LIVESPORTS_MAX_AGE_SEC:
                logger.info("Melewati livesports.m3u karena token stream sudah kadaluwarsa (>2 jam).")
                return []

            with open(ls_path, "r", encoding="utf-8-sig", errors="ignore") as f:
                lines = f.read().splitlines()

            items = []
            cur_ext = ""
            cur_ref = ""
            cur_ua = ""
            for line in lines:
                s = line.strip()
                if s.startswith("#EXTINF:"):
                    if "livesport_standby" in s:
                        cur_ext = ""
                        continue
                    cur_ext = s
                    cur_ref = ""
                    cur_ua = ""
                elif s.lower().startswith("#extvlcopt:http-referrer=") and cur_ext:
                    cur_ref = s.split("=", 1)[1].strip()
                elif s.lower().startswith("#extvlcopt:http-user-agent=") and cur_ext:
                    cur_ua = s.split("=", 1)[1].strip()
                elif s.startswith(("http://", "https://")) and cur_ext:
                    tvg_id_m = re.search(r'tvg-id="([^"]*)"', cur_ext)
                    tvg_name_m = re.search(r'tvg-name="([^"]*)"', cur_ext)
                    logo_m = re.search(r'tvg-logo="([^"]*)"', cur_ext)
                    grp_m = re.search(r'group-title="([^"]*)"', cur_ext)
                    display_name = cur_ext.split(",", 1)[-1].strip() if "," in cur_ext else "Live Sports"
                    items.append({
                        "matchId": (tvg_id_m.group(1) if tvg_id_m else "").replace("ls808_", ""),
                        "fullTitle": tvg_name_m.group(1) if tvg_name_m else display_name,
                        "displayName": display_name,
                        "logo": logo_m.group(1) if logo_m else "",
                        "groupTitle": grp_m.group(1) if grp_m else "⚽ LIVE SEPAK BOLA",
                        "streamUrl": s,
                        "referer": cur_ref,
                        "userAgent": cur_ua,
                    })
                    cur_ext = ""
            return items
        except Exception as e:
            logger.warning(f"Gagal membaca livesports.m3u: {e}")
            return []

    def _format_livesports_entries(self, ls_items: List[Dict], group_filter: Optional[str] = None) -> List[str]:
        entries = []
        for m in ls_items:
            grp = m.get("groupTitle") or "⚽ LIVE SEPAK BOLA"
            if group_filter and grp != group_filter:
                continue

            clean_title = (m.get("fullTitle") or m.get("matchTitle") or "Live Match").replace("\n", " ").strip()
            score = m.get("score", "")
            score_part = f" [{score}]" if score else ""
            stage = m.get("stageLabel", "LIVE")
            stage_part = f" - {stage}" if stage and stage != "LIVE" else ""
            display_name = m.get("displayName") or f"(LIVE{stage_part}{score_part}) {clean_title}"

            mid = m.get("matchId") or re.sub(r"\W+", "_", clean_title)[:20]
            logo = m.get("logo") or ""

            entries.append(
                f'#EXTINF:-1 tvg-id="ls808_{mid}" '
                f'tvg-name="{clean_title}" '
                f'tvg-logo="{logo}" '
                f'logo="{logo}" '
                f'group-title="{grp}" '
                f'tvg-country="ID" '
                f'tvg-language="Indonesian" '
                f'catchup="false",{display_name}'
            )
            if m.get("referer"):
                entries.append(f'#EXTVLCOPT:http-referrer={m["referer"]}')
            if m.get("userAgent"):
                entries.append(f'#EXTVLCOPT:http-user-agent={m["userAgent"]}')
            entries.append(m["streamUrl"])
            entries.append("")
        return entries

    def _format_tv_entries(self, channels: List[Dict]) -> List[str]:
        entries = []
        for ch in channels:
            tvg_id = ch.get("tvg_id") or re.sub(r"\W+", "_", ch.get("name", "tv"))
            name = ch.get("name", "TV Channel")
            logo = ch.get("logo", "")
            grp = ch.get("group_title", "📺 TV NASIONAL INDONESIA")
            country = ch.get("country", "ID")
            lang = "Indonesian" if country == "ID" else "English"

            entries.append(
                f'#EXTINF:-1 tvg-id="{tvg_id}" '
                f'tvg-name="{name}" '
                f'tvg-logo="{logo}" '
                f'logo="{logo}" '
                f'group-title="{grp}" '
                f'tvg-country="{country}" '
                f'tvg-language="{lang}" '
                f'catchup="false",{name}'
            )
            for opt in ch.get("vlc_opts", []):
                entries.append(opt)
            entries.append(ch["url"])
            entries.append("")
        return entries

    def _format_match_entries(self, match: Dict, status_prefix: str) -> List[str]:
        """Formats a single Xoilac match into #EXTINF block and stream URL."""
        match_id = match.get("match_id", "")
        home = match.get("home_team", "")
        away = match.get("away_team", "")
        category = match.get("category", "")

        if USE_COMPETITION_LOGO:
            match_logo = match.get("league_logo") or match.get("home_logo") or ""
        else:
            match_logo = match.get("home_logo") or match.get("league_logo") or ""

        competition = match.get("competition", "Sepak Bola")
        kickoff_str = match.get("kickoff_display", "")
        streams = match.get("streams", [])

        if USE_SMART_CATEGORY_GROUPS:
            if category == "Timnas Indonesia":
                group_title = "⭐ TIMNAS INDONESIA"
            elif status_prefix == "LIVE":
                group_title = "⚽ LIVE SEPAK BOLA"
            else:
                group_title = "📅 JADWAL SEPAK BOLA"
        elif XOILAC_GROUP_TITLE:
            group_title = XOILAC_GROUP_TITLE
        else:
            group_title = f"{status_prefix} | {competition}"

        match_title = f"{home} vs {away}"

        if status_prefix == "LIVE":
            live_tag = match.get("live_status_tag", "LIVE")
            score_val = match.get("score", "")
            score_str = f" [{score_val}]" if score_val and score_val != "VS" else ""

            if live_tag != "LIVE":
                display_title = f"[{competition}] {home} vs {away} (LIVE - {live_tag}{score_str})"
            else:
                display_title = f"[{competition}] {home} vs {away} (LIVE{score_str})"
        else:
            time_tag = f"[{kickoff_str}] " if kickoff_str else ""
            comp_tag = f"[{competition}] " if competition else ""
            display_title = f"{time_tag}{comp_tag}{home} vs {away}"

        if not SPLIT_SERVERS_INTO_ITEMS and streams:
            urls_to_emit = [streams[0]]
            emit_server_label = False
        else:
            urls_to_emit = streams if streams else [DEFAULT_STANDBY_STREAM]
            emit_server_label = len(urls_to_emit) > 1

        entries = []
        for idx, url in enumerate(urls_to_emit):
            server_suffix = f" (Server {idx + 1})" if (emit_server_label and len(urls_to_emit) > 1) else ""
            item_display = f"{display_title}{server_suffix}"
            item_id = f"{match_id}_srv{idx+1}" if (emit_server_label and len(urls_to_emit) > 1) else match_id

            extinf = (
                f'#EXTINF:-1 tvg-id="{item_id}" '
                f'tvg-name="{match_title}" '
                f'tvg-logo="{match_logo}" '
                f'logo="{match_logo}" '
                f'group-title="{group_title}" '
                f'tvg-country="ID" '
                f'tvg-language="Indonesian" '
                f'catchup="false",'
                f'{item_display}'
            )

            entries.append(extinf)
            if match.get("referrer"):
                entries.append(f'#EXTVLCOPT:http-referrer={match["referrer"]}')
            if match.get("user_agent"):
                entries.append(f'#EXTVLCOPT:http-user-agent={match["user_agent"]}')
            entries.append(url)
            entries.append("")

        return entries

    def build_m3u(self, matches: List[Dict], tv_data: Optional[Dict] = None) -> str:
        """
        Builds Master All-in-One Playlist (xoilac.m3u):
        Timnas Indonesia -> Live Football -> Live Badminton -> Live Basket/Voli ->
        Motorsport/Tenis/Lainnya -> Jadwal Mendatang -> TV Nasional ID -> TV Olahraga Dunia.
        """
        lines = [
            '#EXTM3U x-tvg-url="" url-tvg="" tvg-shift="0"',
            ""
        ]

        custom_entries = self._load_custom_channels()
        if custom_entries and CUSTOM_CHANNELS_POSITION == "top":
            lines.extend(custom_entries)
            lines.append("")

        ls_items = self.load_livesports_items()

        # Split Xoilac matches: Timnas Indonesia vs regular live/upcoming
        timnas_matches = [m for m in matches if m.get("category") == "Timnas Indonesia"]
        other_matches = [m for m in matches if m.get("category") != "Timnas Indonesia"]

        live_matches = sorted([m for m in other_matches if m.get("is_live")], key=lambda x: x.get("kickoff_ts", 0))
        upcoming_matches = sorted([m for m in other_matches if not m.get("is_live")], key=lambda x: x.get("kickoff_ts", 0))
        timnas_matches.sort(key=lambda x: (0 if x.get("is_live") else 1, x.get("kickoff_ts", 0)))

        # 1. TIMNAS INDONESIA (TOP PRIORITY)
        ls_timnas = self._format_livesports_entries(ls_items, group_filter="⭐ TIMNAS INDONESIA")
        if timnas_matches or ls_timnas:
            lines.append("########################################################")
            lines.append("## ⭐ TIMNAS INDONESIA (PRIORITAS UTAMA)")
            lines.append("########################################################")
            lines.append("")
            for m in timnas_matches:
                lines.extend(self._format_match_entries(m, status_prefix="LIVE" if m.get("is_live") else "UPCOMING"))
            lines.extend(ls_timnas)

        # 2. LIVE SEPAK BOLA (XOILAC + LIVESPORTS808)
        ls_football = self._format_livesports_entries(ls_items, group_filter="⚽ LIVE SEPAK BOLA")
        if live_matches or ls_football:
            lines.append("########################################################")
            lines.append("## ⚽ SEPAK BOLA SEDANG LIVE")
            lines.append("########################################################")
            lines.append("")
            for m in live_matches:
                lines.extend(self._format_match_entries(m, status_prefix="LIVE"))
            lines.extend(ls_football)

        # 3. BADMINTON LIVE
        ls_badminton = self._format_livesports_entries(ls_items, group_filter="🏸 BADMINTON LIVE")
        if ls_badminton:
            lines.append("########################################################")
            lines.append("## 🏸 BADMINTON / BULU TANGKIS LIVE")
            lines.append("########################################################")
            lines.append("")
            lines.extend(ls_badminton)

        # 4. BASKET & VOLI LIVE
        ls_court = self._format_livesports_entries(ls_items, group_filter="🏀 BASKET & VOLI LIVE")
        if ls_court:
            lines.append("########################################################")
            lines.append("## 🏀 BOLA BASKET & BOLA VOLI LIVE")
            lines.append("########################################################")
            lines.append("")
            lines.extend(ls_court)

        # 5. MOTORSPORT, TENIS & OLAHRAGA LAINNYA
        ls_other_sports = self._format_livesports_entries(ls_items, group_filter="🏎️ MOTORSPORT & LAINNYA")
        if ls_other_sports:
            lines.append("########################################################")
            lines.append("## 🏎️ MOTORSPORT, TENIS, UFC & OLAHRAGA LAINNYA")
            lines.append("########################################################")
            lines.append("")
            lines.extend(ls_other_sports)

        # 6. JADWAL SEPAK BOLA MENDATANG
        if upcoming_matches:
            lines.append("########################################################")
            lines.append("## 📅 JADWAL SEPAK BOLA MENDATANG (WIB)")
            lines.append("########################################################")
            lines.append("")
            for m in upcoming_matches:
                lines.extend(self._format_match_entries(m, status_prefix="UPCOMING"))

        # 7. 24/7 TV NASIONAL INDONESIA & TV OLAHRAGA DUNIA
        if tv_data:
            id_ch = tv_data.get("id_channels", [])
            sp_ch = tv_data.get("sports_channels", [])
            if id_ch:
                lines.append("########################################################")
                lines.append("## 📺 TV NASIONAL INDONESIA (24/7 TERVERIFIKASI)")
                lines.append("########################################################")
                lines.append("")
                lines.extend(self._format_tv_entries(id_ch))
            if sp_ch:
                lines.append("########################################################")
                lines.append("## 🏆 TV OLAHRAGA DUNIA (24/7 TERVERIFIKASI)")
                lines.append("########################################################")
                lines.append("")
                lines.extend(self._format_tv_entries(sp_ch))

        if custom_entries and CUSTOM_CHANNELS_POSITION == "bottom":
            lines.append("")
            lines.extend(custom_entries)

        return "\n".join(lines)

    def build_live_only_m3u(self, matches: List[Dict]) -> str:
        """Builds live_only.m3u containing ONLY active LIVE matches across all sports."""
        lines = [
            '#EXTM3U x-tvg-url="" url-tvg="" tvg-shift="0"',
            "",
            "########################################################",
            "## LIVE ONLY PLAYLIST (SEDANG TAYANG SEKARANG)",
            "########################################################",
            ""
        ]

        ls_items = self.load_livesports_items()
        live_xoilac = sorted([m for m in matches if m.get("is_live")], key=lambda x: (0 if x.get("category") == "Timnas Indonesia" else 1, x.get("kickoff_ts", 0)))

        has_entries = False
        for m in live_xoilac:
            lines.extend(self._format_match_entries(m, status_prefix="LIVE"))
            has_entries = True

        ls_entries = self._format_livesports_entries(ls_items)
        if ls_entries:
            lines.extend(ls_entries)
            has_entries = True

        if not has_entries:
            lines.append('#EXTINF:-1 tvg-id="live_standby" tvg-name="Standby Info" group-title="⚽ LIVE SEPAK BOLA",Belum Ada Siaran Live Aktif Saat Ini (Auto-Update tiap 15 Menit)')
            lines.append(DEFAULT_STANDBY_STREAM)
            lines.append("")

        return "\n".join(lines)

    def build_sports_tv_m3u(self, tv_data: Optional[Dict]) -> str:
        """Builds sports_tv.m3u containing verified 24/7 Indonesian TV & Global Sports TV."""
        lines = [
            '#EXTM3U x-tvg-url="" url-tvg="" tvg-shift="0"',
            "",
            "########################################################",
            "## TV NASIONAL & TV OLAHRAGA 24/7 (TERVERIFIKASI ONLINE)",
            "########################################################",
            ""
        ]

        custom_entries = self._load_custom_channels()
        if custom_entries:
            lines.extend(custom_entries)
            lines.append("")

        if tv_data:
            if tv_data.get("id_channels"):
                lines.extend(self._format_tv_entries(tv_data["id_channels"]))
            if tv_data.get("sports_channels"):
                lines.extend(self._format_tv_entries(tv_data["sports_channels"]))

        return "\n".join(lines)

    def save_to_file(self, content: str, target_path: Optional[str] = None) -> str:
        """Writes playlist content to disk."""
        dest = target_path or self.output_path
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(content)
        logger.info(f"Playlist successfully written to {dest}")
        return dest
