# BTD Android Kit

<div align="center">

### **B**uild · **T**est · **D**eploy

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776ab.svg)](https://www.python.org/)
[![CI](https://github.com/gauravghongde/btd-android-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/gauravghongde/btd-android-kit/actions)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-brightgreen.svg)](#zero-runtime-dependencies)

---

**The complete Android app development cycle — on any computer, without Android Studio.**

</div>

> **You don't need a $2,000 machine to build Android apps.**
>
> Android Studio is an 8 GB RAM-hungry, 4+ GB beast that assumes you have hardware to spare. Millions of developers don't.
>
> **Enter the new era of AI + BTD:** Combine an AI coding assistant (like **Cursor, Claude, or Antigravity**) with **BTD Android Kit**, and you completely eliminate the need for Android Studio. The AI writes your code, and BTD handles the compilation, wireless deployment, and log streaming. BTD even includes an **MCP server** so AI agents can trigger builds and deploy directly to your phone!
>
> With just a JDK, the Android SDK command-line tools (~200 MB total), and Python 3.9+, you get the full cycle: **Build** your APK, **Test** it live on your phone with real-time logcat in the browser, and **Deploy** a signed release bundle straight to the Google Play Store. No IDE. No 16 GB RAM. No excuses.
>
> This is Android development for everyone — including those on potato PCs.

---

## What Can You Do?

| Command | What happens |
|---------|-------------|
| `btd init` | **Setup** — Automates Android SDK download and config generation |
| `btd --config app.json mcp` | **AI Integration** — Starts an MCP server for Cursor/Claude/Antigravity to interact with the project |
| `btd --config app.json dev` | **Full cycle** — Build debug APK → deploy to phone via wireless ADB → launch app → open logcat viewer → start LAN download server |
| `btd --config app.json build` | **Build** — Compile debug APK only |
| `btd --config app.json bundle` | **Deploy** — Build signed release AAB for Play Store upload |
| `btd --config app.json serve` | **Share** — Serve existing APK/AAB over LAN for sideloading |

### Feature Highlights

- 🔨 **Build** — Gradle builds (`assembleDebug`, `bundleRelease`) driven entirely from the terminal
- 🧪 **Test** — Browser-based logcat viewer with real-time SSE streaming, level/tag/package filters, regex search, pause/resume, and copy-to-clipboard
- 🚀 **Deploy** — Wireless ADB with interactive pairing wizard (pair once, deploy forever), plus signed `.aab` bundles ready for Google Play Console
- 📲 **Share** — LAN staging server lets any phone on your Wi-Fi download the APK directly
- ⚙️ **Config-driven** — One JSON file per app: paths, ports, JDK locations, everything
- 🛠️ **Smart discovery** — Auto-finds `adb` and `JAVA_HOME` from env vars, `local.properties`, and common install paths
- 🐛 **Samsung fix** — Auto-drops duplicate `_adb-tls-connect._tcp` mDNS transports
- **Zero runtime dependencies** — Uses only the Python standard library

---

## Quick Start

### Prerequisites

| Tool | Notes |
|------|-------|
| **Python 3.9+** | [Download](https://www.python.org/downloads/) |
| **JDK 17** | [Eclipse Temurin](https://adoptium.net/) (recommended) or any OpenJDK distribution |
| **Your Android project** | **IMPORTANT**: You must already have an existing Android project (with a `gradlew` / `gradlew.bat` wrapper). BTD is a supporting toolchain that runs *inside* your existing project. |

> **Total disk footprint: ~200 MB** — compare that to Android Studio's 4+ GB.

### 1. Install BTD Android Kit

```bash
pip install -e .
```
*(If you want to use the AI Agent MCP server, install via `pip install -e ".[mcp]"*)*

This gives you the `btd` command globally.

### 2. Initialize your project

Navigate into the root directory of your **existing Android project** and run the setup command. 

```bash
cd /path/to/your/android/project
btd init
```

**What this does:**
1. Automatically downloads the Android SDK command-line tools if you don't have them.
2. Installs the necessary packages (`platform-tools`, `build-tools`, `platforms`).
3. Generates a default configuration file at `deploy/app.deploy.json` (so you don't have to create it manually).

### 3. Configure your app

Open the newly generated `deploy/app.deploy.json` file in a text editor and update it with your app's specific details:

```jsonc
{
  "display_name": "My App",
  "project_root": "..",           // relative to this JSON file
  "application_id": "com.example.myapp",
  "main_activity": ".MainActivity"
}
```

### 4. Build, Test & Deploy

```bash
btd --config deploy/myapp.deploy.json dev
```

This single command will:
1. ⚒️ **Build** — Run `assembleDebug` via Gradle
2. 📡 **Deploy** — Connect to your phone (USB or wireless ADB), uninstall → install → launch
3. 🧪 **Test** — Open the logcat viewer in your browser for real-time debugging
4. 📲 **Share** — Start a LAN download server for sideloading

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
   btd --config deploy/myapp.deploy.json bundle
   ```

5. Upload the printed `.aab` path to [Google Play Console](https://play.google.com/console/).

---

## How It Works

```
┌──────────────────────────────────────────────────────────────────┐
│                      btd --config ... dev                        │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  1. Config Loader     ─── reads JSON, resolves paths, finds JDK │
│          │                                                       │
│  2. BUILD             ─── invokes gradlew assembleDebug          │
│          │                                                       │
│  3. DEPLOY            ─── discovers adb, connects wireless,     │
│          │                 dedupes transports, installs APK      │
│          │                                                       │
│  4. TEST              ─── SSE logcat stream → browser UI (:8766)│
│          │                                                       │
│  5. SHARE             ─── HTTP download page (:8080)             │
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

This is intentional: the target users are on constrained machines. Every dependency is a potential install failure, a version conflict, a reason to give up. BTD doesn't do that to you.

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
