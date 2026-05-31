"""Tests for config_loader module."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import pytest

from android_deploy_kit.config_loader import KitConfig, load_config, apply_java_home


@pytest.fixture
def minimal_config(tmp_path: Path) -> Path:
    """Create a minimal valid config JSON and return its path."""
    cfg = {
        "display_name": "Test App",
        "project_root": str(tmp_path),
        "application_id": "com.example.test",
        "main_activity": ".MainActivity",
    }
    config_file = tmp_path / "test.deploy.json"
    config_file.write_text(json.dumps(cfg), encoding="utf-8")
    return config_file


@pytest.fixture
def full_config(tmp_path: Path) -> Path:
    """Create a fully-specified config JSON and return its path."""
    cfg = {
        "display_name": "Full App",
        "project_root": ".",
        "application_id": "com.example.full",
        "main_activity": ".ui.HomeActivity",
        "logcat_default_package_filter": "com.example.full",
        "artifacts": {
            "debug_apk": "app/build/outputs/apk/debug/app-debug.apk",
            "release_aab": "app/build/outputs/bundle/release/app-release.aab",
        },
        "gradle": {
            "wrapper_windows": "gradlew.bat",
            "wrapper_unix": "./gradlew",
            "task_assemble_debug": "assembleDebug",
            "task_bundle_release": "bundleRelease",
        },
        "java_home_candidates": [
            "env:JAVA_HOME",
            "C:\\Program Files\\Eclipse Adoptium\\jdk-17",
        ],
        "extra_android_sdk_search_roots": [],
        "network": {
            "apk_server_host": "0.0.0.0",
            "apk_server_port": 9090,
            "logcat_bind_host": "127.0.0.1",
            "logcat_port": 9999,
            "staging_dir": "my_staging",
            "download_apk_filename": "my-app.apk",
            "download_page_title": "Get the App",
            "include_aab_in_staging": True,
            "download_aab_filename": "my-app.aab",
        },
        "wireless": {
            "state_file": "wireless_state.json",
        },
    }
    config_file = tmp_path / "full.deploy.json"
    config_file.write_text(json.dumps(cfg), encoding="utf-8")
    return config_file


class TestLoadConfig:
    """Tests for load_config()."""

    def test_minimal_config_loads(self, minimal_config: Path) -> None:
        cfg = load_config(minimal_config)
        assert cfg.display_name == "Test App"
        assert cfg.application_id == "com.example.test"
        assert cfg.main_activity == ".MainActivity"

    def test_missing_config_raises(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            load_config(tmp_path / "does_not_exist.json")

    def test_defaults_applied(self, minimal_config: Path) -> None:
        cfg = load_config(minimal_config)
        assert cfg.apk_server_host == "0.0.0.0"
        assert cfg.apk_server_port == 8080
        assert cfg.logcat_bind_host == "127.0.0.1"
        assert cfg.logcat_port == 8766
        assert cfg.task_assemble_debug == "assembleDebug"
        assert cfg.task_bundle_release == "bundleRelease"
        assert cfg.gradle_wrapper_win == "gradlew.bat"
        assert cfg.gradle_wrapper_unix == "./gradlew"
        assert cfg.include_aab_in_staging is False
        assert cfg.download_apk_filename == "app-debug.apk"

    def test_full_config_values(self, full_config: Path) -> None:
        cfg = load_config(full_config)
        assert cfg.display_name == "Full App"
        assert cfg.application_id == "com.example.full"
        assert cfg.main_activity == ".ui.HomeActivity"
        assert cfg.logcat_package_hint == "com.example.full"
        assert cfg.apk_server_port == 9090
        assert cfg.logcat_port == 9999
        assert cfg.download_apk_filename == "my-app.apk"
        assert cfg.download_page_title == "Get the App"
        assert cfg.include_aab_in_staging is True
        assert cfg.download_aab_filename == "my-app.aab"

    def test_project_root_resolved(self, minimal_config: Path) -> None:
        cfg = load_config(minimal_config)
        assert cfg.project_root.is_absolute()

    def test_artifact_paths_resolved(self, minimal_config: Path) -> None:
        cfg = load_config(minimal_config)
        assert cfg.debug_apk.is_absolute()
        assert cfg.release_aab.is_absolute()

    def test_raw_dict_preserved(self, minimal_config: Path) -> None:
        cfg = load_config(minimal_config)
        assert isinstance(cfg.raw, dict)
        assert cfg.raw["display_name"] == "Test App"

    def test_logcat_hint_falls_back_to_app_id(self, minimal_config: Path) -> None:
        """When logcat_default_package_filter is absent, falls back to application_id."""
        cfg = load_config(minimal_config)
        assert cfg.logcat_package_hint == "com.example.test"


class TestApplyJavaHome:
    """Tests for apply_java_home()."""

    def test_existing_java_home_not_overwritten(
        self, minimal_config: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("JAVA_HOME", "/existing/jdk")
        cfg = load_config(minimal_config)
        apply_java_home(cfg)
        assert os.environ["JAVA_HOME"] == "/existing/jdk"

    def test_env_prefix_resolved(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Create a fake JDK directory
        fake_jdk = tmp_path / "fake_jdk"
        (fake_jdk / "bin").mkdir(parents=True)
        monkeypatch.setenv("MY_JDK", str(fake_jdk))
        monkeypatch.delenv("JAVA_HOME", raising=False)

        cfg_data = {
            "display_name": "Test",
            "project_root": str(tmp_path),
            "application_id": "com.test",
            "main_activity": ".Main",
            "java_home_candidates": ["env:MY_JDK"],
        }
        config_file = tmp_path / "test.json"
        config_file.write_text(json.dumps(cfg_data), encoding="utf-8")

        cfg = load_config(config_file)
        apply_java_home(cfg)
        assert os.environ["JAVA_HOME"] == str(fake_jdk)

    def test_skips_nonexistent_candidates(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("JAVA_HOME", raising=False)
        cfg_data = {
            "display_name": "Test",
            "project_root": str(tmp_path),
            "application_id": "com.test",
            "main_activity": ".Main",
            "java_home_candidates": [
                "/nonexistent/path/1",
                "/nonexistent/path/2",
            ],
        }
        config_file = tmp_path / "test.json"
        config_file.write_text(json.dumps(cfg_data), encoding="utf-8")

        cfg = load_config(config_file)
        apply_java_home(cfg)
        assert "JAVA_HOME" not in os.environ


class TestAdbUtil:
    """Tests for adb_util pure functions (no subprocess)."""

    def test_parse_gradle_sdk_dir_backslashes(self) -> None:
        from android_deploy_kit.adb_util import parse_gradle_sdk_dir_value

        assert parse_gradle_sdk_dir_value("C\\:\\\\Android\\\\Sdk") == "C:\\Android\\Sdk"

    def test_parse_gradle_sdk_dir_plain(self) -> None:
        from android_deploy_kit.adb_util import parse_gradle_sdk_dir_value

        assert parse_gradle_sdk_dir_value("/home/user/Android/Sdk") == "/home/user/Android/Sdk"

    def test_sdk_dir_from_local_properties(self, tmp_path: Path) -> None:
        from android_deploy_kit.adb_util import sdk_dir_from_local_properties

        lp = tmp_path / "local.properties"
        lp.write_text("sdk.dir=/home/user/Android/Sdk\n", encoding="utf-8")
        assert sdk_dir_from_local_properties(str(tmp_path)) == "/home/user/Android/Sdk"

    def test_sdk_dir_missing_file(self, tmp_path: Path) -> None:
        from android_deploy_kit.adb_util import sdk_dir_from_local_properties

        assert sdk_dir_from_local_properties(str(tmp_path)) is None


class TestLogcatParser:
    """Tests for logcat line parser."""

    def test_parse_standard_line(self) -> None:
        from android_deploy_kit.logcat.server import parse_line

        line = "05-31 12:34:56.789  1234  5678 I ActivityManager: Start proc 9999"
        result = parse_line(line)
        assert result["level"] == "I"
        assert result["tag"] == "ActivityManager"
        assert "Start proc 9999" in result["msg"]
        assert result["pid"] == "1234"

    def test_parse_unparseable_line(self) -> None:
        from android_deploy_kit.logcat.server import parse_line

        result = parse_line("--- beginning of main")
        assert result["level"] == "?"
        assert result["msg"] == "--- beginning of main"
