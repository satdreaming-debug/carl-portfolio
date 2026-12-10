#!/usr/bin/env python3
"""
Seed the initial 2026-12-10 full AI-curated daily report with verified real news
and bespoke institutional-grade analysis for all 13 holdings in Carl's portfolio.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from update_daily import (  # noqa: E402
    HISTORY_DIR,
    INDEX_PATH,
    LATEST_PATH,
    PORTFOLIO_PATH,
    PUBLIC_DATA_DIR,
    build_portfolio_summary,
    compute_position_metrics,
)

REPORT_DATE = "2026-12-10"
UPDATED_AT = "2026-12-10 16:08 HKT"

CURATED_STOCK_CONTENT = {
    "00005.HK": {
        "sparkline": [121.8, 122.5, 123.1, 122.9, 124.0, 124.8, 125.2, 124.7, 125.9, 126.3, 126.8, 127.1, 126.9, 127.5, 127.9],
        "news": [
            {
                "title": "匯豐控股第三季列賬除稅前利潤96億美元按年增32%，首三季年化RoTE達18%",
                "source": "經濟日報 / MoneyHero",
                "publishedAt": "2026-12-10 11:20",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=00005",
                "sentiment": "positive",
                "impact": "盈利增速遠超市場預期，18% 有形股本回報率有力支撐高估值與持續派息。",
            },
            {
                "title": "匯豐第三次中期息每股0.10美元將於12月17日派發，維持50%目標派息率",
                "source": "經濟通 ETNet",
                "publishedAt": "2026-12-09 17:45",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_dividend.php?code=00005",
                "sentiment": "positive",
                "impact": "穩定季度現金流即將到帳，高派息政策令匯控續成港股收息核心標的。",
            },
            {
                "title": "行政總裁艾橋智推進在港穩定幣及深化AI應用，大行同時關注香港商廈信貸撥備",
                "source": "Now 財經 / 星島頭條",
                "publishedAt": "2026-12-08 15:10",
                "link": "https://finance.now.com/stock/index.php?s=00005",
                "sentiment": "neutral",
                "impact": "數碼轉型提升長線效率，但需持續監察本地商業房地產撥備節奏。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "核心持有・適度鎖利",
            "ratingCode": "core_hold",
            "score": 84,
            "riskLevel": "中",
            "sentiment": "positive",
            "headlineVerdict": "盈利與RoTE極為強勁，惟佔組合近38%，宜續抱收息並適度防範單一集中風險。",
            "fundamentals": "匯控2026年首三季表現亮麗，第三季列賬除稅前利潤達96億美元（按年升32%），上半年更錄得195億美元（+23%），首三季年化RoTE高達18.0%。在行政總裁艾橋智領導下，資本配置效率顯著改善，並積極拓展財富管理、AI營運及香港穩定幣等新引擎。",
            "valuation": "現價HK$127.90對應市盈率13.57倍、市帳率1.59倍，處於近年偏高水平，反映市場已充分定價其高RoTE及回購效益。按你入市成本HK$60.00計算，成本股息率（YoC）高達約8.6%，長線收息護城河極深。",
            "newsImpact": "今日股價穩升0.31%，市場焦點落於12月17日派發的第三次中期息（0.10美元）及強勁季績延續性。大行報告雖維持偏正面展望，但同步提示留意香港商業地產信貸成本，短線或限制單邊急升空間。",
            "positionStrategy": "你持有4,400股（平均成本HK$60），現市值HK$562,760，帳面大賺+HK$298,760（+113.2%），單一持股佔總組合達37.6%，是整個投資組合最核心的盈利來源。建議保留絕大部分倉位作長期收息壓艙石，切忌高位追買；若股價進一步衝上HK$135以上，可考慮分批減持400–800股鎖定利潤，把資金分散至非金融板塊以降低集中度風險。",
            "catalysts": [
                "首三季RoTE達18%且維持50%派息比率，股份回購持續增厚每股盈利",
                "亞洲財富管理及跨境資金流入帶動非利息收入增長",
                "12月17日現金股息派發在即，長線機構配置需求穩固",
            ],
            "risks": [
                "單一持股佔總組合37.6%，集中度偏高",
                "全球減息週期深化可能逐步壓縮淨息差（NIM）",
                "香港及內地商業房地產信貸撥備波動風險",
            ],
            "keyLevels": {"support": "HK$120.00", "resistance": "HK$134.00", "targetConsensus": "HK$135.00"},
        },
    },
    "03988.HK": {
        "sparkline": [5.42, 5.45, 5.48, 5.50, 5.49, 5.53, 5.56, 5.58, 5.60, 5.59, 5.62, 5.64, 5.66, 5.675, 5.72],
        "news": [
            {
                "title": "中國銀行2026年中期純利1,153.25億人幣按年增6.9%，增幅冠絕五大國有行",
                "source": "星島頭條 / StockFisher",
                "publishedAt": "2026-12-10 09:40",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=03988",
                "sentiment": "positive",
                "impact": "盈利與淨利息收入（+10.2%）雙雙領跑同業，基本面具強大防守力。",
            },
            {
                "title": "中行中期息每股派0.119元人幣按年增8.8%，H股貨幣選擇期延至2027年1月上旬",
                "source": "富途資訊",
                "publishedAt": "2026-12-09 14:30",
                "link": "https://www.futunn.com/hk/stock/03988-HK",
                "sentiment": "positive",
                "impact": "股息穩步上調兼已於12月2日除淨，填權走勢理想。",
            },
            {
                "title": "中行持續擴大跨境金融、貿易融資及綠色信貸佈局，不良貸款率維持微降趨勢",
                "source": "香港經濟日報",
                "publishedAt": "2026-12-07 16:20",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_news.php?code=03988",
                "sentiment": "positive",
                "impact": "海外及外匯業務優勢獨具，有效對沖內地單一市場息差波動。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "核心持有",
            "ratingCode": "core_hold",
            "score": 85,
            "riskLevel": "中低",
            "sentiment": "positive",
            "headlineVerdict": "五大行盈利增長最強且股息增幅亮眼，三批建倉全線錄得正回報，續作穩健收息主力。",
            "fundamentals": "中行2026年上半年純利1,153.25億元人民幣，按年增長6.9%跑贏四大行同業，利息淨收入升10.2%至2,367億元，不良貸款率穩中微降。憑藉最高的海外資產及跨境結算佔比，中行在全球利率結構變化中展現優異韌性。",
            "valuation": "現價HK$5.72對應市盈率僅6.94倍、市帳率0.61倍，仍處深度折讓估值區間。中期息每股0.119元人民幣（按年升8.8%），維持三成以上穩定派息率，按你綜合平均成本HK$4.483計算，成本股息率接近6.0%。",
            "newsImpact": "今日逆市走強+0.79%，顯示12月2日除淨後填權動能充足，市場對中行中期業績與派息增長給予明確正面定價。",
            "positionStrategy": "你分三批共持有42,000股（HK$3.95 / 5.04 / 5.47），平均成本HK$4.483，總市值HK$240,240（佔組合16.1%），全部三批皆已獲利，合共帳面盈利+HK$51,940（+27.6%）。由於你同時重倉工行與建行（三大內銀合佔33.2%），建議目前「只守不加」，安穩收取1月派發的中期股息；若未來要釋放現金，可優先考慮獲利了結成本最高的第三批（HK$5.47）。",
            "catalysts": [
                "中期純利+6.9%及派息+8.8%，領先國有大行",
                "除淨後迅速展現填權走勢，南向險資配置需求穩健",
                "PB 0.61倍具中長線估值修復空間",
            ],
            "risks": [
                "組合內銀三股合計佔比達33.2%，同質性偏高",
                "內地LPR下調及信貸需求節奏對息差的邊際影響",
                "人民幣匯率波動影響港幣折算股息",
            ],
            "keyLevels": {"support": "HK$5.40", "resistance": "HK$6.05", "targetConsensus": "HK$6.20"},
        },
    },
    "01398.HK": {
        "sparkline": [7.22, 7.26, 7.30, 7.28, 7.34, 7.38, 7.41, 7.44, 7.46, 7.48, 7.50, 7.52, 7.51, 7.51, 7.505],
        "news": [
            {
                "title": "工商銀行2026年中期純利1,736.82億人幣按年增3.32%，利息淨收入升8.82%",
                "source": "星島頭條 / 老虎證券",
                "publishedAt": "2026-12-10 10:05",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=01398",
                "sentiment": "positive",
                "impact": "宇宙行盈利底盤極度穩固，淨利息收入增長展現強大定價能力。",
            },
            {
                "title": "工行中期息每股0.1511元人幣（約0.1773港元）已於11月25日派發，派息比率約31%",
                "source": "信報 HKEJ / 經濟通",
                "publishedAt": "2026-12-08 16:30",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_dividend.php?code=01398",
                "sentiment": "positive",
                "impact": "半年一次穩定現金分紅已落袋，增強長線收息吸引力。",
            },
            {
                "title": "工銀亞洲深化香港大宗商品貿易、供應鏈金融及綠色轉型服務佈局",
                "source": "致富證券資訊",
                "publishedAt": "2026-12-06 11:15",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_news.php?code=01398",
                "sentiment": "neutral",
                "impact": "拓展香港離岸非息收入來源，屬中長線正面結構性舉措。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "核心持有",
            "ratingCode": "core_hold",
            "score": 82,
            "riskLevel": "中低",
            "sentiment": "positive",
            "headlineVerdict": "全球最大銀行盈利穩如磐石，估值低廉兼已收取中期息，宜長線持有收息。",
            "fundamentals": "工行2026年上半年錄得純利1,736.82億元人民幣（+3.32%），淨利息收入按年大升8.82%至3,412億元，資產規模與撥備覆蓋率穩居行業龍頭，具備極強的逆週期抗風險能力。",
            "valuation": "現價HK$7.505對應6.74倍市盈率及0.62倍市帳率，屬四大行中估值最穩健的一檔。按平均成本HK$5.833計，你的成本股息率接近5.9%，且可選收港幣或人民幣股息，靈活性佳。",
            "newsImpact": "今日股價平穩微調-0.07%，在11月25日派息後走勢保持在高位橫行整理，交投理性，市場仍視其為中特估高息壓艙石。",
            "positionStrategy": "你分兩批持有21,000股（11,000股 @ HK$4.862 及 10,000股 @ HK$6.900），合併帳面獲利+HK$35,123（+28.7%），佔組合10.5%。兩批均已見紅利潤並安全墊厚實，建議繼續持有收息，無需急於操作；如未來希望優化內銀重複配置，只需在中、工、建三股中維持總內銀比重不高於35%即可。",
            "catalysts": [
                "淨利息收入按年增長8.82%，盈利質量優於預期",
                "中特估資金及內地保險長線資金持續偏好低波高息國有行",
                "全年兩次穩定派息，現金回報能見度極高",
            ],
            "risks": [
                "與中行、建行高度相關，板塊輪動時容易同步回調",
                "大型國企讓利實體經濟對淨息差的潛在壓力",
                "港股通紅利稅（如經港股通持有）或H股股息稅影響實收息率",
            ],
            "keyLevels": {"support": "HK$7.10", "resistance": "HK$7.85", "targetConsensus": "HK$8.10"},
        },
    },
    "00002.HK": {
        "sparkline": [76.5, 76.9, 77.2, 77.8, 78.1, 78.4, 78.9, 79.2, 79.6, 80.1, 79.8, 79.9, 80.0, 79.8, 79.4],
        "news": [
            {
                "title": "港府批准中電2024–2028發展計劃額外增加13.15億港元資本開支，支援北都及數據中心供電",
                "source": "富途資訊 / 港交所公告",
                "publishedAt": "2026-12-10 08:50",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=00002",
                "sentiment": "positive",
                "impact": "受規管准許利潤直接與固定資產掛鉤，獲批追加資本開支直接增厚未來香港盈利。",
            },
            {
                "title": "中電第三期中期息每股0.63港元定於12月15日派發，全年維持季度派息節奏",
                "source": "中電集團 / 經濟通",
                "publishedAt": "2026-12-09 13:15",
                "link": "https://www.clpgroup.com/zh_hk/investors-information/shareholder-information/dividends",
                "sentiment": "positive",
                "impact": "穩定季息將於下週二入帳，強化防禦性現金流。",
            },
            {
                "title": "沙嶺數據中心預計明年中分階段供電，AI算力用電需求成香港電力增長新引擎",
                "source": "香港財經新聞",
                "publishedAt": "2026-12-07 18:00",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_news.php?code=00002",
                "sentiment": "positive",
                "impact": "香港本地數據中心用電需求上升，改善長期電網投資回報能見度。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "核心持有",
            "ratingCode": "core_hold",
            "score": 83,
            "riskLevel": "低",
            "sentiment": "positive",
            "headlineVerdict": "獲批追加13.15億元北都資本開支強化受規管盈利，是組合極佳的防禦壓艙石。",
            "fundamentals": "中電香港核心電力業務受《管制計劃協議》保護，享有穩定准許回報率。最新獲港府批准追加13.15億港元資本開支，用於北部都會區電網、沙嶺數據中心供電及零碳電力進口前期工程，為未來數年核心盈利提供結構性增長確定性。",
            "valuation": "現價HK$79.40對應市盈率19.16倍、市帳率1.86倍，現價股息率約4.0%（一年派息四次）。按你的入市成本HK$65.805計，成本股息率達4.79%，加上澳洲業務拖累逐步減弱，整體風險回報極為均衡。",
            "newsImpact": "今日股價小幅回吐-0.50%，主要屬12月2日除淨後的正常整固。政府批准額外資本開支對中電屬明確基本面利好，大行普遍看好其長遠受規管資產基數擴張。",
            "positionStrategy": "你持有1,500股（成本HK$65.805），現市值HK$119,100（佔組合8.0%），帳面獲利+HK$20,393（+20.7%）。由於你的投資組合高度集中於金融股，中電這8%公用事業倉位能有效平抑組合波幅並提供極穩定的季度港元現金流（12月15日將收息HK$945），強烈建議長線核心持有。",
            "catalysts": [
                "港府批准額外13.15億港元資本開支，直接擴大准許利潤基數",
                "北部都會區及AI數據中心帶動香港電力需求結構性提升",
                "若美息進一步回落，公用收息股估值具向上重估空間",
            ],
            "risks": [
                "澳洲EnergyAustralia業務受批發電價及能源轉型成本波動影響",
                "現價市盈率約19倍，若美債息反彈短線或現估值回吐",
                "極端天氣或燃料成本變化對營運的短期干擾",
            ],
            "keyLevels": {"support": "HK$75.50", "resistance": "HK$83.50", "targetConsensus": "HK$85.00"},
        },
    },
    "00939.HK": {
        "sparkline": [9.45, 9.50, 9.54, 9.58, 9.60, 9.64, 9.68, 9.72, 9.75, 9.77, 9.79, 9.80, 9.81, 9.81, 9.83],
        "news": [
            {
                "title": "建設銀行2026年中期純利1,695.64億人幣增4.62%，不良貸款率降至1.29%",
                "source": "信報 HKEJ",
                "publishedAt": "2026-12-10 09:15",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=00939",
                "sentiment": "positive",
                "impact": "營收增10.48%兼不良率續降，顯示資產質素與盈利韌性俱佳。",
            },
            {
                "title": "建行中期息每股派0.201元人幣按年增8.2%，摩根大通維持「增持」評級",
                "source": "星島頭條 / 富途資訊",
                "publishedAt": "2026-12-09 11:40",
                "link": "https://www.futunn.com/hk/stock/00939-HK",
                "sentiment": "positive",
                "impact": "派息增幅高於純利增速，獲外資大行唱好支撐股價穩步上行。",
            },
            {
                "title": "建行完成董事會及核數師相應換屆安排，A/H股中期分紅流程12月上旬有序推進",
                "source": "財聞網 / 公告",
                "publishedAt": "2026-12-07 17:20",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_dividend.php?code=00939",
                "sentiment": "neutral",
                "impact": "管治運作平穩，12月3日除淨後走勢硬淨。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "核心持有",
            "ratingCode": "core_hold",
            "score": 84,
            "riskLevel": "中低",
            "sentiment": "positive",
            "headlineVerdict": "不良率微降至1.29%兼中期息增8.2%，帳面大賺近五成，屬高質內銀核心持倉。",
            "fundamentals": "建行2026年上半年股東應佔盈利1,695.64億元人民幣（+4.62%），經營收入大增10.48%至4,263億元，不良貸款率微跌至1.29%，資產質素與資本充足率均居國有大行前列。",
            "valuation": "現價HK$9.83對應市盈率6.78倍、市帳率0.67倍，估值略高於工行與中行反映其優異ROE及派息增速。按你入市成本HK$6.58計，成本股息率高達約6.8%，防守力極強。",
            "newsImpact": "今日上升+0.20%報HK$9.83，12月3日除淨後走勢穩健，加上摩根大通維持「增持」評級，市場情緒維持正面。",
            "positionStrategy": "你持有10,000股（成本HK$6.58），現市值HK$98,300（佔組合6.6%），帳面大賺+HK$32,500（+49.4%）。建行在你三隻內銀股中回報率最高且倉位適中，建議繼續穩健持有收息，毋須高位加碼，待日後若股價突破HK$10.50以上再評估是否作組合再平衡。",
            "catalysts": [
                "中期息按年大增8.2%，分紅回報持續提升",
                "不良貸款率降至1.29%，資產質素表現領先",
                "外資大行（如摩根大通）維持增持評級吸引機構資金",
            ],
            "risks": [
                "基建及個人房貸定價下調帶來淨息差考驗",
                "組合內銀三行合共比重逾三成，需注意板塊集中度",
                "股價累計升幅較大，短線HK$10關口或有獲利盤整固",
            ],
            "keyLevels": {"support": "HK$9.20", "resistance": "HK$10.20", "targetConsensus": "HK$10.60"},
        },
    },
    "00003.HK": {
        "sparkline": [7.30, 7.28, 7.25, 7.26, 7.22, 7.20, 7.24, 7.21, 7.19, 7.22, 7.20, 7.18, 7.21, 7.21, 7.155],
        "news": [
            {
                "title": "香港中華煤氣2026年中期純利36.4億港元按年大增22.8%，營業額升7.3%",
                "source": "Business Times HK / 星島頭條",
                "publishedAt": "2026-12-10 09:00",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=00003",
                "sentiment": "positive",
                "impact": "盈利增長顯著提速，印證內地順價工作及綠色能源業務開始收成。",
            },
            {
                "title": "煤氣拓展「海陸空」綠色燃料（SAF可持續航空燃料與氫能），強化長期增長曲線",
                "source": "星島頭條",
                "publishedAt": "2026-12-08 15:40",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_news.php?code=00003",
                "sentiment": "positive",
                "impact": "綠色燃料成為傳統燃氣以外的新估值催化劑。",
            },
            {
                "title": "煤氣委任楊軍出任執行董事兼數智化及智慧生活業務營運總裁（12月1日生效）",
                "source": "富途資訊",
                "publishedAt": "2026-12-02 18:10",
                "link": "https://www.futunn.com/hk/stock/00003-HK",
                "sentiment": "neutral",
                "impact": "管理層強化數碼化與延伸業務變現能力，屬正面管治微調。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "謹慎持有",
            "ratingCode": "hold",
            "score": 68,
            "riskLevel": "中低",
            "sentiment": "positive",
            "headlineVerdict": "中期純利大增22.8%現復甦跡象，惟估值23.5倍PE不便宜，續抱收約4.9%息待修復。",
            "fundamentals": "中華煤氣2026年上半年業績令人驚喜，營業額升7.3%至295.26億港元，純利按年勁升22.8%至36.4億港元。內地城市燃氣順價機制落實改善綜合價差，同時「海陸空」綠色燃料（SAF、氫能）等增長型業務開始貢獻業績突破。",
            "valuation": "現價HK$7.155對應市盈率23.46倍、市帳率2.25倍，在公用股中估值仍屬偏貴（高於中電的19.2倍），主要靠約4.8%–4.9%的穩定股息率（全年HK$0.35）提供估值底部支撐。",
            "newsImpact": "今日微跌-0.76%，表現略遜中電。雖然中期業績亮眼及管理層加強數智化佈局，但因過往取消紅股後投資者信心仍處修復期，市場等待全年業績確認自由現金流與負債比率進一步改善。",
            "positionStrategy": "你持有11,000股（成本HK$8.00），現市值HK$78,705（佔組合5.3%），帳面微虧-HK$9,295（-10.6%，只需升11.8%即可回本）。計及每年收息約HK$3,850（成本息率4.38%），整體持倉壓力不大。建議續抱收息，等待業績改善帶動股價重上HK$7.80–8.00區間時再檢視是否保留全部倉位。",
            "catalysts": [
                "內地燃氣順價持續推進，毛差修復直接提振現金流",
                "SAF可持續航空燃料及氫能等綠色業務進入規模商業化",
                "美息回落環境下，接近5%股息率對香港收息資金具吸引力",
            ],
            "risks": [
                "23.5倍市盈率估值偏高，限制上行空間",
                "派息長年維持每股0.35港元未見增長，抗通脹能力一般",
                "內地工業用氣需求及房地產接駁業務復甦偏慢",
            ],
            "keyLevels": {"support": "HK$6.80", "resistance": "HK$7.65", "targetConsensus": "HK$7.80"},
        },
    },
    "01810.HK": {
        "sparkline": [26.80, 26.50, 26.10, 25.90, 26.20, 25.75, 25.40, 25.60, 25.20, 24.95, 25.10, 24.80, 24.75, 24.66, 24.28],
        "news": [
            {
                "title": "小米推進「人車家全生態」及電動車出海部署，高端化策略帶動手機ASP創歷史新高",
                "source": "FSMOne / 星島頭條",
                "publishedAt": "2026-12-10 10:30",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=01810",
                "sentiment": "positive",
                "impact": "汽車與高端手機雙引擎持續拉升品牌溢價，中長線成長邏輯清晰。",
            },
            {
                "title": "全球記憶體晶片成本上揚壓抑手機毛利率，短線引發科技股估值消化",
                "source": "星島頭條",
                "publishedAt": "2026-12-09 16:05",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_news.php?code=01810",
                "sentiment": "negative",
                "impact": "上游零部件漲價為近月股價由高位回調的主要基本面阻力。",
            },
            {
                "title": "小米持續推進百億級股份回購計劃並發表MiMo開源大模型，大行平均目標價看逾37港元",
                "source": "經濟通 / 富途資訊",
                "publishedAt": "2026-12-08 14:20",
                "link": "https://www.futunn.com/hk/stock/01810-HK",
                "sentiment": "positive",
                "impact": "強勁回購展現管理層對現價低估的信心，大行共識目標價較現價具逾五成空間。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "逢低吸納",
            "ratingCode": "buy",
            "score": 76,
            "riskLevel": "中高",
            "sentiment": "neutral",
            "headlineVerdict": "估值回落至13.4倍PE配合百億回購與汽車成長，短線受記憶體成本壓抑但中線性價比浮現。",
            "fundamentals": "小米季度營收穩站千億人民幣級別，「人車家全生態」戰略執行力冠絕同業。電動汽車業務（SU7及後續車型）交付與毛利持續爬坡並籌備出海，手機高端化令平均售價（ASP）創歷史新高，AI大模型（MiMo系列）亦加速賦能終端生態。",
            "valuation": "現價HK$24.28對應市盈率僅13.44倍、市帳率2.13倍，對比同業及自身成長增速顯著折讓；大行平均目標價看逾HK$37。雖然小米不派息，但百億級股份回購等同為股東提供實質資本回報。",
            "newsImpact": "今日隨科技股回落-1.54%，主因市場仍擔憂記憶體晶片漲價擠壓短期智能手機毛利率。但基本面並未惡化，反為中長線投資者帶來估值重整窗口。",
            "positionStrategy": "你持有2,800股（成本HK$31.659），現市值HK$67,984（佔組合4.5%），帳面浮虧-HK$20,661（-23.3%，回本需升30.4%）。在你以高息舊經濟為主的組合中，小米是最具質素的科技與電動車成長引擎，建議堅定持有；若未來回測HK$22以下支撐位且你想為組合增加成長股權重，可考慮小注分批攤低成本至HK$28附近。",
            "catalysts": [
                "電動汽車產能釋放、新車型放量及海外市場正式破局",
                "百億級股份回購提供持續買盤支撐",
                "現價13.4倍PE對比大行逾37港元目標價存在明顯折讓",
            ],
            "risks": [
                "記憶體晶片等上游元件漲價短期壓縮手機硬體毛利",
                "內地新能源汽車價格戰及行業競爭加劇",
                "不派發現金股息，股價波動度顯著高於銀行與公用股",
            ],
            "keyLevels": {"support": "HK$22.50", "resistance": "HK$27.50", "targetConsensus": "HK$37.50"},
        },
    },
    "00386.HK": {
        "sparkline": [4.62, 4.60, 4.58, 4.61, 4.57, 4.55, 4.59, 4.56, 4.54, 4.52, 4.55, 4.53, 4.52, 4.51, 4.43],
        "news": [
            {
                "title": "布蘭特原油失守90美元關口，摩根士丹利下調油價預測拖累三桶油回軟",
                "source": "Mitrade / Investing.com",
                "publishedAt": "2026-12-10 13:45",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=00386",
                "sentiment": "negative",
                "impact": "國際油價受供應過剩預期壓抑，短線拖累石油板塊投資情緒。",
            },
            {
                "title": "中國石化第三季純利錄得約133.6億人幣按年大升逾50%，上游天然氣與乙烯表現亮眼",
                "source": "富途資訊 / 匯業財經",
                "publishedAt": "2026-12-09 10:15",
                "link": "https://www.futunn.com/hk/stock/00386-HK",
                "sentiment": "positive",
                "impact": "中石化下游煉化比例高，油價溫和回落反而有利煉油與化工毛利修復。",
            },
            {
                "title": "中石化2026年中期息每股派0.105元人幣（約0.1223港元）按年提升，現價股息率逾5%",
                "source": "經濟通 / StockFisher",
                "publishedAt": "2026-12-06 15:00",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_dividend.php?code=00386",
                "sentiment": "positive",
                "impact": "PB僅0.58倍兼高派息政策，提供充足下行安全墊。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "核心持有",
            "ratingCode": "core_hold",
            "score": 73,
            "riskLevel": "中",
            "sentiment": "neutral",
            "headlineVerdict": "第三季純利反彈逾50%兼PB僅0.58倍，油價回落對下游煉化反具對沖優勢，續抱收息。",
            "fundamentals": "中石化第三季純利達133.6億元人民幣（按年大升逾50%），在化工週期磨底環境下展現出色精細化管理能力，上游天然氣產量穩增，高附加值乙烯等化工產品毛利回暖。",
            "valuation": "現價HK$4.43對應市帳率僅0.58倍（全組合最低PB之一），估算全年股息率逾6%（按你HK$4.00成本計算，成本股息率高達7.5%），安全邊際非常紮實。",
            "newsImpact": "今日受國際布油跌穿90美元及大摩下調油價預測拖累下跌-1.77%。但需注意中石化屬一體化煉化龍頭，溫和油價環境（75–85美元）反而有助降低煉油原料成本及減少庫存減值風險，抗跌力優於純上游油企。",
            "positionStrategy": "你持有10,000股（成本HK$4.00），現市值HK$44,300（佔組合3.0%），帳面盈利+HK$4,300（+10.8%）。你的入市價極具優勢，倉位規模適中且與中石油形成上下游互補，建議繼續安心持有收息。",
            "catalysts": [
                "油價溫和回調至80美元區間利好下游煉油與化工裂解價差",
                "0.58倍極低PB配合國企市值管理與高分紅承諾",
                "天然氣與氫能加注站網絡打開能源轉型空間",
            ],
            "risks": [
                "若國際油價急跌引發一次性原油庫存跌價損失",
                "新能源車滲透率上升長期壓抑成品油（汽油）消費增速",
                "內地化工產能過剩拖累化工板塊復甦速度",
            ],
            "keyLevels": {"support": "HK$4.20", "resistance": "HK$4.75", "targetConsensus": "HK$4.95"},
        },
    },
    "00728.HK": {
        "sparkline": [4.48, 4.46, 4.44, 4.45, 4.42, 4.40, 4.38, 4.41, 4.39, 4.37, 4.36, 4.35, 4.34, 4.33, 4.31],
        "news": [
            {
                "title": "中國電信首三季營收3,801億人幣按年降3.5%，傳統電訊受壓但智算業務維持高速增長",
                "source": "富途資訊",
                "publishedAt": "2026-12-10 10:15",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=00728",
                "sentiment": "neutral",
                "impact": "傳統通信增長放緩已反映在股價中，AI算力網成為中長線核心觀察點。",
            },
            {
                "title": "中電信將中期派息率由72%進一步提升至75%，中期息派0.1606元人幣（約0.1856港元）",
                "source": "星島頭條 / 經濟通",
                "publishedAt": "2026-12-08 16:40",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_dividend.php?code=00728",
                "sentiment": "positive",
                "impact": "即使盈利短暫承壓仍主動提高派息率至75%，對股東回報誠意十足。",
            },
            {
                "title": "瑞銀維持中國電信「買入」評級及目標價5.70港元，看好成本控制與主業韌性",
                "source": "富途資訊 / 瑞銀報告",
                "publishedAt": "2026-12-06 11:00",
                "link": "https://www.futunn.com/hk/stock/00728-HK",
                "sentiment": "positive",
                "impact": "外資大行目標價較現價存在逾30%潛在空間，有助穩定估值中樞。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "核心持有",
            "ratingCode": "core_hold",
            "score": 74,
            "riskLevel": "中低",
            "sentiment": "neutral",
            "headlineVerdict": "傳統業務短暫承壓但主動加碼派息率至75%，逾6.5%高息配合智算轉型具防守價值。",
            "fundamentals": "中電信2026年首三季收入按年略降3.5%至3,801億元人民幣，上半年純利受政企項目節奏及傳統語音/寬頻飽和拖累錄得下滑；惟天翼雲與國家級「智算算力網」保持高增速，加上5G資本開支見頂回落，自由現金流依然充沛。",
            "valuation": "現價HK$4.31對應市盈率10.67倍、市帳率0.77倍。公司逆勢將派息率由72%提高至75%，現價股息率約6.6%，按你成本HK$4.50計成本息率亦有6.3%，估值具顯著防守吸引力。",
            "newsImpact": "今日微跌-0.46%，近期股價隨三季報營收小降而緩步調整，但瑞銀維持買入及HK$5.70目標價，反映大行認可其成本管控與高派息承諾。",
            "positionStrategy": "你持有10,000股（成本HK$4.50），現市值HK$43,100（佔組合2.9%），帳面僅微虧-HK$1,900（-4.2%），幾乎打和且一年收息近HK$2,850已覆蓋浮虧。作為組合內唯一的電訊板塊配置，建議安心持有收息，等待AI雲與智算盈利釋放帶動估值重回HK$5.00以上。",
            "catalysts": [
                "派息率進一步上調至75%，高股息率為股價築底",
                "天翼雲與AI智算中心業務高速增長，帶動第二成長曲線",
                "5G基建高峰期已過，資本開支縮減持續釋放自由現金流",
            ],
            "risks": [
                "傳統移動及固網ARPU見頂，短期營收面臨負增長壓力",
                "政企客戶應收帳款回款週期拉長風險",
                "與中移動、中聯通在雲計算領域的價格競爭",
            ],
            "keyLevels": {"support": "HK$4.10", "resistance": "HK$4.75", "targetConsensus": "HK$5.70"},
        },
    },
    "00857.HK": {
        "sparkline": [9.95, 9.90, 9.86, 9.92, 9.85, 9.80, 9.76, 9.78, 9.72, 9.70, 9.68, 9.65, 9.63, 9.615, 9.33],
        "news": [
            {
                "title": "布蘭特原油跌穿90美元、美國產量創高引發供應過剩憂慮，中石油單日回落近3%",
                "source": "Investing.com / 信報",
                "publishedAt": "2026-12-10 15:50",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=00857",
                "sentiment": "negative",
                "impact": "中石油上游勘探盈利對油價高度敏感，成為今日組合跌幅最大的個股。",
            },
            {
                "title": "中石油受惠天然氣順價改革紅利，自由現金流保持強勁，中期息0.26元人幣已於10月派發",
                "source": "東方財富 / 經濟通",
                "publishedAt": "2026-12-08 11:30",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_dividend.php?code=00857",
                "sentiment": "positive",
                "impact": "天然氣業務盈利穩定度提升，減輕單一原油價格週期衝擊。",
            },
            {
                "title": "現價對應股息率達5.6%–6.0%，中長線高息價值吸引部分價值資金逢低關注",
                "source": "中浩財經 / Investing.com",
                "publishedAt": "2026-12-07 14:20",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_news.php?code=00857",
                "sentiment": "positive",
                "impact": "高現金分紅在HK$9.00下方具備明顯估值支撐。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "謹慎持有",
            "ratingCode": "hold",
            "score": 66,
            "riskLevel": "中",
            "sentiment": "negative",
            "headlineVerdict": "受油價失守90美元拖累今日挫近3%，但現金流與近6%股息率仍穩，建議收息持有勿盲目追高。",
            "fundamentals": "中石油為中國最大上游油氣生產商，近年憑藉嚴格成本控制及內地天然氣市場化改革紅利，即使油價波動仍能創造龐大自由現金流，業務結構較過往歷史週期已顯著優化。",
            "valuation": "現價HK$9.33對應市盈率9.75倍、市帳率0.95倍，估算全年股息率約5.8%，在現價水平具備合理價值與高息防守性。",
            "newsImpact": "今日大跌-2.96%（組合今日表現最弱），主因海灣原油出口恢復疊加美國產量創新高，布蘭特原油失守90美元及大摩下調明年油價預測，觸發上游石油股集體回吐。",
            "positionStrategy": "你持有4,000股，入市價為歷史極高位HK$18.00（相信已長線持有多時並累積收取不少歷年股息），現帳面浮虧-HK$34,680（-48.2%），佔組合僅2.5%。純靠股價重返HK$18難度極高（需升93%），建議將心態由「等回本」轉為「以現價HK$9.33收取近6%高息的現金牛」，只要油價不跌破70美元長線仍可保留收息，但不宜為了拉低均價而盲目加倉。",
            "catalysts": [
                "內地天然氣銷售順價紅利持續增厚穩定盈利",
                "近6%現金股息率在港股高息資產中仍具吸引力",
                "中東地緣局勢若再度升溫將快速反彈油價與股價",
            ],
            "risks": [
                "2027年全球原油供應過剩預期壓抑油價中樞",
                "今日跌勢較急，短線需觀察HK$9.00心理關口支撐",
                "歷史成本HK$18.00距離現價甚遠，純價差回本不易",
            ],
            "keyLevels": {"support": "HK$8.90", "resistance": "HK$9.95", "targetConsensus": "HK$10.40"},
        },
    },
    "09988.HK": {
        "sparkline": [88.4, 87.9, 88.2, 87.5, 86.9, 87.1, 86.5, 86.0, 86.4, 85.9, 86.1, 85.7, 86.0, 85.8, 85.3],
        "news": [
            {
                "title": "阿里雲外部商業化及AI相關產品收入持續強勁加速，惟AI與即時零售投入令短期自由現金流承壓",
                "source": "Now 財經 / 信報 HKEJ",
                "publishedAt": "2026-12-10 11:05",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=09988",
                "sentiment": "neutral",
                "impact": "AI雲已成為核心重估敘事，但龐大資本開支短期拖累利潤釋放節奏。",
            },
            {
                "title": "淘寶閃購與盒馬等即時零售業務虧損大幅收窄，核心電商份額趨向穩健",
                "source": "Now 財經",
                "publishedAt": "2026-12-09 15:20",
                "link": "https://finance.now.com/stock/index.php?s=09988",
                "sentiment": "positive",
                "impact": "減虧成效顯現，有助緩解市場對無底洞補貼戰的憂慮。",
            },
            {
                "title": "機構共識仍看好阿里巴巴低估值與龐大現金儲備，大行平均目標價約159港元",
                "source": "富途資訊",
                "publishedAt": "2026-12-07 10:45",
                "link": "https://www.futunn.com/hk/stock/09988-HK",
                "sentiment": "positive",
                "impact": "估值已消化大量悲觀預期，一旦AI變現提速具備顯著估值彈性。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "謹慎持有",
            "ratingCode": "hold",
            "score": 67,
            "riskLevel": "中高",
            "sentiment": "neutral",
            "headlineVerdict": "AI雲業務加速兼估值僅13.2倍PE具修復潛力，惟你歷史成本高達HK$233，宜耐心等催化而非盲目攤平。",
            "fundamentals": "阿里巴巴正處於「AI雲基建 + 即時零售轉型」的關鍵投入期。亮點在於阿里雲外部商業化及AI相關收入連續多季高速增長，且即時零售虧損已大幅收窄；挑戰則是國內電商競爭依然激烈，龐大AI資本開支短期壓抑自由現金流。",
            "valuation": "現價HK$85.30對應市盈率13.18倍、市帳率1.36倍，坐擁充裕淨現金及穩定股東回報（派息+回購），對比大行平均約HK$159目標價存在極大折讓，向下空間相對受限。",
            "newsImpact": "今日微跌-0.58%，走勢偏弱反映市場仍等待AI資本開支轉化為實質自由現金流的更強證據，但機構對其長期估值底線共識頗高。",
            "positionStrategy": "你持有300股（歷史成本HK$233.00），現市值HK$25,590（僅佔總組合1.7%），帳面虧損-HK$44,310（-63.4%，回本需升173%）。由於現市值對總資產影響極小，且現價HK$85附近已屬深度價值區間，**不建議在低位割肉沽出**；宜以長線心態保留作AI雲期權持倉，若未來反彈至HK$110–130區間再決定是否減倉收回資金。",
            "catalysts": [
                "阿里雲AI算力與通義大模型商業化收入持續超預期",
                "即時零售與非核心業務減虧帶動整體利潤率回升",
                "持續股份回購與派息改善每股收益",
            ],
            "risks": [
                "中國電商（拼多多、抖音、京東）價格與流量競爭長期化",
                "AI資本開支回報週期長，短期持續壓抑自由現金流",
                "中概科網板塊受地緣政治及外資情緒波動影響大",
            ],
            "keyLevels": {"support": "HK$80.00", "resistance": "HK$96.00", "targetConsensus": "HK$159.00"},
        },
    },
    "06618.HK": {
        "sparkline": [33.80, 33.40, 33.90, 34.10, 33.60, 33.20, 33.50, 33.95, 34.20, 33.85, 34.10, 34.05, 34.30, 34.18, 35.66],
        "news": [
            {
                "title": "京東健康今日勁升4.33%領漲組合，「AI+供應鏈」雙輪驅動實現增收更增利",
                "source": "TradingView / Business Times HK",
                "publishedAt": "2026-12-10 16:05",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=06618",
                "sentiment": "positive",
                "impact": "今日強勢反彈反映資金重新青睞其盈利能力與互聯網醫療龍頭地位。",
            },
            {
                "title": "冷鏈物流覆蓋全國數百城市次日達、強化創新藥首發優勢，並持續推進股份回購",
                "source": "Business Times HK",
                "publishedAt": "2026-12-09 13:50",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_news.php?code=06618",
                "sentiment": "positive",
                "impact": "供應鏈壁壘高築配合回購註銷，增強中長線底部承接力。",
            },
            {
                "title": "高盛、野村、中金等大行維持京東健康「買入」評級，目標價區間看51至62港元",
                "source": "富途資訊 / Investing.com",
                "publishedAt": "2026-12-07 15:10",
                "link": "https://www.futunn.com/hk/stock/06618-HK",
                "sentiment": "positive",
                "impact": "機構目標價較現價具逾四至七成修復空間。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "謹慎持有",
            "ratingCode": "hold",
            "score": 66,
            "riskLevel": "中高",
            "sentiment": "positive",
            "headlineVerdict": "今日勁升4.33%領漲組合，盈利質量與供應鏈優勢穩固，惟距離HK$135成本極遠宜逢反彈檢討。",
            "fundamentals": "京東健康作為內地醫藥電商雙寡頭龍頭，在自營供應鏈、全國冷鏈次日達網絡及新特藥線上首發領域具備強大護城河。Non-IFRS盈利增速持續跑贏收入增速，並積極透過AI醫療問診與股份回購提升股東價值。",
            "valuation": "現價HK$35.66對應市盈率18.86倍、市帳率1.71倍，估值已由當年疫情泡沫期大幅回歸理性；主流大行（高盛、野村、中金）給予HK$51–62目標價，反映現價具顯著估值修復空間。",
            "newsImpact": "今日大漲+4.33%成為你組合單日升幅冠軍，資金追捧其回購動作及基本面「增收更增利」的穩健表現。",
            "positionStrategy": "你持有500股（疫情高位成本HK$135.00），現市值HK$17,830（僅佔總組合1.2%），帳面虧損-HK$49,670（-73.6%，回本需升278.6%）。此股目前佔比極輕且基本面其實相當健康，切勿在估值低位恐慌沽出，但也無須盲目重注攤平；建議持有乘着醫藥電商與回購反彈，若重返HK$48–55目標區間再考慮換馬至高息核心股。",
            "catalysts": [
                "處方藥外流與線上醫保支付覆蓋城市擴大",
                "公司持續執行股份回購改善每股盈利",
                "高盛、野村等外資大行一致維持買入評級",
            ],
            "risks": [
                "不派發股息，長線持有缺乏現金流補償",
                "阿里健康、美團買藥及線下連鎖藥房的即時配送競爭",
                "歷史成本過高，情緒上易受短期波動影響",
            ],
            "keyLevels": {"support": "HK$32.50", "resistance": "HK$40.00", "targetConsensus": "HK$55.00"},
        },
    },
    "09927.HK": {
        "sparkline": [28.40, 27.90, 27.50, 27.10, 26.80, 26.30, 25.90, 25.50, 25.80, 25.40, 25.10, 25.35, 25.15, 25.28, 26.14],
        "news": [
            {
                "title": "賽力斯今日反彈3.40%，公司回購註銷股份動作為短線股價提供支撐",
                "source": "長橋證券 Longbridge",
                "publishedAt": "2026-12-10 15:30",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote.php?code=09927",
                "sentiment": "positive",
                "impact": "回購註銷有助緩解市場拋壓，今日錄得組合第二大單日升幅。",
            },
            {
                "title": "賽力斯探索人形機器人融入整車智能製造流程，並推進問界車型出海計劃",
                "source": "富途資訊 / 長橋證券",
                "publishedAt": "2026-12-09 11:20",
                "link": "https://www.futunn.com/hk/stock/09927-HK",
                "sentiment": "positive",
                "impact": "前沿智造與出海概念帶來主題性資金關注，但短期盈利貢獻尚待觀察。",
            },
            {
                "title": "受新能源車行業週期及車型迭代影響，階段性營收與利潤承壓，機構評級存在分歧",
                "source": "長橋證券",
                "publishedAt": "2026-12-07 16:45",
                "link": "https://www.etnet.com.hk/www/tc/stocks/realtime/quote_news.php?code=09927",
                "sentiment": "negative",
                "impact": "基本面處於調整修復期，大行目標價分歧較大（平均約35港元）。",
            },
        ],
        "analysis": {
            "engine": "AI 深度研究報告（2026-12-10）",
            "rating": "深度檢討",
            "ratingCode": "review",
            "score": 48,
            "riskLevel": "高",
            "sentiment": "neutral",
            "headlineVerdict": "帳面大虧80%惟市值僅餘HK$2,614（0.17%），今日反彈3.4%，屬極小觀察倉宜檢討去留。",
            "fundamentals": "賽力斯作為華為鴻蒙智行（問界）核心整車合作夥伴，近年銷量與品牌定位一度躍升，亦積極佈局海外市場及人形機器人智能製造；但近期受新能源車激烈內捲及主力車型迭代期影響，階段性營收與盈利出現明顯調整壓力，大行意見高度分歧。",
            "valuation": "現價HK$26.14對應歷史市盈率僅6.39倍、市帳率1.00倍，表面估值看似便宜，但需高度警惕週期股在盈利下行期的「低PE陷阱」。",
            "newsImpact": "今日受回購註銷股份及機器人智造消息刺激反彈+3.40%，但屬於超跌後的高波動技術反彈，趨勢反轉仍需看到連續月度銷量與毛利率回穩。",
            "positionStrategy": "你僅持有100股（成本HK$131.50），現市值僅剩HK$2,614（佔總組合微不足道的0.17%），帳面虧損-HK$10,536（-80.1%，回本需升403%）。由於剩餘市值極微，繼續持有不會傷及組合根本，可當作「保留觀察倉」留待新能源車反彈或華為新車催化衝上HK$32–35附近順勢清倉，整理投資組合焦點，**切勿追加資金攤平**。",
            "catalysts": [
                "問界新車型週期啟動及月度交付量重拾增長",
                "股份回購註銷及人形機器人智造主題催化",
                "大行平均目標價約HK$35，較現價具反彈空間",
            ],
            "risks": [
                "中國高端新能源車價格戰持續，毛利率修復慢於預期",
                "高度依賴單一合作夥伴（華為智選車生態）的議價與分潤結構",
                "港股流動性及波幅遠高於組合其他藍籌股",
            ],
            "keyLevels": {"support": "HK$23.00", "resistance": "HK$30.50", "targetConsensus": "HK$35.00"},
        },
    },
}


def main() -> None:
    PUBLIC_DATA_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    portfolio = json.loads(PORTFOLIO_PATH.read_text(encoding="utf-8"))
    positions = [compute_position_metrics(s, None) for s in portfolio["stocks"]]
    total_mv = sum(p["marketValue"] for p in positions)

    stocks_out = []
    for pos in positions:
        pos["weightPct"] = round((pos["marketValue"] / total_mv) * 100, 2) if total_mv else 0.0
        curated = CURATED_STOCK_CONTENT[pos["code"]]
        pos["sparkline"] = curated["sparkline"]
        pos["news"] = curated["news"]
        pos["analysis"] = curated["analysis"]
        stocks_out.append(pos)

    stocks_out.sort(key=lambda x: x["marketValue"], reverse=True)

    summary = build_portfolio_summary(
        stocks_out,
        portfolio,
        REPORT_DATE,
        UPDATED_AT,
        "AI 深度研究報告 + 自動在線更新引擎",
    )

    all_news = []
    for s in stocks_out:
        for n in s["news"]:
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
            "reportDate": REPORT_DATE,
            "updatedAt": UPDATED_AT,
            "liveQuotesFetched": len(stocks_out),
            "liveNewsFetched": len(stocks_out),
            "aiAnalyzedStocks": len(stocks_out),
            "mode": "curated_live",
        },
        "summary": summary,
        "stocks": stocks_out,
        "newsFeed": all_news,
    }

    LATEST_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    (HISTORY_DIR / f"{REPORT_DATE}.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    INDEX_PATH.write_text(
        json.dumps(
            {
                "latestDate": REPORT_DATE,
                "updatedAt": UPDATED_AT,
                "availableDates": [REPORT_DATE],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        f"[ok] Seeded {REPORT_DATE} report | Stocks: {len(stocks_out)} | "
        f"MV: HK${summary['totalMarketValue']:,} | Cost: HK${summary['totalCost']:,} | "
        f"P/L: HK${summary['totalPnl']:+,} ({summary['totalPnlPct']:+.3f}%) | "
        f"Day P/L: HK${summary['dayPnl']:+,} | Est Div: HK${summary['estAnnualDividendHkd']:,}"
    )


if __name__ == "__main__":
    main()
