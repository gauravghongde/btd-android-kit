"""HTTP server to download APK/AAB from the dev machine."""
from __future__ import annotations

import html
import http.server
import os
import shutil
import socket
import socketserver
from pathlib import Path

from android_deploy_kit.config_loader import KitConfig


def get_local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except OSError:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def serve_staging(cfg: KitConfig) -> None:
    staging = cfg.staging_dir
    staging.mkdir(parents=True, exist_ok=True)
    os.chdir(staging)

    apk_src = cfg.debug_apk
    if apk_src.is_file():
        shutil.copy(apk_src, staging / cfg.download_apk_filename)
    else:
        print(f"Warning: debug APK missing: {apk_src}")

    aab_link = ""
    if cfg.include_aab_in_staging and cfg.release_aab.is_file():
        shutil.copy(cfg.release_aab, staging / cfg.download_aab_filename)
        name = html.escape(cfg.download_aab_filename)
        aab_link = f'<p style="margin-top:24px"><a href="{name}">Download release AAB (Play Store)</a></p>'

    title = html.escape(cfg.download_page_title)
    app = html.escape(cfg.display_name)
    apk_name = html.escape(cfg.download_apk_filename)

    index = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>{title}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; text-align: center; margin-top: 48px;
            background: #121212; color: #eee; }}
    a {{ display: inline-block; padding: 18px 36px; font-size: 20px; background: #0e639c;
         color: white; text-decoration: none; border-radius: 10px; margin: 8px; }}
    p.note {{ color: #888; font-size: 14px; max-width: 420px; margin: 24px auto; }}
  </style>
</head>
<body>
  <h1>{app}</h1>
  <p class="note">Use the same Wi-Fi as this PC for sideloading.</p>
  <a href="{apk_name}">Download debug APK</a>
  {aab_link}
</body>
</html>
"""
    (staging / "index.html").write_text(index, encoding="utf-8")

    ip = get_local_ip()
    host = cfg.apk_server_host
    port = cfg.apk_server_port

    print("\n" + "=" * 50)
    print("Staging server")
    print("=" * 50)
    print(f"Phone browser: http://{ip}:{port}/")
    print(f"  (bound {host}:{port})")
    print("Ctrl+C to stop.")
    print("=" * 50 + "\n")

    handler = http.server.SimpleHTTPRequestHandler
    with socketserver.TCPServer((host, port), handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")
