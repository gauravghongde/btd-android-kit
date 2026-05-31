# android-deploy-kit

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776ab.svg)](https://www.python.org/)
[![CI](https://github.com/gauravghongde/android-deploy-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/gauravghongde/android-deploy-kit/actions)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-brightgreen.svg)](#zero-runtime-dependencies)

**Build, deploy, and debug Android apps — without Android Studio.**

A lightweight, config-driven Python CLI for developers on resource-constrained machines. If you have a JDK, the Android SDK command-line tools, and Python 3.9+, you have everything you need.

---

## Why?

Android Studio is a **4+ GB** download that needs **8 GB+ RAM** to run comfortably. Not everyone has that luxury.

**android-deploy-kit** is for developers who:
- 💻 Work on older or low-spec machines ("potato computers")
- ⚡ Prefer terminal workflows over a heavy IDE
- 🧪 Want a fast build → deploy → debug loop without overhead
- 📦 Need to produce signed release bundles for the Play Store

All you need is **~200 MB** for the JDK + SDK command-line tools + this kit.

---

## Features

| Command | What it does |
|---------|-------------|
| `android-deploy --config app.json dev` | Build debug APK → wireless ADB deploy → launch app → open logcat UI → start LAN download server |
| `android-deploy --config app.json apk` | Build debug APK only |
| `android-deploy --config app.json bundle` | Build signed release AAB for Play Store |
| `android-deploy --config app.json serve` | Serve existing APK/AAB over LAN for sideloading |

### Highlights

- 🔧 **Config-driven** — one JSON file per app: paths, ports, JDK locations, everything
- 📡 **Wireless ADB** — interactive pairing wizard with persistent state (pair once, deploy forever)
- 🖥️ **Browser-based logcat viewer** — real-time SSE stream with pause, level filters, tag/package filters, regex search, and copy
- 📲 **LAN staging server** — download APK/AAB from any phone on your Wi-Fi
- 🔑 **Release signing** — build signed `.aab` bundles ready for Google Play Console
- 🛠️ **Smart discovery** — auto-finds `adb` and `JAVA_HOME` from env vars, `local.properties`, and common install paths
- 🐛 **Samsung fix** — auto-drops duplicate `_adb-tls-connect._tcp` mDNS transports
- **Zero runtime dependencies** — uses only the Python standard library

---

## Quick Start

### Prerequisites

| Tool | Notes |
|------|-------|
| **Python 3.9+** | [Download](https://www.python.org/downloads/) |
| **JDK 17** | [Eclipse Temurin](https://adoptium.net/) (recommended) or any OpenJDK distribution |
| **Android SDK** (CLI tools only) | [Command-line tools](https://developer.android.com/studio#command-line-tools-only) (~150 MB) |
| **Your Android project** | Must include the Gradle wrapper (`gradlew` / `gradlew.bat`) |

### 1. Install the SDK command-line tools

Download the [command-line tools](https://developer.android.com/studio#command-line-tools-only), unpack them, then install the minimum packages:

```bash
sdkmanager "platform-tools" "platforms;android-35" "build-tools;35.0.0"
```

Set `ANDROID_HOME` (or `ANDROID_SDK_ROOT`) to the SDK directory, **or** create a `local.properties` file in your project with:

```properties
sdk.dir=/path/to/your/android/sdk
```

### 2. Install android-deploy-kit

```bash
pip install -e .
```

This gives you the `android-deploy` command globally.

### 3. Configure your app

Copy the example config into your Android project:

```bash
cp config.example.json deploy/myapp.deploy.json
```

Edit the key fields:

```jsonc
{
  "display_name": "My App",
  "project_root": "..",           // relative to this JSON file
  "application_id": "com.example.myapp",
  "main_activity": ".MainActivity"
}
```

### 4. Build & deploy

```bash
android-deploy --config deploy/myapp.deploy.json dev
```

This single command will:
1. Run `assembleDebug` via Gradle
2. Connect to your phone (USB or wireless ADB)
3. Uninstall → install → launch the app
4. Open the logcat viewer in your browser
5. Start a LAN download server for sideloading

---

## Configuration Reference

See [config.example.json](config.example.json) for a fully-commented example. Key sections:

| Section | Purpose |
|---------|---------|
| `project_root` | Path to your Android project (relative to config JSON) |
| `application_id` | Your app's package name |
| `artifacts` | Paths to debug APK and release AAB within the project |
| `gradle` | Wrapper filenames and Gradle task names |
| `java_home_candidates` | Ordered list of JDK paths to try (supports `env:VAR` syntax) |
| `network` | Server hosts, ports, staging directory, filenames |
| `wireless` | Path to wireless ADB state file |

---

## Play Store Release Bundle

To produce a signed AAB for Google Play:

1. **Create an upload keystore** (once):
   ```bash
   keytool -genkey -v -keystore upload.keystore -alias upload -keyalg RSA -keysize 2048 -validity 10000
   ```

2. **Create `keystore.properties`** in your Android project root (gitignored):
   ```properties
   storePassword=your_store_password
   keyPassword=your_key_password
   keyAlias=upload
   storeFile=../upload.keystore
   ```

3. **Configure your `app/build.gradle.kts`** to read from `keystore.properties` for the `release` signing config.

4. **Build**:
   ```bash
   android-deploy --config deploy/myapp.deploy.json bundle
   ```

5. Upload the printed `.aab` path to [Google Play Console](https://play.google.com/console/).

---

## How It Works

```
┌──────────────────────────────────────────────────────────────────┐
│                    android-deploy --config ... dev               │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  1. Config Loader     ─── reads JSON, resolves paths, finds JDK │
│          │                                                       │
│  2. Gradle Runner     ─── invokes gradlew assembleDebug          │
│          │                                                       │
│  3. ADB Manager       ─── discovers adb, connects wireless,     │
│          │                 dedupes transports, installs APK      │
│          │                                                       │
│  4. Logcat Server     ─── SSE stream → browser UI (port 8766)   │
│          │                                                       │
│  5. Staging Server    ─── HTTP download page (port 8080)         │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

---

## Security Notes

- **Logcat server** binds to `127.0.0.1` by default — only accessible from your machine.
- **Staging server** binds to `0.0.0.0` so phones on Wi-Fi can download. Change `apk_server_host` to `127.0.0.1` if you want loopback only.
- **Never commit** `keystore.properties` or keystore files — they're in the default `.gitignore`.

---

## Zero Runtime Dependencies

This project uses **only the Python standard library**. No `pip install requests`, no `pip install click`. Just Python.

This is intentional: the target users are on constrained machines. Every dependency is a potential install failure.

---

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest -v

# Lint
ruff check src/
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines.

---

## License

[MIT](LICENSE) — free for personal and commercial use.
