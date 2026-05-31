"""Model Context Protocol (MCP) server for BTD Android Kit.

Exposes tools for AI agents (Cursor, Claude, Antigravity) to build and deploy apps.
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

from btd_android_kit.config_loader import KitConfig, load_config
from btd_android_kit.gradle import run_gradle
from btd_android_kit.adb_util import resolve_adb_executable
from btd_android_kit.wireless import ensure_device_install_launch

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    FastMCP = None


def run_mcp_server(config_path: str) -> int:
    if FastMCP is None:
        print(
            "MCP is not installed. To use AI agent integration, please install the MCP extension:\n"
            "  pip install btd-android-kit[mcp]",
            file=sys.stderr,
        )
        return 1

    try:
        cfg = load_config(config_path)
    except Exception as e:
        print(f"Failed to load config: {e}", file=sys.stderr)
        return 1

    mcp = FastMCP("BTD-Android-Kit")

    @mcp.tool()
    def build_apk() -> str:
        """Build the debug APK for the Android project."""
        code = run_gradle(cfg, cfg.task_assemble_debug)
        if code == 0:
            return f"Build successful! APK located at: {cfg.debug_apk}"
        return f"Build failed with exit code {code}."

    @mcp.tool()
    def deploy_to_device() -> str:
        """Deploy the built debug APK to a connected or wireless device and launch it."""
        if not cfg.debug_apk.is_file():
            return f"Error: APK not found at {cfg.debug_apk}. Did you build first?"
        
        adb = resolve_adb_executable(cfg)
        if not adb:
            return "Error: ADB not found. Check your Android SDK installation."
        
        serial = ensure_device_install_launch(adb, cfg, str(cfg.debug_apk.resolve()))
        if serial:
            return f"Successfully deployed and launched app on device: {serial}"
        return "Failed to deploy to device."

    @mcp.tool()
    def build_bundle() -> str:
        """Build the release AAB (Android App Bundle) for the Play Store."""
        code = run_gradle(cfg, cfg.task_bundle_release)
        if code == 0:
            return f"Bundle successful! AAB located at: {cfg.release_aab}"
        return f"Build failed with exit code {code}."

    mcp.run()
    return 0
