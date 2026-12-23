"""Difficulty and realism checks for a TestPackage. Imported by lint.py.

default mode: these are ERRORS (a default test must feel like a real paper).
community mode: the same findings are WARNINGS (a user's own test may be rougher).

Thresholds are working heuristics set by the admin, not statistics taken from official papers.
They exist to stop the thin, flat, copy-the-passage tests. Tune them in THRESH after reviewing real output.
"""
import re

THRESH = dict(
    words_err=(650, 1100), words_warn=(780, 960),
    paras_err=(5, 9), paras_warn_min=6, para_words_err_min=45, para_words_warn=(70, 200),
    sent_len_err=16.0, sent_len_warn=19.0,
    longword_err=0.15, longword_warn=0.18,             # share of words with 8+ letters
    hedge_err=3, hedge_warn=7, contrast_err=2, contrast_warn=4,
    overlap_judge=(0.45, 0.60),                        # tfng, ynng, matching_info: warn, error
    overlap_short=(0.55, 0.70), overlap_fill=(0.75, 0.90),
    evidence_paras_err=4, evidence_paras_warn=5,
    t2_words_err=(20, 100), t2_words_warn=(30, 75),
)

STOP = set("a an the and or but of to in on at by for with from as is are was were be been being it its this that these those their there "
           "have has had do does did not no can could may might will would should which who whom whose what when where why how than then so "
           "into over under about between after before during while also more most less any some all each other such only very one two three".split())
HEDGES = set("may might could perhaps possibly probably likely unlikely suggest suggests suggested appear appears appeared seem seems seemed "
             "tend tends tended largely mostly usually often typically arguably somewhat apparently relatively roughly partly generally "
             "potentially presumably suspect".split())
CONTRAST = ["however", "although", "though", "whereas", "while ", "yet ", "despite", "in contrast", "on the other hand", "nevertheless",
            "but ", "unlike", "rather than", "instead of", "even so", "critics", "supporters"]
T2_FRAMES = ["to what extent", "agree or disagree", "discuss both views", "give your own opinion", "advantages", "disadvantages",
             "outweigh", "what problems", "what measures", "what solutions", "what are the causes", "why is this", "do you think",
             "is this a positive", "positive or negative", "what can be done", "who should", "what are the reasons"]

def stems(s):
    return {w[:5] for w in re.findall(r"[a-z]+", s.lower()) if len(w) >= 3 and w not in STOP}

def overlap(a, b):
    sa = stems(a)
    return (len(sa & stems(b)) / len(sa)) if sa else 0.0

def _sent_len(text):
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
    return (sum(len(s.split()) for s in sents) / len(sents)) if sents else 0.0

def _gate(R, mode):
    return R.err if mode == "default" else R.warn

def check_reading_quality(R, r, mode):
    T, E = THRESH, _gate(R, mode)
    paras = r.get("paragraphs", [])
    texts = [p.get("text", "") for p in paras]
    allt = " ".join(texts)
    words = allt.split()
    n = len(words)
    if n:
        if not T["words_err"][0] <= n <= T["words_err"][1]:
            E(f"reading: {n} words. A real Academic passage runs 700 to 1,000. Below {T['words_err'][0]} is too thin")
        elif not T["words_warn"][0] <= n <= T["words_warn"][1]:
            R.warn(f"reading: {n} words. Aim for {T['words_warn'][0]} to {T['words_warn'][1]}")
    k = len(paras)
    if not T["paras_err"][0] <= k <= T["paras_err"][1]: E(f"reading: {k} paragraphs. Use 6 to 8")
    elif k < T["paras_warn_min"]: R.warn(f"reading: {k} paragraphs. Use 6 to 8")
    for p in paras:
        w = len(p.get("text", "").split())
        if w < T["para_words_err_min"]: E(f"reading {p.get('label')}: {w} words. A paragraph carries at least {T['para_words_err_min']}")
        elif not T["para_words_warn"][0] <= w <= T["para_words_warn"][1]: R.warn(f"reading {p.get('label')}: {w} words. Aim for 70 to 200")
    if n >= 200:
        sl = _sent_len(allt)
        if sl < T["sent_len_err"]: E(f"reading: average sentence is {sl:.1f} words. Academic prose runs about 20 to 26. Join and subordinate")
        elif sl < T["sent_len_warn"]: R.warn(f"reading: average sentence is {sl:.1f} words. Aim for 20 to 26")
        lw = sum(1 for w in re.findall(r"[A-Za-z]+", allt) if len(w) >= 8) / max(1, len(re.findall(r"[A-Za-z]+", allt)))
        if lw < T["longword_err"]: E(f"reading: only {lw:.0%} of words have 8+ letters. The vocabulary is too plain for Academic")
        elif lw < T["longword_warn"]: R.warn(f"reading: {lw:.0%} of words have 8+ letters. Add more precise, less common words")
        low = allt.lower()
        hed = sum(1 for w in re.findall(r"[a-z]+", low) if w in HEDGES)
        con = sum(low.count(c) for c in CONTRAST)
        if hed < T["hedge_err"]: E(f"reading: {hed} hedging words (may, suggest, largely...). Real passages qualify their claims")
        elif hed < T["hedge_warn"]: R.warn(f"reading: {hed} hedging words. Aim for 7 or more")
        if con < T["contrast_err"]: E(f"reading: {con} contrast or concession markers. The passage has no competing views")
        elif con < T["contrast_warn"]: R.warn(f"reading: {con} contrast markers. Aim for 4 or more")
    # --- question engineering ---
    ptext = {p.get("label"): p.get("text", "") for p in paras}
    order = {p.get("label"): i for i, p in enumerate(paras)}
    qs = r.get("questions", [])
    used = {q.get("evidenceParagraph") for q in qs if q.get("evidenceParagraph") in ptext}
    for q in qs:
        i, t = q.get("id"), q.get("type")
        eq, stem = q.get("evidenceQuote", ""), re.sub(r"\[\d+\]\s*_+", " ", q.get("questionText", ""))
        if not isinstance(eq, str) or not eq or t in ("matching_headings",): continue
        if t in ("tfng", "ynng", "matching_info"): lo, hi, kind = *T["overlap_judge"], "statement"
        elif t == "short_answer": lo, hi, kind = *T["overlap_short"], "question"
        elif t in ("sentence", "summary", "note", "table", "flow_chart"): lo, hi, kind = *T["overlap_fill"], "stem"
        elif t == "mcq":
            lo, hi, kind = 0.60, 0.80, "correct option"
            ans = q.get("correctAnswer", "")
            stem = ans[4:] if isinstance(ans, str) else ""
        else: continue
        ov = overlap(stem, eq)
        if ov >= hi: E(f"reading Q{i}: {ov:.0%} of the {kind}'s key words are copied from the passage. Paraphrase it")
        elif ov >= lo: R.warn(f"reading Q{i}: {ov:.0%} of the {kind}'s key words repeat the passage. Paraphrase more")
    if len(used) < T["evidence_paras_err"]: E(f"reading: questions draw on only {len(used)} paragraph(s). Spread them across at least {T['evidence_paras_warn']}")
    elif len(used) < T["evidence_paras_warn"]: R.warn(f"reading: questions draw on {len(used)} paragraphs. Aim for 5 or more")
    # text order inside each run of one question type
    ORD = {"tfng", "ynng", "mcq", "sentence", "summary", "note", "table", "flow_chart", "short_answer"}
    run, prev = [], None
    for q in qs + [{"type": None}]:
        if q.get("type") != prev and run:
            idx = [order.get(x.get("evidenceParagraph"), -1) for x in run]
            if prev in ORD and any(b < a for a, b in zip(idx, idx[1:])):
                E(f"reading: Q{run[0].get('id')} to Q{run[-1].get('id')} ({prev}) are not in text order")
            run = []
        run.append(q); prev = q.get("type")
    # true/false balance
    for kind in ("tfng", "ynng"):
        a = [q.get("correctAnswer") for q in qs if q.get("type") == kind]
        if len(a) >= 3 and any(a[i] == a[i + 1] == a[i + 2] for i in range(len(a) - 2)):
            R.warn(f"reading: three {kind} answers in a row are the same")
        if len(a) >= 4 and a.count("NOT GIVEN") == 0: E(f"reading: {kind} set has no NOT GIVEN")
    # mcq balance
    mcqs = [q for q in qs if q.get("type") == "mcq" and isinstance(q.get("options"), list)]
    longest = 0
    for q in mcqs:
        lens = [len(o.split()) for o in q["options"]]
        if lens and max(lens) > 2.2 * max(1, min(lens)): R.warn(f"reading Q{q.get('id')}: option lengths differ too much. Balance them")
        if q.get("correctAnswer") in q["options"] and len(q["correctAnswer"].split()) == max(lens): longest += 1
    if len(mcqs) >= 3 and longest == len(mcqs): R.warn("reading: the correct mcq option is the longest every time")
    heads = [q for q in qs if q.get("type") == "matching_headings"]
    if heads and len(heads[0].get("options", [])) < len(heads) + 2: R.warn("reading: matching_headings is better with at least 2 more headings than questions")
    types = {q.get("type") for q in qs}
    if len(types) < 3: E(f"reading: {len(types)} question type(s). Use at least 3")

def _col(rows, j): return [r_[j] for r_ in rows]

def check_writing_quality(R, w, mode):
    T, E = THRESH, _gate(R, mode)
    ds, t1 = w.get("task1DataSummary"), (w.get("task1Prompt") or "")
    if ds and isinstance(ds.get("rows"), list) and ds.get("rows"):
        ct, rows, hd = ds.get("chartType"), ds["rows"], ds.get("headers", [])
        ns = len(hd) - 1
        if ct == "line":
            if len(rows) < 5: E(f"task1 line chart: {len(rows)} time points. Use at least 6")
            elif len(rows) < 6: R.warn("task1 line chart: use 6 or more time points")
            if ns < 2: E("task1 line chart: use at least 3 series")
            elif ns < 3: R.warn("task1 line chart: 3 or 4 series give more to compare")
        elif ct == "bar":
            if len(rows) < 4: E(f"task1 bar chart: {len(rows)} categories. Use at least 5")
            elif len(rows) < 5: R.warn("task1 bar chart: 5 or more categories")
            if ns < 2: E("task1 bar chart: use at least 2 series")
        elif ct == "table":
            if len(rows) < 4: E(f"task1 table: {len(rows)} rows. Use at least 5")
            if len(hd) < 4: E("task1 table: use at least 3 data columns")
        elif ct == "process":
            if len(rows) < 6: E(f"task1 process: {len(rows)} steps. Use 6 to 9")
        elif ct == "map":
            if len(rows) < 6: E(f"task1 map: {len(rows)} features. Use 6 or more")
            ch = sum(1 for r_ in rows if len(r_) >= 3 and str(r_[1]).strip().lower() != str(r_[2]).strip().lower())
            if ch < 3: E("task1 map: fewer than 3 features change between Before and After")
        if ct in ("bar", "line", "mixed") and ns >= 2 and all(isinstance(c, (int, float)) and not isinstance(c, bool) for r_ in rows for c in r_[1:]):
            leaders = {max(range(1, len(r_)), key=lambda j: r_[j]) for r_ in rows}
            turns = 0
            for j in range(1, len(hd)):
                d = [b[j] - a[j] for a, b in zip(rows, rows[1:])]
                s = [x > 0 for x in d if x != 0]
                turns += sum(1 for a, b in zip(s, s[1:]) if a != b)
            feats = (len(leaders) - 1) + turns
            if feats == 0: E("task1 data has no features worth reporting: the leader never changes and no series peaks or dips")
            elif feats < 2: R.warn("task1 data tells only one simple story. Add a crossover, a peak or a surprise")
            first = [r_[0] for r_ in rows]
            if all(re.fullmatch(r"\d{4}", str(x)) for x in first):
                for y in (first[0], first[-1]):
                    if y not in t1: R.warn(f"task1Prompt does not mention {y}, the first or last year in the data")
        tw = stems(str(ds.get("title", "")))
        if tw and len(tw & stems(t1)) / len(tw) < 0.4: R.warn("task1Prompt shares little with the data title. Make the topic match")
    t2 = (w.get("task2Prompt") or "")
    n = len(t2.split())
    if t2:
        if not T["t2_words_err"][0] <= n <= T["t2_words_err"][1]: E(f"task2Prompt is {n} words. Real prompts run about 35 to 70")
        elif not T["t2_words_warn"][0] <= n <= T["t2_words_warn"][1]: R.warn(f"task2Prompt is {n} words. Aim for 35 to 70")
        full = (t2 + " " + (w.get("followUp") or "")).lower()
        if not any(f in full for f in T2_FRAMES): R.warn("task2Prompt does not use a recognisable question frame (to what extent, discuss both views, advantages and disadvantages...)")
        if not re.search(r"\b(some|others|many|few|most|increasingly|argue|believe|claim)\b", t2.lower()): R.warn("task2Prompt states no position or debate for the candidate to respond to")

def check_speaking_quality(R, s, mode):
    E = _gate(R, mode)
    p1, p3 = s.get("part1Topics", []), s.get("part3Questions", [])
    cc = s.get("part2CueCard", {})
    if len(p1) < 4: E(f"speaking: {len(p1)} Part 1 questions. Use 6, in two frames of three")
    elif len(p1) < 6: R.warn("speaking: Part 1 usually has 6 questions in two frames")
    if len(p3) < 4: E(f"speaking: {len(p3)} Part 3 questions. Use 5 or 6")
    elif len(p3) < 5: R.warn("speaking: Part 3 usually has 5 or 6 questions")
    if p3:
        open_q = sum(1 for q in p3 if re.search(r"\b(why|how|what|which|to what extent|in what ways|some people|who should)\b", q.lower()))
        if open_q < max(2, len(p3) // 2): R.warn("speaking: most Part 3 questions should be open (why, how, to what extent), not yes/no")
        if sum(len(q.split()) for q in p3) / len(p3) < 8: R.warn("speaking: Part 3 questions are too short. Make them abstract and specific")
    bl = cc.get("bullets", [])
    if bl and not any(re.search(r"\b(explain|why|how you felt|how it|what you thought)\b", b.lower()) for b in bl):
        R.warn("speaking: no cue-card bullet asks the candidate to explain or reflect. Make the last one 'and explain ...'")
