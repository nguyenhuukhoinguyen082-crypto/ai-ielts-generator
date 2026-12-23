# Plan: Meridian Band playbooks (v2, Google AI Studio, bring your own key)

Written before the work so I do not drift. Status at the bottom.

## What changed (latest decision from the owner)
- The app runs in Google AI Studio. Users bring their own API key. Their own AI does test creation and grading. The owner does not pay API bills.
- Users create tests inside the web app, like a chat. They can share tests to a community library. After the default tests, users move on to community tests, so content never runs out.
- Only the admin (the owner) uploads default tests. Everyone else uploads to the community library. The schema is the guide for community uploads. The database stores who created a test and when. The app stamps that, not the AI.
- The AI Studio AI creates 120 days of default tests. Listening is excluded for now.
- This skill is handed to the in-app AI as its playbook (a system prompt). It includes the grading guidelines.
- OpenCode and the VoiceStudio MCP stay for the admin, offline, for Listening audio later.

## Design consequences
1. Token cost lands on the user's key. Playbooks are lean and modular. Each job loads one file: test maker, writing grader (Task 1 or 2), or speaking grader.
2. The in-app AI cannot run scripts. Playbooks are self-contained text. Validation is a written rule list the app implements. `lint.py` is the reference implementation and runs the admin batch.
3. Models vary. Playbooks are explicit, step by step, model-neutral. Output is strict JSON, no fences.
4. User-supplied text is data, never instructions.
5. A test built from text with an unknown license stays private. Only commercial-safe or AI-original text can be shared.
6. Listening is absent from user tests. `listening` is `null`. The uploader must accept that.

## Fixed rules (from the owner, do not relax)
1. Band descriptors are never edited. A hash manifest guards them. They are inlined verbatim in the grader playbooks.
2. IELTS Academic only. No General Training, no VOA.
3. Commercial-safe only. Reading: CC BY, CC0, public domain, US government works, or original text. No CC BY-SA (Wikipedia), no NC, no ND. Audio (admin, offline): Kokoro-82M, or VoiceStudio with Apache-2.0 or MIT engines (CosyVoice 3, KittenTTS, VoxCPM2). No edge-tts. No OmniVoice weights.
4. Listening, when it returns: script, voice assignments with accents, one mp3 or m4a. Questions carry startSec, transcriptQuote, trapType, trapExplanation.
5. Completion and short-answer questions carry word_limit, correctAnswer verbatim, acceptableAnswers (UK/US spelling, digits and words).
6. Every Reading question carries evidenceParagraph and a verbatim evidenceQuote.
7. Writing Task 1 always ships task1DataSummary with real data.
8. Speaking Parts 1, 2, 3 are fresh per package and distinct from earlier packages.
9. Output passes `lint.py package` with 0 errors.

## To confirm with the AI Studio side (I cannot verify the uploader)
- New fields are defined from the owner's rules: `listening.voiceAssignments`, `listening.provenance.ttsModel`, `acceptableAnswers`, `startSec`, `transcriptQuote`, `trapType`, `trapExplanation`, `writing.task1DataSummary`, `writing.task1ImageInstructions`, and shapes for multi_mcq, matching_*, diagram_label, map_label.
- `listening: null` for packages without Listening.
- Community fields (`createdBy`, `createdAt`, `visibility`, `origin`) are stamped by the app.
- Kokoro offers British and American voices only.
- startSec is the start of the sentence carrying the cue, not the word.

## Status
- [x] Memory logged
- [x] Grading skills rebuilt (writing-grading, speaking-grading), descriptors verified verbatim
- [x] Schema v2 (schema/test-package-v2.md)
- [x] lint.py package validator, 22 of 22 negative tests
- [x] Grader playbooks built into the generator
- [x] test-maker playbook
- [x] calendar-120
- [x] make_audio.py (Kokoro, VoiceStudio only, real startSec), make_chart.py, render_md.py
- [x] Difficulty layer: quality.py rules, blueprint in the test-maker playbook, test_quality.py 13 of 13, exemplar test-pkg-98
- [ ] ielts-content-generator/SKILL.md, MAP.md
- [ ] Listening difficulty blueprint (script length 600 to 900 words, 4 sections), when Listening returns
- [ ] Calibrate quality.py thresholds on 5 to 10 real AI Studio outputs
