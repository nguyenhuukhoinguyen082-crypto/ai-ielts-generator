#!/usr/bin/env python3
"""Lint IELTS test packages for Meridian Band.

  lint.py package test-pkg-XX.json [--mode default|community] [--dir FOLDER] [--skip-files]
                                   [--library DIR] [--timings timings.json]
  lint.py slop FILE --profile {questions,listening,prompts,model_answer} [--only KEY]

`package` validates a TestPackage v2 (schema/test-package-v2.md) and slop-scans every text the AI wrote.
  default mode   = admin library: 13 reading questions, Task 1 required.
  community mode = relaxed counts for user-made tests.
`slop` scans any text or JSON on its own.
Exit code 1 if any error is found. Warnings are advice and do not fail the run.
"""
import argparse, glob, json, math, os, re, subprocess, sys

# ======================= slop scanner (humanizer and stop-slop tells) =======================
OPENERS = [r"\bhere'?s (the thing|what|why|this|that)\b", r"\bthe uncomfortable truth\b", r"\bit turns out\b",
    r"\blet me be clear\b", r"\bthe truth is\b", r"\bgreat question\b", r"\bcertainly[,!]", r"\blet'?s dive in\b",
    r"\bplot twist\b", r"\blet that sink in\b", r"\bmake no mistake\b", r"\bin this section, we'?ll\b",
    r"\bas we'?ll see\b", r"\blet me walk you through\b", r"\bit'?s worth noting\b", r"\bat the end of the day\b",
    r"\bin today'?s\b", r"\bat its core\b", r"\bwhen it comes to\b"]
STOCK = [r"\bdelve\w*\b", r"\btapestry\b", r"\btestament\b", r"\bbeacon\b", r"\bpivotal\b", r"\brealm\b",
    r"\bmoreover\b", r"\bfurthermore\b", r"\bunderscor\w+\b", r"\bgame-changer\b", r"\bdeep dive\b", r"\bnavigate the\b"]
VAGUE = [r"\bthe implications are\b", r"\bthe stakes are high\b", r"\bthe consequences are real\b", r"\bthe reasons are structural\b"]
CONTRAST = [r"\bnot because\b[^.?!]{1,60}[,.] ?(but )?because\b",
    r"\b(isn'?t|wasn'?t|aren'?t) [^.?!]{1,40}[.,] (it'?s|it was|they'?re|that'?s)\b", r"\bnot just [^.?!]{1,40} but (also )?\b"]
EMPHASIS_ADV = [r"\b(really|literally|genuinely|honestly|simply|truly|deeply|fundamentally|inherently|inevitably)\b"]
EM_DASH = [r"\u2014", r"\u2013"]
MARKDOWN = [r"^\s*[-*] ", r"\*\*[^*]+\*\*", r"^\s*#{1,6} "]
IN_CONCL = [r"\bin conclusion\b"]
SEQ_STACK = [r"\b(firstly|secondly|thirdly)\b"]
RULES = {
  "openers":  (OPENERS, {"questions": "error", "listening": "error", "prompts": "error", "model_answer": "error"}),
  "stock":    (STOCK, {"questions": "error", "listening": "warn", "prompts": "error", "model_answer": "warn"}),
  "vague":    (VAGUE, {"questions": "error", "listening": "warn", "prompts": "error", "model_answer": "warn"}),
  "contrast": (CONTRAST, {"questions": "error", "listening": None, "prompts": "warn", "model_answer": "warn"}),
  "adverb":   (EMPHASIS_ADV, {"questions": "warn", "listening": None, "prompts": "warn", "model_answer": "warn"}),
  "dash":     (EM_DASH, {"questions": "warn", "listening": "error", "prompts": "warn", "model_answer": "warn"}),
  "markdown": (MARKDOWN, {"questions": None, "listening": "error", "prompts": None, "model_answer": "error"}),
  "in-conclusion": (IN_CONCL, {"questions": None, "listening": None, "prompts": None, "model_answer": "warn"}),
  "sequencers": (SEQ_STACK, {"questions": None, "listening": None, "prompts": None, "model_answer": "warn"}),
}
TEXT_KEYS = {"text", "stem", "instruction", "instructions", "prompt", "model_answer", "heading", "statement",
             "options", "card", "question"}

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quality import check_reading_quality, check_writing_quality, check_speaking_quality

def collect(obj, keys=TEXT_KEYS, out=None, under=False):
    out = [] if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items(): collect(v, keys, out, under or k in keys)
    elif isinstance(obj, list):
        for v in obj: collect(v, keys, out, under)
    elif isinstance(obj, str) and under:
        out.append(obj)
    return out

def scan(texts, profile, label=""):
    """Return (errors, warnings, messages) for a list of strings under one profile."""
    errs = warns = 0; msgs = []
    for t in texts:
        for line in (t.splitlines() or [t]):
            for name, (pats, levels) in RULES.items():
                lvl = levels[profile]
                if not lvl: continue
                for p in pats:
                    m = re.search(p, line, re.I | re.M)
                    if m:
                        msgs.append(f"{lvl.upper():5} {label}{name}: '{m.group(0).strip()}' in: {line.strip()[:80]}")
                        errs += lvl == "error"; warns += lvl == "warn"
                        break
    return errs, warns, msgs

def lint_slop(path, profile, only=None):
    raw = open(path, encoding="utf-8").read()
    if path.endswith(".json"):
        data = json.loads(raw)
        if only: data = data.get(only, [])
        texts = collect(data, under=bool(only))
    else:
        texts = [raw]
    e, w, msgs = scan(texts, profile)
    for m in msgs: print(m)
    print(f"slop: {e} error(s), {w} warning(s) [{profile}]")
    return 1 if e else 0

# ======================= package validator (TestPackage v2) =======================
ATTRIBUTION = "Practice material modeled on IELTS descriptors (not an official Cambridge, British Council, or IDP test)."
READING_TYPES = ["tfng", "ynng", "mcq", "multi_mcq", "matching_headings", "matching_info", "matching_features",
                 "matching_endings", "summary", "note", "table", "flow_chart", "sentence", "short_answer", "diagram_label"]
LISTEN_TYPES = ["mcq", "multi_mcq", "matching", "note", "table", "flow_chart", "sentence", "short_answer", "map_label"]
R_COMPLETION = {"summary", "note", "table", "flow_chart", "sentence", "short_answer", "diagram_label"}
L_COMPLETION = {"note", "table", "flow_chart", "sentence", "short_answer"}
BLANKLESS = {"short_answer"}
CHART_TYPES = ["bar", "line", "table", "mixed", "process", "map"]
TRAPS = ["self_correction", "changed_number", "reduced_set", "rejected_explanation", "negative_then_positive",
         "exclusion", "ordered_levels", "spatial_language", "delayed_difficulty", "paraphrase", "none"]
ALLOWED_LICENSES = ["CC BY 4.0", "CC BY 3.0", "CC BY 2.5", "CC0 1.0", "Public Domain", "US Government Work",
                    "Original (user-supplied)", "Original (AI-written)"]
DESC_TITLES = ["Task Response", "Coherence & Cohesion", "Lexical Resource", "Grammatical Range"]
TOP = ["id", "testNumber", "title", "track", "targetBandTier", "provenance", "reading", "listening", "writing", "speaking"]
APP_STAMPED = ["createdBy", "createdAt", "origin", "visibility"]
PROV = ["sourceName", "sourceUrl", "license", "author", "retrievalDate", "attributionStatement"]
ALLOWED_TTS = {"Kokoro-82M": {"Apache-2.0"}, "VoiceStudio": {"Apache-2.0", "MIT"}}
VS_MODELS = {"CosyVoice 3", "KittenTTS", "VoxCPM2"}
BANNED_TTS = re.compile(r"edge|omnivoice|eleven|gemini|azure|polly|openai", re.I)

_UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
          "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_W2N = {w: i for i, w in enumerate(_UNITS)}
_W2N.update({w: i * 10 for i, w in enumerate(_TENS) if w})

def words_to_int(text):
    toks = [t for t in re.split(r"[\s-]+", text.lower().strip()) if t and t != "and"]
    if not toks or not all(t in _W2N or t in ("hundred", "thousand") for t in toks): return None
    total = cur = 0
    for t in toks:
        if t == "hundred": cur = max(cur, 1) * 100
        elif t == "thousand": total += max(cur, 1) * 1000; cur = 0
        else: cur += _W2N[t]
    return total + cur

def int_to_words(n, uk=True):
    if n < 20: return _UNITS[n]
    if n < 100: return _TENS[n // 10] + ("-" + _UNITS[n % 10] if n % 10 else "")
    if n < 1000:
        r = n % 100
        return _UNITS[n // 100] + " hundred" + ((" and " if uk else " ") + int_to_words(r, uk) if r else "")
    r = n % 1000
    return int_to_words(n // 1000, uk) + " thousand" + ((" and " if uk and r < 100 else " ") + int_to_words(r, uk) if r else "")

_PAIRS = {"colour": "color", "behaviour": "behavior", "favour": "favor", "labour": "labor", "neighbour": "neighbor",
    "harbour": "harbor", "honour": "honor", "flavour": "flavor", "vapour": "vapor", "humour": "humor", "rumour": "rumor",
    "centre": "center", "metre": "meter", "kilometre": "kilometer", "fibre": "fiber", "theatre": "theater",
    "litre": "liter", "calibre": "caliber", "grey": "gray", "programme": "program", "tyre": "tire", "kerb": "curb",
    "plough": "plow", "defence": "defense", "offence": "offense", "catalogue": "catalog", "dialogue": "dialog",
    "ageing": "aging", "judgement": "judgment", "aluminium": "aluminum", "sulphur": "sulfur", "draught": "draft",
    "analyse": "analyze", "paralyse": "paralyze", "cosy": "cozy", "mould": "mold", "moustache": "mustache",
    "sceptic": "skeptic", "artefact": "artifact", "manoeuvre": "maneuver", "oestrogen": "estrogen",
    "paediatric": "pediatric", "anaemia": "anemia", "diarrhoea": "diarrhea", "foetus": "fetus",
    "haemoglobin": "hemoglobin", "leukaemia": "leukemia", "orthopaedic": "orthopedic",
    "encyclopaedia": "encyclopedia", "licence": "license", "practise": "practice"}
_NOT_ISE = {"rise", "promise", "exercise", "advertise", "surprise", "premise", "compromise", "franchise", "revise",
    "supervise", "advise", "enterprise", "otherwise", "wise", "precise", "concise", "expertise", "paradise", "disguise",
    "merchandise", "televise", "devise", "comprise", "improvise", "demise", "treatise", "noise", "poise", "praise",
    "raise", "arise", "cruise", "bruise", "excise", "incise", "likewise", "clockwise", "sunrise"}
_ISE = re.compile(r"\b([a-z]{3,}?)(is|iz)(e|ed|es|ing|er|ers|ation|ations)\b")

def uk_us_variants(ans):
    """The other-dialect form of the answer, or None when it has no dialect-sensitive word."""
    changed, out = False, []
    for tok in re.split(r"(\W+)", ans):
        low, new = tok.lower(), None
        if low in _PAIRS: new = _PAIRS[low]
        else:
            for uk, us in _PAIRS.items():
                if low == us: new = uk; break
        if new is None:
            m = _ISE.fullmatch(low)
            if m and low not in _NOT_ISE:
                new = m.group(1) + ("iz" if m.group(2) == "is" else "is") + m.group(3)
        if new and tok[:1].isupper(): new = new[:1].upper() + new[1:]
        out.append(new if new else tok); changed = changed or bool(new)
    return "".join(out) if changed else None

def parse_limit(wl):
    m = re.match(r"^(?:NO MORE THAN )?(ONE|TWO|THREE|FOUR) WORDS?(?: ONLY)?( AND/OR A NUMBER)?$", wl or "")
    return ({"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4}[m.group(1)], bool(m.group(2))) if m else None

def n_words(s): return len(s.split())

class Report:
    def __init__(self): self.E, self.W = [], []
    def err(self, m): self.E.append(m)
    def warn(self, m): self.W.append(m)

def need(R, d, keys, where, allow_extra=()):
    if not isinstance(d, dict):
        R.err(f"{where}: expected an object"); return False
    for k in keys:
        if k not in d: R.err(f"{where}: missing '{k}'")
    for k in d:
        if k not in keys and k not in allow_extra: R.warn(f"{where}: key '{k}' is not in the schema")
    return True

def check_completion(R, q, w, source_label, source_text):
    """word_limit, correctAnswer verbatim, acceptableAnswers (spelling and number variants)."""
    wl = q.get("word_limit", "")
    pl = parse_limit(wl)
    if not pl:
        R.err(f"{w}: word_limit '{wl}' is not an official frame like 'NO MORE THAN TWO WORDS AND/OR A NUMBER'"); return
    maxw, num_ok = pl
    ans = q.get("correctAnswer")
    if not isinstance(ans, str) or not ans.strip():
        R.err(f"{w}: correctAnswer must be a non-empty string"); return
    if n_words(ans) > maxw: R.err(f"{w}: answer '{ans}' exceeds '{wl}'")
    if ans not in source_text:
        if ans.lower() in source_text.lower(): R.warn(f"{w}: answer '{ans}' differs only in capitalisation from the {source_label}")
        else: R.err(f"{w}: answer '{ans}' is not verbatim in the {source_label}")
    acc = q.get("acceptableAnswers")
    if not isinstance(acc, list) or not acc or not all(isinstance(a, str) for a in acc):
        R.err(f"{w}: acceptableAnswers must be a non-empty array of strings"); return
    low = [a.strip().lower() for a in acc]
    if ans.strip().lower() not in low: R.err(f"{w}: acceptableAnswers must include correctAnswer")
    if len(set(low)) != len(low): R.warn(f"{w}: acceptableAnswers has duplicates")
    for a in acc:
        # a number written in words is an equivalent of the digit form, so the word limit does not apply to it
        if n_words(a) > maxw and words_to_int(a) is None: R.err(f"{w}: acceptable answer '{a}' exceeds '{wl}'")
        if re.search(r"\d", a) and not num_ok: R.err(f"{w}: acceptable answer '{a}' has digits but the limit has no 'AND/OR A NUMBER'")
    alt = uk_us_variants(ans)
    if alt and alt.lower() not in low: R.err(f"{w}: acceptableAnswers is missing the UK/US spelling variant '{alt}'")
    a0 = ans.strip()
    if re.fullmatch(r"\d{1,4}", a0) and not (len(a0) == 4 and 1000 <= int(a0) <= 2100):
        if not num_ok: R.err(f"{w}: numeric answer '{a0}' needs a limit with 'AND/OR A NUMBER'")
        elif not any(words_to_int(x) == int(a0) for x in acc):
            R.err(f"{w}: acceptableAnswers is missing the number in words ('{int_to_words(int(a0))}')")
    else:
        n = words_to_int(a0)
        if n is not None and not any(re.fullmatch(r"\d+", x.strip()) and int(x) == n for x in acc):
            if num_ok: R.err(f"{w}: acceptableAnswers is missing the digit form '{n}'")
            else: R.warn(f"{w}: number written in words and the limit does not allow digits. Check the item")

def check_provenance(R, p):
    need(R, p, PROV, "provenance")
    if not isinstance(p, dict): return
    if p.get("attributionStatement") != ATTRIBUTION: R.err("provenance.attributionStatement must be the exact fixed sentence")
    lic = p.get("license", "")
    if lic not in ALLOWED_LICENSES:
        bad = re.search(r"\b(SA|NC|ND)\b|share ?alike|non-?commercial|all rights|fair use|unknown", lic or "", re.I) or not lic
        R.err(f"provenance.license '{lic}' is not commercial-safe. Allowed: {', '.join(ALLOWED_LICENSES)}"
              + (" (ShareAlike, NonCommercial, NoDerivatives and unknown are banned)" if bad else ""))
    if lic.startswith("CC BY"):
        if not str(p.get("sourceUrl", "")).startswith("http"): R.err("provenance.sourceUrl must be a URL for a CC BY source")
        if not str(p.get("author", "")).strip(): R.err("provenance.author is required for a CC BY source")
    elif not (str(p.get("sourceUrl", "")).startswith("http") or p.get("sourceUrl", "") in ("", "n/a")):
        R.err("provenance.sourceUrl must be a URL, or 'n/a' for original text")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(p.get("retrievalDate", ""))): R.err("provenance.retrievalDate must be YYYY-MM-DD")
    if not str(p.get("sourceName", "")).strip(): R.err("provenance.sourceName is empty")

def check_reading(R, r, folder, skip_files, mode, texts):
    need(R, r, ["title", "subtitle", "lead", "wordCount", "paragraphs", "questions"], "reading")
    paras = r.get("paragraphs", [])
    labels = [p.get("label") for p in paras]
    exp = [f"[{chr(65 + i)}]" for i in range(len(paras))]
    if labels != exp: R.err(f"reading.paragraphs: labels must run {exp[:3]}... in order, got {labels}")
    ptext = {p.get("label"): p.get("text", "") for p in paras}
    total = sum(n_words(t) for t in ptext.values())
    if r.get("wordCount") != total: R.err(f"reading.wordCount is {r.get('wordCount')}, paragraphs hold {total} words")
    qs = r.get("questions", [])
    if mode == "default" and len(qs) != 13: R.err(f"reading: {len(qs)} questions. A default passage carries 13")
    ids = [q.get("id") for q in qs]
    if len(set(ids)) != len(ids): R.err("reading: duplicate question ids")
    tf, mc = [], []
    heads = [q for q in qs if q.get("type") == "matching_headings"]
    if heads:
        if len({tuple(q.get("options", [])) for q in heads}) != 1: R.err("reading: all matching_headings questions must share one options list")
        elif len(heads[0].get("options", [])) <= len(heads): R.err("reading: matching_headings needs more headings than questions")
        ca = [q.get("correctAnswer") for q in heads]
        if len(set(ca)) != len(ca): R.err("reading: a heading is used as the answer more than once")
    ends = [q for q in qs if q.get("type") == "matching_endings"]
    if ends and len(ends[0].get("options", [])) <= len(ends): R.err("reading: matching_endings needs more endings than questions")
    for q in qs:
        i, t = q.get("id"), q.get("type")
        w = f"reading Q{i}"
        if not isinstance(i, int): R.err(f"{w}: id must be an integer")
        if t not in READING_TYPES:
            R.err(f"{w}: type '{t}' is not supported. Supported: {', '.join(READING_TYPES)}"); continue
        keys = ["id", "type", "questionText", "correctAnswer", "evidenceParagraph", "evidenceQuote"]
        extra = ["groupLabel"]
        if t in ("tfng", "ynng", "mcq", "multi_mcq", "matching_headings", "matching_info", "matching_features", "matching_endings"): keys.append("options")
        if t == "multi_mcq": keys.append("selectCount"); extra.append("extraEvidence")
        if t in R_COMPLETION: keys += ["word_limit", "acceptableAnswers"]
        if t == "diagram_label": keys.append("imageFile")
        need(R, q, keys, w, allow_extra=extra)
        texts.append(("questions", f"{w} questionText", q.get("questionText", "")))
        ep, eq = q.get("evidenceParagraph"), q.get("evidenceQuote", "")
        if ep not in ptext: R.err(f"{w}: evidenceParagraph '{ep}' is not a paragraph label")
        elif not isinstance(eq, str) or not eq.strip(): R.err(f"{w}: evidenceQuote is empty")
        elif eq not in ptext[ep]:
            nm = lambda s: re.sub(r"\s+", " ", s)
            R.err(f"{w}: evidenceQuote " + ("matches only after whitespace changes. Copy it exactly" if nm(eq) in nm(ptext[ep]) else f"is not verbatim in paragraph {ep}"))
        else:
            n = n_words(eq)
            if n < 4: R.warn(f"{w}: evidenceQuote is only {n} words")
            if n > 70: R.warn(f"{w}: evidenceQuote is {n} words. Use the shortest sentence that proves it")
        ans, opts = q.get("correctAnswer"), q.get("options", [])
        if t in ("tfng", "ynng"):
            eo = ["TRUE", "FALSE", "NOT GIVEN"] if t == "tfng" else ["YES", "NO", "NOT GIVEN"]
            if opts != eo: R.err(f"{w}: {t} options must be exactly {eo}")
            if ans not in eo: R.err(f"{w}: {t} correctAnswer '{ans}' invalid")
            tf.append((t, ans))
        elif t in ("mcq", "matching_features", "matching_endings", "matching_headings", "multi_mcq"):
            pat = r"^(?:[A-H]|[ivx]{1,4}) - \S" if t == "matching_headings" else r"^[A-H] - \S"
            if not (isinstance(opts, list) and opts and all(isinstance(o, str) and re.match(pat, o) for o in opts)):
                R.err(f"{w}: options must look like 'A - text'" + (" or 'i - text'" if t == "matching_headings" else ""))
            for o in opts: texts.append(("questions", f"{w} option", o))
            if t == "mcq" and len(opts) != 4: R.warn(f"{w}: mcq usually has 4 options")
            if t == "multi_mcq":
                sc = q.get("selectCount")
                if sc not in (2, 3): R.err(f"{w}: selectCount must be 2 or 3")
                if not (isinstance(ans, list) and len(ans) == sc and len(set(ans)) == len(ans) and all(a in opts for a in ans)):
                    R.err(f"{w}: correctAnswer must be an array of {sc} different full option strings")
                ee = q.get("extraEvidence", [])
                if sc and len(ee) != sc - 1: R.err(f"{w}: extraEvidence needs {sc - 1} item(s)")
                for e in ee:
                    p2, q2 = e.get("evidenceParagraph"), e.get("evidenceQuote", "")
                    if p2 not in ptext or q2 not in ptext.get(p2, ""): R.err(f"{w}: extraEvidence quote is not verbatim in {p2}")
            else:
                if ans not in opts: R.err(f"{w}: correctAnswer must equal one full option string")
                elif t == "mcq": mc.append(ans[0])
            if t == "matching_headings":
                m = re.match(r"^Paragraph (\[[A-Z]\])$", q.get("questionText", ""))
                if not m or m.group(1) not in ptext: R.err(f"{w}: questionText must be 'Paragraph [X]' with a real label")
                elif m.group(1) != ep: R.err(f"{w}: evidenceParagraph must be the paragraph being headed")
        elif t == "matching_info":
            if opts != exp: R.err(f"{w}: matching_info options must be the paragraph labels {exp}")
            if ans != ep: R.err(f"{w}: correctAnswer must equal evidenceParagraph")
        if t in R_COMPLETION:
            if t not in BLANKLESS and not re.search(rf"\[{i}\]\s*_+", q.get("questionText", "")):
                R.err(f"{w}: questionText needs the blank written as '[{i}] _______'")
            check_completion(R, q, w, "evidence quote", eq if isinstance(eq, str) else "")
            if t == "diagram_label" and not skip_files and not os.path.isfile(os.path.join(folder, str(q.get("imageFile", "")))):
                R.err(f"{w}: imageFile not found")
        if q.get("groupLabel"): texts.append(("prompts", f"{w} groupLabel", q["groupLabel"]))
    for kind, labels3 in (("tfng", ["TRUE", "FALSE", "NOT GIVEN"]), ("ynng", ["YES", "NO", "NOT GIVEN"])):
        a = [x for k, x in tf if k == kind]
        if len(a) >= 3:
            for lb in labels3:
                if lb not in a: R.warn(f"reading: no {kind} answer is {lb}. Use all three labels")
    if len(mc) >= 3 and len(set(mc)) == 1: R.warn("reading: every mcq answer is the same letter")
    texts.append(("prompts", "reading.lead", r.get("lead", "")))
    check_reading_quality(R, r, mode)

def check_writing(R, w, pkg_id, folder, skip_files, mode, texts):
    need(R, w, ["module", "task1Prompt", "task1DataSummary", "task1ImageInstructions", "task2Prompt", "followUp",
                "targetWords", "descriptors", "suggestedCollocations"], "writing")
    t1 = (w.get("task1Prompt") or "").strip()
    ds = w.get("task1DataSummary")
    if mode == "default" and not t1: R.err("writing.task1Prompt is empty. Every default package carries Task 1")
    if t1 and not ds: R.err("writing: a Task 1 prompt must come with task1DataSummary. Never a prompt without data")
    if ds and not t1: R.err("writing: task1DataSummary is present but task1Prompt is empty")
    if ds:
        need(R, ds, ["title", "chartType", "headers", "rows"], "writing.task1DataSummary")
        ct, hd, rows = ds.get("chartType"), ds.get("headers", []), ds.get("rows", [])
        if ct not in CHART_TYPES: R.err(f"writing.task1DataSummary.chartType must be one of {CHART_TYPES}")
        if not str(ds.get("title", "")).strip(): R.err("writing.task1DataSummary.title is empty")
        if not (isinstance(hd, list) and hd and all(isinstance(x, str) and x.strip() for x in hd)): R.err("task1DataSummary.headers must be a non-empty list of strings")
        if not (isinstance(rows, list) and rows): R.err("task1DataSummary.rows is empty")
        else:
            if any(not isinstance(r_, list) or len(r_) != len(hd) for r_ in rows): R.err("task1DataSummary: every row must have one cell per header")
            if len({json.dumps(r_) for r_ in rows}) != len(rows): R.warn("task1DataSummary has duplicate rows")
            minrows = 4 if ct in ("process", "map") else 3
            if len(rows) < minrows: R.err(f"task1DataSummary: {ct} needs at least {minrows} rows")
            if ct in ("bar", "line", "mixed"):
                bad = [c for r_ in rows if isinstance(r_, list) for c in r_[1:]
                       if isinstance(c, bool) or not isinstance(c, (int, float)) or (isinstance(c, float) and math.isnan(c))]
                if bad: R.err(f"task1DataSummary: {ct} needs numbers in every column after the first, got {bad[0]!r}")
                nums = [c for r_ in rows if isinstance(r_, list) for c in r_[1:] if isinstance(c, (int, float))]
                if nums and len(set(nums)) == 1: R.err("task1DataSummary: all values are identical, so there is nothing to describe")
            if ct == "process" and hd[:2] != ["Step", "Description"]: R.err("process headers must start ['Step','Description']")
            if ct == "map" and hd[:3] != ["Feature", "Before", "After"]: R.err("map headers must be ['Feature','Before','After']")
        if ct in ("process", "map", "mixed") and not str(w.get("task1ImageInstructions", "")).strip():
            R.err(f"writing.task1ImageInstructions is required for {ct}")
        if not skip_files and not os.path.isfile(os.path.join(folder, f"{pkg_id}-task1.png")):
            (R.err if ct == "map" else R.warn)(f"writing: {pkg_id}-task1.png not found" + ("" if ct == "map" else ". Run make_chart.py"))
    mod = str(w.get("module", ""))
    if not mod.startswith("Academic Module"): R.warn("writing.module should start 'Academic Module'")
    if t1 and "Task 1" not in mod: R.warn("writing.module should name Task 1 when a Task 1 prompt is present")
    if not str(w.get("task2Prompt", "")).strip(): R.err("writing.task2Prompt is empty")
    if w.get("targetWords") != 250: R.warn("writing.targetWords is not 250 (Task 2 minimum)")
    d = w.get("descriptors", [])
    if [x.get("title") for x in d] != DESC_TITLES: R.err(f"writing.descriptors titles must be exactly {DESC_TITLES}")
    for x in d:
        need(R, x, ["title", "note"], "writing.descriptors[]")
        if not str(x.get("note", "")).strip(): R.err(f"writing.descriptors '{x.get('title')}' note is empty")
        texts.append(("prompts", f"writing.descriptors {x.get('title')}", x.get("note", "")))
    if len(w.get("suggestedCollocations", [])) < 5: R.warn("writing.suggestedCollocations: give at least 5")
    for k in ("task1Prompt", "task2Prompt", "task1ImageInstructions"): texts.append(("prompts", f"writing.{k}", w.get(k, "") or ""))
    if ds: texts.append(("prompts", "writing.task1DataSummary.title", ds.get("title", "")))
    check_writing_quality(R, w, mode)

_STOP = {"describe", "the", "and", "that", "you", "who", "what", "have", "with", "where", "when", "how", "your", "was", "were", "for", "about", "which"}
def _tw(s): return set(re.findall(r"[a-z]{3,}", s.lower())) - _STOP

def check_speaking(R, s, pid, library, texts):
    need(R, s, ["partTitle", "part1Topics", "part2CueCard", "part3Questions", "benchmark", "sampleTranscript", "detectedCollocations"], "speaking")
    p1, cc, p3 = s.get("part1Topics", []), s.get("part2CueCard", {}), s.get("part3Questions", [])
    if len(p1) < 4: R.warn("speaking.part1Topics: fewer than 4 questions")
    need(R, cc, ["topic", "bullets", "roundingOff"], "speaking.part2CueCard")
    if not str(cc.get("topic", "")).startswith("Describe"): R.warn("cue card topic should start 'Describe'")
    if len(cc.get("bullets", [])) != 3: R.err("speaking cue card needs exactly 3 bullets")
    if len(cc.get("roundingOff", [])) > 2: R.warn("roundingOff: 2 questions at most")
    if len(p3) < 3: R.warn("speaking.part3Questions: fewer than 3")
    if not str(s.get("benchmark", "")).startswith("Band 8"): R.warn("speaking.benchmark should start 'Band 8'")
    tr = s.get("sampleTranscript", "")
    if not 140 <= n_words(tr) <= 330: R.warn(f"speaking.sampleTranscript is {n_words(tr)} words. A long turn runs about 150 to 300")
    for c in s.get("detectedCollocations", []):
        need(R, c, ["text", "tier"], "speaking.detectedCollocations[]")
        if c.get("text", "").lower() not in tr.lower(): R.err(f"speaking collocation '{c.get('text')}' is not in sampleTranscript")
        if c.get("tier") not in ("B2", "C1", "C2"): R.warn(f"collocation tier '{c.get('tier')}'. Use B2, C1 or C2")
    texts.append(("listening", "speaking.sampleTranscript", tr))
    for q in p1: texts.append(("prompts", "speaking.part1", q))
    for q in p3: texts.append(("prompts", "speaking.part3", q))
    texts.append(("prompts", "speaking.cueCard", cc.get("topic", "")))
    for b in cc.get("bullets", []): texts.append(("prompts", "speaking.cueCard bullet", b))
    if library:
        nm = lambda x: re.sub(r"[^a-z0-9 ]", "", x.lower()).strip()
        mine = _tw(cc.get("topic", ""))
        for f in sorted(glob.glob(os.path.join(library, "test-pkg-*.json"))):
            try: o = json.load(open(f, encoding="utf-8"))
            except Exception: continue
            if o.get("id") == pid: continue
            os_ = o.get("speaking", {}) or {}
            ocue = (os_.get("part2CueCard") or {}).get("topic", "")
            jac = len(mine & _tw(ocue)) / max(1, len(mine | _tw(ocue)))
            if nm(cc.get("topic", "")) == nm(ocue) or jac >= 0.6: R.err(f"speaking: cue card repeats {o.get('id')} ('{ocue[:50]}')")
            if s.get("partTitle") and nm(s["partTitle"]) == nm(os_.get("partTitle", "")): R.err(f"speaking: partTitle repeats {o.get('id')}")
            same1 = {nm(x) for x in p1} & {nm(x) for x in os_.get("part1Topics", [])}
            if len(same1) >= 2: R.err(f"speaking: {len(same1)} Part 1 questions repeat {o.get('id')}")
            if {nm(x) for x in p3} & {nm(x) for x in os_.get("part3Questions", [])}: R.err(f"speaking: a Part 3 question repeats {o.get('id')}")

def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,bit_rate:stream=channels", "-of", "json", path], capture_output=True, text=True)
    try:
        j = json.loads(r.stdout)
        return float(j["format"]["duration"]), int(j["format"].get("bit_rate", 0)), int(j["streams"][0]["channels"])
    except Exception: return None

def check_listening(R, l, pid, folder, skip_files, timings, texts):
    need(R, l, ["sectionTitle", "trackLabel", "description", "audioFile", "totalDurationSec", "initialSec", "audioScript",
                "voiceAssignments", "provenance", "participants", "questions"], "listening")
    m = re.match(r"^Section ([1-4]): \S", l.get("sectionTitle", ""))
    if not m: R.err("listening.sectionTitle must start 'Section N: ' with N from 1 to 4")
    sec = int(m.group(1)) if m else None
    if not re.match(r"^SEC-AUD-REC-\d{3}$", l.get("trackLabel", "")): R.warn("listening.trackLabel does not follow SEC-AUD-REC-###")
    if l.get("initialSec") != 0: R.warn("listening.initialSec is not 0")
    af = l.get("audioFile", "")
    if af not in (f"{pid}-listening.mp3", f"{pid}-listening.m4a"): R.err(f"listening.audioFile should be {pid}-listening.mp3 or .m4a, got '{af}'")
    script = l.get("audioScript", "")
    lines = [x for x in script.split("\n") if x.strip()]
    labels = []
    for x in lines:
        mm = re.match(r"^(SPEAKER [A-Z]): \S", x)
        if not mm: R.err(f"listening.audioScript: line must start 'SPEAKER X: ' -> {x[:50]}")
        else: labels.append(mm.group(1))
    texts.append(("listening", "listening.audioScript", script))
    texts.append(("prompts", "listening.description", l.get("description", "")))
    wc = n_words(script)
    if wc < 550: R.warn(f"listening: script is {wc} words. A full section runs about 600 to 900")
    va = l.get("voiceAssignments", [])
    if not va: R.err("listening.voiceAssignments is required: one entry per speaker")
    seen = set()
    for v in va:
        need(R, v, ["speaker", "name", "gender", "accent", "ttsEngine", "ttsVoice"], "listening.voiceAssignments[]")
        seen.add(v.get("speaker")); eng = v.get("ttsEngine", "")
        if BANNED_TTS.search(eng) or eng not in ALLOWED_TTS: R.err(f"listening voice '{v.get('speaker')}': ttsEngine '{eng}' is not allowed (Kokoro-82M or VoiceStudio only)")
    for lb in set(labels):
        if lb not in seen: R.err(f"listening: {lb} speaks but has no voiceAssignments entry")
    accents = {v.get("accent", "").strip().lower() for v in va if v.get("accent")}
    if len(set(labels)) >= 2 and len(accents) < 2: R.err("listening: two or more speakers need at least two distinct accents (multi-accent audio)")
    pv = l.get("provenance", {})
    need(R, pv, ["scriptAuthor", "ttsEngine", "ttsModel", "license", "generationDate"], "listening.provenance")
    eng, mdl, lic = pv.get("ttsEngine", ""), pv.get("ttsModel", ""), pv.get("license", "")
    if BANNED_TTS.search(f"{eng} {mdl}") or eng not in ALLOWED_TTS:
        R.err(f"listening.provenance.ttsEngine '{eng}' is not allowed. Use Kokoro-82M, or VoiceStudio with CosyVoice 3, KittenTTS or VoxCPM2")
    elif lic not in ALLOWED_TTS[eng]: R.err(f"listening.provenance.license '{lic}' must be one of {sorted(ALLOWED_TTS[eng])} for {eng}")
    if eng == "VoiceStudio" and mdl not in VS_MODELS: R.err(f"listening.provenance.ttsModel '{mdl}' must be one of {sorted(VS_MODELS)}")
    if eng == "Kokoro-82M" and mdl != "Kokoro-82M": R.err("listening.provenance.ttsModel must be 'Kokoro-82M'")
    if pv.get("scriptAuthor") != "ielts-content-generator": R.warn("listening.provenance.scriptAuthor is not 'ielts-content-generator'")
    for p in l.get("participants", []): need(R, p, ["name", "role"], "listening.participants[]")
    if len(l.get("participants", [])) != len(set(labels)): R.warn(f"listening: {len(set(labels))} speaker(s), {len(l.get('participants', []))} participant(s)")
    qs = l.get("questions", [])
    if len(qs) != 10: R.err(f"listening: {len(qs)} questions. A section carries 10")
    ids, last = [], -1
    for q in qs:
        i, t = q.get("id"), q.get("type"); w = f"listening Q{i}"; ids.append(i)
        if t not in LISTEN_TYPES: R.err(f"{w}: type '{t}' is not supported. Supported: {', '.join(LISTEN_TYPES)}"); continue
        k = ["id", "type", "questionText", "correctAnswer", "startSec", "transcriptQuote", "trapType", "trapExplanation"]
        if t in ("mcq", "multi_mcq", "matching", "map_label"): k.append("options")
        if t == "multi_mcq": k.append("selectCount")
        if t == "map_label": k.append("imageFile")
        if t in L_COMPLETION: k += ["word_limit", "acceptableAnswers"]
        need(R, q, k, w)
        texts.append(("questions", f"{w} questionText", q.get("questionText", "")))
        tq = q.get("transcriptQuote", "")
        holder = [x for x in lines if isinstance(tq, str) and tq and tq in x]
        if not holder: R.err(f"{w}: transcriptQuote is not verbatim inside one SPEAKER line")
        if q.get("trapType") not in TRAPS: R.err(f"{w}: trapType must be one of {TRAPS}")
        if len(str(q.get("trapExplanation", "")).strip()) < 15: R.err(f"{w}: trapExplanation is missing or too short")
        texts.append(("prompts", f"{w} trapExplanation", str(q.get("trapExplanation", ""))))
        ss = q.get("startSec")
        if not isinstance(ss, int) or isinstance(ss, bool) or ss < 0: R.err(f"{w}: startSec must be a whole number of seconds")
        else:
            if ss < last: R.warn(f"{w}: startSec goes backwards. Questions follow audio order")
            last = max(last, ss)
            if l.get("totalDurationSec") and ss > l["totalDurationSec"]: R.err(f"{w}: startSec is beyond the audio length")
            if timings and holder:
                off = holder[0].index(tq); ln = lines.index(holder[0])
                seg = next((s_ for s_ in timings.get("segments", []) if s_["line"] == ln and s_["char0"] <= off < s_["char1"]), None)
                if seg and abs(int(seg["start"]) - ss) > 1: R.err(f"{w}: startSec {ss} does not match the rendered audio ({int(seg['start'])}). Re-run make_audio.py --update-package")
        if t in ("mcq", "multi_mcq", "matching", "map_label"):
            opts = q.get("options", []); keys_ = [o.get("key") for o in opts]
            for o in opts:
                need(R, o, ["key", "label"], f"{w} option"); texts.append(("questions", f"{w} option", o.get("label", "")))
            if len(set(keys_)) != len(keys_): R.err(f"{w}: duplicate option keys")
            ca = q.get("correctAnswer")
            one = lambda x: isinstance(x, str) and len(x) == 1 and x.isalpha() and x.isupper()
            if t == "multi_mcq":
                sc = q.get("selectCount")
                if sc not in (2, 3): R.err(f"{w}: selectCount must be 2 or 3")
                if not (isinstance(ca, list) and len(ca) == sc and all(one(x) and x in keys_ for x in ca) and len(set(ca)) == len(ca)):
                    R.err(f"{w}: correctAnswer must be an array of {sc} different option letters")
            elif not one(ca): R.err(f"{w}: correctAnswer must be a single capital letter, got '{ca}'")
            elif ca not in keys_: R.err(f"{w}: correctAnswer '{ca}' is not an option key")
            if t == "map_label" and not skip_files and not os.path.isfile(os.path.join(folder, str(q.get("imageFile", "")))): R.err(f"{w}: imageFile not found")
        else:
            check_completion(R, q, w, "transcript quote", tq if isinstance(tq, str) else "")
            if t not in BLANKLESS and not re.search(rf"\[{i}\]\s*_+", q.get("questionText", "")): R.err(f"{w}: questionText needs the blank written as '[{i}] _______'")
    if sec and ids and not all(isinstance(i, int) and (sec - 1) * 10 + 1 <= i <= sec * 10 for i in ids):
        R.err(f"listening: ids must run {(sec - 1) * 10 + 1} to {sec * 10} for section {sec}")
    if len(set(ids)) != len(ids): R.err("listening: duplicate question ids")
    if skip_files: return
    path = os.path.join(folder, af)
    if not os.path.isfile(path): R.err(f"listening: audio file not found: {path}"); return
    pr = probe(path)
    if not pr: R.err("listening: ffprobe could not read the audio file"); return
    dur, br, ch = pr
    if abs(dur - l.get("totalDurationSec", -99)) > 2: R.err(f"listening.totalDurationSec is {l.get('totalDurationSec')}, audio is {dur:.1f}s")
    if ch != 1: R.warn(f"listening audio has {ch} channels. Mono is recommended")
    if br and not 60_000 <= br <= 100_000: R.warn(f"listening audio bitrate {br // 1000} kbps. Recommended 64 to 96")
    if os.path.getsize(path) / 1e6 > 6: R.warn("listening audio is over 6 MB. Target 3 to 5")
    wpm = wc / (dur / 60)
    if not 110 <= wpm <= 190: R.warn(f"listening: {wpm:.0f} words per minute. Normal pace is about 120 to 170")

def lint_package(path, mode="default", folder=None, skip_files=False, library=None, timings_path=None):
    R = Report()
    pkg = json.load(open(path, encoding="utf-8"))
    folder = folder or os.path.dirname(os.path.abspath(path))
    timings = json.load(open(timings_path, encoding="utf-8")) if timings_path else None
    need(R, pkg, TOP, "package", allow_extra=APP_STAMPED)
    for k in ("createdBy", "createdAt"):
        if k in pkg: R.warn(f"package: '{k}' is stamped by the app. The AI should not write it")
    pid = pkg.get("id", "")
    if not re.match(r"^test-pkg-\d{2,}$", str(pid)): R.err(f"id '{pid}' should look like test-pkg-04")
    if os.path.basename(path) != f"{pid}.json": R.warn(f"file name should be {pid}.json")
    if not isinstance(pkg.get("testNumber"), int) or isinstance(pkg.get("testNumber"), bool): R.err("testNumber must be an integer")
    if pkg.get("track") != "academic": R.err("track must be 'academic'. This product is IELTS Academic only")
    if not str(pkg.get("targetBandTier", "")).startswith("Band"): R.err("targetBandTier should look like 'Band 6.5 – 8.0'")
    texts = [("prompts", "title", pkg.get("title", ""))]
    check_provenance(R, pkg.get("provenance", {}))
    check_reading(R, pkg.get("reading", {}), folder, skip_files, mode, texts)
    if "listening" not in pkg: R.err("package: missing 'listening'. Use null when the package has no Listening")
    elif pkg["listening"] is not None: check_listening(R, pkg["listening"], pid, folder, skip_files, timings, texts)
    check_writing(R, pkg.get("writing", {}), pid, folder, skip_files, mode, texts)
    check_speaking(R, pkg.get("speaking", {}), pid, library, texts)
    check_speaking_quality(R, pkg.get("speaking", {}), mode)
    for q in pkg.get("reading", {}).get("questions", []):
        a = q.get("correctAnswer")
        if isinstance(a, str) and len(a) > 3 and q.get("type") in R_COMPLETION and a.lower() in str(pkg.get("title", "")).lower():
            R.warn(f"title gives away the answer to reading Q{q.get('id')}")
    for prof in ("questions", "listening", "prompts"):
        for lbl, t in [(l_, t_) for p_, l_, t_ in texts if p_ == prof and t_]:
            e, w, msgs = scan([t], prof, label=f"[{lbl}] ")
            for m_ in msgs: (R.E if m_.startswith("ERROR") else R.W).append(m_.split(" ", 1)[1].strip())
    return R

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("slop"); s.add_argument("file")
    s.add_argument("--profile", choices=["questions", "listening", "prompts", "model_answer"], required=True)
    s.add_argument("--only")
    p = sub.add_parser("package", help="validate a TestPackage JSON"); p.add_argument("file")
    p.add_argument("--mode", choices=["default", "community"], default="default")
    p.add_argument("--dir"); p.add_argument("--skip-files", action="store_true")
    p.add_argument("--library"); p.add_argument("--timings")
    a = ap.parse_args()
    if a.cmd == "slop": sys.exit(lint_slop(a.file, a.profile, a.only))
    R = lint_package(a.file, a.mode, a.dir, a.skip_files, a.library, a.timings)
    for m in R.W: print("WARN ", m)
    for m in R.E: print("ERROR", m)
    print(f"package: {len(R.E)} error(s), {len(R.W)} warning(s) [{a.mode}]")
    sys.exit(1 if R.E else 0)

if __name__ == "__main__":
    main()
