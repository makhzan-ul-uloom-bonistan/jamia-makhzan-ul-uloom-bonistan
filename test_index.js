#!/usr/bin/env node
// Logic test for the edited index.html: extract RESULTS + pure functions and verify.
const fs = require("fs");
const html = fs.readFileSync("/home/hatch/workspace/jamia-site/index.html", "utf-8");
const script = html.slice(html.indexOf("<script>") + "<script>".length, html.lastIndexOf("</script>"));

function extract(re, name) {
  const m = script.match(re);
  if (!m) { console.error("NOT FOUND:", name); process.exit(1); }
  return m[0];
}

// RESULTS
const resultsSrc = extract(/var RESULTS = \[[\s\S]*?\n      \];/, "RESULTS");
eval(resultsSrc.replace("var RESULTS", "var RESULTS"));
console.log("records:", RESULTS.length);

// helpers (single-line functions: take the whole line)
function extractLine(re, name) {
  const m = script.match(re);
  if (!m) { console.error("NOT FOUND:", name); process.exit(1); }
  return m[0];
}
const PASS_MARK = 40;
eval(extractLine(/function escHtml\(x\) \{[^\n]*\}/, "escHtml"));
eval(extractLine(/function gradeOf\(pct\) \{[^\n]*\}/, "gradeOf"));
eval(extract(/function sheetSubjects[\s\S]*?\n      \}/, "sheetSubjects"));
eval(extract(/function buildSheetHTML[\s\S]*?\n      \}/, "buildSheetHTML"));
eval(extract(/var DARAJAT_ALL = \[[^\]]*\];/, "DARAJAT_ALL"));
eval(extract(/function paramDarja[\s\S]*?\n      \}/, "paramDarja"));
eval(extract(/function paramExam[\s\S]*?\n      \}/, "paramExam"));
eval(extract(/function paramYear[\s\S]*?\n      \}/, "paramYear"));
eval(extract(/function individualCardHTML[\s\S]*?\n      \}/, "individualCardHTML"));
global.localStorage = { _v: "", getItem: function () { return this._v; }, setItem: function (k, v) { this._v = v; } };
eval(extract(/var RESULT_STYLES = \[[\s\S]*?\n      \];/, "RESULT_STYLES"));
eval(extract(/var DARJA_COLORS = \{[^}]*\};/, "DARJA_COLORS"));
eval(extract(/function getResultStyle[\s\S]*?\n      \}/, "getResultStyle"));
eval(extract(/function resultStyleOptions[\s\S]*?\n      \}/, "resultStyleOptions"));

let fails = 0;
function check(name, cond, extra) {
  console.log((cond ? "PASS " : "FAIL ") + name + (extra !== undefined ? " :: " + extra : ""));
  if (!cond) fails++;
}

// --- params ---
check("paramDarja 16 = عالیہ سال دوئم", paramDarja("16") === "عالیہ سال دوئم");
check("paramDarja 1 = اعدادیہ اول", paramDarja("1") === "اعدادیہ اول");
check("paramDarja 18 = عالمیہ سال دوئم", paramDarja("18") === "عالمیہ سال دوئم");
check("paramExam 3 = چار ماہی", paramExam("3") === "چار ماہی");
check("paramExam 4 = جائزہ", paramExam("4") === "جائزہ");
check("paramYear 1448 = 1448ھ", paramYear("1448") === "1448ھ");
check("DARAJAT_ALL has 18", DARAJAT_ALL.length === 18);
check("jayza records = 8", RESULTS.filter(r => r.exam === "جائزہ").length === 8);
check("char mahi records = 101", RESULTS.filter(r => r.exam === "چار ماہی").length === 101);

// --- record integrity ---
const seen = new Set();
let dup = [];
RESULTS.forEach(r => {
  if (r.roll) { const k = r.roll + "|" + r.darja + "|" + r.exam; if (seen.has(k)) dup.push(k); seen.add(k); }
  const att = r.subjects.filter(s => typeof s.m === "number");
  const sum = att.reduce((a, s) => a + s.m, 0);
  if (r.total !== null && r.total !== sum) dup.push("total-mismatch " + r.roll);
  if (r.total === null && att.length > 0) dup.push("null-total-with-marks " + r.roll);
  if (r.result === "غیر حاضر" && att.length > 0) dup.push("absent-with-marks " + r.roll);
});
check("no duplicate (roll,darja,exam) / total mismatches", dup.length === 0, dup.join(";"));

// --- اقراء card (must match the design PDF exactly) ---
const iqra = RESULTS.find(r => r.roll === "917");
const card = individualCardHTML(iqra);
check("iqra card has name", card.includes("اقراء"));
check("iqra card total 570", card.includes(">570<"));
check("iqra card 95.0%", card.includes("95.0%"));
check("iqra card ممتاز", card.includes("ممتاز"));
check("iqra card vcode", card.includes("JMU-EEZ2B-1AN74M6"));
check("iqra card QR link", card.includes("?r=917&amp;d=16&amp;e=3&amp;y=1448") || card.includes("?r=917&d=16&e=3&y=1448"), card.match(/data-qr="[^"]*"/)?.[0]);
check("iqra card status کامیاب", card.includes("کامیاب"));

// --- سلمان (partial absent) ---
const salman = RESULTS.find(r => r.name === "سلمان");
const scard = individualCardHTML(salman);
check("salman card 85/200 42.5% مقبول", scard.includes(">85<") && scard.includes(">200<") && scard.includes("42.5%") && scard.includes("مقبول"));
check("salman card has غیر حاضر cells", (scard.match(/غیر حاضر/g) || []).length >= 4);
check("salman card roll ---", scard.includes("---"));
check("salman has no QR", !salman.qr);

// --- عائشہ (fully absent) ---
const ayesha = RESULTS.find(r => r.roll === "912");
const acard = individualCardHTML(ayesha);
check("ayesha card status غیر حاضر", acard.includes("غیر حاضر"));

// --- collective: عالمیہ سال اول ---
const rows1 = RESULTS.filter(r => r.darja === "عالمیہ سال اول");
const sheet1 = buildSheetHTML(rows1, { darja: "عالمیہ سال اول", exam: "چار ماہی", year: "1448ھ" });
check("عالمیہ اول: 19 students", sheet1.includes("کل طلباء: 19"));
check("عالمیہ اول: 17 کامیاب", sheet1.includes("کامیاب: 17"));
check("عالمیہ اول: 0 ناکام", sheet1.includes("ناکام: 0"));
check("عالمیہ اول: 2 غیر حاضر", sheet1.includes("غیر حاضر: 2"));
check("عالمیہ اول: avg 89.2%", sheet1.includes("مجموعی فیصد: 89.2%"));
check("عالمیہ اول: فائزہ 600 100.0% ممتاز", sheet1.includes("فائزہ") && sheet1.includes("100.0%"));

// --- collective: اعدادیہ اول ---
const rows2 = RESULTS.filter(r => r.darja === "اعدادیہ اول");
const sheet2 = buildSheetHTML(rows2, { darja: "اعدادیہ اول", exam: "چار ماہی", year: "1448ھ" });
check("اعدادیہ اول: 5 students, avg 56.3%", sheet2.includes("کل طلباء: 5") && sheet2.includes("مجموعی فیصد: 56.3%"));
check("اعدادیہ اول: سلمان 85 42.5%", sheet2.includes("سلمان") && sheet2.includes("42.5%"));

// --- collective: تمہیدیہ ---
const rows3 = RESULTS.filter(r => r.darja === "تمہیدیہ");
const sheet3 = buildSheetHTML(rows3, { darja: "تمہیدیہ", exam: "چار ماہی", year: "1448ھ" });
check("تمہیدیہ: 28 students, 4 غیر حاضر, 86.1%", sheet3.includes("کل طلباء: 28") && sheet3.includes("غیر حاضر: 4") && sheet3.includes("مجموعی فیصد: 86.1%"));

// --- 15 result styles (انفرادی + مجموعی دونوں) ---
check("15 result styles", RESULT_STYLES.length === 15);
check("style ids unique", new Set(RESULT_STYLES.map(function (s) { return s.id; })).size === 15);
check("bw style exists", RESULT_STYLES.some(function (s) { return s.id === "bw"; }));
check("default style is darja", getResultStyle().id === "darja");
check("style options html has 15", (resultStyleOptions("blue").match(/<option/g) || []).length === 15);
localStorage._v = "blue";
var blueSheet = buildSheetHTML(rows2, { darja: "اعدادیہ اول", exam: "چار ماہی", year: "1448ھ" });
check("blue style: dark blue header", blueSheet.includes("background:#0a2c60"));
check("blue style: striped rows", blueSheet.includes("background:#E8EEF7"));
var blueCard = individualCardHTML(iqra);
check("blue style: card accent", blueCard.includes("--rc-accent:#0a2c60"));
localStorage._v = "mint";
var mintSheet = buildSheetHTML(rows2, { darja: "اعدادیہ اول", exam: "چار ماہی", year: "1448ھ" });
check("mint style: tinted rows", mintSheet.includes("background:#F0FBF4"));
localStorage._v = "";


// --- جائزہ نمبر 2 (2026-12-09) ---
check("paramExam 5 = جائزہ نمبر 2", paramExam("5") === "جائزہ نمبر 2");
const j2 = RESULTS.filter(r => r.exam === "جائزہ نمبر 2");
check("jayza2 records = 7", j2.length === 7);
check("jayza1 records still = 8", RESULTS.filter(r => r.exam === "جائزہ").length === 8);
const j2sheet = buildSheetHTML(j2, { darja: "شعبۂ تجوید دوئم", exam: "جائزہ نمبر 2", year: "1448ھ" });
check("jayza2 sheet: 7 students, 6 کامیاب, 0 ناکام, 1 غیر حاضر, 93.0%",
  j2sheet.includes("کل طلباء: 7") && j2sheet.includes("کامیاب: 6") && j2sheet.includes("ناکام: 0") &&
  j2sheet.includes("غیر حاضر: 1") && j2sheet.includes("مجموعی فیصد: 93.0%"));
const jan = j2.find(r => r.roll === "973");
const janCard = individualCardHTML(jan);
check("jayza2 Muhammad Jan card: title + 96 + ممتاز + e=5 QR",
  janCard.includes("نتیجہ کارڈ — جائزہ نمبر 2") && janCard.includes(">96<") && janCard.includes("ممتاز") &&
  (janCard.includes("?r=973&amp;d=11&amp;e=5&amp;y=1448") || janCard.includes("?r=973&d=11&e=5&y=1448")));
const karim = j2.find(r => r.roll === "979");
const karimCard = individualCardHTML(karim);
check("jayza2 Abdul Karim absent card", karim.total === null && karim.result === "غیر حاضر" && karimCard.includes("غیر حاضر"));
const adil2 = j2.find(r => r.roll === "976");
check("jayza2 Muhammad Adil 89 جید جدا", adil2.total === 89 && adil2.result === "جید جدا");

console.log(fails === 0 ? "ALL TESTS PASSED" : fails + " TESTS FAILED");
process.exit(fails === 0 ? 0 : 1);
