"""
Lightweight Local HTTP Server for Multi-Playlist IPTV System.
Serves xoilac.m3u, live_only.m3u, livesports.m3u, sports_tv.m3u, /api/status,
and a modern status web dashboard over LAN with proper CORS and MIME headers.
"""

import os
import re
import json
import logging
import socket
from http.server import HTTPServer, BaseHTTPRequestHandler

logger = logging.getLogger(__name__)


def _count_playlist_stats(path: str) -> dict:
    if not os.path.exists(path):
        return {"exists": False, "size_kb": 0.0, "channels": 0, "groups": []}
    try:
        with open(path, "r", encoding="utf-8-sig", errors="ignore") as f:
            text = f.read()
        ext_lines = [line for line in text.splitlines() if line.lstrip().startswith("#EXTINF:")]
        channels = len(ext_lines)
        groups = sorted(set(
            m.group(1)
            for line in ext_lines
            for m in [re.search(r'group-title="([^"]+)"', line)]
            if m
        ))
        return {
            "exists": True,
            "size_kb": round(os.path.getsize(path) / 1024, 1),
            "channels": channels,
            "groups": groups,
        }
    except Exception:
        return {"exists": False, "size_kb": 0.0, "channels": 0, "groups": []}


def create_handler(playlist_path: str):
    base_dir = os.path.dirname(os.path.abspath(playlist_path))
    allowed_playlists = {
        "/xoilac.m3u": os.path.basename(playlist_path),
        "/playlist.m3u": os.path.basename(playlist_path),
        "/live_only.m3u": "live_only.m3u",
        "/livesports.m3u": "livesports.m3u",
        "/sports_tv.m3u": "sports_tv.m3u",
    }

    class PlaylistHTTPHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            clean_path = self.path.split("?", 1)[0]

            if clean_path in allowed_playlists:
                fname = allowed_playlists[clean_path]
                target = os.path.join(base_dir, fname)
                if os.path.exists(target):
                    try:
                        with open(target, "rb") as f:
                            content = f.read()
                        self.send_response(200)
                        self.send_header("Content-Type", "application/vnd.apple.mpegurl; charset=utf-8")
                        self.send_header("Content-Disposition", f'inline; filename="{fname}"')
                        self.send_header("Access-Control-Allow-Origin", "*")
                        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
                        self.send_header("Content-Length", str(len(content)))
                        self.end_headers()
                        self.wfile.write(content)
                        return
                    except Exception as e:
                        self.send_error(500, f"Error reading {fname}: {e}")
                        return
                self.send_error(404, f"Playlist {fname} belum dibuat.")
                return

            elif clean_path == "/api/status":
                status_payload = {
                    name: _count_playlist_stats(os.path.join(base_dir, name))
                    for name in ["xoilac.m3u", "live_only.m3u", "livesports.m3u", "sports_tv.m3u"]
                }
                body = json.dumps(status_payload, ensure_ascii=False, indent=2).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)
                return

            elif clean_path in ("/", "/index.html"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()

                try:
                    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    s.connect(("8.8.8.8", 80))
                    host_ip = s.getsockname()[0]
                    s.close()
                except Exception:
                    host_ip = "localhost"

                port = self.server.server_port
                cards_html = ""
                items = [
                    ("xoilac.m3u", "Master All-in-One (Super Lengkap)", "Gabungan semua bola live, jadwal WIB, multi-sport LiveSports808, TV Nasional ID & TV Olahraga 24/7"),
                    ("live_only.m3u", "Khusus Siaran LIVE Sekarang", "Hanya pertandingan olahraga yang sedang tayang live detik ini"),
                    ("livesports.m3u", "LiveSports808 Multi-Sport", "Sepak Bola, Badminton, Basket, Voli & Motorsport lengkap dengan Referer & UA"),
                    ("sports_tv.m3u", "TV Nasional & Olahraga 24/7", "Saluran TV Indonesia dan Sports TV dunia terverifikasi online"),
                ]
                for fname, title, desc in items:
                    st = _count_playlist_stats(os.path.join(base_dir, fname))
                    url = f"http://{host_ip}:{port}/{fname}"
                    badge = f"{st['channels']} Channel • {st['size_kb']} KB" if st["exists"] else "Belum tersedia"
                    cards_html += f"""
                    <div class="playlist-card">
                        <div class="pl-head">
                            <strong>{title}</strong>
                            <span class="pill">{badge}</span>
                        </div>
                        <p class="desc">{desc}</p>
                        <div class="url-box">{url}</div>
                        <a class="btn" href="/{fname}" download="{fname}">Download {fname}</a>
                    </div>"""

                html = f"""<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Playlist Otomatis Super Lengkap Dashboard</title>
    <style>
        body {{ font-family: system-ui, -apple-system, sans-serif; background: #0b1120; color: #f8fafc; margin: 0; padding: 2rem; }}
        .wrap {{ max-width: 820px; margin: 0 auto; }}
        h1 {{ color: #38bdf8; margin-bottom: 0.25rem; }}
        .sub {{ color: #94a3b8; margin-top: 0; margin-bottom: 1.5rem; }}
        .playlist-card {{ background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 1.25rem; margin-bottom: 1rem; }}
        .pl-head {{ display: flex; justify-content: space-between; align-items: center; gap: 1rem; }}
        .pill {{ background: #16a34a; color: #fff; font-size: 0.78rem; font-weight: 700; padding: 0.2rem 0.65rem; border-radius: 999px; }}
        .desc {{ color: #cbd5e1; font-size: 0.9rem; margin: 0.4rem 0 0.8rem; }}
        .url-box {{ background: #090d16; border: 1px solid #475569; border-radius: 6px; padding: 0.65rem 0.9rem; font-family: monospace; color: #4ade80; word-break: break-all; margin-bottom: 0.8rem; user-select: all; }}
        .btn {{ background: #0284c7; color: #fff; text-decoration: none; padding: 0.5rem 1rem; border-radius: 6px; font-weight: 600; font-size: 0.85rem; display: inline-block; }}
        .btn:hover {{ background: #0369a1; }}
    </style>
</head>
<body>
    <div class="wrap">
        <h1>Playlist Otomatis Super Lengkap #1</h1>
        <p class="sub">Server IPTV lokal aktif di {host_ip}:{port} • Kompatibel dengan TiviMate, OTT Navigator, Televizo & VLC</p>
        {cards_html}
    </div>
</body>
</html>"""
                self.wfile.write(html.encode("utf-8"))
                return

            self.send_error(404, "Endpoint not found.")

        def log_message(self, format, *args):
            pass

    return PlaylistHTTPHandler


def run_local_server(port: int, playlist_path: str):
    """Starts the HTTP server."""
    handler = create_handler(playlist_path)
    server = HTTPServer(("0.0.0.0", port), handler)
    logger.info(f"Server HTTP aktif di port {port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
