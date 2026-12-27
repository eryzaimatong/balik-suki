/*
 * BALIK-SUKI analysis engine.
 * Reproduces the study pipeline (Chapters 3 to 5) on a TikTok Shop Completed Orders export:
 *   privacy cleaning -> orders -> purchase occasions -> customers -> segments -> factor tests
 *   -> model check (training window vs. later test window) -> scores for the current customers.
 * Runs entirely on the user's computer. No data leaves the browser.
 * The same file is loaded by the dashboard page and by the Node test (dashboard/test/check_engine.js).
 */
(function (root) {
  "use strict";

  // ---- Study constants (Chapter 3 and Chapter 4) ----------------------------------------------
  const T1_HOURS = 3;          // purchase occasion window (Section 3.9)
  const N_DAYS = 90;           // prediction window (Section 3.9)
  const LR_C = 0.01;           // L2 strength selected by cross-validation (Table 8)
  const K = 3;                 // K-Means clusters (Section 5.3)
  const SEED = 42;
  const DAY = 86400000;
  const HOUR = 3600000;

  const REGION_GROUP = {
    "Metro Manila": "Metro Manila", "Calabarzon": "Rest of Luzon", "Central Luzon": "Rest of Luzon",
    "Gitnang Luzon": "Rest of Luzon", "Ilocos": "Rest of Luzon", "Cagayan Valley": "Rest of Luzon",
    "Cordillera": "Rest of Luzon", "La Cordillera": "Rest of Luzon", "Bicol": "Rest of Luzon",
    "Mimaropa": "Rest of Luzon", "Southwestern Tagalog": "Rest of Luzon", "Central Visayas": "Visayas",
    "Western Visayas": "Visayas", "Eastern Visayas": "Visayas", "Davao": "Mindanao",
    "Northern Mindanao": "Mindanao", "Caraga": "Mindanao", "Soccsksargen": "Mindanao",
    "Zamboanga Peninsula": "Mindanao", "BARMM": "Mindanao",
  };
  const REGIONS = ["Metro Manila", "Rest of Luzon", "Visayas", "Mindanao"];

  // Columns dropped on reading, before anything else happens (RA 10173; Section 3.4)
  const DIRECT_IDENTIFIERS = ["Recipient", "Phone #", "Detail Address", "Additional address information", "Barangay"];
  const INDIRECT_IDENTIFIERS = ["Tracking ID", "Buyer Message", "Request Tax Invoice", "Seller Note",
                                "Checked Marked by", "Warehouse Name"];
  // The only columns the analysis reads
  const NEEDED = ["Order ID", "Buyer Username", "Created Time", "Shipped Time", "Delivered Time",
                  "Normal or Pre-order", "Payment Method", "Region", "Order Amount", "Order Refund Amount",
                  "SKU Seller Discount", "SKU Subtotal Before Discount", "Cancelation/Return Type",
                  "Order Channel", "Creator Handle"];

  const NUMERIC = ["recency", "frequency", "monetary", "avg_order_value", "tenure", "share_late_delivery", "share_live"];
  const BINARY = ["late_delivery_last", "late_processing_last", "preorder_last", "prior_return",
                  "cod_last", "high_discount_last", "live_last", "creator_order"];
  const FACTORS = [
    ["late_delivery_last", "Late delivery (last occasion)"],
    ["late_processing_last", "Late processing (last occasion)"],
    ["preorder_last", "Pre-order (last occasion)"],
    ["prior_return", "Prior return or refund"],
    ["cod_last", "Cash on delivery (last occasion)"],
    ["high_discount_last", "High seller discount (last occasion)"],
    ["live_last", "LIVE selling (last occasion)"],
    ["region_group", "Region group"],
  ];
  const ALPHA_FACTORS = 0.05 / 8;

  // ---- Reading files --------------------------------------------------------------------------
  function parseCSV(text) {
    if (text.charCodeAt(0) === 0xfeff) text = text.slice(1);
    const rows = []; let row = []; let field = ""; let q = false; let i = 0; const n = text.length;
    while (i < n) {
      const c = text[i];
      if (q) {
        if (c === '"') { if (text[i + 1] === '"') { field += '"'; i += 2; continue; } q = false; i++; continue; }
        field += c; i++; continue;
      }
      if (c === '"') { q = true; i++; continue; }
      if (c === ",") { row.push(field); field = ""; i++; continue; }
      if (c === "\r") { i++; continue; }
      if (c === "\n") { row.push(field); rows.push(row); row = []; field = ""; i++; continue; }
      field += c; i++;
    }
    if (field !== "" || row.length) { row.push(field); rows.push(row); }
    return rows;
  }

  // Minimal .xlsx reader (first worksheet). Uses the browser's own zip inflater; no libraries.
  async function readXLSX(buf) {
    const u8 = new Uint8Array(buf); const dv = new DataView(buf);
    let eocd = -1;
    for (let i = u8.length - 22; i >= Math.max(0, u8.length - 70000); i--) if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    if (eocd < 0) throw new Error("This Excel file could not be opened.");
    const count = dv.getUint16(eocd + 10, true); let p = dv.getUint32(eocd + 16, true);
    const files = {};
    for (let k = 0; k < count; k++) {
      const method = dv.getUint16(p + 10, true), csize = dv.getUint32(p + 20, true);
      const nlen = dv.getUint16(p + 28, true), elen = dv.getUint16(p + 30, true), clen = dv.getUint16(p + 32, true);
      const off = dv.getUint32(p + 42, true);
      const name = new TextDecoder().decode(u8.subarray(p + 46, p + 46 + nlen));
      files[name] = { method, csize, off }; p += 46 + nlen + elen + clen;
    }
    async function get(name) {
      const f = files[name]; if (!f) return null;
      const ln = dv.getUint16(f.off + 26, true), le = dv.getUint16(f.off + 28, true);
      const data = u8.subarray(f.off + 30 + ln + le, f.off + 30 + ln + le + f.csize);
      if (f.method === 0) return new TextDecoder().decode(data);
      const ds = new DecompressionStream("deflate-raw");
      const out = await new Response(new Blob([data]).stream().pipeThrough(ds)).arrayBuffer();
      return new TextDecoder().decode(out);
    }
    const xmlText = (s) => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'")
                             .replace(/&#(\d+);/g, (_, d) => String.fromCharCode(+d)).replace(/&amp;/g, "&");
    const shared = [];
    const ss = await get("xl/sharedStrings.xml");
    if (ss) for (const m of ss.matchAll(/<si>([\s\S]*?)<\/si>/g)) {
      let t = ""; for (const tm of m[1].matchAll(/<t[^>]*>([\s\S]*?)<\/t>/g)) t += tm[1]; shared.push(xmlText(t));
    }
    const sheetName = Object.keys(files).filter((f) => /^xl\/worksheets\/sheet\d+\.xml$/.test(f)).sort()[0];
    const sheet = await get(sheetName);
    const colIndex = (ref) => { let c = 0; for (const ch of ref.replace(/\d+/g, "")) c = c * 26 + ch.charCodeAt(0) - 64; return c - 1; };
    const rows = [];
    for (const rm of sheet.matchAll(/<row[^>]*>([\s\S]*?)<\/row>/g)) {
      const row = [];
      for (const cm of rm[1].matchAll(/<c ([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) {
        const attrs = cm[1]; const ref = /r="([A-Z]+\d+)"/.exec(attrs); const type = /t="(\w+)"/.exec(attrs);
        const body = cm[2] || ""; let v = "";
        if (type && type[1] === "inlineStr") { const t = /<t[^>]*>([\s\S]*?)<\/t>/.exec(body); v = t ? xmlText(t[1]) : ""; }
        else { const vm = /<v>([\s\S]*?)<\/v>/.exec(body); v = vm ? xmlText(vm[1]) : ""; if (type && type[1] === "s") v = shared[+v] ?? ""; }
        row[ref ? colIndex(ref[1]) : row.length] = v;
      }
      for (let j = 0; j < row.length; j++) if (row[j] === undefined) row[j] = "";
      rows.push(row);
    }
    return rows;
  }

  // ---- Small helpers --------------------------------------------------------------------------
  const clean = (s) => { if (s == null) return null; s = String(s).replace(/\t/g, " ").trim(); return s === "" ? null : s; };
  function parseTime(s) {            // "MM/DD/YYYY hh:mm:ss AM" (TikTok export); Excel serial numbers also accepted
    if (s == null) return null;
    let m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})\s+(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([AaPp][Mm])?$/.exec(s);
    if (m) {
      let h = +m[4]; const ap = m[7] && m[7].toUpperCase();
      if (ap === "PM" && h < 12) h += 12; if (ap === "AM" && h === 12) h = 0;
      return Date.UTC(+m[3], +m[1] - 1, +m[2], h, +m[5], +(m[6] || 0));
    }
    m = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?/.exec(s);
    if (m) return Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0));
    if (/^\d+(\.\d+)?$/.test(s) && +s > 20000 && +s < 80000) return Math.round((+s - 25569) * DAY);
    return null;
  }
  const money = (s) => { if (s == null) return null; const v = parseFloat(String(s).replace(/,/g, "").replace(/[^\d.\-]/g, "")); return isNaN(v) ? null : v; };
  function quantile(arr, q) {        // linear interpolation, as pandas / NumPy default
    const a = arr.filter((v) => v != null && !isNaN(v)).sort((x, y) => x - y);
    if (!a.length) return NaN;
    const pos = (a.length - 1) * q, lo = Math.floor(pos), hi = Math.ceil(pos);
    return a[lo] + (a[hi] - a[lo]) * (pos - lo);
  }
  const median = (a) => quantile(a, 0.5);
  function mulberry32(a) { return function () { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const monthStart = (t) => { const d = new Date(t); return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1); };
  const addMonths = (t, k) => { const d = new Date(t); return Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + k, 1); };
  const dayStart = (t) => Math.floor(t / DAY) * DAY;

  // ---- Step 1: privacy cleaning and order table ----------------------------------------------
  function buildOrders(rows) {
    const header = rows[0].map((h) => String(h).replace(/^﻿/, "").trim());
    const idx = {}; header.forEach((h, i) => { idx[h] = i; });
    const missing = NEEDED.filter((c) => !(c in idx));
    if (missing.length) throw new Error("This file is missing columns the analysis needs: " + missing.join(", ") +
      ". Please export the Completed Orders report from the Seller Center without changing its columns.");
    const taxCols = header.filter((h) => h.startsWith("Tax Info"));
    const dropped = DIRECT_IDENTIFIERS.concat(INDIRECT_IDENTIFIERS, taxCols).filter((c) => c in idx);
    const readCols = NEEDED;
    // Keep only the needed fields; every other column (names, phones, addresses, tax info, ...) is discarded here.
    const lines = [];
    for (let r = 1; r < rows.length; r++) {
      const raw = rows[r]; if (!raw || raw.length < 2) continue;
      const o = {}; for (const c of readCols) o[c] = clean(raw[idx[c]]);
      if (!o["Order ID"]) continue;
      lines.push(o);
    }
    // Pseudonymize buyers: code in order of first purchase time; the username is not kept afterwards.
    const firstSeen = new Map();
    for (const l of lines) {
      const u = l["Buyer Username"]; if (!u) continue;
      const t = parseTime(l["Created Time"]); const prev = firstSeen.get(u);
      if (prev === undefined || (t != null && (prev == null || t < prev))) firstSeen.set(u, t);
    }
    const ordered = [...firstSeen.entries()].sort((a, b) => (a[1] - b[1]) || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
    const code = new Map(); ordered.forEach(([u], i) => code.set(u, "B" + String(i + 1).padStart(5, "0")));
    for (const l of lines) { l.buyer = l["Buyer Username"] ? code.get(l["Buyer Username"]) : null; delete l["Buyer Username"]; }
    code.clear(); firstSeen.clear();

    // Aggregate lines to orders (Section 3.6, order construction)
    const byId = new Map();
    for (const l of lines) {
      const id = l["Order ID"]; let o = byId.get(id);
      if (!o) { o = { id, lines: 0, refundAny: false, refund: 0, disc: 0, sub: 0, ret: false, ch: new Set() }; byId.set(id, o); }
      o.lines++;
      const first = (k, v) => { if (o[k] == null && v != null) o[k] = v; };
      first("buyer", l.buyer); first("createdS", l["Created Time"]); first("shippedS", l["Shipped Time"]);
      first("deliveredS", l["Delivered Time"]); first("type", l["Normal or Pre-order"]); first("pay", l["Payment Method"]);
      first("region", l["Region"]); first("amountS", l["Order Amount"]); first("creator", l["Creator Handle"]);
      const rf = money(l["Order Refund Amount"]); if (rf != null) { o.refund += rf; o.refundAny = true; }
      o.disc += money(l["SKU Seller Discount"]) || 0; o.sub += money(l["SKU Subtotal Before Discount"]) || 0;
      if (l["Cancelation/Return Type"]) o.ret = true;
      if (l["Order Channel"]) o.ch.add(l["Order Channel"]);
    }
    const unknownRegions = new Set();
    const orders = [];
    for (const o of byId.values()) {
      const amount = money(o.amountS);
      const rg = o.region ? REGION_GROUP[o.region] : null;
      if (o.region && !rg) unknownRegions.add(o.region);
      orders.push({
        id: o.id, buyer: o.buyer || null,
        created: parseTime(o.createdS), shipped: parseTime(o.shippedS), delivered: parseTime(o.deliveredS),
        preorder: o.type === "Pre-order", type: o.type, cod: o.pay === "Cash on delivery", region: rg || null,
        amount, net: Math.max(0, (amount || 0) - (o.refundAny ? o.refund : 0)),
        disc: o.disc, sub: o.sub, ret: o.ret, live: o.ch.has("LIVE"), liveOnly: o.ch.size === 1 && o.ch.has("LIVE"),
        creator: o.creator != null,
      });
      o.creator = null;
    }
    const isPurchase = (o) => o.amount != null && o.amount > 0 && o.created != null;
    const purchases = orders.filter((o) => isPurchase(o) && o.buyer);
    purchases.sort((a, b) => (a.buyer < b.buyer ? -1 : a.buyer > b.buyer ? 1 : a.created - b.created));
    // Purchase occasions: an order within T1 hours of the previous one joins the same occasion
    let prev = null, trip = 0;
    for (const o of purchases) {
      if (!prev || prev.buyer !== o.buyer) trip = 1; else if (o.created - prev.created > T1_HOURS * HOUR) trip++;
      o.trip = trip; prev = o;
    }
    const tripStart = new Map();
    for (const o of purchases) { const k = o.buyer + "#" + o.trip; const s = tripStart.get(k); if (s == null || o.created < s) tripStart.set(k, o.created); }
    for (const o of purchases) o.tripStart = tripStart.get(o.buyer + "#" + o.trip);

    const created = orders.map((o) => o.created).filter((t) => t != null);
    return {
      orders, purchases,
      stats: {
        rows: rows.length - 1, columns: header.length, droppedColumns: dropped.length, keptColumns: readCols.length - 1,
        lines: lines.length, orders: orders.length,
        noUsername: orders.filter((o) => !o.buyer).length, zeroValue: orders.filter((o) => !(o.amount > 0)).length,
        purchases: purchases.length, customers: new Set(purchases.map((o) => o.buyer)).size,
        occasions: tripStart.size, first: Math.min(...created), last: Math.max(...created),
        unknownRegions: [...unknownRegions],
      },
    };
  }

  // ---- Step 2: thresholds (Section 3.9) and windows (Section 3.7) ----------------------------
  function thresholds(orders, cutoff) {
    const o = orders.filter((x) => x.amount > 0 && x.created != null && x.created < cutoff);
    const proc = {}, deliv = {};
    for (const t of new Set(o.map((x) => x.type))) {
      const v = o.filter((x) => x.type === t && x.shipped != null).map((x) => (x.shipped - x.created) / DAY);
      proc[t] = quantile(v, 0.75);
    }
    for (const g of REGIONS) {
      const v = o.filter((x) => x.region === g && x.shipped != null && x.delivered != null).map((x) => (x.delivered - x.shipped) / DAY);
      deliv[g] = quantile(v, 0.75);
    }
    const rates = o.filter((x) => x.sub > 0).map((x) => x.disc / x.sub);
    return { proc, deliv, discount: median(rates) };
  }
  function windows(lastCreated) {
    const last = dayStart(lastCreated);
    const test = monthStart(last - (N_DAYS - 1) * DAY);
    const train = addMonths(test, -3);          // the cutoff three months (about 90 days) earlier
    return { train, test, now: last + DAY };
  }

  // ---- Step 3: one record per customer at a cutoff (Table 3) ---------------------------------
  function customerTable(purchases, cutoff, thr) {
    const end = cutoff + N_DAYS * DAY;
    const returners = new Set();
    for (const o of purchases) if (o.tripStart >= cutoff && o.tripStart < end) returners.add(o.buyer);
    const map = new Map();
    for (const o of purchases) {
      if (o.created >= cutoff) continue;
      let c = map.get(o.buyer);
      if (!c) { c = { id: o.buyer, orders: [] }; map.set(o.buyer, c); }
      const pthr = thr.proc[o.type], dthr = o.region ? thr.deliv[o.region] : NaN;
      const shippedKnown = o.shipped != null && o.shipped < cutoff;
      const lateProc = shippedKnown ? (o.shipped - o.created) / DAY > pthr : (cutoff - o.created) / DAY > pthr;
      const delivKnown = o.delivered != null && o.delivered < cutoff;
      const lateDeliv = delivKnown ? (o.delivered - o.shipped) / DAY > dthr : (shippedKnown ? (cutoff - o.shipped) / DAY > dthr : false);
      const retKnown = o.ret && o.delivered != null && o.delivered < cutoff;
      c.orders.push({ o, lateProc: !!lateProc, lateDeliv: !!lateDeliv, retKnown });
    }
    const out = [];
    for (const c of map.values()) {
      const os = c.orders; // already sorted by created
      const starts = new Map(); for (const x of os) { const s = starts.get(x.o.trip); if (s == null || x.o.created < s) starts.set(x.o.trip, x.o.created); }
      let lastTrip = null, lastStart = -Infinity, firstStart = Infinity;
      for (const [t, s] of starts) { if (s > lastStart) { lastStart = s; lastTrip = t; } if (s < firstStart) firstStart = s; }
      const last = os.filter((x) => x.o.trip === lastTrip);
      const monetary = os.reduce((a, x) => a + x.o.net, 0);
      const ld = last.reduce((a, x) => a + x.o.disc, 0), ls = last.reduce((a, x) => a + x.o.sub, 0);
      const rate = ls > 0 ? ld / ls : 0;
      const lastOrder = os[os.length - 1].o;
      let region = null; for (const x of last) if (x.o.region) region = x.o.region;
      out.push({
        id: c.id,
        recency: Math.floor((cutoff - lastStart) / DAY),
        frequency: starts.size, monetary, n_orders: os.length,
        avg_order_value: monetary / os.length,
        tenure: Math.floor((cutoff - firstStart) / DAY),
        share_late_delivery: os.filter((x) => x.lateDeliv).length / os.length,
        share_live: os.filter((x) => x.o.live).length / os.length,
        prior_return: os.some((x) => x.retKnown) ? 1 : 0,
        creator_order: os.some((x) => x.o.creator) ? 1 : 0,
        late_delivery_last: last.some((x) => x.lateDeliv) ? 1 : 0,
        late_processing_last: last.some((x) => x.lateProc) ? 1 : 0,
        preorder_last: last.some((x) => x.o.preorder) ? 1 : 0,
        cod_last: last.some((x) => x.o.cod) ? 1 : 0,
        high_discount_last: rate > thr.discount + 1e-9 ? 1 : 0,
        live_last: last.some((x) => x.o.live) ? 1 : 0,
        region_group: region,
        lastOrderId: lastOrder.id, lastOrderAt: lastOrder.created,
        y: returners.has(c.id) ? 1 : 0,
      });
    }
    out.sort((a, b) => (a.id < b.id ? -1 : 1));
    return out;
  }

  // ---- Step 4: segments (Section 3.10.2) -----------------------------------------------------
  function standardizer(cols) {
    const n = cols[0].length;
    const mu = cols.map((c) => c.reduce((a, v) => a + v, 0) / n);
    const sd = cols.map((c, j) => Math.sqrt(c.reduce((a, v) => a + (v - mu[j]) ** 2, 0) / n) || 1);
    return { mu, sd, apply: (v) => v.map((x, j) => (x - mu[j]) / sd[j]) };
  }
  const rfm = (c) => [c.recency, Math.log1p(c.frequency), Math.log1p(c.monetary)];
  function kmeans(X, k, nInit, rand) {
    const n = X.length, d = X[0].length;
    const dist = (a, b) => { let s = 0; for (let j = 0; j < d; j++) s += (a[j] - b[j]) ** 2; return s; };
    let best = null;
    for (let run = 0; run < nInit; run++) {
      const C = [X[Math.floor(rand() * n)].slice()];
      const D = X.map((x) => dist(x, C[0]));
      while (C.length < k) {                       // k-means++ (greedy, 2 + log k trials)
        const trials = 2 + Math.floor(Math.log(k)); let bestCand = null, bestPot = Infinity;
        const total = D.reduce((a, v) => a + v, 0);
        for (let t = 0; t < trials; t++) {
          let r = rand() * total, i = 0; while (i < n - 1 && (r -= D[i]) > 0) i++;
          let pot = 0; for (let m = 0; m < n; m++) pot += Math.min(D[m], dist(X[m], X[i]));
          if (pot < bestPot) { bestPot = pot; bestCand = i; }
        }
        C.push(X[bestCand].slice());
        for (let m = 0; m < n; m++) D[m] = Math.min(D[m], dist(X[m], X[bestCand]));
      }
      const lab = new Int32Array(n);
      for (let it = 0; it < 300; it++) {
        let moved = 0;
        for (let m = 0; m < n; m++) { let bi = 0, bd = Infinity; for (let c = 0; c < k; c++) { const v = dist(X[m], C[c]); if (v < bd) { bd = v; bi = c; } } if (lab[m] !== bi || it === 0) { moved++; lab[m] = bi; } }
        const S = Array.from({ length: k }, () => new Array(d).fill(0)), cnt = new Array(k).fill(0);
        for (let m = 0; m < n; m++) { cnt[lab[m]]++; for (let j = 0; j < d; j++) S[lab[m]][j] += X[m][j]; }
        let shift = 0;
        for (let c = 0; c < k; c++) if (cnt[c]) { const nc = S[c].map((v) => v / cnt[c]); shift += dist(nc, C[c]); C[c] = nc; }
        if (!moved || shift < 1e-10) break;
      }
      let inertia = 0; for (let m = 0; m < n; m++) inertia += dist(X[m], C[lab[m]]);
      if (!best || inertia < best.inertia) best = { C, lab: Array.from(lab), inertia };
    }
    return best;
  }
  function fitSegments(cust) {
    const sc = standardizer([0, 1, 2].map((j) => cust.map((c) => rfm(c)[j])));
    const X = cust.map((c) => sc.apply(rfm(c)));
    const km = kmeans(X, K, 20, mulberry32(SEED));
    // Name clusters as in Section 5.3: highest mean frequency = repeat buyers; the others by median recency
    const stats = km.C.map((_, c) => {
      const mem = cust.filter((_, i) => km.lab[i] === c);
      return { c, f: mem.reduce((a, x) => a + x.frequency, 0) / mem.length, r: median(mem.map((x) => x.recency)) };
    });
    const rep = stats.slice().sort((a, b) => b.f - a.f)[0].c;
    const rest = stats.filter((s) => s.c !== rep).sort((a, b) => a.r - b.r);
    const names = {}; names[rep] = "Repeat buyers"; names[rest[0].c] = "Recent one-time buyers"; names[rest[1].c] = "Lapsed one-time buyers";
    const assign = (c) => { const x = sc.apply(rfm(c)); let bi = 0, bd = Infinity; km.C.forEach((cc, i) => { const v = x.reduce((a, xv, j) => a + (xv - cc[j]) ** 2, 0); if (v < bd) { bd = v; bi = i; } }); return names[bi]; };
    return { assign };
  }
  const SEGMENTS = ["Repeat buyers", "Recent one-time buyers", "Lapsed one-time buyers"];

  // ---- Step 5: chi-square tests of the eight factors (Section 3.10.3) ------------------------
  function erfc(x) { // Numerical Recipes erfc, relative error < 1.2e-7
    const z = Math.abs(x), t = 1 / (1 + 0.5 * z);
    const r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 +
      t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))));
    return x >= 0 ? r : 2 - r;
  }
  const chiP = (x, df) => (df === 1 ? erfc(Math.sqrt(x / 2)) : df === 3 ? erfc(Math.sqrt(x / 2)) + Math.sqrt(2 * x / Math.PI) * Math.exp(-x / 2) : NaN);
  function factorTests(cust) {
    return FACTORS.map(([key, label]) => {
      const cats = key === "region_group" ? REGIONS : [0, 1];
      const rows = cats.map((v) => { const m = cust.filter((c) => c[key] === v); return { v, n: m.length, ret: m.filter((c) => c.y).length }; })
        .filter((r) => r.n > 0);
      const n = rows.reduce((a, r) => a + r.n, 0), R = rows.reduce((a, r) => a + r.ret, 0);
      let chi = 0, minE = Infinity;
      for (const r of rows) for (const [obs, col] of [[r.ret, R], [r.n - r.ret, n - R]]) { const e = r.n * col / n; minE = Math.min(minE, e); chi += (obs - e) ** 2 / e; }
      const df = rows.length - 1, p = chiP(chi, df), V = Math.sqrt(chi / n);
      return { key, label, rows, chi, df, p, V, minE, reject: p < ALPHA_FACTORS, meaningful: p < ALPHA_FACTORS && V >= 0.1 };
    });
  }

  // ---- Step 6: models (Sections 3.10.4 to 3.11) ----------------------------------------------
  function design(cust, sc) {
    const raw = cust.map((c) => [c.recency, Math.log1p(c.frequency), Math.log1p(c.monetary), c.avg_order_value, c.tenure, c.share_late_delivery, c.share_live]);
    if (!sc) sc = standardizer([0, 1, 2, 3, 4, 5, 6].map((j) => raw.map((r) => r[j])));
    const X = cust.map((c, i) => {
      const z = sc.apply(raw[i]);
      // ordering as in the study: log-transformed (frequency, monetary), then the other numeric, binary, region
      const v = [z[1], z[2], z[0], z[3], z[4], z[5], z[6]];
      for (const b of BINARY) v.push(c[b]);
      for (const g of REGIONS.slice(1)) v.push(c.region_group === g ? 1 : 0);
      return v;
    });
    return { X, sc };
  }
  function solve(A, b) { // Gaussian elimination with partial pivoting
    const n = b.length; const M = A.map((r, i) => r.concat([b[i]]));
    for (let c = 0; c < n; c++) {
      let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      [M[c], M[p]] = [M[p], M[c]];
      for (let r = c + 1; r < n; r++) { const f = M[r][c] / M[c][c]; for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k]; }
    }
    const x = new Array(n).fill(0);
    for (let r = n - 1; r >= 0; r--) { let s = M[r][n]; for (let k = r + 1; k < n; k++) s -= M[r][k] * x[k]; x[r] = s / M[r][r]; }
    return x;
  }
  function fitLogistic(X, y, C) { // L2-penalized, balanced class weights, intercept not penalized (as scikit-learn)
    const n = X.length, d = X[0].length + 1;
    const pos = y.reduce((a, v) => a + v, 0);
    const w1 = n / (2 * pos), w0 = n / (2 * (n - pos));
    let w = new Array(d).fill(0);
    for (let it = 0; it < 50; it++) {
      const g = w.map((v, j) => (j === 0 ? 0 : v));
      const H = Array.from({ length: d }, (_, i) => Array.from({ length: d }, (_, j) => (i === j && i > 0 ? 1 : 0)));
      for (let m = 0; m < n; m++) {
        const x = [1].concat(X[m]); let z = 0; for (let j = 0; j < d; j++) z += w[j] * x[j];
        const p = 1 / (1 + Math.exp(-z)), s = (y[m] ? w1 : w0) * C;
        const r = s * (p - y[m]), h = s * p * (1 - p);
        for (let i = 0; i < d; i++) { g[i] += r * x[i]; const hx = h * x[i]; for (let j = i; j < d; j++) H[i][j] += hx * x[j]; }
      }
      for (let i = 0; i < d; i++) for (let j = 0; j < i; j++) H[i][j] = H[j][i];
      const step = solve(H, g);
      w = w.map((v, j) => v - step[j]);
      if (Math.max(...step.map(Math.abs)) < 1e-9) break;
    }
    return { w, predict: (x) => 1 / (1 + Math.exp(-(w[0] + x.reduce((a, v, j) => a + v * w[j + 1], 0)))) };
  }
  function averagePrecision(y, s) { // as scikit-learn average_precision_score
    const idx = s.map((v, i) => i).sort((a, b) => s[b] - s[a]);
    const P = y.reduce((a, v) => a + v, 0); let tp = 0, fp = 0, ap = 0, prevR = 0;
    for (let k = 0; k < idx.length; k++) {
      y[idx[k]] ? tp++ : fp++;
      if (k === idx.length - 1 || s[idx[k + 1]] !== s[idx[k]]) { const r = tp / P; ap += (r - prevR) * (tp / (tp + fp)); prevR = r; }
    }
    return ap;
  }
  function rocAuc(y, s) {
    const idx = s.map((v, i) => i).sort((a, b) => s[a] - s[b]);
    const rank = new Array(s.length);
    for (let i = 0; i < idx.length;) { let j = i; while (j + 1 < idx.length && s[idx[j + 1]] === s[idx[i]]) j++; for (let k = i; k <= j; k++) rank[idx[k]] = (i + j) / 2 + 1; i = j + 1; }
    const P = y.reduce((a, v) => a + v, 0), N = y.length - P;
    const sr = y.reduce((a, v, i) => a + (v ? rank[i] : 0), 0);
    return (sr - P * (P + 1) / 2) / (P * N);
  }
  function f1(y, pred) { let tp = 0, fp = 0, fn = 0; y.forEach((v, i) => { if (pred[i] && v) tp++; else if (pred[i]) fp++; else if (v) fn++; });
    const p = tp / (tp + fp) || 0, r = tp / (tp + fn) || 0; return { f1: p + r ? 2 * p * r / (p + r) : 0, precision: p, recall: r, flagged: tp + fp }; }
  function topDecile(y, s) {
    const n = Math.round(0.1 * y.length); const idx = s.map((v, i) => i).sort((a, b) => s[b] - s[a]).slice(0, n);
    const rate = idx.reduce((a, i) => a + y[i], 0) / n, base = y.reduce((a, v) => a + v, 0) / y.length;
    return { n, rate, lift: rate / base, share: idx.reduce((a, i) => a + y[i], 0) / y.reduce((a, v) => a + v, 0) };
  }
  function bestBaseline(cust) { // T6 grid (Section 3.10.4)
    const y = cust.map((c) => c.y); let best = null;
    for (const t of [1, 2, 3]) for (const d of [14, 30, 60, 90, 120]) {
      const r = f1(y, cust.map((c) => (c.frequency >= t && c.recency <= d ? 1 : 0)));
      if (!best || r.f1 > best.f1 + 1e-12) best = { minTrips: t, maxDays: d, f1: r.f1 };
    }
    return best;
  }

  // ---- Extension analyses carried into the dashboard (Section 4.10) ---------------------------
  // Recency-frequency ranking used in the study: more shopping trips first, then the more recent.
  const rankScore = (c) => c.frequency + (1 - c.recency / 1000);

  // Out-of-fold scores: stratified five folds (seed 42); each customer is scored by a model that did not see them.
  function oofScores(cust, k = 5) {
    const rand = mulberry32(SEED), fold = new Int32Array(cust.length);
    for (const cls of [0, 1]) {
      const ix = cust.map((c, i) => (c.y === cls ? i : -1)).filter((i) => i >= 0);
      for (let i = ix.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [ix[i], ix[j]] = [ix[j], ix[i]]; }
      ix.forEach((i, p) => (fold[i] = p % k));
    }
    const out = new Array(cust.length);
    for (let f = 0; f < k; f++) {
      const tr = cust.filter((_, i) => fold[i] !== f), te = cust.map((_, i) => (fold[i] === f ? i : -1)).filter((i) => i >= 0);
      const d = design(tr), m = fitLogistic(d.X, tr.map((c) => c.y), LR_C), dx = design(te.map((i) => cust[i]), d.sc);
      te.forEach((i, p) => (out[i] = m.predict(dx.X[p])));
    }
    return out;
  }
  // Platt scaling: logistic regression of the outcome on the logit of the raw score (unpenalized, unweighted).
  const logit = (p) => { p = Math.min(1 - 1e-9, Math.max(1e-9, p)); return Math.log(p / (1 - p)); };
  function plattFit(s, y) {
    let a = 0, b = 1;
    for (let it = 0; it < 100; it++) {
      let g0 = 0, g1 = 0, h00 = 1e-9, h01 = 0, h11 = 1e-9;
      for (let i = 0; i < s.length; i++) {
        const z = logit(s[i]), p = 1 / (1 + Math.exp(-(a + b * z))), r = p - y[i], h = p * (1 - p);
        g0 += r; g1 += r * z; h00 += h; h01 += h * z; h11 += h * z * z;
      }
      const det = h00 * h11 - h01 * h01, da = (h11 * g0 - h01 * g1) / det, db = (h00 * g1 - h01 * g0) / det;
      a -= da; b -= db; if (Math.abs(da) + Math.abs(db) < 1e-10) break;
    }
    return { a, b, apply: (p) => 1 / (1 + Math.exp(-(a + b * logit(p)))) };
  }
  function calibrationCheck(y, p) {      // mean predicted against observed, overall and in the top 10 percent
    const n = y.length, top = p.map((v, i) => i).sort((a, b) => p[b] - p[a]).slice(0, Math.round(0.1 * n));
    const mean = (ix, a) => ix.reduce((s, i) => s + a[i], 0) / ix.length, all = y.map((_, i) => i);
    return { predicted: mean(all, p), observed: mean(all, y), topPredicted: mean(top, p), topObserved: mean(top, y) };
  }

  // One rolling window: fit at the training cutoff, check on the customers at the test cutoff three months later.
  function scoreWindow(orders, purchases, trainCut, testCut) {
    const thr = thresholds(orders, trainCut);
    const tr = customerTable(purchases, trainCut, thr), te = customerTable(purchases, testCut, thr);
    const dTr = design(tr), lr = fitLogistic(dTr.X, tr.map((c) => c.y), LR_C);
    const y = te.map((c) => c.y), s = design(te, dTr.sc).X.map(lr.predict), rk = te.map(rankScore);
    const base = bestBaseline(tr), bp = te.map((c) => (c.frequency >= base.minTrips && c.recency <= base.maxDays ? 1 : 0));
    return windowRow(trainCut, testCut, y, s, rk, bp);
  }
  function windowRow(trainCut, testCut, y, s, rk, bp) {
    const ret = y.reduce((a, v) => a + v, 0);
    return { trainCut, testCut, customers: y.length, returners: ret, baseRate: ret / y.length,
      lr: averagePrecision(y, s), ranking: averagePrecision(y, rk), rule: averagePrecision(y, bp), lift: topDecile(y, s).lift, _y: y, _s: s, _rk: rk };
  }
  // Average precision under bootstrap weights; the sort is done once per score.
  function apPrep(y, s) {
    const idx = Array.from(s.keys()).sort((a, b) => s[b] - s[a]), brk = new Uint8Array(idx.length);
    for (let k = 0; k < idx.length; k++) brk[k] = k === idx.length - 1 || s[idx[k + 1]] !== s[idx[k]] ? 1 : 0;
    return { idx, brk, y };
  }
  function apWeighted(pr, w) {
    let P = 0; for (let i = 0; i < pr.y.length; i++) P += w[i] * pr.y[i];
    let tp = 0, fp = 0, ap = 0, prevR = 0;
    for (let k = 0; k < pr.idx.length; k++) {
      const i = pr.idx[k]; if (w[i]) { if (pr.y[i]) tp += w[i]; else fp += w[i]; }
      if (pr.brk[k] && tp + fp > 0) { const r = tp / P; ap += (r - prevR) * tp / (tp + fp); prevR = r; }
    }
    return ap;
  }
  // Model against the ranking over all windows: mean PR-AUC gain with a paired bootstrap interval (1,000 resamples).
  function compareWithRanking(ws, B = 1000) {
    const prep = ws.map((w) => ({ m: apPrep(w._y, w._s), r: apPrep(w._y, w._rk), n: w._y.length }));
    const rand = mulberry32(SEED), diffs = [];
    for (let b = 0; b < B; b++) {
      let sum = 0;
      for (const p of prep) { const w = new Uint16Array(p.n); for (let i = 0; i < p.n; i++) w[Math.floor(rand() * p.n)]++; sum += apWeighted(p.m, w) - apWeighted(p.r, w); }
      diffs.push(sum / prep.length);
    }
    return { mean: ws.reduce((a, w) => a + w.lr - w.ranking, 0) / ws.length, lo: quantile(diffs, 0.025), hi: quantile(diffs, 0.975),
      ahead: ws.filter((w) => w.lr > w.ranking).length, windows: ws.length };
  }

  // What changed between the two windows (monitoring plan, Section 5.2): shares of customers at each cutoff.
  function drift(train, test) {
    const share = (cust, f) => cust.filter(f).length / cust.length;
    const rows = [["Bought again within 90 days", (c) => c.y === 1]]
      .concat(SEGMENTS.map((s) => [s, (c) => c.segment === s]))
      .concat([["Bought only once", (c) => c.frequency === 1], ["Pre-order on the last trip", (c) => c.preorder_last === 1],
        ["LIVE selling on the last trip", (c) => c.live_last === 1], ["Cash on delivery on the last trip", (c) => c.cod_last === 1],
        ["Late delivery on the last trip", (c) => c.late_delivery_last === 1], ["Late processing on the last trip", (c) => c.late_processing_last === 1],
        ["High seller discount on the last trip", (c) => c.high_discount_last === 1], ["Earlier return or refund", (c) => c.prior_return === 1]]);
    return rows.map(([label, f]) => { const a = share(train, f), b = share(test, f); return { label, earlier: a, later: b, change: b - a, large: Math.abs(b - a) >= 0.10 }; });
  }

  // Lookup used to check an earlier list against a newer export: order ID -> buyer -> start times of the buyer's trips.
  function tripLookup(purchases) {
    const buyers = new Map(), order = {};
    for (const o of purchases) { let b = buyers.get(o.buyer); if (!b) buyers.set(o.buyer, (b = { i: buyers.size, s: new Set() })); b.s.add(o.tripStart); order[o.id] = b.i; }
    const trips = new Array(buyers.size); for (const b of buyers.values()) trips[b.i] = [...b.s].sort((x, y) => x - y);
    return { order, trips };
  }
  // Compares the Contact and Hold-out groups of a downloaded list: who started a new shopping trip within 90 days of the list date.
  function checkList(lookup, rows, last, fileDate) {
    const h = rows[0].map((x) => String(x).replace(/^﻿/, "").trim());
    const ai = h.indexOf("Action"), oi = h.indexOf("Latest order ID"), di = h.indexOf("List date");
    if (ai < 0 || oi < 0) throw new Error("This file is not a list downloaded from this dashboard (the Action and Latest order ID columns are missing).");
    let date = fileDate == null ? null : fileDate;
    if (di >= 0) for (const r of rows.slice(1)) { const m = r && /^(\d{4})-(\d{2})-(\d{2})/.exec(String(r[di]).trim()); if (m) { date = Date.UTC(+m[1], +m[2] - 1, +m[3]); break; } }
    if (date == null) throw new Error("The list date could not be found. Keep the file name the dashboard gave the list (it ends with the date).");
    const end = date + N_DAYS * DAY, days = Math.min(N_DAYS, Math.round((dayStart(last) + DAY - date) / DAY));
    if (days <= 0) throw new Error("This order export ends before the list was made, so it cannot show what happened afterwards. Upload a newer export.");
    const g = { "Contact": { n: 0, ret: 0 }, "Hold out": { n: 0, ret: 0 } }; let missing = 0;
    for (const r of rows.slice(1)) {
      if (!r || r.length <= Math.max(ai, oi)) continue;
      const act = String(r[ai]).trim(); if (!g[act]) continue;
      const id = String(r[oi]).trim().replace(/^=/, "").replace(/^"|"$/g, "");
      const b = lookup.order[id]; if (b === undefined) { missing++; continue; }
      g[act].n++; if (lookup.trips[b].some((t) => t >= date && t < end)) g[act].ret++;
    }
    const c = g["Contact"], o = g["Hold out"];
    if (!c.n || !o.n) throw new Error("None of the customers on this list could be found in the order export. Use an export that includes the list's latest orders.");
    const p1 = c.ret / c.n, p0 = o.ret / o.n, se = Math.sqrt(p1 * (1 - p1) / c.n + p0 * (1 - p0) / o.n);
    return { date, days, contact: c, hold: o, missing, diff: p1 - p0, lo: p1 - p0 - 1.96 * se, hi: p1 - p0 + 1.96 * se };
  }

  // ---- The full analysis ----------------------------------------------------------------------
  function analyze(rows, progress = () => {}) {
    progress("Removing personal data and building the order table");
    const { orders, purchases, stats } = buildOrders(rows);
    const win = windows(stats.last);
    if (win.train <= stats.first + 30 * DAY) throw new Error("The file covers too short a period. The analysis needs about a year of orders (at least six months before the training cutoff).");

    progress("Building customer records at each cutoff");
    const thrTrain = thresholds(orders, win.train);
    const train = customerTable(purchases, win.train, thrTrain);
    const test = customerTable(purchases, win.test, thrTrain);

    progress("Finding customer segments");
    const segTrain = fitSegments(train);
    train.forEach((c) => (c.segment = segTrain.assign(c))); test.forEach((c) => (c.segment = segTrain.assign(c)));
    const segRate = (cust) => SEGMENTS.map((s) => { const m = cust.filter((c) => c.segment === s); return { segment: s, n: m.length, share: m.length / cust.length, ret: m.filter((c) => c.y).length, rate: m.filter((c) => c.y).length / m.length,
      medRecency: median(m.map((c) => c.recency)), meanFreq: m.reduce((a, c) => a + c.frequency, 0) / m.length, medMonetary: median(m.map((c) => c.monetary)) }; });

    progress("Testing the eight factors");
    const factorsTrain = factorTests(train), factorsTest = factorTests(test);

    progress("Checking the model on the later window");
    const dTr = design(train); const lr = fitLogistic(dTr.X, train.map((c) => c.y), LR_C);
    const dTe = design(test, dTr.sc);
    const yTe = test.map((c) => c.y), sTe = dTe.X.map(lr.predict);
    const base = bestBaseline(train);
    const basePred = test.map((c) => (c.frequency >= base.minTrips && c.recency <= base.maxDays ? 1 : 0));
    const rkTe = test.map(rankScore);
    // Calibration: Platt scaling fitted on out-of-fold training scores, checked on the later window (Section 4.10)
    progress("Checking how accurate the chances are");
    const calTrain = plattFit(oofScores(train), train.map((c) => c.y));
    const calTe = sTe.map(calTrain.apply);
    const check = {
      baseRate: yTe.reduce((a, v) => a + v, 0) / yTe.length,
      lr: { prauc: averagePrecision(yTe, sTe), roc: rocAuc(yTe, sTe), top: topDecile(yTe, sTe) },
      baseline: { rule: base, prauc: averagePrecision(yTe, basePred), ...f1(yTe, basePred) },
      rf: { prauc: averagePrecision(yTe, rkTe) },
      calibration: { raw: calibrationCheck(yTe, sTe), platt: calibrationCheck(yTe, calTe) },
      bySegment: SEGMENTS.map((s) => { const ix = test.map((c, i) => (c.segment === s ? i : -1)).filter((i) => i >= 0);
        const top = new Set(sTe.map((v, i) => i).sort((a, b) => sTe[b] - sTe[a]).slice(0, Math.round(0.1 * test.length)));
        const ret = ix.filter((i) => yTe[i]); return { segment: s, returners: ret.length, found: ret.filter((i) => top.has(i)).length }; }),
    };

    // Rolling check (Section 4.10): the same fit-and-check on each earlier month that the file allows, up to four windows
    progress("Repeating the check on earlier months");
    const rolling = [];
    for (let k = -3; k <= -1; k++) {
      const testCut = addMonths(win.test, k), trainCut = addMonths(testCut, -3);
      if (trainCut > stats.first + 30 * DAY) rolling.push(scoreWindow(orders, purchases, trainCut, testCut));
    }
    rolling.push(windowRow(win.train, win.test, yTe, sTe, rkTe, basePred));
    const versusRanking = compareWithRanking(rolling);
    rolling.forEach((w) => { delete w._y; delete w._s; delete w._rk; });
    check.rolling = rolling; check.versusRanking = versusRanking;

    progress("Scoring today's customers");
    // Deployment (Section 5.11.2): refit on the latest window whose outcome is complete, then score at the export date
    const thrNow = thresholds(orders, win.test);
    const fit = customerTable(purchases, win.test, thrNow);
    // Segments keep the study's definition (fitted at the training cutoff), so every view uses the same groups
    const dFit = design(fit); const lrNow = fitLogistic(dFit.X, fit.map((c) => c.y), LR_C);
    const now = customerTable(purchases, win.now, thrNow);
    const dNow = design(now, dFit.sc);
    // Chance of buying again: Platt calibrator refit on out-of-fold scores of the latest complete window (Section 5.2)
    const calNow = plattFit(oofScores(fit), fit.map((c) => c.y));
    now.forEach((c, i) => { c.score = lrNow.predict(dNow.X[i]); c.chance = calNow.apply(c.score); c.segment = segTrain.assign(c); });
    const order = now.map((c, i) => i).sort((a, b) => now[b].score - now[a].score);
    order.forEach((i, r) => (now[i].rank = r + 1));

    // Monthly orders (descriptive)
    const monthly = new Map();
    for (const o of orders) if (o.amount > 0 && o.created != null) { const m = monthStart(o.created); const v = monthly.get(m) || { orders: 0, net: 0 }; v.orders++; v.net += o.net; monthly.set(m, v); }

    return {
      stats, windows: win, thresholds: thrTrain,
      profile: describe(train),
      monthly: [...monthly.entries()].sort((a, b) => a[0] - b[0]).map(([m, v]) => ({ month: m, ...v })),
      segments: { train: segRate(train), test: segRate(test),
        now: SEGMENTS.map((s) => { const m = now.filter((c) => c.segment === s); return { segment: s, n: m.length, share: m.length / now.length,
          medRecency: median(m.map((c) => c.recency)), medMonetary: median(m.map((c) => c.monetary)) }; }) },
      factors: { train: factorsTrain, test: factorsTest },
      check, now, repeat: repeatValue(purchases, stats.last),
      drift: drift(train, test), lookup: tripLookup(purchases),
      counts: { train: train.length, trainRet: train.filter((c) => c.y).length, test: test.length, testRet: yTe.reduce((a, v) => a + v, 0), fit: fit.length },
    };
  }
  // ---- Repeat value and timing (exploratory; descriptive, no hypothesis test) -----------------
  // Cohort = customers whose first purchase occasion began at least 180 days before the last order in the file,
  // so each of them has a full 180 days in which a second occasion could be observed.
  const TIMING_DAYS = [7, 14, 30, 60, 90, 180];
  function repeatValue(purchases, last) {
    const by = new Map();
    for (const o of purchases) { let b = by.get(o.buyer); if (!b) by.set(o.buyer, (b = { starts: new Set(), net: 0 })); b.starts.add(o.tripStart); b.net += o.net; }
    let total = 0, repNet = 0, repN = 0; const days = []; let cohort = 0;
    for (const b of by.values()) {
      const s = [...b.starts].sort((x, y) => x - y);
      total += b.net; if (s.length > 1) { repNet += b.net; repN++; }
      if (s[0] <= last - 180 * DAY) { cohort++; if (s.length > 1) days.push(Math.floor((s[1] - s[0]) / DAY)); }
    }
    days.sort((x, y) => x - y);
    const upTo = (d) => days.filter((v) => v <= d).length;
    return {
      customers: by.size, repeatCustomers: repN, repeatShare: repN / by.size, revenueShare: repNet / total,
      cohort, ever: days.length / cohort, medianDays: median(days), within30OfRepeaters: upTo(30) / days.length,
      curve: TIMING_DAYS.map((d) => ({ day: d, n: upTo(d), rate: upTo(d) / cohort })),
    };
  }
  function describe(cust) {
    const n = cust.length, pct = (f) => cust.filter(f).length / n;
    const regions = REGIONS.map((g) => ({ region: g, share: pct((c) => c.region_group === g) }));
    return {
      customers: n, oneTime: pct((c) => c.frequency === 1),
      medMonetary: median(cust.map((c) => c.monetary)), medRecency: median(cust.map((c) => c.recency)),
      preorder: pct((c) => c.preorder_last), live: pct((c) => c.live_last), cod: pct((c) => c.cod_last), regions,
      returnRate: pct((c) => c.y),
    };
  }

  const api = { parseCSV, readXLSX, analyze, buildOrders, customerTable, thresholds, windows, averagePrecision, rocAuc, checkList, SEGMENTS, REGIONS, constants: { T1_HOURS, N_DAYS, LR_C, K, SEED } };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.BalikEngine = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
