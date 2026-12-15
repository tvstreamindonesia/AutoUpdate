"""
Main CLI Application for Super Complete Automated IPTV Playlist System.
Integrates:
  1. Xoilac/Vebo Football Scraper (parallel stream resolution)
  2. LiveSports808 Multi-Sport Live Streams (Sepak Bola, Badminton, Basket, Voli, Motorsport)
  3. Verified 24/7 TV Nasional Indonesia & TV Olahraga Dunia
Outputs:
  - xoilac.m3u    (Master All-in-One Playlist)
  - live_only.m3u (Live Sports Only)
  - sports_tv.m3u (Verified 24/7 Indonesian & Sports TV)
  - livesports.m3u (via scraper_livesport.js)
"""

import sys
import time
import argparse
import logging
import socket
import threading
from typing import List, Dict

from config import (
    OUTPUT_FILE,
    LIVE_ONLY_FILE,
    SPORTS_TV_FILE,
    UPDATE_INTERVAL_SECONDS,
    LOCAL_SERVER_PORT,
    INCLUDE_UPCOMING_MATCHES,
    ENABLE_247_TV_CHANNELS,
)
from scraper import MatchScraper
from generator import PlaylistGenerator
from tv_channels import fetch_verified_tv_channels
from server import run_local_server

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("AutoPlaylist")


def get_local_ip() -> str:
    """Detects local LAN IP address for Smart TV connection."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def run_pipeline() -> List[Dict]:
    """Executes a single pass of the complete playlist generation pipeline."""
    logger.info("=" * 64)
    logger.info("Memulai Update Playlist Otomatis Super Lengkap...")
    logger.info("=" * 64)

    scraper = MatchScraper()
    generator = PlaylistGenerator(OUTPUT_FILE)

    # 1. Fetch Xoilac/Vebo whitelisted matches
    logger.info("1. Mengambil jadwal sepak bola & memfilter whitelist...")
    matches = scraper.fetch_all_matches()

    if matches:
        live_count = sum(1 for m in matches if m.get("is_live"))
        upcoming_count = len(matches) - live_count
        logger.info(f"   Ditemukan {len(matches)} laga whitelist (LIVE: {live_count}, MENDATANG: {upcoming_count}).")
        logger.info("2. Mengurai stream URL secara paralel...")
        matches = scraper.resolve_all_streams_parallel(matches)
        for idx, match in enumerate(matches, 1):
            streams = match.get("streams", [])
            status_tag = "LIVE" if match.get("is_live") else "JADWAL"
            logger.info(
                f"   [{idx}/{len(matches)}] ({status_tag}) [{match['competition']}] "
                f"{match['home_team']} vs {match['away_team']} -> {len(streams)} stream"
            )
    else:
        logger.warning("   Tidak ada pertandingan Xoilac yang cocok / sumber sedang tidak dapat dijangkau.")

    final_matches = matches
    if not INCLUDE_UPCOMING_MATCHES:
        final_matches = [m for m in matches if m.get("is_live")]

    # 2. Fetch Verified 24/7 Indonesian TV & Global Sports TV
    tv_data = None
    if ENABLE_247_TV_CHANNELS:
        logger.info("3. Memuat saluran TV Nasional ID & TV Olahraga Dunia 24/7...")
        tv_data = fetch_verified_tv_channels()

    # 3. Generate all playlists
    logger.info("4. Menghasilkan seluruh file playlist M3U8...")
    master_content = generator.build_m3u(final_matches, tv_data=tv_data)
    generator.save_to_file(master_content, OUTPUT_FILE)

    live_content = generator.build_live_only_m3u(final_matches)
    generator.save_to_file(live_content, LIVE_ONLY_FILE)

    sports_tv_content = generator.build_sports_tv_m3u(tv_data)
    generator.save_to_file(sports_tv_content, SPORTS_TV_FILE)

    # 4. Summary
    ls_items = generator.load_livesports_items()
    id_tv_cnt = len(tv_data.get("id_channels", [])) if tv_data else 0
    sp_tv_cnt = len(tv_data.get("sports_channels", [])) if tv_data else 0

    logger.info("-" * 64)
    logger.info("RINGKASAN PLAYLIST SUPER LENGKAP:")
    logger.info(f"- Master Playlist   : {OUTPUT_FILE}")
    logger.info(f"- Live Only Playlist: {LIVE_ONLY_FILE}")
    logger.info(f"- TV 24/7 Playlist  : {SPORTS_TV_FILE}")
    logger.info(f"- Xoilac Bola       : {len(final_matches)} laga (LIVE: {sum(1 for m in final_matches if m.get('is_live'))})")
    logger.info(f"- LiveSports808     : {len(ls_items)} siaran multi-sport LIVE")
    logger.info(f"- TV Nasional ID    : {id_tv_cnt} channel aktif 24/7")
    logger.info(f"- TV Olahraga Dunia : {sp_tv_cnt} channel aktif 24/7")
    logger.info("-" * 64)

    return final_matches


def main():
    parser = argparse.ArgumentParser(description="Super Complete Automatic IPTV M3U8 Playlist Generator")
    parser.add_argument("--watch", action="store_true", help="Mode auto-refresh berkala")
    parser.add_argument("--interval", type=int, default=UPDATE_INTERVAL_SECONDS, help="Interval refresh dalam detik")
    parser.add_argument("--serve", action="store_true", help="Nyalakan web server HTTP lokal untuk Smart TV / VLC")
    parser.add_argument("--port", type=int, default=LOCAL_SERVER_PORT, help="Port server HTTP lokal")

    args = parser.parse_args()
    run_pipeline()

    local_ip = get_local_ip()
    if args.serve:
        logger.info("=" * 64)
        logger.info("SERVER HTTP LOKAL AKTIF:")
        logger.info(f"  Dashboard Web      : http://{local_ip}:{args.port}/")
        logger.info(f"  Master All-in-One  : http://{local_ip}:{args.port}/xoilac.m3u")
        logger.info(f"  Khusus LIVE Only   : http://{local_ip}:{args.port}/live_only.m3u")
        logger.info(f"  Khusus LiveSports  : http://{local_ip}:{args.port}/livesports.m3u")
        logger.info(f"  Khusus TV 24/7     : http://{local_ip}:{args.port}/sports_tv.m3u")
        logger.info("=" * 64)

        server_thread = threading.Thread(target=run_local_server, args=(args.port, OUTPUT_FILE), daemon=True)
        server_thread.start()

    if args.watch:
        logger.info(f"Mode Auto-Refresh Aktif setiap {args.interval} detik...")
        try:
            while True:
                time.sleep(args.interval)
                run_pipeline()
        except KeyboardInterrupt:
            logger.info("Program dihentikan oleh pengguna.")
            sys.exit(0)
    elif args.serve:
        logger.info("Server sedang berjalan. Tekan Ctrl+C untuk keluar.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Server dihentikan.")
            sys.exit(0)


if __name__ == "__main__":
    main()
