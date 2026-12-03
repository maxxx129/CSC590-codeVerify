#!/bin/sh
# two pass build: render, find the page of every heading, render again with page numbers
set -e
cd "$(dirname "$0")"
SK=/root/.claude/skills/synced/8154c8bc-8b8b-429e-9a1b-266834126335_067ac69f-5ba2-4bcb-a1e9-a1183971ab1d/docx
OUT=${2:-CodeVerify_Report_Max_Christian}
rm -f "$OUT.docx.toc.json"
for pass in 1 2; do
  node md2docx.js "$1" "$OUT.docx" >/dev/null
  zip -d "$OUT.docx" '*/' >/dev/null 2>&1 || true
  python3 $SK/scripts/office/soffice.py --headless --convert-to pdf "$OUT.docx" >/dev/null 2>&1
  python3 - "$1" "$OUT" <<'PY'
import json, re, subprocess, sys
src, out = sys.argv[1], sys.argv[2]
heads = [m.group(2) for m in (re.match(r"^(#{1,2}) (.*)$", l.strip()) for l in open(src)) if m]
n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", out + ".pdf"], capture_output=True, text=True).stdout).group(1))
pages = [subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "-layout", out + ".pdf", "-"], capture_output=True, text=True).stdout for p in range(1, n + 1)]
norm = lambda s: re.sub(r"\s+", " ", s.replace("*", "")).strip()
found, start = {}, 4  # skip title, abstract and contents pages
for h in heads:
    for p in range(start, n + 1):
        if any(norm(line) == norm(h) for line in pages[p - 1].splitlines()):
            found[h] = p
            start = p
            break
json.dump(found, open(out + ".docx.toc.json", "w"))
print(f"{n} pages, {len(found)}/{len(heads)} headings located")
PY
done
