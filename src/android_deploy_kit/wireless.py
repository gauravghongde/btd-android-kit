"""Wireless ADB pairing state and wizard."""
from __future__ import annotations

import json
import re
import sys
from typing import Optional

from android_deploy_kit.adb_util import (
    adb_connect,
    adb_install,
    adb_launch,
    adb_pair,
    adb_uninstall,
    pick_install_serial,
    prepare_device_serials,
)
from android_deploy_kit.config_loader import KitConfig


def load_wireless(cfg: KitConfig) -> Optional[dict]:
    p = cfg.wireless_state_file
    if not p.is_file():
        return None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Warning: could not read {p}: {e}")
        return None


def save_wireless(cfg: KitConfig, data: dict) -> None:
    p = cfg.wireless_state_file
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"Saved {p}")


def prompt_int(message: str) -> int:
    s = input(message).strip()
    return int(re.sub(r"\s+", "", s))


def wireless_setup_wizard(adb: str, cfg: KitConfig) -> Optional[dict]:
    print()
    print("=" * 60)
    print("  Wireless ADB - first-time trust (pair this computer)")
    print("=" * 60)
    print("Phone: Developer options - Wireless debugging - ON")
    print('Tap "Pair device with pairing code". Note IP, pairing PORT, and 6-digit code.')
    print()
    try:
        host = input("Phone IP address: ").strip()
        if not host:
            return None
        pair_port = prompt_int("Pairing port: ")
        code = input("6-digit pairing code: ").strip()
        if not code:
            return None
        if not adb_pair(adb, host, pair_port, code):
            print("Pairing failed.")
            return None
        print()
        print('On the main Wireless debugging screen, read "IP address & port" (connect port).')
        connect_port = prompt_int("Connect port: ")
        data = {"host": host, "connect_port": connect_port, "pair_port": pair_port}
        save_wireless(cfg, data)
        return data
    except (ValueError, EOFError, KeyboardInterrupt):
        print("\nWireless setup cancelled.")
        return None


def ensure_device_install_launch(adb: str, cfg: KitConfig, apk_abs: str) -> Optional[str]:
    wcfg = load_wireless(cfg)
    if wcfg and wcfg.get("host") is not None and wcfg.get("connect_port") is not None:
        adb_connect(adb, str(wcfg["host"]), int(wcfg["connect_port"]))

    serials, raw = prepare_device_serials(adb, wcfg)
    if serials:
        use = pick_install_serial(serials, wcfg)
        print(f"Device ready: {use}")
        print("Clean reinstall: uninstall, install, launch...")
        adb_uninstall(adb, use, cfg.application_id)
        if adb_install(adb, apk_abs, serial=use):
            print("Install finished.")
            adb_launch(adb, use, cfg.application_id, cfg.main_activity)
        else:
            print("adb install failed.")
        return use

    print("No device in 'device' state yet.")
    print(raw.strip() or "(no output)")
    print()
    if not sys.stdin.isatty():
        print("Non-interactive: add wireless state JSON or connect USB.")
        return None

    a = input("First-time wireless setup (pairing code)? [Y/n]: ").strip().lower()
    if a == "n":
        print("Skipped.")
        return None

    wcfg = wireless_setup_wizard(adb, cfg)
    if not wcfg:
        return None
    adb_connect(adb, str(wcfg["host"]), int(wcfg["connect_port"]))
    serials, _ = prepare_device_serials(adb, wcfg)
    if not serials:
        print("Still no device.")
        return None
    use = pick_install_serial(serials, wcfg)
    print("Clean reinstall: uninstall, install, launch...")
    adb_uninstall(adb, use, cfg.application_id)
    if adb_install(adb, apk_abs, serial=use):
        print("Wireless install finished.")
        adb_launch(adb, use, cfg.application_id, cfg.main_activity)
    else:
        print("adb install failed.")
    return use


def resolve_serial_for_logcat(adb: str, cfg: KitConfig) -> Optional[str]:
    wcfg = load_wireless(cfg)
    if wcfg and wcfg.get("host") is not None and wcfg.get("connect_port") is not None:
        adb_connect(adb, str(wcfg["host"]), int(wcfg["connect_port"]))
    serials, _ = prepare_device_serials(adb, wcfg)
    return pick_install_serial(serials, wcfg)
