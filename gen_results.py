#!/usr/bin/env python3
"""Generate website RESULTS data + verification codes + QR codes from the
extracted چار ماہی 1448ھ result sheets (results_1448_char_mahi.json).

Rules (from the real sheets, 2026-11-17):
- فیصد = مجموعہ / (دیے گئے مضامین × 100) — partially-absent students are
  graded only over the books they attempted (e.g. سلمان: 85/200 = 42.5%).
- Fully-absent students: no مجموعہ/فیصد/تقدیر — تقدیر "غیر حاضر".
- مجموعی فیصد = mean of the UNROUNDED per-student percentages.
- Position = dense ranking by percentage; ties share a position.
- Grade bands: 100-90 ممتاز، 89-80 جید جدا، 79-60 جید، 59-40 مقبول، 39-0 راسب.
- Pass per book 40; a book < 40 fails only that book (underlined in sheets).
Outputs:
- results_js.txt  (JS array literal for index.html RESULTS)
- assets/qr/<roll>.png (one QR PNG per student with a roll number)
- qr-codes.zip (same PNGs, for WhatsApp)
- qr-cards.pdf is built by build_qr_cards.py from the same data
"""
import hashlib
import json
import os
import zipfile

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "results_1448_char_mahi.json")
EXAM = "چار ماہی"
YEAR = "1448ھ"
SITE = "https://makhzan-ul-uloom-bonistan.github.io/jamia-makhzan-ul-uloom-bonistan/"

# Darja numbers for QR links (?d=), بنین then بنات, اعدادیہ اول first (new).
DARAJAT_ALL = ["اعدادیہ اول", "اولیٰ", "ثانیہ", "ثالثہ", "رابعہ", "خامسہ", "سادسہ",
               "سابعہ", "دورۂ حدیث", "شعبۂ تجوید اول", "شعبۂ تجوید دوئم",
               "تمہیدیہ", "خاصہ سال", "خاصہ سال دوئم", "عالیہ سال اول",
               "عالیہ سال دوئم", "عالمیہ سال اول", "عالمیہ سال دوئم"]
DNUM = {d: i + 1 for i, d in enumerate(DARAJAT_ALL)}

# Printed class summaries from the source sheets (for validation).
EXPECTED = {
    "شعبۂ تجوید اول": (5, 5, 0, 0, 82.5),
    "ثانیہ": (1, 1, 0, 0, 98.6),
    "عالمیہ سال دوئم": (7, 7, 0, 0, 80.8),
    "عالمیہ سال اول": (19, 17, 0, 2, 89.2),
    "تمہیدیہ": (28, 24, 0, 4, 86.1),
    "خاصہ سال": (8, 6, 0, 2, 73.0),
    "اعدادیہ اول": (5, 5, 0, 0, 56.3),
    "عالیہ سال اول": (3, 2, 0, 1, 83.3),
    "عالیہ سال دوئم": (10, 7, 0, 3, 79.9),
    "رابعہ": (1, 1, 0, 0, 79.7),
    "شعبۂ تجوید دوئم": (7, 7, 0, 0, 75.2),
    "اولیٰ": (7, 7, 0, 0, 73.9),
}

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford base32 (no I,L,O,U)


def vcode(roll, darja):
    """Deterministic verification code JMU-XXXXX-XXXXXXX. اقراء's code is the
    one printed on the design PDF sample, kept identical."""
    if str(roll) == "917" and darja == "عالیہ سال دوئم":
        return "JMU-EEZ2B-1AN74M6"
    h = hashlib.sha256(("%s|%s|%s|%s" % (roll, darja, EXAM, YEAR)).encode("utf-8")).digest()
    n = int.from_bytes(h[:8], "big")
    chars = []
    for _ in range(12):
        chars.append(ALPHABET[n & 31])
        n >>= 5
    chars.reverse()
    return "JMU-%s-%s" % ("".join(chars[:5]), "".join(chars[5:]))


def grade(pct):
    if pct >= 90:
        return "ممتاز"
    if pct >= 80:
        return "جید جدا"
    if pct >= 60:
        return "جید"
    if pct >= 40:
        return "مقبول"
    return "راسب"


def js_str(s):
    return json.dumps(s, ensure_ascii=False)


def main():
    d = json.load(open(DATA, encoding="utf-8"))
    records = []
    errors = []
    for c in d["classes"]:
        darja = c["darja"]
        subjects = c["subjects"]
        # per-student computed values
        comp = []
        for s in c["students"]:
            att = [m for m in s["marks"] if m is not None]
            if not att:
                comp.append((s, None, None, None, "غیر حاضر"))
            else:
                total = sum(att)
                pct = total / (len(att) * 100) * 100
                comp.append((s, total, pct, grade(pct), "حاضر"))
        # dense ranking by pct (absent last, no position)
        ranked = sorted([x for x in comp if x[2] is not None], key=lambda x: -x[2])
        pos_of = {}
        pos = 0
        prev = None
        for s, total, pct, g, _ in ranked:
            if pct != prev:
                pos += 1
                prev = pct
            pos_of[id(s)] = pos
        # validate against the printed sheet summary
        n = len(c["students"])
        n_pass = sum(1 for _, _, pct, _, st in comp if pct is not None and pct >= 40)
        n_fail = sum(1 for _, _, pct, _, st in comp if pct is not None and pct < 40)
        n_abs = sum(1 for _, _, pct, _, st in comp if pct is None)
        pcts = [pct for _, _, pct, _, _ in comp if pct is not None]
        avg = round(sum(pcts) / len(pcts), 1) if pcts else 0.0
        exp = EXPECTED.get(darja)
        if exp:
            got = (n, n_pass, n_fail, n_abs, avg)
            if got != exp:
                errors.append("%s: computed %s != printed %s" % (darja, got, exp))
        for s, total, pct, g, st in comp:
            roll = s["roll"]
            rec = {
                "roll": "" if roll is None else str(roll),
                "name": s["name"],
                "father": s.get("father", ""),
                "darja": darja,
                "exam": EXAM,
                "year": YEAR,
                "subjects": [{"n": subjects[i], "m": s["marks"][i]} for i in range(len(subjects))],
                "total": total,
                "result": "غیر حاضر" if st == "غیر حاضر" else g,
                "note": s.get("note", ""),
                "vcode": vcode(roll if roll is not None else "—", darja),
                "qr": (SITE + "?r=%s&d=%d&e=3&y=1448" % (roll, DNUM[darja])) if roll is not None else "",
            }
            records.append(rec)
    if errors:
        print("VALIDATION ERRORS:")
        for e in errors:
            print("  ", e)
        raise SystemExit(1)
    print("validated %d classes, %d students" % (len(d["classes"]), len(records)))

    # ---- RESULTS JS ----
    lines = []
    for r in records:
        subs = ",".join('{n:%s,m:%s}' % (js_str(s["n"]), "null" if s["m"] is None else s["m"]) for s in r["subjects"])
        tot = "null" if r["total"] is None else str(r["total"])
        lines.append('  {roll:%s,name:%s,father:%s,darja:%s,exam:%s,year:%s,subjects:[%s],total:%s,result:%s,note:%s,vcode:%s,qr:%s},' % (
            js_str(r["roll"]), js_str(r["name"]), js_str(r["father"]), js_str(r["darja"]),
            js_str(r["exam"]), js_str(r["year"]), subs, tot, js_str(r["result"]),
            js_str(r["note"]), js_str(r["vcode"]), js_str(r["qr"])))
    open(os.path.join(BASE, "results_js.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    # ---- QR PNGs ----
    import segno
    qr_dir = os.path.join(BASE, "assets", "qr")
    os.makedirs(qr_dir, exist_ok=True)
    zpath = os.path.expanduser("~/workspace/your_files/qr-codes.zip")
    zf = zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED)
    made = 0
    for r in records:
        if not r["qr"]:
            continue
        q = segno.make(r["qr"], error="m")
        path = os.path.join(qr_dir, r["roll"] + ".png")
        q.save(path, kind="png", scale=10, border=2, dark="#14532d", light="white")
        zf.write(path, r["roll"] + ".png")
        made += 1
    zf.close()
    print("QR PNGs: %d -> %s and %s" % (made, qr_dir, zpath))
    # summary
    print("students without roll (no QR):", [r["name"] + " (" + r["darja"] + ")" for r in records if not r["qr"]])
    print("students without name:", [str(r["roll"]) + " (" + r["darja"] + ")" for r in records if not r["name"]])
    print("iqra check:", [r for r in records if r["roll"] == "917"][0])


if __name__ == "__main__":
    main()
