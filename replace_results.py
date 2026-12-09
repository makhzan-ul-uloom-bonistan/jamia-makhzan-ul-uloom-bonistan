"""Replace the RESULTS array in index.html with the generated record lines.

Sources (in order):
- results_js.txt          (چار ماہی 1448ھ — gen_results.py)
- results_jayza_js.txt    (جائزہ 1448ھ — gen_jayza_results.py; skipped if missing)

The two files are concatenated so the site holds BOTH exams. NEVER replace
the array from results_js.txt alone — that would wipe the جائزہ records.
Run from ~/workspace/jamia-site:  python3 replace_results.py
"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
parts = []
for fname in ("results_js.txt", "results_jayza_js.txt", "results_jayza2_js.txt"):
    path = os.path.join(BASE, fname)
    if os.path.exists(path):
        parts.append(open(path, encoding="utf-8").read().rstrip("\n"))
    else:
        print("note: %s not found, skipped" % fname)
js = "\n".join(parts)
html = open(os.path.join(BASE, "index.html"), encoding="utf-8").read()
pat = re.compile(r"(var RESULTS = \[\n).*?(\n      \];\n)", re.S)
m = pat.search(html)
assert m, "RESULTS array not found"
html = html[:m.start()] + m.group(1) + js + m.group(2) + html[m.end():]
open(os.path.join(BASE, "index.html"), "w", encoding="utf-8").write(html)
print("RESULTS replaced; records:", js.count("{roll:"),
      "(char mahi:", js.count('exam:"چار ماہی"'),
      ", jayza:", js.count('exam:"جائزہ"'), ", jayza2:", js.count('exam:"جائزہ نمبر 2"'), ")")
