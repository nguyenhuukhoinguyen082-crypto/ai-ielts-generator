#!/usr/bin/env python3
"""Render a TestPackage's listening section to test-pkg-XX-listening.mp3 and fill the timings.

Admin tool, offline. Allowed engines: Kokoro-82M (Apache-2.0), or VoiceStudio with an Apache-2.0 or
MIT engine (CosyVoice 3, KittenTTS, VoxCPM2). Nothing else can write into a package.

  A. Kokoro, on this machine
     make_audio.py test-pkg-04.json --engine kokoro --out build/ --update-package

  B. VoiceStudio over HTTP (VoiceStudio running locally)
     make_audio.py test-pkg-04.json --engine voicestudio --tts-model "CosyVoice 3" --license Apache-2.0 \
        --out build/ --update-package

  C. VoiceStudio over its MCP tool (the agent renders each sentence)
     make_audio.py test-pkg-04.json --manifest > plan.json
     (render sentence i to DIR/s000.wav, s001.wav ... exactly as the manifest lists)
     make_audio.py test-pkg-04.json --join-dir DIR --tts-model "CosyVoice 3" --license Apache-2.0 \
        --out build/ --update-package

  make_audio.py test-pkg-04.json --count-only

Voices come from listening.voiceAssignments[].ttsVoice. The script is rendered one sentence at a time, so
every sentence has an exact start in the final file. startSec is the start of the sentence that holds each
question's transcriptQuote. It writes startSec, audioFile, totalDurationSec, initialSec and provenance
into the package, and <id>.timings.json for lint.py --timings.
"""
import argparse, datetime, glob, json, os, re, shutil, subprocess, sys, tempfile, urllib.request

PAUSE_SENT, PAUSE_LINE, PAUSE_SWITCH, PRE, POST = 0.15, 0.35, 0.60, 0.8, 1.5
EXTS = ("wav", "mp3", "ogg", "flac", "m4a")
ALLOWED = {"Kokoro-82M": ({"Kokoro-82M"}, {"Apache-2.0"}), "VoiceStudio": ({"CosyVoice 3", "KittenTTS", "VoxCPM2"}, {"Apache-2.0", "MIT"})}
BANNED = re.compile(r"edge|omnivoice|eleven|gemini|azure|polly|openai", re.I)

def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-400:])

def silence(path, secs): run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{secs:.3f}", path])

def dur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True).stdout.strip())

_kokoro = {}
def synth_kokoro(text, voice, path):
    import numpy as np, soundfile as sf
    from kokoro import KPipeline
    pipe = _kokoro.setdefault(voice[0], KPipeline(lang_code="b" if voice.startswith("b") else "a"))
    sf.write(path, np.concatenate([np.asarray(a) for _, _, a in pipe(text, voice=voice)]), 24000)

def synth_voicestudio(text, voice, path):
    base = os.environ.get("VOICESTUDIO_URL", "http://localhost:3900").rstrip("/")
    body = json.dumps({"model": os.environ.get("VOICESTUDIO_MODEL", "tts-1"), "input": text, "voice": voice,
                       "response_format": "wav"}).encode()
    req = urllib.request.Request(f"{base}/v1/audio/speech", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r, open(path, "wb") as f: f.write(r.read())

def synth_dry(text, voice, path): silence(path, max(0.4, len(text.split()) / 2.5))

def plan(script):
    """Split the script into sentences. Each carries its line index and character range."""
    out = []
    for li, line in enumerate([x for x in script.split("\n") if x.strip()]):
        m = re.match(r"^(SPEAKER [A-Z]+):\s*(.+)$", line)
        if not m: sys.exit(f"audioScript line must start 'SPEAKER X: ' -> {line[:60]}")
        spk, text = m.group(1), m.group(2)
        base = len(line) - len(text)
        for sm in re.finditer(r"[^.?!]+(?:[.?!]+[\"')\]]*|$)\s*", text):
            s = sm.group(0).strip()
            if s: out.append({"line": li, "speaker": spk, "text": s, "char0": base + sm.start(), "char1": base + sm.end()})
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("package")
    ap.add_argument("--engine", choices=["kokoro", "voicestudio", "dry"], default="voicestudio")
    ap.add_argument("--out", default="."); ap.add_argument("--kbps", type=int, default=80)
    ap.add_argument("--manifest", action="store_true"); ap.add_argument("--count-only", action="store_true")
    ap.add_argument("--join-dir"); ap.add_argument("--update-package", action="store_true")
    ap.add_argument("--tts-model"); ap.add_argument("--license")
    ap.add_argument("--allow-dry-for-tests", action="store_true", help="pipeline tests only. Never for a shipped package")
    a = ap.parse_args()
    pkg = json.load(open(a.package, encoding="utf-8"))
    l = pkg.get("listening")
    if not l: sys.exit("this package has no listening section")
    segs = plan(l["audioScript"])
    voices = {v["speaker"]: v["ttsVoice"] for v in l.get("voiceAssignments", [])}
    if a.count_only:
        print(f"{len(segs)} sentences, {sum(len(s['text']) for s in segs)} characters"); return
    if a.manifest:
        print(json.dumps([{"file": f"s{i:03d}.wav", "speaker": s["speaker"], "voice": voices.get(s["speaker"], "<missing>"), "text": s["text"]}
                          for i, s in enumerate(segs)], indent=1, ensure_ascii=False)); return
    for sp in {s["speaker"] for s in segs}:
        if sp not in voices: sys.exit(f"voiceAssignments has no entry for {sp}")
    engine_name = "Kokoro-82M" if a.engine == "kokoro" else "VoiceStudio"
    if a.engine == "dry" and not a.allow_dry_for_tests: sys.exit("dry is for pipeline tests only. Use --allow-dry-for-tests")
    if a.engine != "dry" or a.update_package:
        mdl = a.tts_model or ("Kokoro-82M" if a.engine == "kokoro" else None)
        lic = a.license or ("Apache-2.0" if a.engine == "kokoro" else None)
        if a.engine == "dry": engine_name, mdl, lic = "Kokoro-82M", "Kokoro-82M", "Apache-2.0"
        if BANNED.search(f"{engine_name} {mdl}"): sys.exit("banned engine. Kokoro-82M or VoiceStudio with Apache-2.0 or MIT engines only")
        if not mdl or mdl not in ALLOWED[engine_name][0]: sys.exit(f"--tts-model must be one of {sorted(ALLOWED[engine_name][0])}")
        if lic not in ALLOWED[engine_name][1]: sys.exit(f"--license must be one of {sorted(ALLOWED[engine_name][1])}")
    if not shutil.which("ffmpeg"): sys.exit("ffmpeg not found")
    os.makedirs(a.out, exist_ok=True)
    mp3 = os.path.join(a.out, f"{pkg['id']}-listening.mp3")
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for i, s in enumerate(segs):
            if a.join_dir:
                hit = [p for e in EXTS for p in glob.glob(os.path.join(a.join_dir, f"s{i:03d}.{e}"))]
                if not hit: sys.exit(f"missing audio for sentence {i}: {a.join_dir}/s{i:03d}.wav")
                files.append(hit[0])
            else:
                p = os.path.join(tmp, f"s{i:03d}.wav")
                {"kokoro": synth_kokoro, "voicestudio": synth_voicestudio, "dry": synth_dry}[a.engine](s["text"], voices[s["speaker"]], p)
                files.append(p)
        parts, t, prev = [], 0.0, None
        def add(path, d): parts.append(path); return d
        sp0 = os.path.join(tmp, "pre.wav"); silence(sp0, PRE); t += add(sp0, PRE)
        for i, (s, f) in enumerate(zip(segs, files)):
            if prev is not None:
                gap = PAUSE_SWITCH if s["speaker"] != prev["speaker"] else (PAUSE_LINE if s["line"] != prev["line"] else PAUSE_SENT)
                g = os.path.join(tmp, f"g{i}.wav"); silence(g, gap); t += add(g, gap)
            d = dur(f); s["start"], s["end"] = round(t, 3), round(t + d, 3); t += add(f, d); prev = s
        ep = os.path.join(tmp, "post.wav"); silence(ep, POST); t += add(ep, POST)
        lst = os.path.join(tmp, "list.txt")
        open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-ar", "44100", "-ac", "1", "-b:a", f"{a.kbps}k", mp3])
    total = dur(mp3)
    if abs(total - t) > 0.5: print(f"warning: mp3 is {total:.2f}s but the timeline says {t:.2f}s. Check the timings before shipping")
    tj = os.path.join(a.out, f"{pkg['id']}.timings.json")
    json.dump({"audio": os.path.basename(mp3), "duration": round(total, 3), "segments": segs}, open(tj, "w"), indent=1, ensure_ascii=False)
    print(f"wrote {mp3}: {total:.1f}s, {os.path.getsize(mp3)/1e6:.1f} MB; timings {tj}")
    if a.update_package:
        lines = [x for x in l["audioScript"].split("\n") if x.strip()]
        for q in l["questions"]:
            tq = q["transcriptQuote"]; li = next((i for i, x in enumerate(lines) if tq in x), None)
            if li is None: sys.exit(f"Q{q['id']}: transcriptQuote is not inside one SPEAKER line")
            off = lines[li].index(tq)
            seg = next(s for s in segs if s["line"] == li and s["char0"] <= off < s["char1"])
            q["startSec"] = int(seg["start"])
        l.update({"audioFile": os.path.basename(mp3), "totalDurationSec": int(round(total)), "initialSec": 0})
        l.setdefault("provenance", {}).update({"scriptAuthor": "ielts-content-generator", "ttsEngine": engine_name, "ttsModel": mdl,
                                               "license": lic, "generationDate": datetime.date.today().isoformat()})
        json.dump(pkg, open(a.package, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        print(f"updated {a.package}: startSec for {len(l['questions'])} questions, audioFile, totalDurationSec={l['totalDurationSec']}, provenance")

if __name__ == "__main__":
    main()
