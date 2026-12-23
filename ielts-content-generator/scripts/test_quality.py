#!/usr/bin/env python3
"""Negative tests for the difficulty rules. Each case breaks the exemplar one way and expects lint to say so.
Run: python3 test_quality.py   (exit code 1 if any case is missed)"""
import copy, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.join(HERE, "..", "schema", "exemplar")
base = json.load(open(os.path.join(EX, "test-pkg-98.json")))

def run(pkg, mode="default"):
    d = tempfile.mkdtemp()
    shutil.copy(os.path.join(EX, "test-pkg-98-task1.png"), d)
    json.dump(pkg, open(os.path.join(d, "test-pkg-98.json"), "w"))
    out = subprocess.run([sys.executable, os.path.join(HERE, "lint.py"), "package", os.path.join(d, "test-pkg-98.json"), "--dir", d, "--mode", mode],
                         capture_output=True, text=True).stdout
    shutil.rmtree(d); return out

def case(name, fn, expect, level="ERROR", mode="default"):
    p = copy.deepcopy(base); fn(p)
    out = run(p, mode)
    ok = any(l.startswith(level) and re.search(expect, l) for l in out.splitlines())
    print(("PASS " if ok else "FAIL ") + name)
    if not ok: print("   expected", level, expect); print("   got:\n   " + "\n   ".join(out.splitlines()[-6:]))
    return ok

def thin(p):
    for x in p["reading"]["paragraphs"]: x["text"] = " ".join(x["text"].split(". ")[:2])
    p["reading"]["wordCount"] = sum(len(x["text"].split()) for x in p["reading"]["paragraphs"])
def plain(p):
    t = "The man went to the shop and he saw a big red car. He liked the car a lot and he said it was good. "
    for x in p["reading"]["paragraphs"]: x["text"] = (t * 8).strip()
    p["reading"]["wordCount"] = sum(len(x["text"].split()) for x in p["reading"]["paragraphs"])
def copied(p):
    q = p["reading"]["questions"][1]; q["questionText"] = q["evidenceQuote"]
def swap_order(p):
    qs = p["reading"]["questions"]; qs[1]["evidenceParagraph"], qs[3]["evidenceParagraph"] = "[C]", "[B]"
def no_ng(p):
    for q in p["reading"]["questions"]:
        if q["type"] == "tfng" and q["correctAnswer"] == "NOT GIVEN": q["correctAnswer"] = "TRUE"
def few_paras(p):
    for q in p["reading"]["questions"]:
        if q.get("evidenceParagraph") in ("[C]", "[D]", "[E]", "[F]"): q["evidenceParagraph"] = "[G]"
        for e in q.get("extraEvidence", []): e["evidenceParagraph"] = "[G]"
def flat(p):
    p["writing"]["task1DataSummary"]["rows"] = [["2000",60,40,20,5],["2004",62,41,21,6],["2008",64,42,22,7],["2012",66,43,23,8],["2016",68,44,24,9],["2020",70,45,25,10]]
def short_line(p): p["writing"]["task1DataSummary"]["rows"] = p["writing"]["task1DataSummary"]["rows"][:3]
def short_t2(p): p["writing"]["task2Prompt"] = "Is technology good?"; p["writing"]["followUp"] = "Discuss."
def p3_short(p): p["speaking"]["part3Questions"] = p["speaking"]["part3Questions"][:3]
def p1_short(p): p["speaking"]["part1Topics"] = p["speaking"]["part1Topics"][:3]

ok = [
 case("thin passage", thin, r"words|paragraph|sentence"),
 case("plain vocabulary", plain, r"8\+ letters|hedging|contrast|average sentence"),
 case("statement copied from passage", copied, r"Q2.*copied|Q2.*Paraphrase"),
 case("questions out of text order", swap_order, r"not in text order"),
 case("tfng without NOT GIVEN", no_ng, r"no NOT GIVEN"),
 case("evidence in too few paragraphs", few_paras, r"draw on only"),
 case("flat task 1 data", flat, r"no features worth reporting"),
 case("line chart with 3 points", short_line, r"line chart"),
 case("tiny task 2 prompt", short_t2, r"task2Prompt is"),
 case("part 3 with 3 questions", p3_short, r"Part 3"),
 case("part 1 with 3 questions", p1_short, r"Part 1"),
 case("community mode softens thin passage to WARN", thin, r"words|paragraph|sentence", level="WARN", mode="community"),
]
clean = run(copy.deepcopy(base))
good = "0 error(s), 0 warning(s)" in clean
print(("PASS " if good else "FAIL ") + "exemplar is clean")
n = sum(ok) + good
print(f"{n} of {len(ok)+1} passed"); sys.exit(0 if n == len(ok) + 1 else 1)
