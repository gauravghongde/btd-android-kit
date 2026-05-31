"""Automated Android SDK setup and project initialization."""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path


def get_sdk_url() -> str:
    """Return the correct SDK command-line tools download URL for the current OS."""
    os_name = platform.system().lower()
    # URLs for the latest cmdline-tools (version 11044037)
    if os_name == "windows":
        return "https://dl.google.com/android/repository/commandlinetools-win-11044037_latest.zip"
    elif os_name == "darwin":
        return "https://dl.google.com/android/repository/commandlinetools-mac-11044037_latest.zip"
    else:
        return "https://dl.google.com/android/repository/commandlinetools-linux-11044037_latest.zip"


def default_sdk_dir() -> Path:
    """Return the default installation directory for the SDK."""
    home = Path.home()
    if platform.system().lower() == "windows":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / "btd" / "android-sdk"
    return home / ".btd" / "android-sdk"


def download_and_extract(url: str, dest: Path) -> None:
    print(f"Downloading SDK command-line tools from {url}...")
    zip_path = dest / "cmdline-tools.zip"
    urllib.request.urlretrieve(url, zip_path)
    print("Extracting...")
    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        zip_ref.extractall(dest)
    zip_path.unlink()


def run_sdkmanager(sdk_dir: Path) -> bool:
    """Run sdkmanager to install platform-tools, build-tools, and platforms."""
    # The tools are extracted to cmdline-tools/cmdline-tools.
    # We need to move them to cmdline-tools/latest for sdkmanager to work properly.
    extracted_dir = sdk_dir / "cmdline-tools"
    latest_dir = extracted_dir / "latest"
    if not latest_dir.exists():
        temp_dir = sdk_dir / "temp-cmdline-tools"
        if extracted_dir.exists():
            shutil.move(str(extracted_dir), str(temp_dir))
            extracted_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(temp_dir), str(latest_dir))

    if platform.system().lower() == "windows":
        sdkmanager = latest_dir / "bin" / "sdkmanager.bat"
    else:
        sdkmanager = latest_dir / "bin" / "sdkmanager"
        sdkmanager.chmod(0o755)

    if not sdkmanager.exists():
        print(f"Error: sdkmanager not found at {sdkmanager}")
        return False

    packages = ["platform-tools", "platforms;android-35", "build-tools;35.0.0"]
    print(f"Installing SDK packages: {', '.join(packages)}...")

    # Accept licenses automatically
    yes = b"y\n" * 50
    process = subprocess.Popen(
        [str(sdkmanager)] + packages,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace"
    )
    if process.stdin:
        process.stdin.write("y\n" * 50)
        process.stdin.flush()

    for line in process.stdout:
        print(line, end="")

    process.wait()
    return process.returncode == 0


def generate_config_example(project_root: Path) -> None:
    """Generate a default deploy.json configuration."""
    config_path = project_root / "deploy" / "app.deploy.json"
    if config_path.exists():
        print(f"Config already exists at {config_path}")
        return

    config_path.parent.mkdir(parents=True, exist_ok=True)
    config = {
        "_comment": "BTD configuration file",
        "display_name": "My App",
        "project_root": "..",
        "application_id": "com.example.myapp",
        "main_activity": ".MainActivity",
        "artifacts": {
            "debug_apk": "app/build/outputs/apk/debug/app-debug.apk",
            "release_aab": "app/build/outputs/bundle/release/app-release.aab"
        },
        "gradle": {
            "wrapper_windows": "gradlew.bat",
            "wrapper_unix": "./gradlew",
            "task_assemble_debug": "assembleDebug",
            "task_bundle_release": "bundleRelease"
        }
    }
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    print(f"Generated default config at {config_path}")


def init_project() -> int:
    print("BTD Android Kit Initialization")
    print("==============================")
    
    sdk_dir = default_sdk_dir()
    if sdk_dir.exists() and (sdk_dir / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb")).exists():
        print(f"Android SDK already detected at: {sdk_dir}")
    else:
        choice = input(f"Android SDK not found in default BTD location.\nWould you like to download and install it to {sdk_dir}? (y/n) [y]: ").strip().lower()
        if choice in ("", "y", "yes"):
            sdk_dir.mkdir(parents=True, exist_ok=True)
            url = get_sdk_url()
            try:
                download_and_extract(url, sdk_dir)
                if run_sdkmanager(sdk_dir):
                    print("SDK installation successful.")
                else:
                    print("SDK installation failed.")
                    return 1
            except Exception as e:
                print(f"Error during SDK download/setup: {e}")
                return 1

    # Check for gradle wrapper
    if not (Path("gradlew").exists() or Path("gradlew.bat").exists()):
        print("Warning: gradlew not found in current directory. Run this inside an Android project.")
    
    generate_config_example(Path.cwd())
    
    # Configure local.properties if needed
    local_props = Path("local.properties")
    sdk_dir_str = str(sdk_dir).replace("\\", "\\\\") if os.name == "nt" else str(sdk_dir)
    if not local_props.exists():
        local_props.write_text(f"sdk.dir={sdk_dir_str}\n", encoding="utf-8")
        print("Created local.properties with SDK path.")
    else:
        content = local_props.read_text(encoding="utf-8")
        if "sdk.dir" not in content:
            with open(local_props, "a", encoding="utf-8") as f:
                f.write(f"\nsdk.dir={sdk_dir_str}\n")
            print("Appended sdk.dir to local.properties.")

    print("\nInitialization complete! Next steps:")
    print("1. Update deploy/app.deploy.json with your app details (application_id, main_activity).")
    print("2. Run 'btd --config deploy/app.deploy.json dev' to build, test, and deploy.")
    return 0
