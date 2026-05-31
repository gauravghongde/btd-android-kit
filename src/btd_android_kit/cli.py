"""Command-line entry: btd --config …"""
from __future__ import annotations

import argparse
import os
import sys
import threading
import time
import webbrowser
from typing import Optional

from btd_android_kit.adb_util import resolve_adb_executable
from btd_android_kit.config_loader import KitConfig, load_config
from btd_android_kit.gradle import run_gradle
from btd_android_kit.logcat.server import build_logcat_html, run_logcat_server
from btd_android_kit.staging import serve_staging
from btd_android_kit.wireless import ensure_device_install_launch, load_wireless, resolve_serial_for_logcat
from btd_android_kit.init_setup import init_project
from btd_android_kit.mcp_server import run_mcp_server


def _start_logcat_thread(cfg: KitConfig, adb: str, serial: Optional[str]) -> None:
    page = build_logcat_html(cfg.display_name + " - Logcat", cfg.logcat_package_hint)
    t = threading.Thread(
        target=run_logcat_server,
        args=(adb, serial, cfg.logcat_bind_host, cfg.logcat_port, page),
        daemon=True,
    )
    t.start()
    time.sleep(0.45)
    url = f"http://{cfg.logcat_bind_host}:{cfg.logcat_port}/"
    print(f"Logcat UI: {url}")
    if cfg.logcat_bind_host in ("127.0.0.1", "localhost"):
        try:
            webbrowser.open(url)
        except OSError:
            pass


def cmd_dev(cfg: KitConfig, args: argparse.Namespace) -> int:
    if run_gradle(cfg, cfg.task_assemble_debug) != 0:
        print("Gradle assembleDebug failed.")
        return 1

    apk = cfg.debug_apk
    if not apk.is_file():
        print(f"Missing APK: {apk}")
        return 1

    adb = resolve_adb_executable(cfg)
    device_serial = None
    if adb:
        os.environ["PATH"] = os.path.dirname(adb) + os.pathsep + os.environ.get("PATH", "")
        print(f"adb: {adb}\n")
        if not args.skip_device:
            device_serial = ensure_device_install_launch(adb, cfg, str(apk.resolve()))
    else:
        print("WARNING: adb not found. Install platform-tools or set ANDROID_SDK_ROOT.\n")

    if adb and not args.skip_logcat:
        log_serial = device_serial or resolve_serial_for_logcat(adb, cfg)
        if log_serial:
            print(f"\nLogcat device: {log_serial}\n")
            _start_logcat_thread(cfg, adb, log_serial)
        else:
            print("\nNo device serial - logcat UI skipped.\n")
    elif not args.skip_logcat and not adb:
        print("Skipping logcat (no adb).\n")

    if not args.skip_serve:
        serve_staging(cfg)
    return 0


def cmd_bundle(cfg: KitConfig, args: argparse.Namespace) -> int:
    if run_gradle(cfg, cfg.task_bundle_release) != 0:
        print("Gradle bundleRelease failed.")
        return 1
    aab = cfg.release_aab
    if aab.is_file():
        print(f"\nRelease AAB ready:\n  {aab}\n")
        print("Upload this file to Google Play Console (Internal testing or Production track).")
    else:
        print(f"Expected AAB not found: {aab}")
        return 1
    if args.serve_after:
        if not cfg.include_aab_in_staging:
            print("Note: set network.include_aab_in_staging true in config to also offer AAB on the HTTP page.")
        serve_staging(cfg)
    return 0


def cmd_apk_only(cfg: KitConfig, args: argparse.Namespace) -> int:
    return 0 if run_gradle(cfg, cfg.task_assemble_debug) == 0 else 1


def cmd_serve(cfg: KitConfig, args: argparse.Namespace) -> int:
    serve_staging(cfg)
    return 0


def main() -> None:
    p = argparse.ArgumentParser(
        prog="btd",
        description="BTD Android Kit: Build, Test & Deploy Android apps -- no Android Studio required.",
    )
    
    # Extract config argument optionally depending on the command
    p.add_argument(
        "--config",
        required=False,
        help="Path to deploy JSON (required for most commands, not required for 'init')",
    )
    sub = p.add_subparsers(dest="command", required=True)

    # Init
    sub.add_parser("init", help="Automated setup: download SDK, install tools, create config")

    # MCP
    sub.add_parser("mcp", help="Start MCP server for AI agents (Cursor, Claude, Antigravity)")

    d = sub.add_parser("dev", help="Build -> Deploy -> Test: assembleDebug, device install, logcat, HTTP staging")
    d.add_argument("--skip-device", action="store_true")
    d.add_argument("--skip-logcat", action="store_true")
    d.add_argument("--skip-serve", action="store_true")

    sub.add_parser("build", help="Build debug APK only (assembleDebug)")

    b = sub.add_parser("bundle", help="Build signed release AAB for Play Store (bundleRelease)")
    b.add_argument("--serve-after", action="store_true", help="Start HTTP staging after build")

    sub.add_parser("serve", help="HTTP staging only (expects APK/AAB already in build outputs)")

    args = p.parse_args()

    if args.command == "init":
        sys.exit(init_project())

    if not args.config:
        print(f"Error: --config is required for command '{args.command}'", file=sys.stderr)
        sys.exit(1)

    if args.command == "mcp":
        sys.exit(run_mcp_server(args.config))

    try:
        cfg = load_config(args.config)
    except FileNotFoundError as e:
        print(e)
        sys.exit(1)

    if args.command == "dev":
        sys.exit(cmd_dev(cfg, args))
    if args.command == "build":
        sys.exit(cmd_apk_only(cfg, args))
    if args.command == "bundle":
        sys.exit(cmd_bundle(cfg, args))
    if args.command == "serve":
        sys.exit(cmd_serve(cfg, args))

    sys.exit(1)


if __name__ == "__main__":
    main()
