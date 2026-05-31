# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0] — 2026-05-31

### Added

- **`dev` command** — Full Build → Test → Deploy cycle: `assembleDebug`, wireless ADB deploy, uninstall/install/launch, browser-based logcat viewer, and LAN APK staging server.
- **`build` command** — Build debug APK only.
- **`bundle` command** — Build signed release AAB (`bundleRelease`) for Play Store upload, with optional `--serve-after` flag.
- **`serve` command** — Serve existing build artifacts over HTTP for LAN sideloading.
- **Config-driven workflow** — JSON configuration for app ID, activity, artifact paths, JDK locations, network ports, and more.
- **Wireless ADB pairing wizard** — Interactive first-time pairing with persistent state file.
- **Duplicate transport fix** — Automatically drops `_adb-tls-connect._tcp` mDNS entries when a direct IP:port transport is also present (fixes Samsung dual-transport issue).
- **Browser-based logcat viewer** — Real-time SSE-powered log viewer with pause/resume, level filters, tag/package filtering, regex search, search highlighting, and copy-to-clipboard.
- **LAN staging server** — HTTP download page for APK (and optionally AAB) accessible from any device on the same Wi-Fi network.
- **Smart ADB discovery** — Searches `ANDROID_HOME`, `ANDROID_SDK_ROOT`, `local.properties`, `LOCALAPPDATA`, and common install paths.
- **Smart JAVA_HOME resolution** — Auto-detects JDK from a configurable candidate list with `env:` variable support.
- **Cross-platform support** — Works on Windows, macOS, and Linux.
- **Zero runtime dependencies** — Uses only the Python standard library.
