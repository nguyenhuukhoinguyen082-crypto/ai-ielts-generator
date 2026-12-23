#!/usr/bin/env python3
"""Render a TestPackage JSON as a readable Markdown test with the answer key inline.

  render_md.py test-pkg-04.json [--out test-pkg-04.md]
"""
import argparse, json

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("package"); ap.add_argument("--out")
    a = ap.parse_args()
    p = json.load(open(a.package, encoding="utf-8"))
    o = []
    A = o.append
    pv = p["provenance"]
    A(f"# Test {p['testNumber']}: {p['title']}\n")
    A(f"`{p['id']}` · {p['track']} · {p['targetBandTier']}\n")
    A(f"**Source:** {pv['sourceName']} · {pv['author']} · {pv['license']} · {pv['sourceUrl']} · retrieved {pv['retrievalDate']}  \n{pv['attributionStatement']}\n")
    r = p["reading"]
    A(f"## Reading\n\n### {r['title']}\n*{r['subtitle']}* · {r['wordCount']} words\n\n{r['lead']}\n")
    for para in r["paragraphs"]: A(f"**{para['label']}** {para['text']}\n")
    A("### Reading questions\n")
    for q in r["questions"]:
        A(f"**Q{q['id']}** ({q['type']}) {q.get('groupLabel', '')} {q['questionText']}".replace("  ", " "))
        if q.get("word_limit"): A(f"*{q['word_limit']}*")
        for opt in q.get("options", []): A(f"- {opt}")
        ans = q["correctAnswer"]; ans = " / ".join(ans) if isinstance(ans, list) else ans
        extra = f" (also accepted: {', '.join(x for x in q['acceptableAnswers'] if x != ans)})" if q.get("acceptableAnswers") and len(q["acceptableAnswers"]) > 1 else ""
        A(f"\n> **Answer:** {ans}{extra}  \n> **Evidence {q['evidenceParagraph']}:** \"{q['evidenceQuote']}\"\n")
    l = p.get("listening")
    if l:
        A(f"## Listening\n\n### {l['sectionTitle']}\n{l['description']}\n\nAudio: `{l['audioFile']}` · {l['totalDurationSec']} s\n")
        A("**Voices:** " + "; ".join(f"{v['speaker']} = {v['name']} ({v['accent']}, {v['ttsVoice']})" for v in l["voiceAssignments"]) + "\n")
        A("```text\n" + l["audioScript"] + "\n```\n")
        A("### Listening questions\n")
        for q in l["questions"]:
            A(f"**Q{q['id']}** ({q['type']}) {q['questionText']}")
            if q.get("word_limit"): A(f"*{q['word_limit']}*")
            for opt in q.get("options", []): A(f"- {opt['key']}: {opt['label']}")
            ans = q["correctAnswer"]; ans = " / ".join(ans) if isinstance(ans, list) else ans
            A(f"\n> **Answer:** {ans} · **startSec:** {q['startSec']} · **trap:** {q['trapType']}  \n> **Cue:** \"{q['transcriptQuote']}\"  \n> {q['trapExplanation']}\n")
    w = p["writing"]
    A(f"## Writing\n\n*{w['module']}* · {w['targetWords']} words for Task 2\n")
    if w.get("task1Prompt"):
        d = w["task1DataSummary"]
        A(f"### Task 1\n\n{w['task1Prompt']}\n\n**{d['title']}** ({d['chartType']})\n")
        A("| " + " | ".join(d["headers"]) + " |"); A("|" + "---|" * len(d["headers"]))
        for row in d["rows"]: A("| " + " | ".join(str(c) for c in row) + " |")
        if w.get("task1ImageInstructions"): A(f"\nImage: {w['task1ImageInstructions']}")
        A(f"\nImage file: `{p['id']}-task1.png`\n")
    A(f"### Task 2\n\n{w['task2Prompt']}\n\n{w['followUp']}\n")
    A("**Focus notes:** " + " ".join(f"**{x['title']}:** {x['note']}" for x in w["descriptors"]) + "\n")
    A("**Suggested collocations:** " + ", ".join(w["suggestedCollocations"]) + "\n")
    s = p["speaking"]
    A(f"## Speaking\n\n### {s['partTitle']}\n\n**Part 1**\n")
    for q in s["part1Topics"]: A(f"- {q}")
    c = s["part2CueCard"]
    A(f"\n**Part 2**\n\n{c['topic']}\n\nYou should say:\n" + "\n".join(f"- {b}" for b in c["bullets"]))
    if c["roundingOff"]: A("\nRounding off: " + " / ".join(c["roundingOff"]))
    A("\n**Part 3**\n")
    for q in s["part3Questions"]: A(f"- {q}")
    A(f"\n### Benchmark answer\n\n*{s['benchmark']}*\n\n{s['sampleTranscript']}\n")
    A("**Collocations:** " + ", ".join(f"{x['text']} ({x['tier']})" for x in s["detectedCollocations"]) + "\n")
    text = "\n".join(o)
    out = a.out or a.package.rsplit(".", 1)[0] + ".md"
    open(out, "w", encoding="utf-8").write(text); print("wrote", out, f"({len(text.split())} words)")

if __name__ == "__main__":
    main()
