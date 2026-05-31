"""Invoke Gradle wrapper from the Android project root."""
from __future__ import annotations

import os
import subprocess
import sys

from android_deploy_kit.config_loader import KitConfig, apply_java_home


def run_gradle(cfg: KitConfig, *tasks: str) -> int:
    apply_java_home(cfg)
    root = cfg.project_root
    if sys.platform == "win32":
        w = root / cfg.gradle_wrapper_win
        if not w.is_file():
            print(f"Gradle wrapper not found: {w}")
            return 1
        cmd = ["cmd.exe", "/c", cfg.gradle_wrapper_win] + list(tasks)
    else:
        w = root / "gradlew"
        if not w.is_file():
            print(f"Gradle wrapper not found: {w}")
            return 1
        cmd = [str(w)] + list(tasks)
    print(f"Gradle ({root}): {' '.join(tasks)}")
    r = subprocess.run(cmd, cwd=str(root))
    return r.returncode
