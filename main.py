"""
Main CLI Application for Automated Live Event Playlist System
(Sepak Bola, Badminton, Bola Basket — Live & Upcoming).
Outputs:
  - xoilac.m3u     (Master Live & Upcoming Playlist)
  - live_only.m3u  (Live Matches Only)
  - livesports.m3u (LiveSports808 Live & Upcoming — via scraper_livesport.js)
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
    UPDATE_INTERVAL_SECONDS,
    LOCAL_SERVER_PORT,
    INCLUDE_UPCOMING_MATCHES,
)
from scraper import MatchScraper
from generator import PlaylistGenerator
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
    """Executes a single pass of the playlist generation pipeline."""
    logger.info("=" * 64)
    logger.info("Memulai Update Playlist Live Event (Sepak Bola | Badminton | Basket)...")
    logger.info("=" * 64)

    scraper = MatchScraper()
    generator = PlaylistGenerator(OUTPUT_FILE)

    logger.info("1. Mengambil jadwal Sepak Bola, Badminton & Basket...")
    matches = scraper.fetch_all_matches()

    if matches:
        live_count = sum(1 for m in matches if m.get("is_live"))
        upcoming_count = len(matches) - live_count
        logger.info(f"   Ditemukan {len(matches)} laga Xoilac/Vebo (LIVE: {live_count}, MENDATANG: {upcoming_count}).")
        logger.info("2. Mengurai stream URL secara paralel...")
        matches = scraper.resolve_all_streams_parallel(matches)
        for idx, match in enumerate(matches, 1):
            streams = match.get("streams", [])
            status_tag = "LIVE" if match.get("is_live") else "JADWAL"
            sport_tag = match.get("sport", "football").upper()
            logger.info(
                f"   [{idx}/{len(matches)}] ({status_tag}/{sport_tag}) [{match['competition']}] "
                f"{match['home_team']} vs {match['away_team']} -> {len(streams)} stream"
            )
    else:
        logger.warning("   Tidak ada pertandingan Xoilac/Vebo yang cocok / sumber sedang tidak dapat dijangkau.")

    final_matches = matches
    if not INCLUDE_UPCOMING_MATCHES:
        final_matches = [m for m in matches if m.get("is_live")]

    logger.info("3. Menghasilkan file playlist M3U8...")
    master_content = generator.build_m3u(final_matches)
    generator.save_to_file(master_content, OUTPUT_FILE)

    live_content = generator.build_live_only_m3u(final_matches)
    generator.save_to_file(live_content, LIVE_ONLY_FILE)

    ls_live, ls_upcoming = generator.load_livesports_data()

    logger.info("-" * 64)
    logger.info("RINGKASAN PLAYLIST LIVE EVENT:")
    logger.info(f"- Master (Live+Upcoming): {OUTPUT_FILE}")
    logger.info(f"- Khusus LIVE           : {LIVE_ONLY_FILE}")
    logger.info(f"- Xoilac/Vebo           : {len(final_matches)} laga (LIVE: {sum(1 for m in final_matches if m.get('is_live'))})")
    logger.info(f"- LiveSports808         : {len(ls_live)} LIVE, {len(ls_upcoming)} UPCOMING")
    logger.info("-" * 64)

    return final_matches


def main():
    parser = argparse.ArgumentParser(description="Automated Live Event M3U8 Playlist Generator (Football, Badminton, Basketball)")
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
        logger.info(f"  Live & Upcoming    : http://{local_ip}:{args.port}/xoilac.m3u")
        logger.info(f"  Khusus LIVE Only   : http://{local_ip}:{args.port}/live_only.m3u")
        logger.info(f"  LiveSports808      : http://{local_ip}:{args.port}/livesports.m3u")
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
