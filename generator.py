"""
Playlist Generator Module (Football, Badminton, Basketball — Live & Upcoming).
Generates clean, standard M3U/M3U8 playlists compatible with
TiviMate, OTT Navigator, IPTV Smarters, Televizo, Kodi, and VLC:
  1. xoilac.m3u     -> Master Live Event Playlist (Live & Upcoming: Sepak Bola, Badminton, Basket)
  2. live_only.m3u  -> Live Only (Khusus Sepak Bola, Badminton & Basket yang sedang LIVE)
"""

import os
import re
import json
import time
import logging
from typing import List, Dict, Optional, Tuple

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


def _clean_team_token(s: str) -> str:
    s = (s or "").lower()
    s = re.sub(r"\b(fc|cf|sc|ac|as|us|cd|ud|rc|rcd|real|club|united|utd|city|de)\b", "", s)
    return re.sub(r"[^a-z0-9]", "", s)


def _normalize_team_pair(home: str, away: str) -> str:
    """Normalizes team names for deduplication across Xoilac and LiveSports808."""
    a, b = sorted([_clean_team_token(home), _clean_team_token(away)])
    return f"{a}_{b}" if (a or b) else ""


class PlaylistGenerator:
    def __init__(self, output_path: str):
        self.output_path = output_path
        self.base_dir = os.path.dirname(os.path.abspath(output_path))

    def _load_custom_channels(self) -> List[str]:
        """Loads manual/custom M3U channel entries from CUSTOM_CHANNELS_FILE if present."""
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

    def load_livesports_data(self) -> Tuple[List[Dict], List[Dict]]:
        """
        Loads structured LiveSports808 live & upcoming matches from livesports_data.json
        (or falls back to parsing livesports.m3u), ignoring stale expired tokens (>2 hours).
        """
        data_file = LIVESPORTS_DATA_FILE if os.path.isabs(LIVESPORTS_DATA_FILE) else os.path.join(self.base_dir, LIVESPORTS_DATA_FILE)
        if os.path.exists(data_file):
            try:
                age = time.time() - os.path.getmtime(data_file)
                if age <= LIVESPORTS_MAX_AGE_SEC:
                    with open(data_file, "r", encoding="utf-8") as f:
                        payload = json.load(f)
                    live = payload.get("live_matches", [])
                    upcoming = payload.get("upcoming_matches", [])
                    if live or upcoming:
                        logger.info(f"Loaded LiveSports808 data: {len(live)} LIVE, {len(upcoming)} UPCOMING")
                        return live, upcoming
            except Exception as e:
                logger.debug(f"Gagal membaca livesports_data.json: {e}")

        # Fallback: parse livesports.m3u
        ls_path = LIVESPORTS_FILE if os.path.isabs(LIVESPORTS_FILE) else os.path.join(self.base_dir, LIVESPORTS_FILE)
        if not os.path.exists(ls_path):
            return [], []

        try:
            age = time.time() - os.path.getmtime(ls_path)
            if age > LIVESPORTS_MAX_AGE_SEC:
                logger.info("Melewati livesports.m3u karena token stream sudah kadaluwarsa (>2 jam).")
                return [], []

            with open(ls_path, "r", encoding="utf-8-sig", errors="ignore") as f:
                lines = f.read().splitlines()

            live, upcoming = [], []
            cur_ext, cur_ref, cur_ua = "", "", ""
            for line in lines:
                s = line.strip()
                if s.startswith("#EXTINF:"):
                    if "livesport_standby" in s:
                        cur_ext = ""
                        continue
                    cur_ext, cur_ref, cur_ua = s, "", ""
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
                    raw_id = (tvg_id_m.group(1) if tvg_id_m else "")
                    is_up = raw_id.startswith("ls808_up_") or not display_name.startswith("(LIVE")
                    item = {
                        "matchId": raw_id.replace("ls808_up_", "").replace("ls808_", ""),
                        "fullTitle": tvg_name_m.group(1) if tvg_name_m else display_name,
                        "displayName": display_name,
                        "logo": logo_m.group(1) if logo_m else "",
                        "groupTitle": grp_m.group(1) if grp_m else "⚽ LIVE SEPAK BOLA",
                        "upcomingGroup": grp_m.group(1) if grp_m else "📅 JADWAL SEPAK BOLA",
                        "streamUrl": s,
                        "referer": cur_ref,
                        "userAgent": cur_ua,
                    }
                    if is_up:
                        upcoming.append(item)
                    else:
                        live.append(item)
                    cur_ext = ""
            return live, upcoming
        except Exception as e:
            logger.warning(f"Gagal membaca livesports.m3u: {e}")
            return [], []

    def _format_livesports_live_entries(self, ls_items: List[Dict], group_filter: Optional[str] = None) -> List[str]:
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

    def _format_livesports_upcoming_entries(
        self, ls_upcoming: List[Dict], group_filter: Optional[str] = None, skip_pairs: Optional[set] = None
    ) -> List[str]:
        entries = []
        for u in ls_upcoming:
            grp = u.get("upcomingGroup") or "📅 JADWAL SEPAK BOLA"
            if group_filter and grp != group_filter:
                continue

            pair = _normalize_team_pair(u.get("homeTeam", ""), u.get("awayTeam", ""))
            if skip_pairs and pair and pair in skip_pairs:
                continue

            clean_title = (u.get("fullTitle") or u.get("matchTitle") or "Jadwal Pertandingan").replace("\n", " ").strip()
            kickoff = u.get("kickoffDisplay", "")
            time_part = f"[{kickoff}] " if kickoff else ""
            display_name = u.get("displayName") or f"{time_part}{clean_title}"

            mid = u.get("matchId") or re.sub(r"\W+", "_", clean_title)[:20]
            logo = u.get("logo") or ""
            stream_url = u.get("streamUrl") or DEFAULT_STANDBY_STREAM

            entries.append(
                f'#EXTINF:-1 tvg-id="ls808_up_{mid}" '
                f'tvg-name="{clean_title}" '
                f'tvg-logo="{logo}" '
                f'logo="{logo}" '
                f'group-title="{grp}" '
                f'tvg-country="ID" '
                f'tvg-language="Indonesian" '
                f'catchup="false",{display_name}'
            )
            if u.get("referer"):
                entries.append(f'#EXTVLCOPT:http-referrer={u["referer"]}')
            if u.get("userAgent"):
                entries.append(f'#EXTVLCOPT:http-user-agent={u["userAgent"]}')
            entries.append(stream_url)
            entries.append("")
        return entries

    def _get_xoilac_group(self, match: Dict, status_prefix: str) -> str:
        category = match.get("category", "")
        sport = (match.get("sport") or "football").lower()
        competition = match.get("competition", "Sepak Bola")

        if USE_SMART_CATEGORY_GROUPS:
            if category == "Timnas Indonesia":
                return "⭐ TIMNAS INDONESIA"
            if sport == "badminton":
                return "🏸 LIVE BADMINTON" if status_prefix == "LIVE" else "📅 JADWAL BADMINTON"
            if sport == "basketball":
                return "🏀 LIVE BASKET" if status_prefix == "LIVE" else "📅 JADWAL BASKET"
            return "⚽ LIVE SEPAK BOLA" if status_prefix == "LIVE" else "📅 JADWAL SEPAK BOLA"
        elif XOILAC_GROUP_TITLE:
            return XOILAC_GROUP_TITLE
        else:
            return f"{status_prefix} | {competition}"

    def _format_match_entries(self, match: Dict, status_prefix: str) -> List[str]:
        """Formats a single Xoilac match into #EXTINF block and stream URL."""
        match_id = match.get("match_id", "")
        home = match.get("home_team", "")
        away = match.get("away_team", "")

        if USE_COMPETITION_LOGO:
            match_logo = match.get("league_logo") or match.get("home_logo") or ""
        else:
            match_logo = match.get("home_logo") or match.get("league_logo") or ""

        competition = match.get("competition", "Sepak Bola")
        kickoff_str = match.get("kickoff_display", "")
        streams = match.get("streams", [])
        group_title = self._get_xoilac_group(match, status_prefix)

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

    def build_m3u(self, matches: List[Dict]) -> str:
        """
        Builds Master Live Event Playlist (xoilac.m3u) for Football, Badminton, and Basketball
        covering BOTH Live and Upcoming matches.
        """
        lines = [
            '#EXTM3U x-tvg-url="" url-tvg="" tvg-shift="0"',
            ""
        ]

        custom_entries = self._load_custom_channels()
        if custom_entries and CUSTOM_CHANNELS_POSITION == "top":
            lines.extend(custom_entries)
            lines.append("")

        ls_live, ls_upcoming = self.load_livesports_data()

        timnas_matches = sorted(
            [m for m in matches if m.get("category") == "Timnas Indonesia"],
            key=lambda x: (0 if x.get("is_live") else 1, x.get("kickoff_ts", 0))
        )
        other_matches = [m for m in matches if m.get("category") != "Timnas Indonesia"]

        live_fb = sorted([m for m in other_matches if m.get("is_live") and (m.get("sport", "football") == "football")], key=lambda x: x.get("kickoff_ts", 0))
        live_bd = sorted([m for m in other_matches if m.get("is_live") and m.get("sport") == "badminton"], key=lambda x: x.get("kickoff_ts", 0))
        live_bb = sorted([m for m in other_matches if m.get("is_live") and m.get("sport") == "basketball"], key=lambda x: x.get("kickoff_ts", 0))

        up_fb = sorted([m for m in other_matches if not m.get("is_live") and (m.get("sport", "football") == "football")], key=lambda x: x.get("kickoff_ts", 0))
        up_bd = sorted([m for m in other_matches if not m.get("is_live") and m.get("sport") == "badminton"], key=lambda x: x.get("kickoff_ts", 0))
        up_bb = sorted([m for m in other_matches if not m.get("is_live") and m.get("sport") == "basketball"], key=lambda x: x.get("kickoff_ts", 0))

        xoilac_upcoming_pairs = {
            _normalize_team_pair(m.get("home_team", ""), m.get("away_team", ""))
            for m in matches if not m.get("is_live")
        }

        # 1. TIMNAS INDONESIA (LIVE & UPCOMING)
        ls_timnas_live = self._format_livesports_live_entries(ls_live, group_filter="⭐ TIMNAS INDONESIA")
        ls_timnas_up = self._format_livesports_upcoming_entries(ls_upcoming, group_filter="⭐ TIMNAS INDONESIA", skip_pairs=xoilac_upcoming_pairs)
        if timnas_matches or ls_timnas_live or ls_timnas_up:
            lines.append("########################################################")
            lines.append("## ⭐ TIMNAS INDONESIA (LIVE & JADWAL)")
            lines.append("########################################################")
            lines.append("")
            for m in timnas_matches:
                lines.extend(self._format_match_entries(m, status_prefix="LIVE" if m.get("is_live") else "UPCOMING"))
            lines.extend(ls_timnas_live)
            lines.extend(ls_timnas_up)

        # 2. LIVE SEPAK BOLA
        ls_fb_live = self._format_livesports_live_entries(ls_live, group_filter="⚽ LIVE SEPAK BOLA")
        if live_fb or ls_fb_live:
            lines.append("########################################################")
            lines.append("## ⚽ SEPAK BOLA SEDANG LIVE")
            lines.append("########################################################")
            lines.append("")
            for m in live_fb:
                lines.extend(self._format_match_entries(m, status_prefix="LIVE"))
            lines.extend(ls_fb_live)

        # 3. LIVE BADMINTON
        ls_bd_live = self._format_livesports_live_entries(ls_live, group_filter="🏸 LIVE BADMINTON")
        if live_bd or ls_bd_live:
            lines.append("########################################################")
            lines.append("## 🏸 BADMINTON / BULU TANGKIS SEDANG LIVE")
            lines.append("########################################################")
            lines.append("")
            for m in live_bd:
                lines.extend(self._format_match_entries(m, status_prefix="LIVE"))
            lines.extend(ls_bd_live)

        # 4. LIVE BASKET
        ls_bb_live = self._format_livesports_live_entries(ls_live, group_filter="🏀 LIVE BASKET")
        if live_bb or ls_bb_live:
            lines.append("########################################################")
            lines.append("## 🏀 BOLA BASKET SEDANG LIVE")
            lines.append("########################################################")
            lines.append("")
            for m in live_bb:
                lines.extend(self._format_match_entries(m, status_prefix="LIVE"))
            lines.extend(ls_bb_live)

        # 5. JADWAL SEPAK BOLA MENDATANG
        ls_fb_up = self._format_livesports_upcoming_entries(ls_upcoming, group_filter="📅 JADWAL SEPAK BOLA", skip_pairs=xoilac_upcoming_pairs)
        if up_fb or ls_fb_up:
            lines.append("########################################################")
            lines.append("## 📅 JADWAL SEPAK BOLA MENDATANG (WIB)")
            lines.append("########################################################")
            lines.append("")
            for m in up_fb:
                lines.extend(self._format_match_entries(m, status_prefix="UPCOMING"))
            lines.extend(ls_fb_up)

        # 6. JADWAL BADMINTON MENDATANG
        ls_bd_up = self._format_livesports_upcoming_entries(ls_upcoming, group_filter="📅 JADWAL BADMINTON", skip_pairs=xoilac_upcoming_pairs)
        if up_bd or ls_bd_up:
            lines.append("########################################################")
            lines.append("## 📅 JADWAL BADMINTON MENDATANG (WIB)")
            lines.append("########################################################")
            lines.append("")
            for m in up_bd:
                lines.extend(self._format_match_entries(m, status_prefix="UPCOMING"))
            lines.extend(ls_bd_up)

        # 7. JADWAL BASKET MENDATANG
        ls_bb_up = self._format_livesports_upcoming_entries(ls_upcoming, group_filter="📅 JADWAL BASKET", skip_pairs=xoilac_upcoming_pairs)
        if up_bb or ls_bb_up:
            lines.append("########################################################")
            lines.append("## 📅 JADWAL BOLA BASKET MENDATANG (WIB)")
            lines.append("########################################################")
            lines.append("")
            for m in up_bb:
                lines.extend(self._format_match_entries(m, status_prefix="UPCOMING"))
            lines.extend(ls_bb_up)

        if custom_entries and CUSTOM_CHANNELS_POSITION == "bottom":
            lines.append("")
            lines.extend(custom_entries)

        return "\n".join(lines)

    def build_live_only_m3u(self, matches: List[Dict]) -> str:
        """Builds live_only.m3u containing ONLY active LIVE matches (Sepak Bola, Badminton, Basket)."""
        lines = [
            '#EXTM3U x-tvg-url="" url-tvg="" tvg-shift="0"',
            "",
            "########################################################",
            "## LIVE ONLY PLAYLIST (SEPAK BOLA | BADMINTON | BASKET)",
            "########################################################",
            ""
        ]

        ls_live, _ = self.load_livesports_data()
        live_xoilac = sorted(
            [m for m in matches if m.get("is_live")],
            key=lambda x: (0 if x.get("category") == "Timnas Indonesia" else 1, x.get("kickoff_ts", 0))
        )

        has_entries = False
        for m in live_xoilac:
            lines.extend(self._format_match_entries(m, status_prefix="LIVE"))
            has_entries = True

        ls_entries = self._format_livesports_live_entries(ls_live)
        if ls_entries:
            lines.extend(ls_entries)
            has_entries = True

        if not has_entries:
            lines.append('#EXTINF:-1 tvg-id="live_standby" tvg-name="Standby Info" group-title="⚽ LIVE SEPAK BOLA",Belum Ada Siaran Live Aktif Saat Ini (Auto-Update tiap 15 Menit)')
            lines.append(DEFAULT_STANDBY_STREAM)
            lines.append("")

        return "\n".join(lines)

    def save_to_file(self, content: str, target_path: Optional[str] = None) -> str:
        """Writes playlist content to disk."""
        dest = target_path or self.output_path
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(content)
        logger.info(f"Playlist successfully written to {dest}")
        return dest
