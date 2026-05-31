"""Load and resolve deploy kit JSON configuration."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional


def _resolve_path(base: Path, p: str) -> Path:
    path = Path(p)
    if path.is_absolute():
        return path.resolve()
    return (base / path).resolve()


def _subst_env(s: str) -> str:
    if s.startswith("env:"):
        return os.environ.get(s[4:], "") or ""
    return s


@dataclass
class KitConfig:
    config_path: Path
    display_name: str
    project_root: Path
    application_id: str
    main_activity: str
    logcat_package_hint: str
    debug_apk: Path
    release_aab: Path
    gradle_wrapper_win: str
    gradle_wrapper_unix: str
    task_assemble_debug: str
    task_bundle_release: str
    java_home_candidates: List[str]
    extra_sdk_roots: List[str]
    apk_server_host: str
    apk_server_port: int
    logcat_bind_host: str
    logcat_port: int
    staging_dir: Path
    download_apk_filename: str
    download_page_title: str
    include_aab_in_staging: bool
    download_aab_filename: str
    wireless_state_file: Path
    raw: dict


def load_config(config_path: str | Path) -> KitConfig:
    path = Path(config_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Config not found: {path}")

    with open(path, encoding="utf-8") as f:
        raw: dict[str, Any] = json.load(f)

    base = path.parent

    project_root = _resolve_path(base, str(raw.get("project_root", "..")))

    art = raw.get("artifacts") or {}
    net = raw.get("network") or {}
    gr = raw.get("gradle") or {}
    wl = raw.get("wireless") or {}

    staging_rel = str(net.get("staging_dir", "deploy_staging"))
    staging_dir = _resolve_path(project_root, staging_rel)

    wireless_rel = str(wl.get("state_file", "deploy/deploy_wireless.json"))
    wireless_state = _resolve_path(project_root, wireless_rel)

    return KitConfig(
        config_path=path,
        display_name=str(raw.get("display_name", "Android app")),
        project_root=project_root,
        application_id=str(raw.get("application_id", "com.example.app")),
        main_activity=str(raw.get("main_activity", ".MainActivity")),
        logcat_package_hint=str(
            raw.get("logcat_default_package_filter")
            or raw.get("application_id", "com.example.app")
        ),
        debug_apk=_resolve_path(project_root, str(art.get("debug_apk", "app/build/outputs/apk/debug/app-debug.apk"))),
        release_aab=_resolve_path(
            project_root,
            str(art.get("release_aab", "app/build/outputs/bundle/release/app-release.aab")),
        ),
        gradle_wrapper_win=str(gr.get("wrapper_windows", "gradlew.bat")),
        gradle_wrapper_unix=str(gr.get("wrapper_unix", "./gradlew")),
        task_assemble_debug=str(gr.get("task_assemble_debug", "assembleDebug")),
        task_bundle_release=str(gr.get("task_bundle_release", "bundleRelease")),
        java_home_candidates=list(raw.get("java_home_candidates") or []),
        extra_sdk_roots=list(raw.get("extra_android_sdk_search_roots") or []),
        apk_server_host=str(net.get("apk_server_host", "0.0.0.0")),
        apk_server_port=int(net.get("apk_server_port", 8080)),
        logcat_bind_host=str(net.get("logcat_bind_host", "127.0.0.1")),
        logcat_port=int(net.get("logcat_port", 8766)),
        staging_dir=staging_dir,
        download_apk_filename=str(net.get("download_apk_filename", "app-debug.apk")),
        download_page_title=str(net.get("download_page_title", "Download build")),
        include_aab_in_staging=bool(net.get("include_aab_in_staging", False)),
        download_aab_filename=str(net.get("download_aab_filename", "app-release.aab")),
        wireless_state_file=wireless_state,
        raw=raw,
    )


def apply_java_home(cfg: KitConfig) -> None:
    if os.environ.get("JAVA_HOME"):
        return
    for cand in cfg.java_home_candidates:
        expanded = _subst_env(cand) if cand.startswith("env:") else cand
        if not expanded:
            continue
        p = Path(expanded)
        if p.is_dir() and (p / "bin").is_dir():
            os.environ["JAVA_HOME"] = str(p)
            print(f"JAVA_HOME set to {p}")
            return
