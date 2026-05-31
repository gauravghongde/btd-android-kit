"""ADB discovery, devices, install, wireless dedupe."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from typing import Dict, List, Optional, Tuple

from android_deploy_kit.config_loader import KitConfig

_WIRELESS_IPV4_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}:\d+$")


def parse_gradle_sdk_dir_value(raw: str) -> str:
    raw = raw.strip()
    out: list[str] = []
    i = 0
    while i < len(raw):
        if raw[i] == "\\" and i + 1 < len(raw):
            n = raw[i + 1]
            if n == ":":
                out.append(":")
                i += 2
                continue
            if n == "\\":
                out.append("\\")
                i += 2
                continue
        out.append(raw[i])
        i += 1
    return "".join(out)


def sdk_dir_from_local_properties(project_root: str) -> Optional[str]:
    lp = os.path.join(project_root, "local.properties")
    if not os.path.isfile(lp):
        return None
    try:
        with open(lp, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("sdk.dir="):
                    return parse_gradle_sdk_dir_value(line.split("=", 1)[1])
    except OSError:
        pass
    return None


def resolve_adb_executable(cfg: KitConfig) -> Optional[str]:
    w = shutil.which("adb")
    if w and os.path.isfile(w):
        return w

    roots: List[str] = []
    for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        v = os.environ.get(key)
        if v:
            roots.append(v)

    sd = sdk_dir_from_local_properties(str(cfg.project_root))
    if sd:
        roots.append(sd)

    for extra in cfg.extra_sdk_roots:
        roots.append(os.path.expandvars(os.path.expanduser(extra)))

    la = os.environ.get("LOCALAPPDATA", "")
    if la:
        roots.append(os.path.join(la, "Android", "Sdk"))
    up = os.environ.get("USERPROFILE", os.environ.get("HOME", ""))
    if up:
        roots.append(os.path.join(up, "AppData", "Local", "Android", "Sdk"))

    roots.append(r"C:\Android\Sdk")
    roots.append(os.path.join(os.path.expanduser("~"), "Android", "Sdk"))

    seen: set[str] = set()
    for root in roots:
        if not root or root in seen:
            continue
        seen.add(root)
        for name in ("adb.exe", "adb"):
            adb = os.path.join(root, "platform-tools", name)
            if os.path.isfile(adb):
                return adb
    return None


def adb_devices(adb: str) -> Tuple[List[str], str]:
    r = subprocess.run(
        [adb, "devices", "-l"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = r.stdout or ""
    serials: List[str] = []
    for line in out.splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        serial, state = parts[0], parts[1]
        if state == "device":
            serials.append(serial)
        elif state == "unauthorized":
            print(f"  Device {serial} is UNAUTHORIZED - allow debugging on the device.")
    return serials, out


def _has_tls_mdns_duplicate(serials: List[str]) -> bool:
    if len(serials) < 2:
        return False
    has_mdns = any("_adb-tls-connect._tcp" in s for s in serials)
    has_ip = any(_WIRELESS_IPV4_RE.match(s) for s in serials)
    return has_mdns and has_ip


def disconnect_tls_mdns_transports(adb: str, serials: List[str]) -> None:
    for s in serials:
        if "_adb-tls-connect._tcp" in s:
            print(f"  adb disconnect {s} … (duplicate wireless transport)")
            subprocess.run(
                [adb, "disconnect", s],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )


def prepare_device_serials(adb: str, wireless_cfg: Optional[dict]) -> Tuple[List[str], str]:
    serials, raw = adb_devices(adb)
    if _has_tls_mdns_duplicate(serials):
        disconnect_tls_mdns_transports(adb, serials)
        serials, raw = adb_devices(adb)
    return serials, raw


def pick_install_serial(serials: List[str], wireless_cfg: Optional[dict] = None) -> Optional[str]:
    if not serials:
        return None
    if wireless_cfg and wireless_cfg.get("host") is not None and wireless_cfg.get("connect_port") is not None:
        want = f'{wireless_cfg["host"]}:{int(wireless_cfg["connect_port"])}'
        if want in serials:
            return want
    if len(serials) == 1:
        return serials[0]
    for s in serials:
        if _WIRELESS_IPV4_RE.match(s):
            return s
    return serials[0]


def adb_connect(adb: str, host: str, port: int) -> bool:
    addr = f"{host.strip()}:{int(port)}"
    print(f"  adb connect {addr} …")
    r = subprocess.run(
        [adb, "connect", addr],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    text = (r.stdout or "") + (r.stderr or "")
    print(text.strip() or f"(exit {r.returncode})")
    return r.returncode == 0 and ("connected" in text.lower() or "already" in text.lower())


def adb_pair(adb: str, host: str, pair_port: int, code: str) -> bool:
    addr = f"{host.strip()}:{int(pair_port)}"
    print(f"  adb pair {addr} …")
    r = subprocess.run(
        [adb, "pair", addr],
        input=(code.strip() + "\n"),
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    text = (r.stdout or "") + (r.stderr or "")
    print(text.strip() or f"(exit {r.returncode})")
    tl = text.lower()
    return r.returncode == 0 and (
        "successfully paired" in tl or "pairing successful" in tl or "already paired" in tl
    )


def adb_uninstall(adb: str, serial: Optional[str], package: str) -> None:
    cmd = [adb]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(["uninstall", package])
    print(f"  adb uninstall {package} …")
    r = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = (r.stdout or "") + (r.stderr or "")
    if out.strip():
        print(out.strip())


def adb_launch(adb: str, serial: Optional[str], package: str, main_activity: str) -> bool:
    if main_activity.startswith("."):
        comp = f"{package}/{main_activity}"
    else:
        comp = f"{package}/{main_activity}"
    cmd = [adb]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(["shell", "am", "start", "-n", comp])
    print(f"  adb shell am start -n {comp} …")
    r = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    text = (r.stdout or "") + (r.stderr or "")
    if text.strip():
        print(text.strip())
    return r.returncode == 0


def adb_install(adb: str, apk_abs: str, serial: Optional[str] = None) -> bool:
    if serial:
        cmd = [adb, "-s", serial, "install", "-r", apk_abs]
        print(f"  adb -s {serial} install -r …")
    else:
        cmd = [adb, "install", "-r", apk_abs]
        print("  adb install -r …")
    r = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    text = (r.stdout or "") + (r.stderr or "")
    print(text.strip() or f"(exit {r.returncode})")
    return r.returncode == 0 and "success" in text.lower()
