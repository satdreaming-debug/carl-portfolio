#!/usr/bin/env python3
"""
Carl's HKEX Portfolio Daily Online Updater & AI Analysis Engine.
Zero external dependencies (Python 3.9+ standard library only).

Capabilities:
1. Fetches live/closing HKEX quotes from Yahoo Finance Chart API.
2. Aggregates daily HK Traditional Chinese news per stock via Google News HK RSS.
3. Generates detailed per-stock analysis & evaluation via Gemini API (when GEMINI_API_KEY
   is provided), with an automatic multi-factor quantitative + sentiment fallback engine.
4. Supports recalculating portfolio metrics from user-edited holdings (`--recalc-only`).
5. Saves `public/data/latest.json`, `public/data/history/YYYY-MM-DD.json`, and `index.json`.
6. Optional Telegram daily brief notification via TELEGRAM_BOT_TOKEN & TELEGRAM_CHAT_ID.
"""

from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import html
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
PORTFOLIO_PATH = ROOT_DIR / "data" / "portfolio.json"
PUBLIC_DATA_DIR = ROOT_DIR / "public" / "data"
HISTORY_DIR = PUBLIC_DATA_DIR / "history"
LATEST_PATH = PUBLIC_DATA_DIR / "latest.json"
INDEX_PATH = PUBLIC_DATA_DIR / "index.json"

HKT = dt.timezone(dt.timedelta(hours=8))

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

POSITIVE_KEYWORDS = [
    "增長", "上升", "增持", "買入", "跑贏", "回購", "加息", "派息", "高息",
    "突破", "創新高", "獲批", "擴張", "領先", "盈利", "純利增", "利好",
    "超預期", "上調", "強勁", "反彈", "受惠", "大增", "提升", "合作", "AI",
]

NEGATIVE_KEYWORDS = [
    "下跌", "下調", "減持", "沽售", "虧損", "受壓", "失守", "警告", "盈警",
    "跌穿", "風險", "疲弱", "過剩", "裁員", "訴訟", "罰款", "下滑", "收縮",
    "拖累", "放緩", "雙降", "回落", "震盪", "競爭加劇", "撥備",
]

SECTOR_BENCHMARKS = {
    "國際銀行": {"pe": 11.5, "pb": 1.25, "yield": 5.0},
    "內銀金融": {"pe": 6.5, "pb": 0.60, "yield": 5.5},
    "公用事業": {"pe": 18.0, "pb": 1.75, "yield": 4.3},
    "能源石油": {"pe": 10.5, "pb": 0.80, "yield": 5.5},
    "電訊營運": {"pe": 11.0, "pb": 0.85, "yield": 6.0},
    "科技與電商": {"pe": 15.0, "pb": 1.80, "yield": 1.5},
    "科技與電動車": {"pe": 16.0, "pb": 2.00, "yield": 0.5},
    "互聯網醫療": {"pe": 20.0, "pb": 2.00, "yield": 0.0},
}


def http_get_text(url: str, timeout: int = 12) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json, application/xml, text/xml, */*",
            "Accept-Language": "zh-HK,zh-TW;q=0.9,en;q=0.8",
        },
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return resp.read().decode("utf-8", errors="replace")


def http_post_json(url: str, payload: dict[str, Any], timeout: int = 45) -> dict[str, Any]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": USER_AGENT,
        },
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def fetch_yahoo_quote(yahoo_symbol: str) -> dict[str, Any] | None:
    """Fetch latest quote and 52-week metadata from Yahoo Finance v8 chart API."""
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{urllib.parse.quote(yahoo_symbol)}?interval=1d&range=1mo"
    )
    try:
        raw = http_get_text(url, timeout=10)
        data = json.loads(raw)
        result = (data.get("chart", {}).get("result") or [None])[0]
        if not result:
            return None
        meta = result.get("meta", {})
        price = meta.get("regularMarketPrice")
        prev_close = meta.get("chartPreviousClose") or meta.get("previousClose")
        if price is None:
            return None
        price = float(price)
        prev_close = float(prev_close) if prev_close else price
        change = round(price - prev_close, 4)
        change_pct = round((change / prev_close) * 100, 3) if prev_close else 0.0

        # Extract recent closing sparkline (up to 15 trading days)
        closes = (
            result.get("indicators", {})
            .get("quote", [{}])[0]
            .get("close", [])
        )
        sparkline = [round(float(c), 3) for c in closes if c is not None][-15:]

        return {
            "price": round(price, 3),
            "prevClose": round(prev_close, 3),
            "change": round(change, 3),
            "changePct": change_pct,
            "dayHigh": meta.get("regularMarketDayHigh"),
            "dayLow": meta.get("regularMarketDayLow"),
            "fiftyTwoWeekHigh": meta.get("fiftyTwoWeekHigh"),
            "fiftyTwoWeekLow": meta.get("fiftyTwoWeekLow"),
            "volume": meta.get("regularMarketVolume"),
            "sparkline": sparkline,
            "source": "Yahoo Finance Live",
        }
    except Exception:
        return None


def score_headline_sentiment(text: str) -> str:
    pos = sum(1 for k in POSITIVE_KEYWORDS if k in text)
    neg = sum(1 for k in NEGATIVE_KEYWORDS if k in text)
    if pos > neg:
        return "positive"
    if neg > pos:
        return "negative"
    return "neutral"


def clean_html(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def fetch_google_news_hk(queries: list[str], limit: int = 5) -> list[dict[str, Any]]:
    """Fetch HK Traditional Chinese news via Google News RSS."""
    articles: list[dict[str, Any]] = []
    seen_titles: set[str] = set()

    for query in queries[:2]:
        encoded = urllib.parse.quote(f"{query} when:7d")
        url = f"https://news.google.com/rss/search?q={encoded}&hl=zh-HK&gl=HK&ceid=HK:zh-Hant"
        try:
            xml_text = http_get_text(url, timeout=10)
            root = ET.fromstring(xml_text)
            for item in root.findall("./channel/item"):
                raw_title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub_date_raw = (item.findtext("pubDate") or "").strip()
                source_el = item.find("source")
                source_name = (source_el.text or "財經新聞").strip() if source_el is not None else "財經新聞"
                desc = clean_html(item.findtext("description") or "")

                # Google News titles often end with " - Source"
                title = raw_title
                if " - " in raw_title and source_name in raw_title.split(" - ")[-1]:
                    title = " - ".join(raw_title.split(" - ")[:-1]).strip()

                norm_key = re.sub(r"[\W_]+", "", title)[:24]
                if not title or norm_key in seen_titles:
                    continue
                seen_titles.add(norm_key)

                iso_date = ""
                try:
                    parsed_dt = email.utils.parsedate_to_datetime(pub_date_raw)
                    iso_date = parsed_dt.astimezone(HKT).strftime("%Y-%m-%d %H:%M")
                except Exception:
                    iso_date = dt.datetime.now(HKT).strftime("%Y-%m-%d")

                sentiment = score_headline_sentiment(f"{title} {desc}")
                articles.append(
                    {
                        "title": title,
                        "source": source_name,
                        "publishedAt": iso_date,
                        "link": link,
                        "sentiment": sentiment,
                        "impact": (
                            "消息偏向正面，有助支撐市場對盈利或派息前景的信心。"
                            if sentiment == "positive"
                            else "消息偏向謹慎，短線或對股價情緒造成波動，需持續留意基本面影響。"
                            if sentiment == "negative"
                            else "屬於常規營運或行業追蹤資訊，對估值中樞影響中性。"
                        ),
                    }
                )
                if len(articles) >= limit:
                    return articles
        except Exception:
            continue

    return articles


def compute_position_metrics(stock: dict[str, Any], live_quote: dict[str, Any] | None) -> dict[str, Any]:
    snap = stock.get("snapshot", {})
    price = float(live_quote["price"]) if live_quote else float(snap.get("price", 0))
    change = float(live_quote["change"]) if live_quote else float(snap.get("change", 0))
    change_pct = float(live_quote["changePct"]) if live_quote else float(snap.get("changePct", 0))

    lots_out = []
    total_shares = 0
    total_cost = 0.0
    total_mv = 0.0

    for lot in stock.get("lots", []):
        shares = int(lot["shares"])
        entry = float(lot["entryPrice"])
        cost = round(shares * entry, 2)
        mv = round(shares * price, 2)
        pnl = round(mv - cost, 2)
        pnl_pct = round((pnl / cost) * 100, 2) if cost > 0 else 0.0
        total_shares += shares
        total_cost += cost
        total_mv += mv
        lots_out.append(
            {
                "id": lot.get("id") or f"{stock['code']}-{len(lots_out)+1}",
                "shares": shares,
                "entryPrice": round(entry, 4),
                "cost": round(cost),
                "marketValue": round(mv),
                "pnl": round(pnl),
                "pnlPct": pnl_pct,
                "note": lot.get("note", ""),
            }
        )

    avg_cost = round(total_cost / total_shares, 4) if total_shares > 0 else 0.0
    total_pnl = round(total_mv - total_cost, 2)
    total_pnl_pct = round((total_pnl / total_cost) * 100, 2) if total_cost > 0 else 0.0
    day_pnl = round(total_shares * change, 2)
    breakeven_gain_pct = (
        round(((avg_cost - price) / price) * 100, 1)
        if price > 0 and price < avg_cost
        else 0.0
    )

    est_annual_div_hkd = float(snap.get("estAnnualDivHkd", 0) or 0)
    est_annual_income = round(total_shares * est_annual_div_hkd)
    div_yield_pct = round((est_annual_div_hkd / price) * 100, 2) if price > 0 else 0.0
    yield_on_cost_pct = round((est_annual_div_hkd / avg_cost) * 100, 2) if avg_cost > 0 else 0.0

    return {
        "code": stock["code"],
        "yahooSymbol": stock["yahooSymbol"],
        "name": stock["name"],
        "nameEn": stock.get("nameEn", ""),
        "sector": stock.get("sector", "其他"),
        "price": round(price, 3),
        "change": round(change, 3),
        "changePct": round(change_pct, 3),
        "quoteSource": live_quote["source"] if live_quote else "本地快照數據",
        "fiftyTwoWeekHigh": live_quote.get("fiftyTwoWeekHigh") if live_quote else None,
        "fiftyTwoWeekLow": live_quote.get("fiftyTwoWeekLow") if live_quote else None,
        "sparkline": live_quote.get("sparkline", []) if live_quote else [],
        "pe": snap.get("pe"),
        "pb": snap.get("pb"),
        "exDivDate": snap.get("exDivDate", "N/A"),
        "lastDividend": snap.get("lastDividend", "N/A"),
        "estAnnualDivHkd": est_annual_div_hkd,
        "estAnnualIncomeHkd": est_annual_income,
        "divYieldPct": div_yield_pct,
        "yieldOnCostPct": yield_on_cost_pct,
        "totalShares": total_shares,
        "avgCost": avg_cost,
        "totalCost": round(total_cost),
        "marketValue": round(total_mv),
        "pnl": round(total_pnl),
        "pnlPct": total_pnl_pct,
        "dayPnl": round(day_pnl),
        "breakevenGainPct": breakeven_gain_pct,
        "lots": lots_out,
        "weightPct": 0.0,  # Populated once total portfolio MV is summed
    }


def quant_analyze_stock(pos: dict[str, Any], news: list[dict[str, Any]]) -> dict[str, Any]:
    """Deterministic multi-factor quantitative + sentiment evaluation fallback."""
    bench = SECTOR_BENCHMARKS.get(pos["sector"], {"pe": 12.0, "pb": 1.2, "yield": 3.5})
    pe = pos.get("pe") or bench["pe"]
    pb = pos.get("pb") or bench["pb"]
    div_yield = pos.get("divYieldPct", 0.0)
    yoc = pos.get("yieldOnCostPct", 0.0)
    pnl_pct = pos["pnlPct"]
    weight = pos["weightPct"]

    score = 62
    if pe <= bench["pe"] * 0.9:
        score += 10
    elif pe >= bench["pe"] * 1.25:
        score -= 8
    if pb <= bench["pb"] * 0.9:
        score += 6
    elif pb >= bench["pb"] * 1.25:
        score -= 5
    if div_yield >= 5.0:
        score += 10
    elif div_yield >= 3.5:
        score += 5
    elif div_yield == 0:
        score -= 4

    pos_news = sum(1 for n in news if n.get("sentiment") == "positive")
    neg_news = sum(1 for n in news if n.get("sentiment") == "negative")
    score += (pos_news - neg_news) * 3

    if pnl_pct < -50:
        score -= 8
    elif pnl_pct > 25:
        score += 4

    score = max(28, min(94, int(round(score))))

    if weight >= 25 and pnl_pct >= 60:
        rating, rating_code = "核心持有・適度鎖利", "core_hold"
    elif score >= 78:
        rating, rating_code = "核心持有", "core_hold"
    elif score >= 68:
        rating, rating_code = "逢低吸納", "buy"
    elif score >= 54:
        rating, rating_code = "謹慎持有", "hold"
    elif pnl_pct <= -60:
        rating, rating_code = "深度檢討", "review"
    else:
        rating, rating_code = "觀察減持", "trim"

    if pos["sector"] in ("公用事業", "內銀金融", "電訊營運") and pb <= 1.9:
        risk_level = "中低" if weight < 15 else "中"
    elif pos["sector"] in ("科技與電動車", "互聯網醫療") or abs(pnl_pct) > 50:
        risk_level = "中高" if pos["code"] != "09927.HK" else "高"
    else:
        risk_level = "中"

    sentiment = (
        "positive" if pos_news > neg_news
        else "negative" if neg_news > pos_news
        else "neutral"
    )

    news_note = (
        f"今日聚合 {len(news)} 則相關新聞，情緒整體偏向{'利好' if sentiment=='positive' else '謹慎' if sentiment=='negative' else '中性'}。"
        if news
        else "今日暫無重大突發個股新聞，股價主要跟隨大市及板塊資金流向波動。"
    )

    if pnl_pct >= 30 and weight >= 20:
        pos_strategy = (
            f"此股佔總組合高達 {weight:.1f}%，帳面已錄得 +{pnl_pct:.1f}% 豐厚盈利（成本股息率約 {yoc:.1f}%）。"
            f"建議作為核心收息壓艙石繼續持有，但避免再追高加倉，若升勢過急可分階段沽出 10%–15% 鎖定利潤並分散單一持股風險。"
        )
    elif pnl_pct >= 10:
        pos_strategy = (
            f"現價高於平均成本 HK${pos['avgCost']:.3f}（帳面 +{pnl_pct:.1f}%），具備良好安全邊際與約 {yoc:.1f}% 成本股息率。"
            f"建議續抱收息，利用除息後回調再評估是否微調倉位。"
        )
    elif pnl_pct >= -25:
        pos_strategy = (
            f"現價較成本 HK${pos['avgCost']:.3f} 輕微浮虧 {pnl_pct:.1f}%（需升約 {pos['breakevenGainPct']:.1f}% 回本）。"
            f"跌幅仍屬可控範圍，建議以基本面業績及派息穩定度為依歸，暫以持有觀察為主。"
        )
    else:
        pos_strategy = (
            f"現價較歷史入市成本 HK${pos['avgCost']:.3f} 深度折讓 {pnl_pct:.1f}%（純靠股價回本需升 {pos['breakevenGainPct']:.1f}%），"
            f"現佔組合比重 {weight:.1f}%。切忌盲目攤平，建議以現價估值重新審視機會成本，逢反彈檢討是否換馬至盈利能見度更高的核心資產。"
        )

    return {
        "engine": "量化多因子評估模型",
        "rating": rating,
        "ratingCode": rating_code,
        "score": score,
        "riskLevel": risk_level,
        "sentiment": sentiment,
        "headlineVerdict": f"估值 {pe:.2f}x PE / {pb:.2f}x PB，現價股息率約 {div_yield:.1f}%，建議「{rating}」。",
        "fundamentals": (
            f"{pos['name']}屬{pos['sector']}板塊，現價 HK${pos['price']:.3f}（今日 {pos['changePct']:+.2f}%）。"
            f"目前持有 {pos['totalShares']:,} 股，市值 HK${pos['marketValue']:,}，佔投資組合 {weight:.1f}%。"
        ),
        "valuation": (
            f"現時市盈率 {pe:.2f} 倍（行業基準約 {bench['pe']:.1f} 倍）、市帳率 {pb:.2f} 倍（行業基準約 {bench['pb']:.2f} 倍）。"
            + (
                f"估算全年派息約 HK${pos['estAnnualIncomeHkd']:,}，現價股息率 {div_yield:.2f}%，按你入市成本計算的股息率（YoC）達 {yoc:.2f}%。"
                if est_has_div(pos)
                else "現階段不派發常規現金股息，回報主要依賴盈利增長與估值重估。"
            )
        ),
        "newsImpact": news_note,
        "positionStrategy": pos_strategy,
        "catalysts": [
            f"估值處於 {pe:.1f}x PE 水平，具備板塊修復或資金輪動空間",
            "高息防禦或股份回購政策有助支撐中長線股價底部" if div_yield >= 3 else "業務轉型及盈利增速超預期將帶動估值重估",
        ],
        "risks": [
            "宏觀利率、人民幣匯率及港股整體流動性波動風險",
            f"單一持倉佔比 {weight:.1f}%，需留意倉位集中風險" if weight >= 15 else "行業競爭加劇或盈利增長不及預期風險",
        ],
        "keyLevels": {
            "support": f"HK${round(pos['price'] * 0.93, 2):.2f}",
            "resistance": f"HK${round(pos['price'] * 1.08, 2):.2f}",
            "targetConsensus": f"HK${round(pos['price'] * (1.12 if score >= 65 else 1.04), 2):.2f}",
        },
    }


def est_has_div(pos: dict[str, Any]) -> bool:
    return float(pos.get("estAnnualDivHkd", 0) or 0) > 0


def gemini_analyze_stock(
    api_key: str,
    model: str,
    pos: dict[str, Any],
    news: list[dict[str, Any]],
    report_date: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]] | None:
    """Use Gemini REST API to generate structured HK Traditional Chinese daily analysis."""
    news_lines = "\n".join(
        f"- [{idx+1}] ({n.get('publishedAt','')}, {n.get('source','')}) {n.get('title','')}"
        for idx, n in enumerate(news[:6])
    ) or "- 今日未抓取到突發新聞，請結合該公司近期已知基本面與市場環境分析。"

    prompt = f"""你是一位資深香港持牌證券分析師與財富管理顧問。今天是 {report_date}。
請根據以下真實港股持倉數據與今日新聞，為客戶 Carl 撰寫【香港繁體中文（專業財經書面語）】的每日個股深度分析及評估。

【持倉資料】
- 股票：{pos['name']} ({pos['code']})｜行業：{pos['sector']}
- 現價：HK${pos['price']:.3f}（今日變動：{pos['change']:+.3f} / {pos['changePct']:+.2f}%）
- 持倉：{pos['totalShares']:,} 股（分 {len(pos['lots'])} 批買入），平均入市成本：HK${pos['avgCost']:.3f}
- 總成本：HK${pos['totalCost']:,}｜現市值：HK${pos['marketValue']:,}｜佔組合比重：{pos['weightPct']:.2f}%
- 帳面盈虧：HK${pos['pnl']:+,} ({pos['pnlPct']:+.2f}%)｜回本所需升幅：{pos['breakevenGainPct']:.1f}%
- 估值：市盈率 {pos.get('pe')} 倍｜市帳率 {pos.get('pb')} 倍
- 股息：最近除息日 {pos.get('exDivDate')}｜對上一次股息 {pos.get('lastDividend')}｜現價估算股息率 {pos.get('divYieldPct')}%｜成本股息率 {pos.get('yieldOnCostPct')}%

【今日聚合相關新聞】
{news_lines}

請嚴格回傳 JSON 物件（不要任何 markdown 圍欄），欄位如下：
{{
  "rating": "核心持有 | 逢低吸納 | 謹慎持有 | 逢高減持 | 深度檢討 (五選一或簡短補充)",
  "ratingCode": "core_hold | buy | hold | trim | review",
  "score": 0到100整數,
  "riskLevel": "低 | 中低 | 中 | 中高 | 高",
  "sentiment": "positive | neutral | negative",
  "headlineVerdict": "一句精準總結（35字內）",
  "fundamentals": "基本面與業務近況分析（80-130字）",
  "valuation": "估值、派息與安全邊際評估（80-120字）",
  "newsImpact": "今日新聞綜合解讀及短線影響（70-120字）",
  "positionStrategy": "針對 Carl 真實入市成本與倉位佔比的具體操作建議（90-140字）",
  "catalysts": ["催化劑1", "催化劑2", "催化劑3"],
  "risks": ["風險1", "風險2", "風險3"],
  "keyLevels": {{
    "support": "HK$XX.XX",
    "resistance": "HK$XX.XX",
    "targetConsensus": "HK$XX.XX"
  }},
  "newsSentiments": [
    {{"index": 1, "sentiment": "positive | neutral | negative", "impact": "25字內一句點評該新聞對股價影響"}}
  ]
}}"""

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{urllib.parse.quote(model)}:generateContent?key={urllib.parse.quote(api_key)}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.35,
            "responseMimeType": "application/json",
        },
    }
    try:
        resp = http_post_json(url, payload, timeout=45)
        text = resp["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)

        updated_news = [dict(n) for n in news]
        for item in parsed.get("newsSentiments") or []:
            idx = int(item.get("index", 0)) - 1
            if 0 <= idx < len(updated_news):
                if item.get("sentiment") in ("positive", "neutral", "negative"):
                    updated_news[idx]["sentiment"] = item["sentiment"]
                if item.get("impact"):
                    updated_news[idx]["impact"] = str(item["impact"])

        analysis = {
            "engine": f"Gemini AI ({model})",
            "rating": parsed.get("rating", "謹慎持有"),
            "ratingCode": parsed.get("ratingCode", "hold"),
            "score": max(1, min(100, int(parsed.get("score", 65)))),
            "riskLevel": parsed.get("riskLevel", "中"),
            "sentiment": parsed.get("sentiment", "neutral"),
            "headlineVerdict": parsed.get("headlineVerdict", ""),
            "fundamentals": parsed.get("fundamentals", ""),
            "valuation": parsed.get("valuation", ""),
            "newsImpact": parsed.get("newsImpact", ""),
            "positionStrategy": parsed.get("positionStrategy", ""),
            "catalysts": (parsed.get("catalysts") or [])[:3],
            "risks": (parsed.get("risks") or [])[:3],
            "keyLevels": parsed.get("keyLevels") or {},
        }
        return analysis, updated_news
    except Exception as exc:
        print(f"[warn] Gemini analysis failed for {pos['code']}: {exc}", file=sys.stderr)
        return None


def build_portfolio_summary(
    stocks_out: list[dict[str, Any]],
    portfolio_meta: dict[str, Any],
    report_date: str,
    now_str: str,
    engine_label: str,
    prev_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    total_cost = sum(s["totalCost"] for s in stocks_out)
    total_mv = sum(s["marketValue"] for s in stocks_out)
    total_pnl = total_mv - total_cost
    total_pnl_pct = round((total_pnl / total_cost) * 100, 3) if total_cost else 0.0
    day_pnl = sum(s["dayPnl"] for s in stocks_out)
    prev_mv = total_mv - day_pnl
    day_pnl_pct = round((day_pnl / prev_mv) * 100, 3) if prev_mv else 0.0
    est_annual_div = sum(s["estAnnualIncomeHkd"] for s in stocks_out)
    est_div_yield = round((est_annual_div / total_mv) * 100, 2) if total_mv else 0.0
    est_yoc = round((est_annual_div / total_cost) * 100, 2) if total_cost else 0.0

    # Market-value weighted PE & PB
    weighted_pe_num = sum(s["marketValue"] * float(s["pe"]) for s in stocks_out if s.get("pe"))
    weighted_pe_den = sum(s["marketValue"] for s in stocks_out if s.get("pe"))
    avg_pe = round(weighted_pe_num / weighted_pe_den, 2) if weighted_pe_den else 0.0

    weighted_pb_num = sum(s["marketValue"] * float(s["pb"]) for s in stocks_out if s.get("pb"))
    weighted_pb_den = sum(s["marketValue"] for s in stocks_out if s.get("pb"))
    avg_pb = round(weighted_pb_num / weighted_pb_den, 2) if weighted_pb_den else 0.0

    # Sector allocation
    sector_map: dict[str, dict[str, Any]] = {}
    for s in stocks_out:
        sec = s["sector"]
        if sec not in sector_map:
            sector_map[sec] = {"sector": sec, "marketValue": 0, "cost": 0, "pnl": 0, "count": 0}
        sector_map[sec]["marketValue"] += s["marketValue"]
        sector_map[sec]["cost"] += s["totalCost"]
        sector_map[sec]["pnl"] += s["pnl"]
        sector_map[sec]["count"] += 1

    sectors = sorted(sector_map.values(), key=lambda x: x["marketValue"], reverse=True)
    for sec in sectors:
        sec["weightPct"] = round((sec["marketValue"] / total_mv) * 100, 2) if total_mv else 0.0

    # Risk diagnostics
    top_stock = max(stocks_out, key=lambda x: x["weightPct"]) if stocks_out else None
    finance_weight = sum(
        s["weightPct"] for s in stocks_out if "銀行" in s["sector"] or "金融" in s["sector"]
    )
    deep_loss_stocks = [s for s in stocks_out if s["pnlPct"] <= -45]
    top_gainer_today = max(stocks_out, key=lambda x: x["changePct"]) if stocks_out else None
    top_loser_today = min(stocks_out, key=lambda x: x["changePct"]) if stocks_out else None

    alerts = []
    if top_stock and top_stock["weightPct"] >= 25:
        alerts.append(
            {
                "level": "warning",
                "title": f"單一持股高度集中：{top_stock['name']} 佔比 {top_stock['weightPct']:.1f}%",
                "detail": f"現市值 HK${top_stock['marketValue']:,}，貢獻組合絕大部分利潤（HK${top_stock['pnl']:+,}），建議留意單一公司與息口週期風險。",
            }
        )
    if finance_weight >= 50:
        alerts.append(
            {
                "level": "warning",
                "title": f"金融銀行板塊合計佔比達 {finance_weight:.1f}%",
                "detail": "匯豐控股與三大國有內銀（中行、工行、建行）為組合核心現金流引擎，但行業高度相關，降息週期或信貸波動會同步影響組合表現。",
            }
        )
    if deep_loss_stocks:
        names = "、".join(f"{s['name']}({s['pnlPct']:.1f}%)" for s in deep_loss_stocks)
        alerts.append(
            {
                "level": "info",
                "title": f"{len(deep_loss_stocks)} 隻歷史高位持倉深度浮虧",
                "detail": f"{names} 合計市值佔比約 {sum(s['weightPct'] for s in deep_loss_stocks):.1f}%，對總組合拖累有限，但宜趁反彈作紀律檢討。",
            }
        )

    cio_brief = (
        f"截至 {now_str}，Carl 投資組合總市值 HK${total_mv:,}，總帳面盈利 HK${total_pnl:+,}（{total_pnl_pct:+.2f}%），"
        f"今日組合變動 HK${day_pnl:+,}（{day_pnl_pct:+.3f}%）。"
        f"組合核心由高息銀行股（金融佔比 {finance_weight:.1f}%）及公用事業支撐，估算全年現金股息約 HK${est_annual_div:,}（現價股息率 {est_div_yield:.2f}%，成本股息率 {est_yoc:.2f}%）。"
        + (
            f"今日領漲個股為{top_gainer_today['name']}（{top_gainer_today['changePct']:+.2f}%），"
            f"受壓較大為{top_loser_today['name']}（{top_loser_today['changePct']:+.2f}%）。"
            if top_gainer_today and top_loser_today
            else ""
        )
    )

    return {
        "portfolioName": portfolio_meta.get("portfolioName", "Carl"),
        "currency": portfolio_meta.get("currency", "HKD"),
        "reportDate": report_date,
        "updatedAt": now_str,
        "analysisEngine": engine_label,
        "stockCount": len(stocks_out),
        "lotCount": sum(len(s["lots"]) for s in stocks_out),
        "totalCost": total_cost,
        "totalMarketValue": total_mv,
        "totalPnl": total_pnl,
        "totalPnlPct": total_pnl_pct,
        "dayPnl": day_pnl,
        "dayPnlPct": day_pnl_pct,
        "avgPe": avg_pe,
        "avgPb": avg_pb,
        "estAnnualDividendHkd": est_annual_div,
        "estDivYieldPct": est_div_yield,
        "estYieldOnCostPct": est_yoc,
        "financeWeightPct": round(finance_weight, 2),
        "sectors": sectors,
        "riskAlerts": alerts,
        "cioBrief": cio_brief,
    }


def send_telegram_digest(summary: dict[str, Any], stocks: list[dict[str, Any]]) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return
    top_movers = sorted(stocks, key=lambda x: abs(x["changePct"]), reverse=True)[:4]
    mover_lines = "\n".join(
        f"• {s['name']} ({s['code']}): HK${s['price']:.2f} ({s['changePct']:+.2f}%)｜評級：{s['analysis']['rating']}"
        for s in top_movers
    )
    msg = (
        f"📊 *Carl 港股投資組合日報* ({summary['reportDate']})\n\n"
        f"總市值：HK${summary['totalMarketValue']:,}\n"
        f"總利潤：HK${summary['totalPnl']:+,} ({summary['totalPnlPct']:+.2f}%)\n"
        f"今日變動：HK${summary['dayPnl']:+,} ({summary['dayPnlPct']:+.3f}%)\n"
        f"估算年息：HK${summary['estAnnualDividendHkd']:,} ({summary['estDivYieldPct']:.2f}%)\n\n"
        f"🔥 *今日焦點異動*\n{mover_lines}"
    )
    try:
        http_post_json(
            f"https://api.telegram.org/bot{token}/sendMessage",
            {"chat_id": chat_id, "text": msg, "parse_mode": "Markdown"},
            timeout=15,
        )
    except Exception as exc:
        print(f"[warn] Telegram digest failed: {exc}", file=sys.stderr)


def run_update(
    offline: bool = False,
    recalc_only: bool = False,
    report_date_override: str | None = None,
) -> dict[str, Any]:
    PUBLIC_DATA_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    portfolio = json.loads(PORTFOLIO_PATH.read_text(encoding="utf-8"))
    existing_latest = (
        json.loads(LATEST_PATH.read_text(encoding="utf-8"))
        if LATEST_PATH.exists()
        else None
    )
    existing_by_code = {
        s["code"]: s for s in (existing_latest or {}).get("stocks", [])
    }

    now = dt.datetime.now(HKT)
    report_date = report_date_override or now.strftime("%Y-%m-%d")
    now_str = now.strftime("%Y-%m-%d %H:%M HKT")

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    gemini_model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()

    live_quotes_ok = 0
    live_news_ok = 0
    ai_used_count = 0

    # Step 1: Compute metrics & optionally fetch live quotes
    positions: list[dict[str, Any]] = []
    for stock in portfolio["stocks"]:
        live_quote = None
        if not offline and not recalc_only:
            live_quote = fetch_yahoo_quote(stock["yahooSymbol"])
            if live_quote:
                live_quotes_ok += 1
        pos = compute_position_metrics(stock, live_quote)
        positions.append(pos)

    total_mv = sum(p["marketValue"] for p in positions)
    for pos in positions:
        pos["weightPct"] = round((pos["marketValue"] / total_mv) * 100, 2) if total_mv else 0.0

    # Step 2: Fetch news & run analysis per stock
    stocks_out: list[dict[str, Any]] = []
    for stock_cfg, pos in zip(portfolio["stocks"], positions):
        prev_stock = existing_by_code.get(pos["code"], {})
        news: list[dict[str, Any]] = []

        if not offline and not recalc_only:
            news = fetch_google_news_hk(stock_cfg.get("newsQueries") or [stock_cfg["name"]], limit=5)
            if news:
                live_news_ok += 1

        if not news:
            news = prev_stock.get("news", [])

        analysis = None
        if recalc_only and prev_stock.get("analysis"):
            analysis = prev_stock["analysis"]
        elif api_key and not offline and not recalc_only:
            ai_result = gemini_analyze_stock(api_key, gemini_model, pos, news, report_date)
            if ai_result:
                analysis, news = ai_result
                ai_used_count += 1

        if analysis is None:
            if offline and prev_stock.get("analysis"):
                analysis = prev_stock["analysis"]
            else:
                analysis = quant_analyze_stock(pos, news)

        pos["news"] = news
        pos["analysis"] = analysis
        stocks_out.append(pos)

    # Sort default order by market value descending
    stocks_out.sort(key=lambda x: x["marketValue"], reverse=True)

    engine_label = (
        f"Gemini AI ({gemini_model})"
        if ai_used_count > 0
        else (
            existing_latest.get("summary", {}).get("analysisEngine", "量化多因子評估模型")
            if (offline or recalc_only) and existing_latest
            else "量化多因子評估模型（填入 GEMINI_API_KEY 可啟用深度 AI）"
        )
    )

    summary = build_portfolio_summary(
        stocks_out, portfolio, report_date, now_str, engine_label
    )

    # Flatten daily news feed sorted by date desc
    all_news = []
    for s in stocks_out:
        for n in s.get("news", []):
            all_news.append(
                {
                    **n,
                    "stockCode": s["code"],
                    "stockName": s["name"],
                    "sector": s["sector"],
                    "weightPct": s["weightPct"],
                }
            )
    all_news.sort(key=lambda x: x.get("publishedAt", ""), reverse=True)

    output = {
        "schemaVersion": "1.0",
        "meta": {
            "reportDate": report_date,
            "updatedAt": now_str,
            "liveQuotesFetched": live_quotes_ok,
            "liveNewsFetched": live_news_ok,
            "aiAnalyzedStocks": ai_used_count,
            "mode": "recalc" if recalc_only else ("offline" if offline else "online"),
        },
        "summary": summary,
        "stocks": stocks_out,
        "newsFeed": all_news,
    }

    LATEST_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    hist_path = HISTORY_DIR / f"{report_date}.json"
    hist_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    # Update index.json for date archive switcher
    dates = sorted(
        [p.stem for p in HISTORY_DIR.glob("*.json")],
        reverse=True,
    )
    INDEX_PATH.write_text(
        json.dumps(
            {
                "latestDate": report_date,
                "updatedAt": now_str,
                "availableDates": dates[:60],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    if not offline and not recalc_only:
        send_telegram_digest(summary, stocks_out)

    print(
        f"[ok] Updated {report_date} | MV: HK${summary['totalMarketValue']:,} "
        f"| Live quotes: {live_quotes_ok}/{len(stocks_out)} "
        f"| Live news: {live_news_ok}/{len(stocks_out)} | AI: {ai_used_count}"
    )
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Update Carl's HKEX portfolio daily data.")
    parser.add_argument("--offline", action="store_true", help="Skip external network requests.")
    parser.add_argument("--recalc-only", action="store_true", help="Recalculate portfolio math preserving existing news & analysis.")
    parser.add_argument("--date", type=str, default=None, help="Override report date (YYYY-MM-DD).")
    args = parser.parse_args()
    run_update(offline=args.offline, recalc_only=args.recalc_only, report_date_override=args.date)


if __name__ == "__main__":
    main()
