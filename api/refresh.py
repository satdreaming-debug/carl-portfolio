"""
Vercel Python Serverless Function: /api/refresh
Allows live on-demand HKEX quote + news + Gemini/Quant analysis refresh when deployed to Vercel.
Note: Vercel filesystem is ephemeral; this returns freshly computed JSON directly to the browser.
For persistent daily history snapshots, use the included GitHub Actions workflow.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from update_daily import (  # noqa: E402
    HKT,
    PORTFOLIO_PATH,
    build_portfolio_summary,
    compute_position_metrics,
    fetch_google_news_hk,
    fetch_yahoo_quote,
    gemini_analyze_stock,
    quant_analyze_stock,
)


class handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

        portfolio = body.get("portfolio") or json.loads(PORTFOLIO_PATH.read_text(encoding="utf-8"))
        api_key = (body.get("geminiApiKey") or os.environ.get("GEMINI_API_KEY") or "").strip()
        model = (body.get("geminiModel") or os.environ.get("GEMINI_MODEL") or "gemini-2.5-flash").strip()

        now = dt.datetime.now(HKT)
        report_date = now.strftime("%Y-%m-%d")
        now_str = now.strftime("%Y-%m-%d %H:%M HKT")

        positions = []
        live_quotes_ok = 0
        for stock in portfolio.get("stocks", []):
            quote = fetch_yahoo_quote(stock["yahooSymbol"])
            if quote:
                live_quotes_ok += 1
            positions.append(compute_position_metrics(stock, quote))

        total_mv = sum(p["marketValue"] for p in positions)
        for p in positions:
            p["weightPct"] = round((p["marketValue"] / total_mv) * 100, 2) if total_mv else 0.0

        stocks_out = []
        live_news_ok = 0
        ai_ok = 0
        for stock_cfg, pos in zip(portfolio.get("stocks", []), positions):
            news = fetch_google_news_hk(stock_cfg.get("newsQueries") or [stock_cfg["name"]], limit=4)
            if news:
                live_news_ok += 1
            analysis = None
            if api_key:
                ai_res = gemini_analyze_stock(api_key, model, pos, news, report_date)
                if ai_res:
                    analysis, news = ai_res
                    ai_ok += 1
            if analysis is None:
                analysis = quant_analyze_stock(pos, news)
            pos["news"] = news
            pos["analysis"] = analysis
            stocks_out.append(pos)

        stocks_out.sort(key=lambda x: x["marketValue"], reverse=True)
        engine_label = f"Gemini AI ({model})" if ai_ok > 0 else "量化多因子評估模型"
        summary = build_portfolio_summary(stocks_out, portfolio, report_date, now_str, engine_label)

        all_news = [
            {**n, "stockCode": s["code"], "stockName": s["name"], "sector": s["sector"], "weightPct": s["weightPct"]}
            for s in stocks_out
            for n in s.get("news", [])
        ]
        all_news.sort(key=lambda x: x.get("publishedAt", ""), reverse=True)

        payload = {
            "ok": True,
            "data": {
                "schemaVersion": "1.0",
                "meta": {
                    "reportDate": report_date,
                    "updatedAt": now_str,
                    "liveQuotesFetched": live_quotes_ok,
                    "liveNewsFetched": live_news_ok,
                    "aiAnalyzedStocks": ai_ok,
                    "mode": "vercel_live",
                },
                "summary": summary,
                "stocks": stocks_out,
                "newsFeed": all_news,
            },
        }
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
