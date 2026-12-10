#!/usr/bin/env python3
"""
Local live web server for Carl's Portfolio Intelligence System.
Serves the static web dashboard from `public/` and provides live REST APIs for:
- GET  /api/status     -> Backend capabilities & mode
- GET  /api/portfolio  -> Read editable `data/portfolio.json`
- POST /api/portfolio  -> Save edited lots/stocks & recalculate dashboard immediately
- POST /api/refresh    -> Fetch live HKEX prices, Google News HK RSS & run AI/Quant analysis
"""

from __future__ import annotations

import argparse
import http.server
import json
import os
import socket
import socketserver
import subprocess
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = ROOT_DIR / "public"
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from update_daily import PORTFOLIO_PATH, run_update  # noqa: E402


class PortfolioHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC_DIR), **kwargs)

    def log_message(self, format: str, *args) -> None:
        sys.stdout.write(f"[http] {self.address_string()} - {format % args}\n")

    def send_json(self, payload: dict, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        body = self.rfile.read(length).decode("utf-8", errors="replace")
        return json.loads(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/status":
            self.send_json(
                {
                    "ok": True,
                    "mode": "local_live_server",
                    "hasEnvGeminiKey": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
                    "portfolioPath": str(PORTFOLIO_PATH),
                }
            )
            return

        if parsed.path == "/api/portfolio":
            try:
                data = json.loads(PORTFOLIO_PATH.read_text(encoding="utf-8"))
                self.send_json({"ok": True, "portfolio": data})
            except Exception as exc:
                self.send_json({"ok": False, "error": str(exc)}, status=500)
            return

        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path == "/api/portfolio":
            try:
                body = self.read_json_body()
                portfolio = body.get("portfolio")
                if not isinstance(portfolio, dict) or not isinstance(portfolio.get("stocks"), list):
                    self.send_json({"ok": False, "error": "Invalid portfolio payload"}, status=400)
                    return
                PORTFOLIO_PATH.write_text(
                    json.dumps(portfolio, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                updated = run_update(recalc_only=True)
                self.send_json({"ok": True, "data": updated})
            except Exception as exc:
                self.send_json({"ok": False, "error": str(exc)}, status=500)
            return

        if parsed.path == "/api/refresh":
            try:
                body = self.read_json_body()
                req_key = (body.get("geminiApiKey") or "").strip()
                req_model = (body.get("geminiModel") or "").strip()
                offline = bool(body.get("offline", False))

                prev_key = os.environ.get("GEMINI_API_KEY")
                prev_model = os.environ.get("GEMINI_MODEL")
                try:
                    if req_key:
                        os.environ["GEMINI_API_KEY"] = req_key
                    if req_model:
                        os.environ["GEMINI_MODEL"] = req_model
                    updated = run_update(offline=offline)
                finally:
                    if req_key:
                        if prev_key is None:
                            os.environ.pop("GEMINI_API_KEY", None)
                        else:
                            os.environ["GEMINI_API_KEY"] = prev_key
                    if req_model:
                        if prev_model is None:
                            os.environ.pop("GEMINI_MODEL", None)
                        else:
                            os.environ["GEMINI_MODEL"] = prev_model

                self.send_json({"ok": True, "data": updated})
            except Exception as exc:
                self.send_json({"ok": False, "error": str(exc)}, status=500)
            return

        self.send_json({"ok": False, "error": "Not found"}, status=404)


class ReusableTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def detect_lan_ip() -> str | None:
    """Detect Mac's local Wi-Fi IP so iPad/iPhone on the same Wi-Fi can connect."""
    for iface in ("en0", "en1"):
        try:
            out = subprocess.check_output(
                ["ipconfig", "getifaddr", iface], stderr=subprocess.DEVNULL, text=True
            ).strip()
            if out:
                return out
        except Exception:
            pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Carl's Portfolio Dashboard local server.")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Bind host (use 0.0.0.0 for iPad/LAN access)")
    parser.add_argument("--port", type=int, default=8787, help="Port to listen on (default: 8787)")
    parser.add_argument("--open", action="store_true", help="Open browser automatically")
    args = parser.parse_args()

    local_url = f"http://127.0.0.1:{args.port}"
    lan_ip = detect_lan_ip() if args.host == "0.0.0.0" else None

    print("=======================================================")
    print("  Carl 港股投資組合智能分析系統 已啟動")
    print(f"  本機網址：{local_url}")
    if lan_ip:
        print(f"  iPad / iPhone（同一 Wi-Fi）網址：http://{lan_ip}:{args.port}")
    elif args.host == "0.0.0.0":
        print(f"  區網存取已開啟：請在 iPad 輸入 http://<你部Mac的區域網IP>:{args.port}")
    print("  按 Ctrl+C 可停止伺服器")
    print("=======================================================")

    if args.open:
        webbrowser.open(local_url)

    with ReusableTCPServer((args.host, args.port), PortfolioHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[ok] Server stopped.")


if __name__ == "__main__":
    main()
