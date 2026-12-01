#!/usr/bin/env python3
"""Generate website RESULTS records + QR codes for the جائزہ (class test)
from results_1448_jayza.json — same format as gen_results.py (چار ماہی).

The جائزہ is a separate exam type (e=4 in QR links), year 1448ھ.
- vcode hashes roll|darja|جائزہ|1448ھ (same algorithm as gen_results.vcode,
  so a جائزہ card's code differs from the same student's چار ماہی code).
- QR links: SITE + "?r=<roll>&d=<dnum>&e=4&y=1448".
- QR PNGs go to assets/qr/jayza-<roll>.png (NOT assets/qr/<roll>.png — that
  name belongs to the چار ماہی QR for the same roll).
Outputs:
- results_jayza_js.txt (JS record lines for index.html RESULTS — combined
  with results_js.txt by replace_results.py)
- assets/qr/jayza-<roll>.png (one per student)
Run: ~/workspace/jamia-site/.venv/bin/python gen_jayza_results.py
Then: python3 replace_results.py (combines چار ماہی + جائزہ records).
"""
import hashlib
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from gen_results import DNUM, SITE, grade, js_str, ALPHABET  # noqa: E402

DATA = os.path.join(BASE, "results_1448_jayza.json")
EXAM = "جائزہ"
YEAR = "1448ھ"


def vcode_jayza(roll, darja):
    """Deterministic verification code JMU-XXXXX-XXXXXXX for a جائزہ record."""
    h = hashlib.sha256(("%s|%s|%s|%s" % (roll, darja, EXAM, YEAR)).encode("utf-8")).digest()
    n = int.from_bytes(h[:8], "big")
    chars = []
    for _ in range(12):
        chars.append(ALPHABET[n & 31])
        n >>= 5
    chars.reverse()
    return "JMU-%s-%s" % ("".join(chars[:5]), "".join(chars[5:]))


def main():
    d = json.load(open(DATA, encoding="utf-8"))
    records = []
    for c in d["classes"]:
        darja = c["darja"]
        subjects = c["subjects"]
        for s in c["students"]:
            att = [m for m in s["marks"] if m is not None]
            total = sum(att)
            pct = total / (len(att) * 100) * 100
            roll = s["roll"]
            rec = {
                "roll": str(roll),
                "name": s["name"],
                "father": s.get("father", ""),
                "darja": darja,
                "exam": EXAM,
                "year": YEAR,
                "subjects": [{"n": subjects[i], "m": s["marks"][i]} for i in range(len(subjects))],
                "total": total,
                "result": grade(pct),
                "note": s.get("note", ""),
                "vcode": vcode_jayza(roll, darja),
                "qr": SITE + "?r=%s&d=%d&e=4&y=1448" % (roll, DNUM[darja]),
            }
            records.append(rec)
            print("  %s %s (%s): %d -> %s, %s, %s" % (
                darja, rec["name"], rec["roll"], rec["total"], rec["result"],
                rec["vcode"], rec["qr"].split("?")[1]))
    print("jayza records: %d" % len(records))

    lines = []
    for r in records:
        subs = ",".join('{n:%s,m:%s}' % (js_str(s["n"]), "null" if s["m"] is None else s["m"]) for s in r["subjects"])
        lines.append('  {roll:%s,name:%s,father:%s,darja:%s,exam:%s,year:%s,subjects:[%s],total:%s,result:%s,note:%s,vcode:%s,qr:%s},' % (
            js_str(r["roll"]), js_str(r["name"]), js_str(r["father"]), js_str(r["darja"]),
            js_str(r["exam"]), js_str(r["year"]), subs, str(r["total"]), js_str(r["result"]),
            js_str(r["note"]), js_str(r["vcode"]), js_str(r["qr"])))
    open(os.path.join(BASE, "results_jayza_js.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("wrote results_jayza_js.txt:", len(lines), "records")

    import segno
    qr_dir = os.path.join(BASE, "assets", "qr")
    os.makedirs(qr_dir, exist_ok=True)
    made = 0
    for r in records:
        q = segno.make(r["qr"], error="m")
        path = os.path.join(qr_dir, "jayza-" + r["roll"] + ".png")
        q.save(path, kind="png", scale=10, border=2, dark="#14532d", light="white")
        made += 1
    print("QR PNGs: %d -> %s (jayza-<roll>.png)" % (made, qr_dir))


if __name__ == "__main__":
    main()
