#!/usr/bin/env python3
"""Check that text the feedback quotes really comes from the essay.

  check_quotes.py essay.txt feedback.md

Flags every double-quoted span of 3 or more words in the feedback that is not found in the essay.
Corrected and example sentences are not in the essay, so some flags are expected. Read each flag
and confirm it is a suggested rewrite and not a misquote. Exit 1 if any flag.
"""
import re, sys

def norm(s):
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s).strip().lower()

essay = norm(open(sys.argv[1], encoding="utf-8").read())
fb = open(sys.argv[2], encoding="utf-8").read()
spans = re.findall(r'"([^"\n]{10,400})"|\u201c([^\u201d\n]{10,400})\u201d', fb)
flags = 0
for a, b in spans:
    q = a or b
    if len(q.split()) < 3: continue
    core = norm(q).strip(" .,;:!?")
    parts = [p.strip() for p in re.split(r"\s*(?:\.\.\.|\u2026)\s*", core) if p.strip()]
    if not all(p in essay for p in parts):
        print(f'CHECK: not found in the essay: "{q[:100]}"'); flags += 1
print(f"{flags} quote(s) to verify out of {len(spans)}")
sys.exit(1 if flags else 0)
