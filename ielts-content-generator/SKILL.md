---
name: ielts-content-generator
description: Admin toolkit for Meridian Band (IELTS Academic). Builds, validates, and renders TestPackages (Reading, Writing, Speaking, and Listening audio), and holds the system prompts the app's own AI follows. Use when asked to create, check, repair, or schedule Meridian Band tests, to build Listening audio, or to tune test difficulty.
---

# ielts-content-generator (v2)

Commercial-safe, Academic only. The app's AI writes tests with the user's own API key. This folder holds what the app's AI is told, plus the admin tools around it.

## Pick the job

| Job | Do this |
|---|---|
| Give the app's AI its instructions | Paste `playbooks/test-maker.md` as the system prompt for test creation. Paste `playbooks/writing-grader-task1.md`, `writing-grader-task2.md`, `speaking-grader.md` for grading |
| Check a package | `python3 scripts/lint.py package test-pkg-NN.json --dir <folder with png and mp3>` |
| Repair a package | Send the lint errors back inside `<lint_errors>` to the test-maker playbook. It fixes only those items |
| See a test as a reader would | `python3 scripts/render_md.py test-pkg-NN.json` |
| Task 1 chart image | `python3 scripts/make_chart.py test-pkg-NN.json --out <folder>` (map is drawn by hand) |
| Plan 120 days | `library/calendar-120.md`, built by `scripts/make_calendar.py` |
| Listening audio | `scripts/make_audio.py` (see below). Kokoro-82M, or VoiceStudio with CosyVoice 3, KittenTTS, VoxCPM2 |
| Judge difficulty | `schema/exemplar/test-pkg-98.md` is the standard. `scripts/quality.py` holds the thresholds. `scripts/test_quality.py` must stay 13 of 13 |

## Rules that never change

- Band descriptors are never edited. Hash manifests in the grading skills guard them.
- Reading sources: CC BY, CC0, public domain, US government works, or original text. No CC BY-SA, NC, ND.
- Listening voices: Apache-2.0 or MIT engines only. edge-tts, OmniVoice, ElevenLabs, Gemini TTS are banned. `make_audio.py` refuses them.
- The AI never writes `createdBy`, `createdAt`, `origin`, `visibility`. The database does.
- Writing Task 1 always ships `task1DataSummary` with real data. Speaking is fresh and checked against the library.

## Difficulty

Default mode rejects thin tests: passage under 650 words, flat charts, copied questions, questions out of text order, Part 3 under 4 questions. Community mode reports the same findings as warnings. The thresholds in `quality.py` are working heuristics, not statistics from official papers. Review them after real output comes in.

## Listening (admin, details in this file)

1. Test-maker leaves `listening: null`. The admin adds the section later.
2. Write the section to `schema/test-package-v2.md`: `audioScript` lines start `SPEAKER A: `, every question has a verbatim `transcriptQuote` and a `trapType`.
3. `make_audio.py <pkg> --engine voicestudio --tts-model "CosyVoice 3" --license Apache-2.0 --out build/ --update-package`. It renders per sentence, so `startSec` is exact.
4. Run lint with `--timings build/<id>.timings.json`.
`schema/example-listening-fixture.json` exists to test this pipeline. It is a format fixture and is not a quality exemplar.
