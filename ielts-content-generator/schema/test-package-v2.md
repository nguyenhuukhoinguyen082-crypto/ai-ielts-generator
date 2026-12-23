# TestPackage v2 (Meridian Band, IELTS Academic)

This extends the app owner's original delivery format. Keys from the original stay exactly as they were. Everything marked NEW is defined from the owner's rules and must be confirmed against the uploader.

A package is one JSON file. Listening, when present, adds one `.mp3` or `.m4a`. Task 1 adds a `.png`.

```
test-pkg-XX.json
test-pkg-XX-listening.mp3        only when listening is not null (admin default tests, later)
test-pkg-XX-task1.png            charts: drawn from task1DataSummary by make_chart.py. map: supplied
```

## Who sets what

| Field group | Set by |
|---|---|
| Everything in the schema below | The AI that creates the test |
| `createdBy`, `createdAt`, `origin`, `visibility` | The app, when it stores the test. The AI never writes these |
| `provenance` | The AI, truthfully. If the source or license is unknown, say so in `license`. The app then keeps the test private |

## Skeleton

```json
{
  "id": "test-pkg-04",
  "testNumber": 24,
  "title": "Short neutral theme title (no answer spoilers)",
  "track": "academic",
  "targetBandTier": "Band 6.5 – 8.0",
  "provenance": {
    "sourceName": "", "sourceUrl": "https://", "license": "CC BY 4.0",
    "author": "", "retrievalDate": "2026-12-01",
    "attributionStatement": "Practice material modeled on IELTS descriptors (not an official Cambridge, British Council, or IDP test)."
  },
  "reading": { "title": "", "subtitle": "", "lead": "", "wordCount": 0,
    "paragraphs": [ { "label": "[A]", "text": "" } ],
    "questions": [] },
  "listening": null,
  "writing": {
    "module": "Academic Module Writing Task 1 and Task 2",
    "task1Prompt": "",
    "task1DataSummary": { "title": "", "chartType": "bar", "headers": [], "rows": [] },
    "task1ImageInstructions": "",
    "task2Prompt": "",
    "followUp": "Give reasons for your answer and include relevant examples from your own knowledge or experience.",
    "targetWords": 250,
    "descriptors": [
      { "title": "Task Response", "note": "" },
      { "title": "Coherence & Cohesion", "note": "" },
      { "title": "Lexical Resource", "note": "" },
      { "title": "Grammatical Range", "note": "" }
    ],
    "suggestedCollocations": []
  },
  "speaking": {
    "partTitle": "", "part1Topics": [],
    "part2CueCard": { "topic": "", "bullets": [], "roundingOff": [] },
    "part3Questions": [], "benchmark": "", "sampleTranscript": "",
    "detectedCollocations": [ { "text": "", "tier": "C1" } ]
  }
}
```

`listening: null` means the package has no Listening. This applies to every user-created test and to the first 120 default days. NEW. Confirm the uploader accepts it.

## Provenance (every package)

All six keys are mandatory. `attributionStatement` is the exact sentence above.

Allowed `license` values for anything that is sold or shared:

| Value | Use |
|---|---|
| `CC BY 4.0`, `CC BY 3.0`, `CC BY 2.5` | Open-access articles and posts. Attribution is mandatory. The app shows `sourceName`, `author`, `sourceUrl` |
| `CC0 1.0` | No conditions |
| `Public Domain` | Classics, old essays |
| `US Government Work` | NASA, NOAA, USGS, NIH and similar. A page can embed third-party material. Check the page |
| `Original (user-supplied)` | The user wrote it or owns it. The user must confirm |
| `Original (AI-written)` | Written by the AI for this test. No third-party source. `sourceUrl` is `n/a` |

Banned for packages that ship or are shared: any `SA` (ShareAlike, so Wikipedia is out), any `NC`, any `ND`, "all rights reserved", "fair use", unknown, blank. Lint reports a banned or unknown license as an error. The app keeps that package private.

## Reading

`wordCount` equals the count of whitespace-separated words across all paragraph texts. Labels run `[A]`, `[B]`, ... in order. Paragraph text is copied unchanged from the source, or written whole by the AI for `Original (AI-written)`.

Every question has `id` (integer, unique), `type`, `questionText`, `evidenceParagraph`, `evidenceQuote`. `evidenceQuote` is a verbatim substring of the named paragraph. The app's "Jump to Proof" depends on it.

| type | Shape | correctAnswer |
|---|---|---|
| `tfng` | `options: ["TRUE","FALSE","NOT GIVEN"]` | One of the three |
| `ynng` | `options: ["YES","NO","NOT GIVEN"]` | One of the three |
| `mcq` | `options: ["A - ...","B - ...","C - ...","D - ..."]` | The full option string |
| `multi_mcq` NEW | `options` as `mcq` (5 to 7), `selectCount` 2 or 3 | Array of full option strings, length `selectCount`. `extraEvidence: [{evidenceParagraph, evidenceQuote}]` carries evidence for each answer after the first |
| `matching_headings` NEW | `questionText: "Paragraph [C]"`. `options: ["i - ...","ii - ...", ...]`, more headings than questions | The full heading string. `evidenceParagraph` is that paragraph. A heading is used once |
| `matching_info` NEW | `questionText` is the statement. `options` are the paragraph labels `["[A]","[B]",...]` | A label. It equals `evidenceParagraph` |
| `matching_features` NEW | `options: ["A - Name",...]` | The full option string |
| `matching_endings` NEW | `questionText` is the sentence start. `options: ["A - ending",...]`, more endings than questions | The full option string |
| `summary`, `note`, `table`, `flow_chart`, `sentence`, `diagram_label` | Completion. `questionText` holds the blank as `[n] _______` (n is the question id). Optional `groupLabel` for the shared heading | A string. See completion rules |
| `short_answer` | `questionText` is a question. No blank | A string. See completion rules |

`diagram_label` also needs `imageFile` (a png in the bundle). NEW.

### Completion rules (all completion and short-answer types, Reading and Listening)

- `word_limit` is an official frame: `NO MORE THAN ONE|TWO|THREE|FOUR WORD(S)`, `ONE WORD ONLY`, `TWO WORDS ONLY`, each optionally followed by ` AND/OR A NUMBER`.
- `correctAnswer` is copied verbatim from the passage or the audio. It sits inside `evidenceQuote` (Reading) or `transcriptQuote` (Listening). It obeys `word_limit`.
- `acceptableAnswers` is an array of strings. It includes `correctAnswer`. It adds:
  - UK and US spelling variants: `["optical fiber","optical fibre"]`
  - digit and word forms of a number: `["180","one hundred and eighty"]`
- Digits are allowed only when the limit says `AND/OR A NUMBER`.
- A number written in words is an equivalent of its digit form. The word limit does not apply to that equivalent.
- Hyphenated words count as one word.
- Write a number answer in digits in the source or script, so the digit form is verbatim.

## Writing

`task1Prompt` and `task1DataSummary` travel together. Never a Task 1 prompt without data.

```json
"task1DataSummary": {
  "title": "Share of households with broadband, 2005 to 2025 (%)",
  "chartType": "line",
  "headers": ["Year", "Country A", "Country B"],
  "rows": [["2005", 12, 30], ["2015", 55, 70], ["2025", 91, 88]]
}
```

| chartType | Headers and rows |
|---|---|
| `bar`, `line` | First column is the category or time. Every other column is numeric. At least 3 rows |
| `table` | Any mix. At least 3 rows |
| `mixed` | Numeric columns. `task1ImageInstructions` names the two visuals (for example a bar plus a table). Required |
| `process` | `["Step","Description"]`, at least 4 rows in order. `task1ImageInstructions` required |
| `map` | `["Feature","Before","After"]`, at least 4 rows. `task1ImageInstructions` required. The png is supplied |

All values must differ somewhere. A chart where every number is equal gives nothing to describe.

`descriptors` carries the four titles exactly as shown. Each `note` is a short, test-specific line written by the AI. It is not the official band descriptor text and must not claim to be.

`module` reads `Academic Module Writing Task 1 and Task 2` when both tasks are present, and `Academic Module Writing Task 2` when Task 1 is empty (community tests only).

## Speaking

Parts 1, 2, 3 are fresh for each package. The cue card topic, the Part 1 frames, and the Part 3 theme differ from every earlier package. `benchmark` starts with `Band 8`. `sampleTranscript` is a Band 8+ Part 2 answer. Every `detectedCollocations[].text` appears in it. `tier` is `B2`, `C1`, or `C2`.

## Listening (admin default tests, when VoiceStudio is connected)

Not part of user-created tests. Not part of the first 120 days. Spec kept so the contract is complete.

```json
"listening": {
  "sectionTitle": "Section 3: Discussion Title",
  "trackLabel": "SEC-AUD-REC-401",
  "description": "",
  "audioFile": "test-pkg-04-listening.mp3",
  "totalDurationSec": 360, "initialSec": 0,
  "audioScript": "SPEAKER A: ...\nSPEAKER B: ...",
  "voiceAssignments": [
    { "speaker": "SPEAKER A", "name": "Mia", "gender": "female", "accent": "British",
      "ttsEngine": "Kokoro-82M", "ttsVoice": "bf_emma" }
  ],
  "provenance": { "scriptAuthor": "ielts-content-generator", "ttsEngine": "Kokoro-82M",
                  "ttsModel": "Kokoro-82M", "license": "Apache-2.0", "generationDate": "2026-12-01" },
  "participants": [ { "name": "Mia", "role": "Student" } ],
  "questions": []
}
```

NEW: `voiceAssignments`, `provenance.ttsModel`.

- Allowed engines: `Kokoro-82M` (Apache-2.0), or `VoiceStudio` with `ttsModel` one of `CosyVoice 3`, `KittenTTS`, `VoxCPM2` and `license` `Apache-2.0` or `MIT`.
- Banned in any exported package: `edge-tts`, `OmniVoice`, ElevenLabs, Gemini TTS, anything else.
- Two or more speakers need at least two distinct accents. Kokoro offers British and American only. Other accents need a VoiceStudio engine that provides them.
- Letter answers are a single capital letter.

| type | Shape | correctAnswer |
|---|---|---|
| `mcq` | `options: [{key,label}]` | Letter |
| `multi_mcq` | `options: [{key,label}]`, `selectCount` | Array of letters |
| `matching` | `options: [{key,label}]` | Letter |
| `map_label` | `options: [{key,label}]` A to H, `imageFile` | Letter |
| `note`, `table`, `flow_chart`, `sentence`, `short_answer` | Completion rules above | String |

Every Listening question also carries (all NEW):

| Field | Meaning |
|---|---|
| `startSec` | Integer second in the rendered audio where the sentence carrying the answer cue begins. Filled by `make_audio.py` from real render timings. The sentence, not the word |
| `transcriptQuote` | Verbatim substring of one `SPEAKER` line in `audioScript` that carries the cue. Completion answers sit inside it |
| `trapType` | `self_correction`, `changed_number`, `reduced_set`, `rejected_explanation`, `negative_then_positive`, `exclusion`, `ordered_levels`, `spatial_language`, `delayed_difficulty`, `paraphrase`, or `none` |
| `trapExplanation` | One or two plain sentences saying what tempts a wrong answer and where the right one comes. For `none`, say the answer is stated directly |

Section N uses ids `(N-1)*10+1` to `N*10`. A section has 10 questions in audio order, so `startSec` never goes down as ids go up.

## Community metadata (stamped by the app, never by the AI)

```json
"createdBy": "<user id or display name>",
"createdAt": "2026-12-01T10:22:00Z",
"origin": "community",
"visibility": "private | public"
```

Only the admin account uploads `origin: "default"`. This schema is the guide for community uploads. Public sharing is allowed only when `provenance.license` is in the allowed list and the package passes lint with no errors.

## Open points to confirm with the uploader

1. It accepts `listening: null`.
2. It accepts the NEW keys. If it rejects unknown keys, ask for the field names it wants.
3. Shapes for `multi_mcq`, `matching_*`, `diagram_label`, `map_label`, and `extraEvidence`.
4. Whether `module` may name both tasks.
5. How `trackLabel` is used.
