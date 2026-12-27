// Runs the dashboard engine on the raw export and compares aggregate results with the study's tables.
// Prints counts and statistics only (never personal data).   Usage: node dashboard/test/check_engine.js data/raw/Completed_order.csv
const fs = require("fs");
const E = require("../src/engine.js");
const t0 = Date.now();
const rows = E.parseCSV(fs.readFileSync(process.argv[2], "utf8"));
const r = E.analyze(rows, (m) => process.stdout.write(`  ${m}...\n`));
const f = (x, k = 3) => (typeof x === "number" ? x.toFixed(k) : x);
const expect = [
  ["orders", r.stats.orders, 29944], ["orders without username", r.stats.noUsername, 135],
  ["customers (all)", r.stats.customers, 21883],
  ["training customers", r.counts.train, 13412], ["training returners", r.counts.trainRet, 638],
  ["test customers", r.counts.test, 15971], ["test returners", r.counts.testRet, 910],
  ["one-time share (train)", f(r.profile.oneTime), 0.814], ["median monetary (train)", f(r.profile.medMonetary, 2), 199.75],
  ["median recency (train)", r.profile.medRecency, 102], ["pre-order last (train)", f(r.profile.preorder), 0.910],
  ["discount median", f(r.thresholds.discount, 4), 0.2610],
  ["LR PR-AUC (test)", f(r.check.lr.prauc), 0.160], ["LR ROC-AUC (test)", f(r.check.lr.roc), 0.657],
  ["LR top-10% lift", f(r.check.lr.top.lift, 2), 2.88], ["baseline rule", `${r.check.baseline.rule.minTrips}+ trips, <= ${r.check.baseline.rule.maxDays} d`, "2+ trips, <= 60 d"],
  ["baseline F1 (test)", f(r.check.baseline.f1), 0.188], ["baseline PR-AUC (test)", f(r.check.baseline.prauc), 0.084],
];
for (const [k, got, want] of expect) console.log(`${String(got) === String(want) ? "OK  " : "DIFF"} ${k.padEnd(26)} engine ${got}   study ${want}`);
console.log("\nSegments (train share / train rate / test rate) - study: 18.4/10.2/12.9, 34.8/4.5/6.6, 46.8/2.8/3.9");
r.segments.train.forEach((s, i) => console.log(`  ${s.segment.padEnd(24)} ${(100 * s.share).toFixed(1)}  ${(100 * s.rate).toFixed(1)}  ${(100 * r.segments.test[i].rate).toFixed(1)}`));
console.log("\nFactors, training window (chi2, p, V) - study chi2: 12.94, 3.99, 65.84, 8.59, 9.85, 23.78, 0.13, 0.82");
r.factors.train.forEach((x) => console.log(`  ${x.label.padEnd(38)} ${x.chi.toFixed(2).padStart(6)}  ${x.p.toExponential(2)}  ${x.V.toFixed(3)}  ${x.reject ? "reject" : "fail to reject"}`));
const day = (t) => new Date(t).toISOString().slice(0, 10);
console.log("\nRolling windows (test cutoff: LR / R-F ranking / rule PR-AUC) - study Table 9 (C re-tuned per window):");
console.log("  study: 05-01 0.156/0.146/0.063  06-01 0.144/0.150/0.079  07-01 0.148/0.151/0.076  08-01 0.160/0.146/0.084");
r.check.rolling.forEach((w) => console.log(`  ${day(w.testCut)} (train ${day(w.trainCut)}): ${w.lr.toFixed(3)} / ${w.ranking.toFixed(3)} / ${w.rule.toFixed(3)}   lift ${w.lift.toFixed(2)}   ${w.customers} customers, ${w.returners} returners`));
const v = r.check.versusRanking;
console.log(`  model minus ranking: mean ${v.mean.toFixed(4)} (95% ${v.lo.toFixed(4)} to ${v.hi.toFixed(4)}), ahead in ${v.ahead} of ${v.windows}   study: +0.0034 (-0.001 to 0.008), 2 of 4`);
const cal = r.check.calibration;
console.log(`\nCalibration on the test window (study: top decile predicted 16.9%, observed 16.4%; raw mean score 0.385 vs 0.057)`);
console.log(`  raw:   mean ${cal.raw.predicted.toFixed(3)} vs ${cal.raw.observed.toFixed(3)}; top 10% ${cal.raw.topPredicted.toFixed(3)} vs ${cal.raw.topObserved.toFixed(3)}`);
console.log(`  Platt: mean ${cal.platt.predicted.toFixed(3)} vs ${cal.platt.observed.toFixed(3)}; top 10% ${cal.platt.topPredicted.toFixed(3)} vs ${cal.platt.topObserved.toFixed(3)}`);
console.log("\nDrift between windows (earlier -> later; study pre-order 91.0 -> 77.1):");
r.drift.forEach((d) => console.log(`  ${d.label.padEnd(40)} ${(100 * d.earlier).toFixed(1).padStart(5)} -> ${(100 * d.later).toFixed(1).padStart(5)} ${d.large ? "LARGE" : ""}`));
const ch = r.now.map((c) => c.chance).sort((a, b) => b - a);
console.log(`\nCalibrated chance now: top 10% mean ${(ch.slice(0, Math.round(ch.length / 10)).reduce((a, x) => a + x, 0) / Math.round(ch.length / 10)).toFixed(3)}, overall mean ${(ch.reduce((a, x) => a + x, 0) / ch.length).toFixed(3)}`);
console.log(`\nScored now: ${r.now.length} customers; top score ${r.now.reduce((a, c) => Math.max(a, c.score), 0).toFixed(3)}; time ${(Date.now() - t0) / 1000}s`);
