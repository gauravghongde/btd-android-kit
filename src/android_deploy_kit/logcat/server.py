"""Local logcat web UI (SSE)."""
from __future__ import annotations

import argparse
import html as html_module
import json
import queue
import re
import socketserver
import subprocess
import sys
import threading
import http.server
from pathlib import Path
from typing import Any, Dict, List, Optional

LOGCAT_TIME_RE = re.compile(
    r"^(\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d{3})\s+(\d+)\s+(\d+)\s+([VDIWEF])\s+([^:]+):\s*(.*)$"
)


def _popen_kwargs() -> Dict[str, Any]:
    if sys.platform == "win32":
        flag = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if flag:
            return {"creationflags": flag}
    return {}


def parse_line(line: str) -> Dict[str, Any]:
    line = line.rstrip("\n\r")
    m = LOGCAT_TIME_RE.match(line)
    if m:
        return {
            "t": m.group(1).replace("  ", " ").strip(),
            "pid": m.group(2),
            "tid": m.group(3),
            "level": m.group(4),
            "tag": m.group(5).strip(),
            "msg": m.group(6),
            "raw": line,
        }
    return {"t": "", "pid": "", "tid": "", "level": "?", "tag": "", "msg": line, "raw": line}


class Broadcaster:
    def __init__(self) -> None:
        self._subs: List[queue.Queue] = []
        self._lock = threading.Lock()

    def subscribe(self, maxsize: int = 1000) -> queue.Queue:
        q: queue.Queue = queue.Queue(maxsize=maxsize)
        with self._lock:
            self._subs.append(q)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self._lock:
            if q in self._subs:
                self._subs.remove(q)

    def publish(self, obj: Dict[str, Any]) -> None:
        data = json.dumps(obj, ensure_ascii=False)
        with self._lock:
            for q in list(self._subs):
                try:
                    q.put_nowait(data)
                except queue.Full:
                    try:
                        q.get_nowait()
                        q.put_nowait(data)
                    except Exception:
                        pass


def clear_logcat(adb: str, serial: Optional[str]) -> None:
    cmd = [adb]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(["logcat", "-c"])
    subprocess.run(cmd, capture_output=True, **_popen_kwargs())


def start_logcat_process(adb: str, serial: Optional[str]) -> subprocess.Popen:
    cmd = [adb]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(["logcat", "-v", "time", "*:V"])
    return subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        **_popen_kwargs(),
    )


def reader_thread(proc: subprocess.Popen, broadcaster: Broadcaster) -> None:
    if not proc.stdout:
        return
    try:
        for line in proc.stdout:
            broadcaster.publish(parse_line(line))
    except Exception:
        pass
    finally:
        proc.wait()


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    allow_reuse_address = True


def build_logcat_html(display_name: str, default_package: str) -> bytes:
    path = Path(__file__).with_name("logcat_viewer.html")
    t = path.read_text(encoding="utf-8")
    t = t.replace("__KIT_TITLE__", html_module.escape(display_name))
    t = t.replace("__DEFAULT_PKG__", html_module.escape(default_package))
    return t.encode("utf-8")


def make_handler(page_html: bytes, broadcaster: Broadcaster) -> type:
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            pass

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path in ("/", "/logcat", "/index.html"):
                self.send_response(200)
                self.send_header("Content-type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(page_html)
                return

            if path == "/api/log/stream":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.end_headers()
                q = broadcaster.subscribe(1500)
                try:
                    while True:
                        try:
                            item = q.get(timeout=20)
                        except queue.Empty:
                            self.wfile.write(b": ping\n\n")
                            self.wfile.flush()
                            continue
                        self.wfile.write(b"data: " + item.encode("utf-8") + b"\n\n")
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
                finally:
                    broadcaster.unsubscribe(q)
                return

            self.send_error(404)

    return Handler


def run_logcat_server(
    adb: str,
    serial: Optional[str],
    bind_host: str,
    port: int,
    page_html: bytes,
) -> None:
    clear_logcat(adb, serial)
    broadcaster = Broadcaster()
    proc = start_logcat_process(adb, serial)
    threading.Thread(target=reader_thread, args=(proc, broadcaster), daemon=True).start()

    handler = make_handler(page_html, broadcaster)
    httpd = ThreadedTCPServer((bind_host, port), handler)
    try:
        httpd.serve_forever()
    finally:
        try:
            proc.terminate()
        except Exception:
            pass
        httpd.shutdown()
        httpd.server_close()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--adb", required=True)
    p.add_argument("--serial", default="")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8766)
    p.add_argument("--title", default="Logcat")
    p.add_argument("--package-hint", default="com.example.app")
    args = p.parse_args()
    page = build_logcat_html(args.title, args.package_hint)
    run_logcat_server(args.adb, args.serial or None, args.host, args.port, page)


if __name__ == "__main__":
    main()
