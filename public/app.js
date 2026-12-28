/**
 * Carl's HKEX Portfolio Intelligence Dashboard — Client Application (Zero-Dependency ES6)
 */

const STORAGE_KEYS = {
  theme: "carl_pf_theme",
  colorScheme: "carl_pf_color_scheme",
  geminiKey: "carl_pf_gemini_key",
  geminiModel: "carl_pf_gemini_model",
  customPortfolio: "carl_pf_custom_portfolio_v1",
};

const SECTOR_COLORS = [
  "#1d4ed8", // 國際銀行
  "#0284c7", // 內銀金融
  "#0d9488", // 公用事業
  "#d97706", // 能源石油
  "#7c3aed", // 科技與電動車
  "#4f46e5", // 電訊營運
  "#db2777", // 科技與電商
  "#059669", // 互聯網醫療
  "#64748b", // 其他
];

const state = {
  data: null,
  index: null,
  portfolioDraft: null,
  backendMode: "static", // "local_live_server" | "static"
  hasEnvGeminiKey: false,
  expandedLots: new Set(),
  expandAllLots: false,
  newsSentimentFilter: "ALL",
  selectedStockCode: null,
};

const $ = (id) => document.getElementById(id);

/* ---------- Formatting Helpers ---------- */
const fmtMoney = (n, decimals = 0) => {
  const num = Number(n || 0);
  return num.toLocaleString("en-HK", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
};

const fmtSignedMoney = (n, decimals = 0) => {
  const num = Number(n || 0);
  const sign = num > 0 ? "+" : num < 0 ? "-" : "";
  return `${sign}HK$${fmtMoney(Math.abs(num), decimals)}`;
};

const fmtSignedPct = (n, decimals = 2) => {
  const num = Number(n || 0);
  const sign = num > 0 ? "+" : "";
  return `${sign}${num.toFixed(decimals)}%`;
};

const dirClass = (n) => (Number(n) > 0 ? "text-up" : Number(n) < 0 ? "text-down" : "");

const esc = (str) =>
  String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");

function ratingBadgeClass(code) {
  switch (code) {
    case "core_hold":
    case "buy":
      return "badge-up";
    case "hold":
      return "badge-info";
    case "trim":
      return "badge-warn";
    case "review":
      return "badge-down";
    default:
      return "badge-neutral";
  }
}

function sentimentBadge(sent) {
  if (sent === "positive") return `<span class="badge badge-up">利好</span>`;
  if (sent === "negative") return `<span class="badge badge-down">利淡</span>`;
  return `<span class="badge badge-neutral">中性</span>`;
}

function getHktTodayUtcMs() {
  try {
    const parts = new Intl.DateTimeFormat("sv-SE", {
      timeZone: "Asia/Hong_Kong",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).formatToParts(new Date());
    const y = Number(parts.find((p) => p.type === "year")?.value || 2026);
    const m = Number(parts.find((p) => p.type === "month")?.value || 1);
    const d = Number(parts.find((p) => p.type === "day")?.value || 1);
    return Date.UTC(y, m - 1, d);
  } catch {
    const now = new Date();
    return Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  }
}

function parseDivDateMs(dateStr) {
  if (!dateStr || dateStr === "N/A") return null;
  const m = String(dateStr).trim().match(/^(\d{4})[\/-](\d{1,2})[\/-](\d{1,2})$/);
  if (!m) return null;
  return Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
}

function getDividendInfo(s) {
  const payDate = s.payDate && s.payDate !== "N/A" ? s.payDate : null;
  const exDivDate = s.exDivDate && s.exDivDate !== "N/A" ? s.exDivDate : null;
  const displayDate = payDate || exDivDate;
  const dateLabelPrefix = payDate ? "派息" : exDivDate ? "除淨" : "";
  const ms = parseDivDateMs(displayDate);
  const todayMs = getHktTodayUtcMs();

  let status = "none";
  let daysUntil = null;
  if (ms !== null) {
    daysUntil = Math.round((ms - todayMs) / 86400000);
    status = daysUntil >= 0 ? "upcoming" : "known";
  }

  const lastAmt =
    Number(s.estLastDivIncomeHkd || 0) ||
    Math.round(Number(s.totalShares || 0) * Number(s.lastDivHkd || 0));
  const annualAmt = Number(s.estAnnualIncomeHkd || 0);

  return {
    status,
    payDate,
    exDivDate,
    displayDate,
    dateLabelPrefix,
    ms: ms || 0,
    daysUntil,
    divPeriod: s.divPeriod || "",
    lastAmt,
    annualAmt,
  };
}

function renderDividendDateBadge(s, compact = false) {
  const info = getDividendInfo(s);
  if (info.status === "none") {
    return `<span class="badge badge-neutral">不派息</span>`;
  }
  if (info.status === "upcoming") {
    const countdown =
      info.daysUntil === 0
        ? "今日派息"
        : compact
        ? `${info.displayDate}`
        : `${info.displayDate} · 剩${info.daysUntil}日`;
    return `<span class="badge badge-div-upcoming" title="即將派息日（除淨日：${esc(info.exDivDate || "—")}）">📅 ${esc(countdown)}</span>`;
  }
  return `<span class="badge badge-div-known" title="已知${esc(info.dateLabelPrefix)}日（除淨日：${esc(info.exDivDate || "—")}）">📅 ${esc(info.displayDate)}</span>`;
}

function showToast(msg, duration = 3200) {
  const el = $("toastBanner");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), duration);
}

/* ---------- Sparkline SVG ---------- */
function renderSparklineSvg(values, changePct) {
  if (!Array.isArray(values) || values.length < 2) {
    return `<span class="muted">—</span>`;
  }
  const w = 78;
  const h = 24;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const pts = values
    .map((v, i) => {
      const x = (i / (values.length - 1)) * (w - 4) + 2;
      const y = h - 3 - ((v - min) / span) * (h - 6);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  const stroke = changePct >= 0 ? "var(--up)" : "var(--down)";
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true">
    <polyline fill="none" stroke="${stroke}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" points="${pts}" />
  </svg>`;
}

/* ---------- Client-Side Recalculation (for Static Mode Custom Edits) ---------- */
function buildDraftFromData(data) {
  return {
    portfolioName: data.summary.portfolioName || "Carl",
    currency: data.summary.currency || "HKD",
    stocks: data.stocks.map((s) => ({
      code: s.code,
      yahooSymbol: s.yahooSymbol,
      name: s.name,
      nameEn: s.nameEn || "",
      sector: s.sector,
      newsQueries: [`${s.name} ${s.code}`],
      lots: s.lots.map((l) => ({
        id: l.id,
        shares: Number(l.shares),
        entryPrice: Number(l.entryPrice),
        note: l.note || "",
      })),
      snapshot: {
        price: s.price,
        change: s.change,
        changePct: s.changePct,
        pe: s.pe,
        pb: s.pb,
        exDivDate: s.exDivDate,
        payDate: s.payDate || "N/A",
        divPeriod: s.divPeriod || "",
        lastDividend: s.lastDividend,
        lastDivHkd: s.lastDivHkd || 0,
        estAnnualDivHkd: s.estAnnualDivHkd || 0,
      },
    })),
  };
}

function recalcDatasetWithPortfolio(baseData, portfolio) {
  const existingByCode = new Map(baseData.stocks.map((s) => [s.code, s]));
  const stocks = portfolio.stocks.map((cfg) => {
    const prev = existingByCode.get(cfg.code);
    const price = prev ? prev.price : Number(cfg.snapshot?.price || 0);
    const change = prev ? prev.change : Number(cfg.snapshot?.change || 0);
    const changePct = prev ? prev.changePct : Number(cfg.snapshot?.changePct || 0);
    const estDiv = Number(cfg.snapshot?.estAnnualDivHkd ?? prev?.estAnnualDivHkd ?? 0);
    const lastDivHkd = Number(cfg.snapshot?.lastDivHkd ?? prev?.lastDivHkd ?? 0);

    let totalShares = 0;
    let totalCost = 0;
    let totalMv = 0;
    const lots = (cfg.lots || []).map((lot, idx) => {
      const shares = Math.max(0, Number(lot.shares || 0));
      const entry = Math.max(0, Number(lot.entryPrice || 0));
      const cost = shares * entry;
      const mv = shares * price;
      const pnl = mv - cost;
      const pnlPct = cost > 0 ? (pnl / cost) * 100 : 0;
      totalShares += shares;
      totalCost += cost;
      totalMv += mv;
      return {
        id: lot.id || `${cfg.code}-${idx + 1}`,
        shares,
        entryPrice: Number(entry.toFixed(4)),
        cost: Math.round(cost),
        marketValue: Math.round(mv),
        pnl: Math.round(pnl),
        pnlPct: Number(pnlPct.toFixed(2)),
        note: lot.note || "",
      };
    });

    const avgCost = totalShares > 0 ? Number((totalCost / totalShares).toFixed(4)) : 0;
    const pnl = Math.round(totalMv - totalCost);
    const pnlPct = totalCost > 0 ? Number(((pnl / totalCost) * 100).toFixed(2)) : 0;
    const dayPnl = Math.round(totalShares * change);
    const breakevenGainPct =
      price > 0 && price < avgCost ? Number((((avgCost - price) / price) * 100).toFixed(1)) : 0;
    const estAnnualIncomeHkd = Math.round(totalShares * estDiv);
    const estLastDivIncomeHkd = Math.round(totalShares * lastDivHkd);
    const divYieldPct = price > 0 ? Number(((estDiv / price) * 100).toFixed(2)) : 0;
    const yieldOnCostPct = avgCost > 0 ? Number(((estDiv / avgCost) * 100).toFixed(2)) : 0;

    return {
      ...(prev || {}),
      code: cfg.code,
      yahooSymbol: cfg.yahooSymbol,
      name: cfg.name,
      nameEn: cfg.nameEn || "",
      sector: cfg.sector || "其他",
      price,
      change,
      changePct,
      pe: cfg.snapshot?.pe ?? prev?.pe ?? null,
      pb: cfg.snapshot?.pb ?? prev?.pb ?? null,
      exDivDate: cfg.snapshot?.exDivDate ?? prev?.exDivDate ?? "N/A",
      payDate: cfg.snapshot?.payDate ?? prev?.payDate ?? "N/A",
      divPeriod: cfg.snapshot?.divPeriod ?? prev?.divPeriod ?? "",
      lastDividend: cfg.snapshot?.lastDividend ?? prev?.lastDividend ?? "N/A",
      lastDivHkd,
      estLastDivIncomeHkd,
      estAnnualDivHkd: estDiv,
      estAnnualIncomeHkd,
      divYieldPct,
      yieldOnCostPct,
      totalShares,
      avgCost,
      totalCost: Math.round(totalCost),
      marketValue: Math.round(totalMv),
      pnl,
      pnlPct,
      dayPnl,
      breakevenGainPct,
      lots,
      sparkline: prev?.sparkline || [],
      news: prev?.news || [],
      analysis: prev?.analysis || {
        engine: "即時重算（點擊在線更新可獲取新聞與 AI 分析）",
        rating: "待在線更新",
        ratingCode: "hold",
        score: 60,
        riskLevel: "中",
        sentiment: "neutral",
        headlineVerdict: "新加入持倉，點擊「立即在線更新」即可自動抓取最新股價、新聞及 AI 深度分析。",
        fundamentals: "尚未抓取最新新聞與財務摘要，請執行在線更新。",
        valuation: `目前成本 HK$${avgCost.toFixed(3)}，現價 HK$${price.toFixed(3)}。`,
        newsImpact: "暫無聚合新聞。",
        positionStrategy: "請先執行在線更新以生成針對此倉位的專屬評估。",
        catalysts: ["完成在線數據同步後自動更新"],
        risks: ["請留意新倉位之風險敞口"],
        keyLevels: { support: "—", resistance: "—", targetConsensus: "—" },
      },
    };
  });

  const totalMv = stocks.reduce((a, b) => a + b.marketValue, 0);
  const totalCost = stocks.reduce((a, b) => a + b.totalCost, 0);
  const totalPnl = totalMv - totalCost;
  const totalPnlPct = totalCost > 0 ? Number(((totalPnl / totalCost) * 100).toFixed(3)) : 0;
  const dayPnl = stocks.reduce((a, b) => a + b.dayPnl, 0);
  const prevMv = totalMv - dayPnl;
  const dayPnlPct = prevMv > 0 ? Number(((dayPnl / prevMv) * 100).toFixed(3)) : 0;
  const estAnnualDividendHkd = stocks.reduce((a, b) => a + b.estAnnualIncomeHkd, 0);
  const estDivYieldPct = totalMv > 0 ? Number(((estAnnualDividendHkd / totalMv) * 100).toFixed(2)) : 0;
  const estYieldOnCostPct = totalCost > 0 ? Number(((estAnnualDividendHkd / totalCost) * 100).toFixed(2)) : 0;

  stocks.forEach((s) => {
    s.weightPct = totalMv > 0 ? Number(((s.marketValue / totalMv) * 100).toFixed(2)) : 0;
  });
  stocks.sort((a, b) => b.marketValue - a.marketValue);

  const sectorMap = new Map();
  stocks.forEach((s) => {
    const cur = sectorMap.get(s.sector) || { sector: s.sector, marketValue: 0, cost: 0, pnl: 0, count: 0 };
    cur.marketValue += s.marketValue;
    cur.cost += s.totalCost;
    cur.pnl += s.pnl;
    cur.count += 1;
    sectorMap.set(s.sector, cur);
  });
  const sectors = Array.from(sectorMap.values())
    .sort((a, b) => b.marketValue - a.marketValue)
    .map((sec) => ({
      ...sec,
      weightPct: totalMv > 0 ? Number(((sec.marketValue / totalMv) * 100).toFixed(2)) : 0,
    }));

  const financeWeightPct = Number(
    stocks
      .filter((s) => s.sector.includes("銀行") || s.sector.includes("金融"))
      .reduce((a, b) => a + b.weightPct, 0)
      .toFixed(2)
  );

  const peNum = stocks.reduce((a, s) => a + (s.pe ? s.marketValue * s.pe : 0), 0);
  const peDen = stocks.reduce((a, s) => a + (s.pe ? s.marketValue : 0), 0);
  const pbNum = stocks.reduce((a, s) => a + (s.pb ? s.marketValue * s.pb : 0), 0);
  const pbDen = stocks.reduce((a, s) => a + (s.pb ? s.marketValue : 0), 0);

  return {
    ...baseData,
    summary: {
      ...baseData.summary,
      stockCount: stocks.length,
      lotCount: stocks.reduce((a, s) => a + s.lots.length, 0),
      totalCost,
      totalMarketValue: totalMv,
      totalPnl,
      totalPnlPct,
      dayPnl,
      dayPnlPct,
      avgPe: peDen ? Number((peNum / peDen).toFixed(2)) : 0,
      avgPb: pbDen ? Number((pbNum / pbDen).toFixed(2)) : 0,
      estAnnualDividendHkd,
      estDivYieldPct,
      estYieldOnCostPct,
      financeWeightPct,
      sectors,
    },
    stocks,
  };
}

/* ---------- Data Loading ---------- */
async function detectBackend() {
  try {
    const res = await fetch("/api/status", { cache: "no-store" });
    if (res.ok) {
      const json = await res.json();
      if (json.ok) {
        state.backendMode = json.mode || "local_live_server";
        state.hasEnvGeminiKey = Boolean(json.hasEnvGeminiKey);
      }
    }
  } catch {
    state.backendMode = "static";
  }
}

async function loadData(dateStr = null) {
  const bust = `t=${Date.now()}`;
  try {
    const idxRes = await fetch(`data/index.json?${bust}`, { cache: "no-store" });
    if (idxRes.ok) state.index = await idxRes.json();
  } catch {
    state.index = null;
  }

  const targetUrl = dateStr ? `data/history/${dateStr}.json?${bust}` : `data/latest.json?${bust}`;
  const res = await fetch(targetUrl, { cache: "no-store" });
  if (!res.ok) throw new Error(`無法讀取數據檔 ${targetUrl}`);
  let data = await res.json();

  // If static mode and user saved custom lots in localStorage, apply cleanly
  if (state.backendMode === "static" && !dateStr) {
    const saved = localStorage.getItem(STORAGE_KEYS.customPortfolio);
    if (saved) {
      try {
        const customPf = JSON.parse(saved);
        data = recalcDatasetWithPortfolio(data, customPf);
      } catch {
        // ignore corrupted cache
      }
    }
  }

  state.data = data;

  // Load editable draft
  if (state.backendMode === "local_live_server") {
    try {
      const pfRes = await fetch("/api/portfolio", { cache: "no-store" });
      if (pfRes.ok) {
        const pfJson = await pfRes.json();
        if (pfJson.ok) state.portfolioDraft = pfJson.portfolio;
      }
    } catch {
      state.portfolioDraft = buildDraftFromData(data);
    }
  } else {
    const saved = localStorage.getItem(STORAGE_KEYS.customPortfolio);
    state.portfolioDraft = saved ? JSON.parse(saved) : buildDraftFromData(data);
  }

  renderAll();
}

/* ---------- Render Pipeline ---------- */
function renderAll() {
  const { summary, stocks, newsFeed } = state.data;

  $("headerSubtitle").textContent =
    `最後更新 ${summary.updatedAt} ｜ ${summary.stockCount} 隻港股（${summary.lotCount} 批次）｜ ${summary.analysisEngine}`;
  $("tabStockCount").textContent = stocks.length;
  $("tabNewsCount").textContent = newsFeed.length;

  renderDateSelect();
  renderOverview();
  populateFilters();
  renderHoldingsTable();
  renderAnalysisCards();
  renderNewsHub();
  renderEditor();
  renderSyncPanel();
}

function renderDateSelect() {
  const sel = $("dateSelect");
  const dates = state.index?.availableDates || [state.data.summary.reportDate];
  const current = state.data.summary.reportDate;
  sel.innerHTML = dates
    .map((d) => `<option value="${esc(d)}" ${d === current ? "selected" : ""}>日報：${esc(d)}</option>`)
    .join("");
}

function renderOverview() {
  const { summary, stocks } = state.data;

  // 1. KPI Cards
  const kpis = [
    {
      label: "組合總市值",
      badge: `${summary.stockCount} 股`,
      value: `HK$${fmtMoney(summary.totalMarketValue)}`,
      sub: `總入市成本 HK$${fmtMoney(summary.totalCost)}`,
      cls: "",
    },
    {
      label: "總帳面利潤",
      badge: fmtSignedPct(summary.totalPnlPct, 2),
      value: fmtSignedMoney(summary.totalPnl),
      sub: `盈利股 ${stocks.filter((s) => s.pnl > 0).length} 隻 ｜ 虧損股 ${stocks.filter((s) => s.pnl < 0).length} 隻`,
      cls: dirClass(summary.totalPnl),
    },
    {
      label: "今日市值變動",
      badge: fmtSignedPct(summary.dayPnlPct, 3),
      value: fmtSignedMoney(summary.dayPnl),
      sub: `上升 ${stocks.filter((s) => s.change > 0).length} 隻 ｜ 下跌 ${stocks.filter((s) => s.change < 0).length} 隻`,
      cls: dirClass(summary.dayPnl),
    },
    {
      label: "估算全年股息收入",
      badge: `息率 ${summary.estDivYieldPct.toFixed(2)}%`,
      value: `HK$${fmtMoney(summary.estAnnualDividendHkd)}`,
      sub: `平均每月 HK$${fmtMoney(Math.round(summary.estAnnualDividendHkd / 12))} ｜ 成本息率 ${summary.estYieldOnCostPct.toFixed(2)}%`,
      cls: "text-up",
    },
    {
      label: "組合加權估值",
      badge: `金融佔比 ${summary.financeWeightPct.toFixed(1)}%`,
      value: `${summary.avgPe.toFixed(2)}x PE`,
      sub: `加權市帳率 ${summary.avgPb.toFixed(2)}x PB`,
      cls: "",
    },
    (() => {
      const hsi = summary.hsi;
      if (!hsi || !Number.isFinite(Number(hsi.price)) || Number(hsi.price) <= 0) {
        return {
          label: "恆生指數 (HSI)",
          badge: "載入中…",
          badgeCls: "badge-neutral",
          value: "—",
          sub: "點擊「即時更新股價」同步最新恒指",
          cls: "",
        };
      }
      const chg = Number(hsi.change || 0);
      const pct = Number(hsi.changePct || 0);
      const chgStr = `${chg >= 0 ? "+" : ""}${fmtMoney(chg, 2)} 點`;
      const alpha = Number(summary.dayPnlPct || 0) - pct;
      const alphaStr = `${alpha >= 0 ? "跑贏" : "跑輸"}大市 ${alpha >= 0 ? "+" : ""}${alpha.toFixed(2)}%`;
      return {
        label: "恆生指數 (HSI)",
        badge: fmtSignedPct(pct, 2),
        badgeCls: pct > 0 ? "badge-up" : pct < 0 ? "badge-down" : "badge-neutral",
        value: fmtMoney(hsi.price, 2),
        sub: `升跌 ${chgStr} ｜ ${alphaStr}`,
        cls: dirClass(chg),
      };
    })(),
  ];

  $("kpiGrid").innerHTML = kpis
    .map(
      (k) => `
      <div class="kpi-card">
        <div class="kpi-label">
          <span>${esc(k.label)}</span>
          <span class="badge ${k.badgeCls || "badge-neutral"}">${esc(k.badge)}</span>
        </div>
        <div class="kpi-value ${k.cls}">${esc(k.value)}</div>
        <div class="kpi-sub">${esc(k.sub)}</div>
      </div>`
    )
    .join("");

  // 2. CIO Brief & Risk Alerts
  $("engineBadge").textContent = summary.analysisEngine;
  $("cioBriefText").textContent = summary.cioBrief;
  $("riskAlertsList").innerHTML = (summary.riskAlerts || [])
    .map(
      (a) => `
      <div class="alert-box ${a.level === "warning" ? "warning" : ""}">
        <div class="alert-title">${a.level === "warning" ? "⚠ " : "ℹ "}${esc(a.title)}</div>
        <div class="alert-detail">${esc(a.detail)}</div>
      </div>`
    )
    .join("");

  // 3. Sector Donut SVG
  const sectors = summary.sectors || [];
  const radius = 72;
  const circumference = 2 * Math.PI * radius;
  let offset = 0;
  const circles = sectors
    .map((sec, i) => {
      const dash = (sec.weightPct / 100) * circumference;
      const color = SECTOR_COLORS[i % SECTOR_COLORS.length];
      const svgCircle = `<circle cx="98" cy="98" r="${radius}" fill="none" stroke="${color}" stroke-width="24"
        stroke-dasharray="${dash.toFixed(2)} ${circumference.toFixed(2)}"
        stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 98 98)" />`;
      offset += dash;
      return svgCircle;
    })
    .join("");

  const legend = sectors
    .map((sec, i) => {
      const color = SECTOR_COLORS[i % SECTOR_COLORS.length];
      return `<div class="legend-row">
        <div class="legend-left">
          <span class="legend-dot" style="background:${color}"></span>
          <span><strong>${esc(sec.sector)}</strong> <span class="muted">(${sec.count}股)</span></span>
        </div>
        <div class="num"><strong>${sec.weightPct.toFixed(1)}%</strong> <span class="muted">HK$${fmtMoney(sec.marketValue)}</span></div>
      </div>`;
    })
    .join("");

  $("sectorChartContainer").innerHTML = `
    <div class="donut-wrap">
      <svg width="196" height="196" viewBox="0 0 196 196">
        <circle cx="98" cy="98" r="${radius}" fill="none" stroke="var(--border)" stroke-width="24" />
        ${circles}
      </svg>
      <div class="donut-center">
        <strong class="num">${summary.financeWeightPct.toFixed(1)}%</strong>
        <span>金融板塊合計</span>
      </div>
    </div>
    <div class="sector-legend">${legend}</div>
  `;

  // 4. P/L Contribution Horizontal Bars
  const sortedPnl = [...stocks].sort((a, b) => b.pnl - a.pnl);
  const maxAbsPnl = Math.max(...sortedPnl.map((s) => Math.abs(s.pnl)), 1);
  $("pnlBarContainer").innerHTML = sortedPnl
    .map((s) => {
      const pctWidth = Math.max(4, (Math.abs(s.pnl) / maxAbsPnl) * 100);
      const barColor = s.pnl >= 0 ? "var(--up)" : "var(--down)";
      return `<div class="pnl-bar-row" data-open-stock="${esc(s.code)}">
        <span style="font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(s.name)}</span>
        <div class="pnl-track">
          <div class="pnl-fill" style="width:${pctWidth.toFixed(1)}%;background:${barColor}"></div>
        </div>
        <span class="num ${dirClass(s.pnl)}" style="text-align:right;font-weight:700">${fmtSignedMoney(s.pnl)}</span>
      </div>`;
    })
    .join("");

  // 4b. Known Dividend Schedule & Approximate Payouts Card
  const divRows = [...stocks]
    .map((s) => ({ stock: s, info: getDividendInfo(s) }))
    .sort((a, b) => {
      // Upcoming first (soonest first), then known paid (most recent first), then non-paying
      if (a.info.status === "upcoming" && b.info.status !== "upcoming") return -1;
      if (b.info.status === "upcoming" && a.info.status !== "upcoming") return 1;
      if (a.info.status === "upcoming" && b.info.status === "upcoming") return a.info.ms - b.info.ms;
      if (a.info.status === "known" && b.info.status !== "known") return -1;
      if (b.info.status === "known" && a.info.status !== "known") return 1;
      return b.info.ms - a.info.ms;
    });

  const upcomingRows = divRows.filter((r) => r.info.status === "upcoming");
  const upcomingTotal = upcomingRows.reduce((sum, r) => sum + (r.info.lastAmt || 0), 0);
  const payingCount = divRows.filter((r) => r.info.status !== "none").length;

  const summaryBadgesEl = $("divScheduleSummaryBadges");
  if (summaryBadgesEl) {
    summaryBadgesEl.innerHTML = `
      ${
        upcomingRows.length
          ? `<span class="badge badge-div-upcoming">🔔 即將派息 ${upcomingRows.length} 隻 · 約 HK$${fmtMoney(upcomingTotal)}</span>`
          : ""
      }
      <span class="badge badge-div-known">📅 已知派息 ${payingCount}/${stocks.length} 隻 · 全年約 HK$${fmtMoney(summary.estAnnualDividendHkd)}</span>
    `;
  }

  const divGridEl = $("divScheduleGrid");
  if (divGridEl) {
    divGridEl.innerHTML = divRows
      .map(({ stock: s, info }) => {
        const isUp = info.status === "upcoming";
        const statusTag =
          info.status === "upcoming"
            ? `<span class="badge badge-div-upcoming">即將派息 · 剩 ${info.daysUntil} 日</span>`
            : info.status === "known"
            ? `<span class="badge badge-div-known">已知派息日</span>`
            : `<span class="badge badge-neutral">暫不派息</span>`;
        return `<div class="div-cal-item ${isUp ? "is-upcoming" : ""}" data-open-stock="${esc(s.code)}">
          <div class="div-cal-top">
            <div>
              <strong>${esc(s.name)}</strong> <span class="muted">${esc(s.code)}</span>
              <div class="muted">${esc(info.divPeriod || s.sector)} · ${fmtMoney(s.totalShares)} 股</div>
            </div>
            ${statusTag}
          </div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
            <div>${renderDividendDateBadge(s, true)}</div>
            <span class="muted">${info.exDivDate ? `除淨 ${esc(info.exDivDate)}` : "無除淨紀錄"}</span>
          </div>
          <div class="div-cal-amounts">
            <span>${info.lastAmt > 0 ? `該期約收 <strong class="num div-amount-highlight">HK$${fmtMoney(info.lastAmt)}</strong>` : `<span class="muted">該期 HK$0</span>`}</span>
            <span class="num muted">${info.annualAmt > 0 ? `全年約 <strong>HK$${fmtMoney(info.annualAmt)}</strong>` : "年息 HK$0"}</span>
          </div>
        </div>`;
      })
      .join("");
  }

  // 5. Today's Movers
  const movers = [...stocks].sort((a, b) => Math.abs(b.changePct) - Math.abs(a.changePct)).slice(0, 6);
  $("moversList").innerHTML = movers
    .map(
      (s) => `
      <div class="mover-row" data-open-stock="${esc(s.code)}">
        <div>
          <strong>${esc(s.name)}</strong> <span class="muted">${esc(s.code)}</span>
          <div class="muted">${esc(s.analysis?.headlineVerdict || "")}</div>
        </div>
        <div class="num" style="text-align:right;flex-shrink:0;margin-left:10px">
          <div><strong>HK$${s.price.toFixed(3)}</strong></div>
          <div class="${dirClass(s.changePct)}" style="font-weight:700">${fmtSignedPct(s.changePct, 2)} (${fmtSignedMoney(s.dayPnl)})</div>
        </div>
      </div>`
    )
    .join("");

  // 6. Rating Matrix
  const groups = [
    { key: "core_hold", label: "核心持有（收息與盈利支柱）", cls: "badge-up" },
    { key: "buy", label: "逢低吸納（具估值修復彈性）", cls: "badge-up" },
    { key: "hold", label: "謹慎持有（等待業績或反彈催化）", cls: "badge-info" },
    { key: "trim", label: "觀察減持", cls: "badge-warn" },
    { key: "review", label: "深度檢討（嚴控倉位去留）", cls: "badge-down" },
  ];

  $("ratingMatrix").innerHTML = groups
    .map((g) => {
      const matched = stocks.filter((s) => s.analysis?.ratingCode === g.key);
      if (!matched.length) return "";
      return `<div class="rating-group">
        <div class="rating-group-head">
          <span>${esc(g.label)}</span>
          <span class="badge ${g.cls}">${matched.length} 股</span>
        </div>
        <div class="stock-chips">
          ${matched
            .map(
              (s) => `<button class="stock-chip" data-open-stock="${esc(s.code)}">
                ${esc(s.name)} <span class="muted">${s.analysis.score}分</span>
              </button>`
            )
            .join("")}
        </div>
      </div>`;
    })
    .join("");
}

function populateFilters() {
  const sectors = Array.from(new Set(state.data.stocks.map((s) => s.sector)));
  const sectorSel = $("sectorFilter");
  const curSector = sectorSel.value || "ALL";
  sectorSel.innerHTML =
    `<option value="ALL">全部行業</option>` +
    sectors.map((s) => `<option value="${esc(s)}" ${s === curSector ? "selected" : ""}>${esc(s)}</option>`).join("");

  const newsStockSel = $("newsStockFilter");
  const curNewsStock = newsStockSel.value || "ALL";
  newsStockSel.innerHTML =
    `<option value="ALL">全部 ${state.data.stocks.length} 隻持股</option>` +
    state.data.stocks
      .map(
        (s) =>
          `<option value="${esc(s.code)}" ${s.code === curNewsStock ? "selected" : ""}>${esc(s.name)} (${esc(s.code)})</option>`
      )
      .join("");
}

function getFilteredStocks() {
  const q = ($("holdingSearch").value || "").trim().toLowerCase();
  const sector = $("sectorFilter").value;
  const rating = $("ratingFilter").value;
  const sortBy = $("sortSelect").value;

  let list = [...state.data.stocks];
  if (q) {
    list = list.filter(
      (s) =>
        s.name.toLowerCase().includes(q) ||
        s.code.toLowerCase().includes(q) ||
        (s.nameEn || "").toLowerCase().includes(q) ||
        s.sector.toLowerCase().includes(q)
    );
  }
  if (sector !== "ALL") list = list.filter((s) => s.sector === sector);
  if (rating !== "ALL") list = list.filter((s) => s.analysis?.ratingCode === rating);

  list.sort((a, b) => {
    if (sortBy === "score") return (b.analysis?.score || 0) - (a.analysis?.score || 0);
    if (sortBy === "payDate") {
      const ia = getDividendInfo(a);
      const ib = getDividendInfo(b);
      if (ia.status === "upcoming" && ib.status !== "upcoming") return -1;
      if (ib.status === "upcoming" && ia.status !== "upcoming") return 1;
      if (ia.status === "upcoming" && ib.status === "upcoming") return ia.ms - ib.ms;
      return ib.ms - ia.ms;
    }
    return Number(b[sortBy] || 0) - Number(a[sortBy] || 0);
  });
  return list;
}

function renderHoldingsTable() {
  const list = getFilteredStocks();
  const tbody = $("holdingsTableBody");

  if (!list.length) {
    tbody.innerHTML = `<tr><td colspan="10" style="text-align:center;padding:30px" class="muted">未找到符合篩選條件的持股</td></tr>`;
    return;
  }

  tbody.innerHTML = list
    .map((s) => {
      const hasMultiLots = s.lots.length > 1;
      const isExpanded = state.expandAllLots || state.expandedLots.has(s.code);
      const score = s.analysis?.score || 60;
      const scoreColor = score >= 75 ? "var(--up)" : score >= 55 ? "var(--accent)" : "var(--down)";
      const divInfo = getDividendInfo(s);

      const mainRow = `<tr class="stock-row" data-open-stock="${esc(s.code)}">
        <td>
          <div class="stock-name-cell">
            <div class="stock-title-line">
              <span>${esc(s.name)}</span>
              ${
                hasMultiLots
                  ? `<button class="lot-toggle-btn" data-toggle-lot="${esc(s.code)}" title="展開分批入市明細">
                      ${isExpanded ? "▾" : "▸"} ${s.lots.length}批
                    </button>`
                  : ""
              }
            </div>
            <div class="muted">${esc(s.code)} · ${esc(s.sector)}</div>
          </div>
        </td>
        <td class="num">
          <div><strong>HK$${s.price.toFixed(3)}</strong></div>
          <div class="${dirClass(s.changePct)}" style="font-size:12px;font-weight:600">
            ${s.change >= 0 ? "+" : ""}${s.change.toFixed(3)} (${fmtSignedPct(s.changePct, 2)})
          </div>
        </td>
        <td class="num">${renderSparklineSvg(s.sparkline, s.changePct)}</td>
        <td class="num">
          <div><strong>${fmtMoney(s.totalShares)} 股</strong></div>
          <div class="muted">均價 HK$${s.avgCost.toFixed(3)}</div>
        </td>
        <td class="num">
          <div><strong>HK$${fmtMoney(s.marketValue)}</strong></div>
          <div class="muted">佔比 ${s.weightPct.toFixed(1)}%</div>
        </td>
        <td class="num">
          <div class="${dirClass(s.pnl)}" style="font-weight:700">${fmtSignedMoney(s.pnl)}</div>
          <div class="${dirClass(s.pnlPct)}" style="font-size:12px">${fmtSignedPct(s.pnlPct, 1)}</div>
        </td>
        <td class="num">
          <div class="div-cell">
            ${renderDividendDateBadge(s, true)}
            <div class="num" style="font-size:12px;font-weight:700;color:${divInfo.status === "upcoming" ? "var(--div-upcoming)" : divInfo.lastAmt > 0 ? "var(--div-known)" : "var(--text-muted)"}">
              ${divInfo.lastAmt > 0 ? `該期約 HK$${fmtMoney(divInfo.lastAmt)}` : "—"}
            </div>
            <div class="muted" style="font-size:11.5px">${divInfo.annualAmt > 0 ? `全年約 HK$${fmtMoney(divInfo.annualAmt)}` : "不派息"}</div>
          </div>
        </td>
        <td class="num">
          <div>PE ${s.pe ? s.pe.toFixed(1) : "—"} / PB ${s.pb ? s.pb.toFixed(2) : "—"}</div>
          <div class="muted">${s.divYieldPct > 0 ? `息率 ${s.divYieldPct.toFixed(1)}% (成本${s.yieldOnCostPct.toFixed(1)}%)` : "不派息"}</div>
        </td>
        <td>
          <span class="badge ${ratingBadgeClass(s.analysis?.ratingCode)}">${esc(s.analysis?.rating || "—")}</span>
          <div class="score-bar-wrap">
            <div class="score-bar"><span style="width:${score}%;background:${scoreColor}"></span></div>
            <span class="num muted" style="font-weight:700">${score}分</span>
          </div>
        </td>
        <td class="num">
          <button class="btn-secondary" style="padding:5px 10px;font-size:12px" data-open-stock="${esc(s.code)}">詳情</button>
        </td>
      </tr>`;

      const lotRows =
        hasMultiLots && isExpanded
          ? s.lots
              .map(
                (l, i) => `<tr class="lot-subrow">
                <td style="padding-left:30px">↳ 第 ${i + 1} 批 ${l.note ? `· ${esc(l.note)}` : ""}</td>
                <td class="num muted">入市 HK$${l.entryPrice.toFixed(3)}</td>
                <td class="num muted">—</td>
                <td class="num">${fmtMoney(l.shares)} 股</td>
                <td class="num">市值 HK$${fmtMoney(l.marketValue)}</td>
                <td class="num ${dirClass(l.pnl)}">${fmtSignedMoney(l.pnl)} (${fmtSignedPct(l.pnlPct, 1)})</td>
                <td colspan="4" class="muted">該批成本 HK$${fmtMoney(l.cost)}</td>
              </tr>`
              )
              .join("")
          : "";

      return mainRow + lotRows;
    })
    .join("");
}

function renderAnalysisCards() {
  const list = getFilteredStocks();
  $("analysisCardsGrid").innerHTML = list
    .map((s) => {
      const a = s.analysis || {};
      const divInfo = getDividendInfo(s);
      return `<article class="analysis-card" data-open-stock="${esc(s.code)}">
        <div class="ac-head">
          <div>
            <div style="font-size:15.5px;font-weight:800">${esc(s.name)} <span class="muted" style="font-weight:500">${esc(s.code)}</span></div>
            <div class="muted">${esc(s.sector)} ｜ 佔組合 ${s.weightPct.toFixed(1)}% ｜ 風險：${esc(a.riskLevel || "中")}</div>
          </div>
          <div style="text-align:right">
            <span class="badge ${ratingBadgeClass(a.ratingCode)}">${esc(a.rating || "—")} · ${a.score || 0}分</span>
            <div class="num ${dirClass(s.pnlPct)}" style="font-size:12px;font-weight:700;margin-top:4px">
              現價 HK$${s.price.toFixed(2)} ｜ 盈虧 ${fmtSignedPct(s.pnlPct, 1)}
            </div>
          </div>
        </div>

        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
          ${renderDividendDateBadge(s)}
          <span class="num muted" style="font-size:12px">
            ${divInfo.lastAmt > 0 ? `該期約 <strong>HK$${fmtMoney(divInfo.lastAmt)}</strong> ｜ ` : ""}${divInfo.annualAmt > 0 ? `全年約 <strong>HK$${fmtMoney(divInfo.annualAmt)}</strong>` : "暫不派息"}
          </span>
        </div>

        <div class="ac-verdict">${esc(a.headlineVerdict || "")}</div>
        <div class="ac-strategy"><strong>持倉策略：</strong>${esc(a.positionStrategy || "")}</div>

        <div class="ac-footer">
          <span>相關新聞 ${(s.news || []).length} 則 ｜ 目標參考 ${esc(a.keyLevels?.targetConsensus || "—")}</span>
          <span style="color:var(--accent);font-weight:700">查看完整報告 →</span>
        </div>
      </article>`;
    })
    .join("");
}

function renderNewsHub() {
  const q = ($("newsSearch").value || "").trim().toLowerCase();
  const stockCode = $("newsStockFilter").value;
  const sent = state.newsSentimentFilter;

  let items = [...(state.data.newsFeed || [])];
  if (stockCode !== "ALL") items = items.filter((n) => n.stockCode === stockCode);
  if (sent !== "ALL") items = items.filter((n) => n.sentiment === sent);
  if (q) {
    items = items.filter(
      (n) =>
        (n.title || "").toLowerCase().includes(q) ||
        (n.stockName || "").toLowerCase().includes(q) ||
        (n.impact || "").toLowerCase().includes(q) ||
        (n.source || "").toLowerCase().includes(q)
    );
  }

  const grid = $("newsFeedGrid");
  if (!items.length) {
    grid.innerHTML = `<div class="card muted" style="grid-column:1/-1;text-align:center">未找到符合條件的新聞項目。</div>`;
    return;
  }

  grid.innerHTML = items
    .map(
      (n) => `
      <article class="news-card">
        <div class="news-meta">
          <div>
            <button class="stock-chip" data-open-stock="${esc(n.stockCode)}">
              ${esc(n.stockName)} ${esc(n.stockCode)}
            </button>
            <span class="muted" style="margin-left:6px">佔比 ${Number(n.weightPct || 0).toFixed(1)}%</span>
          </div>
          ${sentimentBadge(n.sentiment)}
        </div>
        <h3 class="news-title">
          <a href="${esc(n.link || "#")}" target="_blank" rel="noopener noreferrer">${esc(n.title)}</a>
        </h3>
        <div class="news-impact"><strong>影響解讀：</strong>${esc(n.impact || "常規市場追蹤資訊。")}</div>
        <div class="muted" style="display:flex;justify-content:space-between;font-size:12px">
          <span>來源：${esc(n.source || "財經媒體")}</span>
          <span>${esc(n.publishedAt || "")}</span>
        </div>
      </article>`
    )
    .join("");
}

/* ---------- Stock Deep-Dive Drawer ---------- */
function openStockDrawer(code) {
  const s = state.data.stocks.find((x) => x.code === code);
  if (!s) return;
  state.selectedStockCode = code;
  const a = s.analysis || {};
  const divInfo = getDividendInfo(s);

  $("drawerTitleWrap").innerHTML = `
    <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
      <h2 style="margin:0;font-size:20px">${esc(s.name)}</h2>
      <span class="badge badge-neutral">${esc(s.code)}</span>
      <span class="badge ${ratingBadgeClass(a.ratingCode)}">${esc(a.rating || "—")} (${a.score || 0}分)</span>
      ${renderDividendDateBadge(s)}
    </div>
    <div class="muted" style="margin-top:4px">${esc(s.sector)} ｜ 風險等級：${esc(a.riskLevel || "中")} ｜ 引擎：${esc(a.engine || "")}</div>
  `;

  const lotsHtml = s.lots
    .map(
      (l, idx) => `
      <tr>
        <td>第 ${idx + 1} 批 ${l.note ? `(${esc(l.note)})` : ""}</td>
        <td class="num">${fmtMoney(l.shares)}</td>
        <td class="num">HK$${l.entryPrice.toFixed(3)}</td>
        <td class="num">HK$${fmtMoney(l.cost)}</td>
        <td class="num ${dirClass(l.pnl)}" style="font-weight:700">${fmtSignedMoney(l.pnl)} (${fmtSignedPct(l.pnlPct, 1)})</td>
      </tr>`
    )
    .join("");

  const newsHtml = (s.news || [])
    .map(
      (n) => `
      <div class="news-card" style="padding:12px">
        <div class="news-meta">
          <span class="muted">${esc(n.source)} · ${esc(n.publishedAt)}</span>
          ${sentimentBadge(n.sentiment)}
        </div>
        <div style="font-weight:700;font-size:13.5px">
          <a href="${esc(n.link || "#")}" target="_blank" rel="noopener noreferrer" style="color:var(--text);text-decoration:none">${esc(n.title)} ↗</a>
        </div>
        <div class="muted" style="font-size:12.5px">${esc(n.impact || "")}</div>
      </div>`
    )
    .join("");

  $("drawerBody").innerHTML = `
    <div class="drawer-metrics">
      <div class="mini-metric">
        <span>現價（今日）</span>
        <strong class="num">HK$${s.price.toFixed(3)}</strong>
        <div class="num ${dirClass(s.changePct)}" style="font-size:11.5px;font-weight:700">${fmtSignedPct(s.changePct, 2)}</div>
      </div>
      <div class="mini-metric">
        <span>平均入市成本</span>
        <strong class="num">HK$${s.avgCost.toFixed(3)}</strong>
        <div class="muted" style="font-size:11.5px">${s.breakevenGainPct > 0 ? `回本需升 ${s.breakevenGainPct}%` : "已高於成本價"}</div>
      </div>
      <div class="mini-metric">
        <span>帳面盈虧</span>
        <strong class="num ${dirClass(s.pnl)}">${fmtSignedMoney(s.pnl)}</strong>
        <div class="num ${dirClass(s.pnlPct)}" style="font-size:11.5px;font-weight:700">${fmtSignedPct(s.pnlPct, 2)}</div>
      </div>
      <div class="mini-metric">
        <span>估值與估算股息</span>
        <strong class="num">${s.pe ? s.pe.toFixed(1) + "x PE" : "—"}</strong>
        <div class="muted" style="font-size:11.5px">息率 ${s.divYieldPct.toFixed(1)}% / 成本息 ${s.yieldOnCostPct.toFixed(1)}%</div>
      </div>
    </div>

    <div class="analysis-block strategy-highlight">
      <h4>📌 針對你持倉成本的專屬操作建議（佔組合 ${s.weightPct.toFixed(1)}%）</h4>
      <p>${esc(a.positionStrategy || "")}</p>
    </div>

    <div class="analysis-block">
      <h4>1. 基本面與核心業務近況</h4>
      <p>${esc(a.fundamentals || "")}</p>
    </div>

    <div class="analysis-block">
      <h4>2. 估值安全邊際與股息評估</h4>
      <p>${esc(a.valuation || "")}</p>
      <div style="margin-top:10px;display:flex;align-items:center;gap:8px;flex-wrap:wrap">
        ${renderDividendDateBadge(s)}
        <span class="num" style="font-size:12.5px;font-weight:700;color:${divInfo.status === "upcoming" ? "var(--div-upcoming)" : "var(--div-known)"}">
          ${divInfo.lastAmt > 0 ? `該期約收 HK$${fmtMoney(divInfo.lastAmt)}` : "該期 HK$0"}
        </span>
        <span class="num muted" style="font-size:12px">｜ 全年估算約 HK$${fmtMoney(s.estAnnualIncomeHkd)}</span>
      </div>
      <div class="muted" style="margin-top:6px;font-size:12px">
        ${divInfo.divPeriod ? `期別：${esc(divInfo.divPeriod)} ｜ ` : ""}除淨日：${esc(s.exDivDate)} ｜ 派息日：${esc(s.payDate || "N/A")} ｜ 每股股息：${esc(s.lastDividend)}
      </div>
    </div>

    <div class="analysis-block">
      <h4>3. 今日新聞情緒綜合解讀</h4>
      <p>${esc(a.newsImpact || "")}</p>
    </div>

    <div class="bullets-grid">
      <div class="bullets-box">
        <strong class="text-up">▲ 核心上行催化劑</strong>
        <ul>${(a.catalysts || []).map((c) => `<li>${esc(c)}</li>`).join("")}</ul>
      </div>
      <div class="bullets-box">
        <strong class="text-down">▼ 主要潛在風險</strong>
        <ul>${(a.risks || []).map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
      </div>
    </div>

    <div class="drawer-metrics" style="grid-template-columns:repeat(3,1fr)">
      <div class="mini-metric">
        <span>技術參考支撐</span>
        <strong class="num">${esc(a.keyLevels?.support || "—")}</strong>
      </div>
      <div class="mini-metric">
        <span>短期參考阻力</span>
        <strong class="num">${esc(a.keyLevels?.resistance || "—")}</strong>
      </div>
      <div class="mini-metric">
        <span>大行共識目標參考</span>
        <strong class="num text-up">${esc(a.keyLevels?.targetConsensus || "—")}</strong>
      </div>
    </div>

    <div>
      <h4 style="margin:0 0 8px">分批持倉明細（共 ${s.lots.length} 批，合計 ${fmtMoney(s.totalShares)} 股）</h4>
      <div class="table-scroll" style="border:1px solid var(--border);border-radius:10px">
        <table class="data-table">
          <thead>
            <tr><th>批次</th><th class="num">股數</th><th class="num">入市價</th><th class="num">成本</th><th class="num">帳面盈虧</th></tr>
          </thead>
          <tbody>${lotsHtml}</tbody>
        </table>
      </div>
    </div>

    <div>
      <h4 style="margin:0 0 8px">該股相關最新新聞（${(s.news || []).length} 則）</h4>
      <div style="display:flex;flex-direction:column;gap:8px">${newsHtml || `<div class="muted">暫無相關新聞</div>`}</div>
    </div>
  `;

  $("drawerBackdrop").classList.remove("hidden");
  $("stockDrawer").classList.remove("hidden");
}

function closeStockDrawer() {
  $("drawerBackdrop").classList.add("hidden");
  $("stockDrawer").classList.add("hidden");
}

/* ---------- Portfolio Lot Editor ---------- */
function renderEditor() {
  const modeNote = $("editorModeNote");
  if (state.backendMode === "local_live_server") {
    modeNote.textContent = "目前連接至本機即時伺服器：按「儲存並即時重算」會直接寫入 data/portfolio.json 並立即更新儀表板。";
  } else {
    modeNote.textContent = "目前為靜態雲端模式：修改後會即時套用並儲存於瀏覽器；如要同步到 GitHub 每日自動更新，請按「匯出 portfolio.json」覆蓋倉庫中的 data/portfolio.json。";
  }

  const pf = state.portfolioDraft;
  if (!pf) return;

  $("editorList").innerHTML = pf.stocks
    .map(
      (s, sIdx) => `
      <div class="editor-stock-block" data-stock-idx="${sIdx}">
        <div class="editor-stock-head">
          <div>
            <strong>${esc(s.name)}</strong> <span class="muted">${esc(s.code)} · ${esc(s.sector)}</span>
          </div>
          <div style="display:flex;gap:6px">
            <button class="btn-secondary" style="padding:5px 10px;font-size:12px" data-add-lot="${sIdx}">+ 新增批次</button>
            <button class="btn-danger" data-remove-stock="${sIdx}">移除股票</button>
          </div>
        </div>
        ${s.lots
          .map(
            (lot, lIdx) => `
            <div class="lot-edit-row">
              <input type="number" min="1" step="1" value="${lot.shares}" data-lot-field="shares" data-s="${sIdx}" data-l="${lIdx}" placeholder="股數" title="股數" />
              <input type="number" min="0.001" step="0.001" value="${lot.entryPrice}" data-lot-field="entryPrice" data-s="${sIdx}" data-l="${lIdx}" placeholder="入市價" title="入市價 (HK$)" />
              <input type="text" value="${esc(lot.note || "")}" data-lot-field="note" data-s="${sIdx}" data-l="${lIdx}" placeholder="批次備註（例如：第一批建倉）" />
              <button class="btn-danger" data-remove-lot="${sIdx}:${lIdx}" ${s.lots.length === 1 ? "disabled" : ""}>刪除</button>
            </div>`
          )
          .join("")}
      </div>`
    )
    .join("");
}

function collectDraftFromInputs() {
  document.querySelectorAll("[data-lot-field]").forEach((el) => {
    const sIdx = Number(el.dataset.s);
    const lIdx = Number(el.dataset.l);
    const field = el.dataset.lotField;
    const lot = state.portfolioDraft?.stocks?.[sIdx]?.lots?.[lIdx];
    if (!lot) return;
    if (field === "shares") lot.shares = Math.max(0, parseInt(el.value || "0", 10));
    else if (field === "entryPrice") lot.entryPrice = Math.max(0, parseFloat(el.value || "0"));
    else lot.note = el.value;
  });
}

async function savePortfolioDraft() {
  collectDraftFromInputs();
  if (state.backendMode === "local_live_server") {
    try {
      const res = await fetch("/api/portfolio", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ portfolio: state.portfolioDraft }),
      });
      const json = await res.json();
      if (!json.ok) throw new Error(json.error || "儲存失敗");
      state.data = json.data;
      renderAll();
      showToast("已寫入 data/portfolio.json 並重新計算全組合數據！");
    } catch (err) {
      showToast(`儲存失敗：${err.message}`);
    }
  } else {
    localStorage.setItem(STORAGE_KEYS.customPortfolio, JSON.stringify(state.portfolioDraft));
    state.data = recalcDatasetWithPortfolio(state.data, state.portfolioDraft);
    renderAll();
    showToast("已即時重算並儲存至瀏覽器！（可匯出 portfolio.json 同步至雲端）");
  }
}

/* ---------- Cloud Sync & Browser-Direct Live HKEX Quote Engine ---------- */
function hkCode5(code) {
  return String(code || "").toUpperCase().replace(".HK", "").padStart(5, "0");
}

function formatHktNow() {
  try {
    const parts = new Intl.DateTimeFormat("sv-SE", {
      timeZone: "Asia/Hong_Kong",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    }).formatToParts(new Date());
    const get = (t) => parts.find((p) => p.type === t)?.value || "00";
    return `${get("year")}-${get("month")}-${get("day")} ${get("hour")}:${get("minute")}:${get("second")} HKT`;
  } catch {
    return new Date().toLocaleString("zh-HK");
  }
}

function fetchLiveQuotesTencentBrowser(stocks, includeHsi = true) {
  return new Promise((resolve) => {
    const codeMap = new Map((stocks || []).map((s) => [hkCode5(s.code), s.code]));
    const keys = Array.from(codeMap.keys());
    const queryParts = keys.map((c5) => `r_hk${c5}`);
    if (includeHsi) queryParts.push("r_hkHSI", "hkHSI");
    if (!queryParts.length) return resolve({});

    const query = queryParts.join(",");
    const script = document.createElement("script");
    script.charset = "gbk";
    script.async = true;
    script.src = `https://qt.gtimg.cn/q=${query}&_t=${Date.now()}`;

    let settled = false;
    const finish = (result) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      script.remove();
      resolve(result);
    };

    const timer = setTimeout(() => finish({}), 6500);

    script.onload = () => {
      const out = {};
      for (const [c5, fullCode] of codeMap.entries()) {
        const varName = `v_r_hk${c5}`;
        const raw = window[varName];
        try {
          delete window[varName];
        } catch {
          window[varName] = undefined;
        }
        if (typeof raw !== "string" || !raw) continue;
        const parts = raw.split("~");
        if (parts.length < 35) continue;
        const price = parseFloat(parts[3]);
        const prevClose = parseFloat(parts[4]) || price;
        if (!Number.isFinite(price) || price <= 0) continue;
        let change = parseFloat(parts[31]);
        let changePct = parseFloat(parts[32]);
        if (!Number.isFinite(change)) change = Number((price - prevClose).toFixed(4));
        if (!Number.isFinite(changePct)) {
          changePct = prevClose ? Number(((change / prevClose) * 100).toFixed(3)) : 0;
        }
        const pe = parseFloat(parts[39]);
        out[fullCode] = {
          price: Number(price.toFixed(3)),
          change: Number(change.toFixed(3)),
          changePct: Number(changePct.toFixed(3)),
          pe: Number.isFinite(pe) && pe > 0 ? Number(pe.toFixed(2)) : null,
          source: "騰訊港股即時報價",
        };
      }

      if (includeHsi) {
        for (const hsiVar of ["v_r_hkHSI", "v_hkHSI"]) {
          const raw = window[hsiVar];
          try {
            delete window[hsiVar];
          } catch {
            window[hsiVar] = undefined;
          }
          if (out.__HSI__ || typeof raw !== "string" || !raw) continue;
          const parts = raw.split("~");
          if (parts.length < 35) continue;
          const price = parseFloat(parts[3]);
          const prevClose = parseFloat(parts[4]) || price;
          if (!Number.isFinite(price) || price <= 1000) continue;
          let change = parseFloat(parts[31]);
          let changePct = parseFloat(parts[32]);
          if (!Number.isFinite(change)) change = Number((price - prevClose).toFixed(2));
          if (!Number.isFinite(changePct)) {
            changePct = prevClose ? Number(((change / prevClose) * 100).toFixed(2)) : 0;
          }
          out.__HSI__ = {
            price: Number(price.toFixed(2)),
            prevClose: Number(prevClose.toFixed(2)),
            change: Number(change.toFixed(2)),
            changePct: Number(changePct.toFixed(2)),
            dayHigh: parseFloat(parts[33]) || null,
            dayLow: parseFloat(parts[34]) || null,
            source: "騰訊恒指即時報價",
          };
        }
      }
      finish(out);
    };

    script.onerror = () => finish({});
    document.head.appendChild(script);
  });
}

function fetchLiveQuotesEastMoneyBrowser(stocks, includeHsi = false) {
  return new Promise((resolve) => {
    const codeMap = new Map((stocks || []).map((s) => [hkCode5(s.code), s.code]));
    const keys = Array.from(codeMap.keys());
    const secidParts = keys.map((c5) => `116.${c5}`);
    if (includeHsi) secidParts.push("100.HSI");
    if (!secidParts.length) return resolve({});

    const cbName = `__carlEmQuotes_${Date.now()}_${Math.floor(Math.random() * 10000)}`;
    const secids = secidParts.join(",");
    const script = document.createElement("script");
    script.async = true;
    script.src =
      `https://push2.eastmoney.com/api/qt/ulist.np/get?fltt=2&invt=2` +
      `&fields=f2,f3,f4,f9,f12,f15,f16,f18,f23&secids=${secids}&cb=${cbName}&_t=${Date.now()}`;

    let settled = false;
    const finish = (result) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      script.remove();
      try {
        delete window[cbName];
      } catch {
        window[cbName] = undefined;
      }
      resolve(result);
    };

    const timer = setTimeout(() => finish({}), 6500);

    window[cbName] = (payload) => {
      const out = {};
      const rows = payload?.data?.diff || [];
      for (const row of rows) {
        const rawCode = String(row.f12 || "").toUpperCase();
        const price = parseFloat(row.f2);
        if (!Number.isFinite(price) || price <= 0) continue;
        const prevClose = parseFloat(row.f18) || price;
        const change = Number.isFinite(parseFloat(row.f4))
          ? parseFloat(row.f4)
          : Number((price - prevClose).toFixed(4));
        const changePct = Number.isFinite(parseFloat(row.f3))
          ? parseFloat(row.f3)
          : prevClose
          ? Number(((change / prevClose) * 100).toFixed(3))
          : 0;

        if (rawCode === "HSI") {
          out.__HSI__ = {
            price: Number(price.toFixed(2)),
            prevClose: Number(prevClose.toFixed(2)),
            change: Number(change.toFixed(2)),
            changePct: Number(changePct.toFixed(2)),
            dayHigh: parseFloat(row.f15) || null,
            dayLow: parseFloat(row.f16) || null,
            source: "東方財富恒指即時報價",
          };
          continue;
        }

        const c5 = rawCode.padStart(5, "0");
        const fullCode = codeMap.get(c5);
        if (!fullCode) continue;
        const pe = parseFloat(row.f9);
        const pb = parseFloat(row.f23);
        out[fullCode] = {
          price: Number(price.toFixed(3)),
          change: Number(change.toFixed(3)),
          changePct: Number(changePct.toFixed(3)),
          pe: Number.isFinite(pe) && pe > 0 ? Number(pe.toFixed(2)) : null,
          pb: Number.isFinite(pb) && pb > 0 ? Number(pb.toFixed(2)) : null,
          source: "東方財富港股即時報價",
        };
      }
      finish(out);
    };

    script.onerror = () => finish({});
    document.head.appendChild(script);
  });
}

async function fetchLiveQuotesBrowser(stocks) {
  let quotes = await fetchLiveQuotesTencentBrowser(stocks, true);
  const missing = stocks.filter((s) => !quotes[s.code]);
  const needHsi = !quotes.__HSI__;
  if (missing.length > 0 || needHsi) {
    const emQuotes = await fetchLiveQuotesEastMoneyBrowser(missing, needHsi);
    quotes = { ...quotes, ...emQuotes };
  }
  return quotes;
}

async function fetchLiveHsiOnlyBrowser() {
  let res = await fetchLiveQuotesTencentBrowser([], true);
  if (!res.__HSI__) {
    res = await fetchLiveQuotesEastMoneyBrowser([], true);
  }
  return res.__HSI__ || null;
}

function applyLiveQuotesToState(quoteMap) {
  const hsiQuote = quoteMap.__HSI__ || null;
  const updatedCodes = Object.keys(quoteMap).filter((k) => k !== "__HSI__");
  if ((!updatedCodes.length && !hsiQuote) || !state.data) return 0;

  // Update prices on current stocks & draft snapshots
  const draftByCode = new Map((state.portfolioDraft?.stocks || []).map((s) => [s.code, s]));
  state.data.stocks.forEach((s) => {
    const q = quoteMap[s.code];
    if (!q) return;
    s.price = q.price;
    s.change = q.change;
    s.changePct = q.changePct;
    if (q.pe) s.pe = q.pe;
    if (q.pb) s.pb = q.pb;
    s.quoteSource = q.source;
    if (Array.isArray(s.sparkline) && s.sparkline.length > 0) {
      s.sparkline = [...s.sparkline.slice(0, -1), q.price];
    }
    const d = draftByCode.get(s.code);
    if (d?.snapshot) {
      d.snapshot.price = q.price;
      d.snapshot.change = q.change;
      d.snapshot.changePct = q.changePct;
      if (q.pe) d.snapshot.pe = q.pe;
      if (q.pb) d.snapshot.pb = q.pb;
    }
  });

  // Recalculate all lots, stock totals, weights, sectors, KPIs
  const draft = state.portfolioDraft || buildDraftFromData(state.data);
  const recalculated = recalcDatasetWithPortfolio(state.data, draft);
  if (hsiQuote) recalculated.summary.hsi = hsiQuote;

  const nowHkt = formatHktNow();
  recalculated.summary.updatedAt = `${nowHkt}（盤中即時價）`;

  // Keep CIO brief numbers in sync with live intraday quotes
  const s = recalculated.summary;
  const topUp = [...recalculated.stocks].sort((a, b) => b.changePct - a.changePct)[0];
  const topDn = [...recalculated.stocks].sort((a, b) => a.changePct - b.changePct)[0];
  const hsiNote = s.hsi
    ? `恒生指數現報 ${fmtMoney(s.hsi.price, 2)} 點（${s.hsi.change >= 0 ? "+" : ""}${fmtMoney(s.hsi.change, 2)} / ${fmtSignedPct(s.hsi.changePct, 2)}）。`
    : "";
  recalculated.summary.cioBrief =
    `截至 ${nowHkt}（盤中即時價），Carl 投資組合總市值 HK$${fmtMoney(s.totalMarketValue)}，總帳面盈利 ${fmtSignedMoney(s.totalPnl)}（${fmtSignedPct(s.totalPnlPct, 2)}），` +
    `今日組合變動 ${fmtSignedMoney(s.dayPnl)}（${fmtSignedPct(s.dayPnlPct, 3)}）。${hsiNote}` +
    `組合核心由高息銀行股（金融佔比 ${s.financeWeightPct.toFixed(1)}%）及公用事業支撐，估算全年現金股息約 HK$${fmtMoney(s.estAnnualDividendHkd)}（現價股息率 ${s.estDivYieldPct.toFixed(2)}%，成本股息率 ${s.estYieldOnCostPct.toFixed(2)}%）。` +
    (topUp && topDn
      ? `今日領漲個股為${topUp.name}（${fmtSignedPct(topUp.changePct, 2)}），受壓較大為${topDn.name}（${fmtSignedPct(topDn.changePct, 2)}）。`
      : "");

  recalculated.meta = {
    ...(recalculated.meta || {}),
    updatedAt: `${nowHkt}（盤中即時價）`,
    liveQuotesFetched: updatedCodes.length,
    mode: "browser_live_quotes",
  };
  state.data = recalculated;
  return updatedCodes.length;
}

function renderSyncPanel() {
  const meta = state.data.meta || {};
  $("geminiKeyInput").value = localStorage.getItem(STORAGE_KEYS.geminiKey) || "";
  $("geminiModelSelect").value = localStorage.getItem(STORAGE_KEYS.geminiModel) || "gemini-2.5-flash";

  $("syncStatusBox").innerHTML = `
    <div><strong>運行環境：</strong>${state.backendMode === "local_live_server" ? "本機即時伺服器（支援一鍵即時報價、新聞與 AI 分析）" : "雲端網頁模式（按鈕可 1 秒即時抓取盤中港股價位；GitHub Actions 每日 17:17 HKT 自動更新新聞與分析）"}</div>
    <div><strong>最近更新：</strong>${esc(meta.reportDate || "")}（${esc(meta.updatedAt || "")}）</div>
    <div><strong>數據覆蓋：</strong>股價 ${meta.liveQuotesFetched || 0}/${state.data.stocks.length} ｜ 新聞 ${meta.liveNewsFetched || 0}/${state.data.stocks.length} ｜ AI 分析 ${meta.aiAnalyzedStocks || 0}/${state.data.stocks.length}</div>
    <div><strong>伺服器環境變數 GEMINI_API_KEY：</strong>${state.hasEnvGeminiKey ? "已設定 ✓" : "未設定（可於 GitHub Secrets 加入免費 Groq 或 DeepSeek API Key）"}</div>
  `;
}

async function triggerLiveRefresh() {
  const btn = $("refreshNowBtn");
  const text = $("refreshBtnText");
  btn.disabled = true;
  text.textContent = "即時抓取中…";

  try {
    // 1. If running on local server / Vercel backend, do full refresh (quotes + news + AI)
    if (state.backendMode === "local_live_server") {
      const geminiApiKey = (localStorage.getItem(STORAGE_KEYS.geminiKey) || "").trim();
      const geminiModel = localStorage.getItem(STORAGE_KEYS.geminiModel) || "gemini-2.5-flash";
      const res = await fetch("/api/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          geminiApiKey,
          geminiModel,
          portfolio: state.portfolioDraft,
        }),
      });
      if (res.ok) {
        const json = await res.json();
        if (json.ok) {
          state.data = json.data;
          renderAll();
          const m = json.data.meta;
          showToast(`完整更新完成！抓取 ${m.liveQuotesFetched} 隻股價、${m.liveNewsFetched} 股新聞，AI 分析 ${m.aiAnalyzedStocks} 股。`, 4500);
          return;
        }
      }
    }

    // 2. Cloud Static Mode (GitHub Pages on iPad / Mac): Direct browser live HKEX quotes!
    const quotes = await fetchLiveQuotesBrowser(state.data.stocks);
    const count = applyLiveQuotesToState(quotes);
    if (count > 0) {
      renderAll();
      if (state.selectedStockCode && !$("stockDrawer").classList.contains("hidden")) {
        openStockDrawer(state.selectedStockCode);
      }
      showToast(
        `⚡ 即時報價已更新（${count}/${state.data.stocks.length} 股）｜最新市值 HK$${fmtMoney(state.data.summary.totalMarketValue)}`,
        4000
      );
    } else {
      showToast("暫時未能連接即時報價源，請檢查網絡後重試。", 4000);
    }
  } catch {
    showToast("即時更新失敗，請稍後再試。", 4000);
  } finally {
    btn.disabled = false;
    text.textContent = "即時更新股價";
  }
}

/* ---------- Events & Initialization ---------- */
function bindEvents() {
  // Tabs
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const tab = btn.dataset.tab;
      document.querySelectorAll(".nav-tab").forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tab}`));
    });
  });

  // Theme & Color Scheme
  const applyPrefs = () => {
    const theme = localStorage.getItem(STORAGE_KEYS.theme) || "light";
    const scheme = localStorage.getItem(STORAGE_KEYS.colorScheme) || "hk";
    document.body.dataset.theme = theme;
    document.body.dataset.colorScheme = scheme;
    $("themeToggleBtn").textContent = theme === "dark" ? "淺色" : "深色";
    $("colorSchemeBtn").textContent = scheme === "hk" ? "綠升紅跌" : "紅升綠跌";
  };
  applyPrefs();

  $("themeToggleBtn").addEventListener("click", () => {
    const next = document.body.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem(STORAGE_KEYS.theme, next);
    applyPrefs();
  });

  $("colorSchemeBtn").addEventListener("click", () => {
    const next = document.body.dataset.colorScheme === "hk" ? "cn" : "hk";
    localStorage.setItem(STORAGE_KEYS.colorScheme, next);
    applyPrefs();
  });

  // Historical date switcher
  $("dateSelect").addEventListener("change", (e) => {
    const d = e.target.value;
    if (d) loadData(d).then(() => showToast(`已切換至 ${d} 歷史日報`));
  });

  // Filters
  ["holdingSearch", "sectorFilter", "ratingFilter", "sortSelect"].forEach((id) => {
    $(id).addEventListener("input", () => {
      renderHoldingsTable();
      renderAnalysisCards();
    });
  });

  $("expandAllLotsBtn").addEventListener("click", () => {
    state.expandAllLots = !state.expandAllLots;
    $("expandAllLotsBtn").textContent = state.expandAllLots ? "收合分批明細" : "展開分批明細";
    renderHoldingsTable();
  });

  // News Hub filters
  $("newsSearch").addEventListener("input", renderNewsHub);
  $("newsStockFilter").addEventListener("change", renderNewsHub);
  $("newsSentimentPills").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-sentiment]");
    if (!btn) return;
    state.newsSentimentFilter = btn.dataset.sentiment;
    document.querySelectorAll("#newsSentimentPills .pill").forEach((p) => p.classList.toggle("active", p === btn));
    renderNewsHub();
  });

  // Delegated click for opening stock drawer & toggling lot rows
  document.addEventListener("click", (e) => {
    const lotToggle = e.target.closest("[data-toggle-lot]");
    if (lotToggle) {
      e.stopPropagation();
      const code = lotToggle.dataset.toggleLot;
      if (state.expandedLots.has(code)) state.expandedLots.delete(code);
      else state.expandedLots.add(code);
      renderHoldingsTable();
      return;
    }

    const openEl = e.target.closest("[data-open-stock]");
    if (openEl) {
      openStockDrawer(openEl.dataset.openStock);
    }
  });

  $("closeDrawerBtn").addEventListener("click", closeStockDrawer);
  $("drawerBackdrop").addEventListener("click", closeStockDrawer);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeStockDrawer();
      closeModal();
    }
  });

  // Editor events
  $("editorList").addEventListener("click", (e) => {
    const addLotBtn = e.target.closest("[data-add-lot]");
    if (addLotBtn) {
      collectDraftFromInputs();
      const idx = Number(addLotBtn.dataset.addLot);
      const stock = state.portfolioDraft.stocks[idx];
      stock.lots.push({
        id: `${stock.code}-${Date.now()}`,
        shares: 1000,
        entryPrice: stock.snapshot?.price || 10,
        note: `第${stock.lots.length + 1}批加倉`,
      });
      renderEditor();
      return;
    }

    const rmLotBtn = e.target.closest("[data-remove-lot]");
    if (rmLotBtn) {
      collectDraftFromInputs();
      const [sIdx, lIdx] = rmLotBtn.dataset.removeLot.split(":").map(Number);
      const stock = state.portfolioDraft.stocks[sIdx];
      if (stock.lots.length > 1) {
        stock.lots.splice(lIdx, 1);
        renderEditor();
      }
      return;
    }

    const rmStockBtn = e.target.closest("[data-remove-stock]");
    if (rmStockBtn) {
      collectDraftFromInputs();
      const sIdx = Number(rmStockBtn.dataset.removeStock);
      const name = state.portfolioDraft.stocks[sIdx].name;
      if (confirm(`確定要從投資組合移除「${name}」嗎？`)) {
        state.portfolioDraft.stocks.splice(sIdx, 1);
        renderEditor();
      }
    }
  });

  $("savePortfolioBtn").addEventListener("click", savePortfolioDraft);
  $("resetPortfolioBtn").addEventListener("click", () => {
    localStorage.removeItem(STORAGE_KEYS.customPortfolio);
    loadData().then(() => showToast("已還原為系統最新持倉快照"));
  });

  $("exportPortfolioBtn").addEventListener("click", () => {
    collectDraftFromInputs();
    const blob = new Blob([JSON.stringify(state.portfolioDraft, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "portfolio.json";
    a.click();
    showToast("已下載 portfolio.json，可直接覆蓋倉庫內的 data/portfolio.json！");
  });

  // Add Stock Modal
  const openModal = () => {
    $("modalBackdrop").classList.remove("hidden");
    $("addStockModal").classList.remove("hidden");
  };
  const closeModal = () => {
    $("modalBackdrop").classList.add("hidden");
    $("addStockModal").classList.add("hidden");
  };
  $("addNewStockBtn").addEventListener("click", openModal);
  $("closeModalBtn").addEventListener("click", closeModal);
  $("cancelModalBtn").addEventListener("click", closeModal);
  $("modalBackdrop").addEventListener("click", closeModal);

  $("addStockForm").addEventListener("submit", (e) => {
    e.preventDefault();
    collectDraftFromInputs();
    let code = $("newCode").value.trim().toUpperCase();
    if (!code.endsWith(".HK")) code = `${code.padStart(5, "0")}.HK`;
    const numPart = code.replace(".HK", "");
    const yahooSymbol = `${numPart.length === 5 && numPart.startsWith("0") ? numPart.slice(1) : numPart}.HK`;
    const name = $("newName").value.trim();
    const sector = $("newSector").value;
    const shares = parseInt($("newShares").value, 10);
    const entryPrice = parseFloat($("newEntry").value);
    const price = parseFloat($("newPrice").value) || entryPrice;
    const estAnnualDivHkd = parseFloat($("newDiv").value) || 0;

    state.portfolioDraft.stocks.push({
      code,
      yahooSymbol,
      name,
      nameEn: "",
      sector,
      newsQueries: [`${name} ${yahooSymbol}`, `${name} ${code} 業績 股價`],
      lots: [{ id: `${code}-${Date.now()}`, shares, entryPrice, note: "新建倉" }],
      snapshot: {
        price,
        change: 0,
        changePct: 0,
        pe: null,
        pb: null,
        exDivDate: "N/A",
        lastDividend: "N/A",
        estAnnualDivHkd,
      },
    });
    closeModal();
    $("addStockForm").reset();
    renderEditor();
    showToast(`已加入 ${name} (${code})，請按「儲存並即時重算」套用！`);
  });

  // Sync & Settings
  $("saveSettingsBtn").addEventListener("click", () => {
    localStorage.setItem(STORAGE_KEYS.geminiKey, $("geminiKeyInput").value.trim());
    localStorage.setItem(STORAGE_KEYS.geminiModel, $("geminiModelSelect").value);
    showToast("AI 更新設定已儲存！");
  });

  $("refreshNowBtn").addEventListener("click", triggerLiveRefresh);
  $("triggerFullRefreshBtn").addEventListener("click", () => {
    localStorage.setItem(STORAGE_KEYS.geminiKey, $("geminiKeyInput").value.trim());
    localStorage.setItem(STORAGE_KEYS.geminiModel, $("geminiModelSelect").value);
    triggerLiveRefresh();
  });
}

(async function init() {
  bindEvents();
  await detectBackend();
  await loadData();
  // Auto-load live Hang Seng Index immediately so the 6th KPI card is always fresh
  fetchLiveHsiOnlyBrowser().then((hsi) => {
    if (hsi && state.data?.summary) {
      state.data.summary.hsi = hsi;
      renderOverview();
    }
  });
})();
