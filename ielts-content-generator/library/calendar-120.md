# 120-day default library plan (Reading, Writing, Speaking; no Listening)

Each row is a slot. The slot fixes the shape. The AI chooses the specific topic inside the domain, and that topic must not appear in `usedTopics`.

`id` is `test-pkg-NN` and `testNumber` is the day. Change both if the app already numbers its tests another way.

## Reading recipes

| Recipe | Mix of 13 questions |
|---|---|
| R1 | 5 tfng, 3 matching_headings, 3 sentence/summary, 2 mcq |
| R2 | 5 ynng, 4 matching_info, 4 summary/short_answer |
| R3 | 4 tfng, 3 mcq (1 may be multi_mcq), 3 short_answer, 3 sentence |

Question types outside these recipes (`matching_features`, `matching_endings`, `note`, `table`, `flow_chart`, `diagram_label`) are used when the passage suits them, in place of a similar type, and the playbook rules for each type apply.

## Band tiers

Days 1 to 30: Band 5.5 – 6.5. Days 31 to 60: Band 6.0 – 7.0. Days 61 to 90: Band 6.5 – 7.5. Days 91 to 120: Band 7.0 – 8.5.

## How to run a batch

1. Send the AI `test-maker.md` as the system instruction. Send one `<request>` per day: `id`, `testNumber`, `today`, `mode: default`, `bandTier`, a one-line brief built from the slot (domain, chart type, Task 2 type, cue-card category, recipe), `usedTopics`, `sourceMode`.
2. `usedTopics` grows after each accepted package. Add the Reading title, the Task 1 title, the Task 2 topic, the cue-card topic, and all Part 1 and Part 3 questions.
3. Validate each package with `lint.py package --mode default --library <folder of accepted packages>`. Send errors back inside `<lint_errors>`. Repeat until 0 errors. The library check is what guarantees no repeated Speaking set.
4. Render the Task 1 png with `make_chart.py`. Maps need a drawn image.
5. Review before upload: read each passage once, check every NOT GIVEN, and check the Task 1 prompt against its data.

## Source plan

Preferred: `licensed_text`. The admin fetches a CC BY, CC0, public domain or US government article that fits the slot, passes it in `<source_text>` with its license and author, and the AI builds questions around it. Fallback: `ai_original`. It is quicker and cheaper but needs a human fact check, because the passage is written by a model.

## Slots

| Day | id | Band tier | Domain | Task 1 chart | Task 2 type | Cue card about | Reading recipe |
|---|---|---|---|---|---|---|---|
| 1 | test-pkg-01 | Band 5.5 – 6.5 | Environment and ecology | bar | advantages and disadvantages | a person | R1 |
| 2 | test-pkg-02 | Band 5.5 – 6.5 | Psychology and behaviour | line | problem and solution | a place | R1 |
| 3 | test-pkg-03 | Band 5.5 – 6.5 | Food and agriculture | table | two-part question | an object | R2 |
| 4 | test-pkg-04 | Band 5.5 – 6.5 | Education and learning | mixed | opinion (agree or disagree) | an event | R2 |
| 5 | test-pkg-05 | Band 5.5 – 6.5 | Arts and culture | process | discuss both views | a past experience | R3 |
| 6 | test-pkg-06 | Band 5.5 – 6.5 | Health and medicine | map | advantages and disadvantages | an activity or habit | R3 |
| 7 | test-pkg-07 | Band 5.5 – 6.5 | History and archaeology | bar | problem and solution | a book, film or programme | R1 |
| 8 | test-pkg-08 | Band 5.5 – 6.5 | Space and physics | line | two-part question | a skill | R1 |
| 9 | test-pkg-09 | Band 5.5 – 6.5 | Cities and transport | table | opinion (agree or disagree) | a person | R2 |
| 10 | test-pkg-10 | Band 5.5 – 6.5 | Language and communication | mixed | discuss both views | a place | R2 |
| 11 | test-pkg-11 | Band 5.5 – 6.5 | Technology and computing | process | advantages and disadvantages | an object | R3 |
| 12 | test-pkg-12 | Band 5.5 – 6.5 | Economics and business | map | problem and solution | an event | R3 |
| 13 | test-pkg-13 | Band 5.5 – 6.5 | Environment and ecology | line | two-part question | a past experience | R2 |
| 14 | test-pkg-14 | Band 5.5 – 6.5 | Psychology and behaviour | table | opinion (agree or disagree) | an activity or habit | R2 |
| 15 | test-pkg-15 | Band 5.5 – 6.5 | Food and agriculture | mixed | discuss both views | a book, film or programme | R3 |
| 16 | test-pkg-16 | Band 5.5 – 6.5 | Education and learning | process | advantages and disadvantages | a skill | R3 |
| 17 | test-pkg-17 | Band 5.5 – 6.5 | Arts and culture | map | problem and solution | a person | R1 |
| 18 | test-pkg-18 | Band 5.5 – 6.5 | Health and medicine | bar | two-part question | a place | R1 |
| 19 | test-pkg-19 | Band 5.5 – 6.5 | History and archaeology | line | opinion (agree or disagree) | an object | R2 |
| 20 | test-pkg-20 | Band 5.5 – 6.5 | Space and physics | table | discuss both views | an event | R2 |
| 21 | test-pkg-21 | Band 5.5 – 6.5 | Cities and transport | mixed | advantages and disadvantages | a past experience | R3 |
| 22 | test-pkg-22 | Band 5.5 – 6.5 | Language and communication | process | problem and solution | an activity or habit | R3 |
| 23 | test-pkg-23 | Band 5.5 – 6.5 | Technology and computing | map | two-part question | a book, film or programme | R1 |
| 24 | test-pkg-24 | Band 5.5 – 6.5 | Economics and business | bar | opinion (agree or disagree) | a skill | R1 |
| 25 | test-pkg-25 | Band 5.5 – 6.5 | Environment and ecology | table | discuss both views | a person | R3 |
| 26 | test-pkg-26 | Band 5.5 – 6.5 | Psychology and behaviour | mixed | advantages and disadvantages | a place | R3 |
| 27 | test-pkg-27 | Band 5.5 – 6.5 | Food and agriculture | process | problem and solution | an object | R1 |
| 28 | test-pkg-28 | Band 5.5 – 6.5 | Education and learning | map | two-part question | an event | R1 |
| 29 | test-pkg-29 | Band 5.5 – 6.5 | Arts and culture | bar | opinion (agree or disagree) | a past experience | R2 |
| 30 | test-pkg-30 | Band 5.5 – 6.5 | Health and medicine | line | discuss both views | an activity or habit | R2 |
| 31 | test-pkg-31 | Band 6.0 – 7.0 | History and archaeology | table | advantages and disadvantages | a book, film or programme | R3 |
| 32 | test-pkg-32 | Band 6.0 – 7.0 | Space and physics | mixed | problem and solution | a skill | R3 |
| 33 | test-pkg-33 | Band 6.0 – 7.0 | Cities and transport | process | two-part question | a person | R1 |
| 34 | test-pkg-34 | Band 6.0 – 7.0 | Language and communication | map | opinion (agree or disagree) | a place | R1 |
| 35 | test-pkg-35 | Band 6.0 – 7.0 | Technology and computing | bar | discuss both views | an object | R2 |
| 36 | test-pkg-36 | Band 6.0 – 7.0 | Economics and business | line | advantages and disadvantages | an event | R2 |
| 37 | test-pkg-37 | Band 6.0 – 7.0 | Environment and ecology | mixed | problem and solution | a past experience | R1 |
| 38 | test-pkg-38 | Band 6.0 – 7.0 | Psychology and behaviour | process | two-part question | an activity or habit | R1 |
| 39 | test-pkg-39 | Band 6.0 – 7.0 | Food and agriculture | map | opinion (agree or disagree) | a book, film or programme | R2 |
| 40 | test-pkg-40 | Band 6.0 – 7.0 | Education and learning | bar | discuss both views | a skill | R2 |
| 41 | test-pkg-41 | Band 6.0 – 7.0 | Arts and culture | line | advantages and disadvantages | a person | R3 |
| 42 | test-pkg-42 | Band 6.0 – 7.0 | Health and medicine | table | problem and solution | a place | R3 |
| 43 | test-pkg-43 | Band 6.0 – 7.0 | History and archaeology | mixed | two-part question | an object | R1 |
| 44 | test-pkg-44 | Band 6.0 – 7.0 | Space and physics | process | opinion (agree or disagree) | an event | R1 |
| 45 | test-pkg-45 | Band 6.0 – 7.0 | Cities and transport | map | discuss both views | a past experience | R2 |
| 46 | test-pkg-46 | Band 6.0 – 7.0 | Language and communication | bar | advantages and disadvantages | an activity or habit | R2 |
| 47 | test-pkg-47 | Band 6.0 – 7.0 | Technology and computing | line | problem and solution | a book, film or programme | R3 |
| 48 | test-pkg-48 | Band 6.0 – 7.0 | Economics and business | table | two-part question | a skill | R3 |
| 49 | test-pkg-49 | Band 6.0 – 7.0 | Environment and ecology | process | opinion (agree or disagree) | a person | R2 |
| 50 | test-pkg-50 | Band 6.0 – 7.0 | Psychology and behaviour | map | discuss both views | a place | R2 |
| 51 | test-pkg-51 | Band 6.0 – 7.0 | Food and agriculture | bar | advantages and disadvantages | an object | R3 |
| 52 | test-pkg-52 | Band 6.0 – 7.0 | Education and learning | line | problem and solution | an event | R3 |
| 53 | test-pkg-53 | Band 6.0 – 7.0 | Arts and culture | table | two-part question | a past experience | R1 |
| 54 | test-pkg-54 | Band 6.0 – 7.0 | Health and medicine | mixed | opinion (agree or disagree) | an activity or habit | R1 |
| 55 | test-pkg-55 | Band 6.0 – 7.0 | History and archaeology | process | discuss both views | a book, film or programme | R2 |
| 56 | test-pkg-56 | Band 6.0 – 7.0 | Space and physics | map | advantages and disadvantages | a skill | R2 |
| 57 | test-pkg-57 | Band 6.0 – 7.0 | Cities and transport | bar | problem and solution | a person | R3 |
| 58 | test-pkg-58 | Band 6.0 – 7.0 | Language and communication | line | two-part question | a place | R3 |
| 59 | test-pkg-59 | Band 6.0 – 7.0 | Technology and computing | table | opinion (agree or disagree) | an object | R1 |
| 60 | test-pkg-60 | Band 6.0 – 7.0 | Economics and business | mixed | discuss both views | an event | R1 |
| 61 | test-pkg-61 | Band 6.5 – 7.5 | Environment and ecology | map | advantages and disadvantages | a past experience | R3 |
| 62 | test-pkg-62 | Band 6.5 – 7.5 | Psychology and behaviour | bar | problem and solution | an activity or habit | R3 |
| 63 | test-pkg-63 | Band 6.5 – 7.5 | Food and agriculture | line | two-part question | a book, film or programme | R1 |
| 64 | test-pkg-64 | Band 6.5 – 7.5 | Education and learning | table | opinion (agree or disagree) | a skill | R1 |
| 65 | test-pkg-65 | Band 6.5 – 7.5 | Arts and culture | mixed | discuss both views | a person | R2 |
| 66 | test-pkg-66 | Band 6.5 – 7.5 | Health and medicine | process | advantages and disadvantages | a place | R2 |
| 67 | test-pkg-67 | Band 6.5 – 7.5 | History and archaeology | map | problem and solution | an object | R3 |
| 68 | test-pkg-68 | Band 6.5 – 7.5 | Space and physics | bar | two-part question | an event | R3 |
| 69 | test-pkg-69 | Band 6.5 – 7.5 | Cities and transport | line | opinion (agree or disagree) | a past experience | R1 |
| 70 | test-pkg-70 | Band 6.5 – 7.5 | Language and communication | table | discuss both views | an activity or habit | R1 |
| 71 | test-pkg-71 | Band 6.5 – 7.5 | Technology and computing | mixed | advantages and disadvantages | a book, film or programme | R2 |
| 72 | test-pkg-72 | Band 6.5 – 7.5 | Economics and business | process | problem and solution | a skill | R2 |
| 73 | test-pkg-73 | Band 6.5 – 7.5 | Environment and ecology | bar | two-part question | a person | R1 |
| 74 | test-pkg-74 | Band 6.5 – 7.5 | Psychology and behaviour | line | opinion (agree or disagree) | a place | R1 |
| 75 | test-pkg-75 | Band 6.5 – 7.5 | Food and agriculture | table | discuss both views | an object | R2 |
| 76 | test-pkg-76 | Band 6.5 – 7.5 | Education and learning | mixed | advantages and disadvantages | an event | R2 |
| 77 | test-pkg-77 | Band 6.5 – 7.5 | Arts and culture | process | problem and solution | a past experience | R3 |
| 78 | test-pkg-78 | Band 6.5 – 7.5 | Health and medicine | map | two-part question | an activity or habit | R3 |
| 79 | test-pkg-79 | Band 6.5 – 7.5 | History and archaeology | bar | opinion (agree or disagree) | a book, film or programme | R1 |
| 80 | test-pkg-80 | Band 6.5 – 7.5 | Space and physics | line | discuss both views | a skill | R1 |
| 81 | test-pkg-81 | Band 6.5 – 7.5 | Cities and transport | table | advantages and disadvantages | a person | R2 |
| 82 | test-pkg-82 | Band 6.5 – 7.5 | Language and communication | mixed | problem and solution | a place | R2 |
| 83 | test-pkg-83 | Band 6.5 – 7.5 | Technology and computing | process | two-part question | an object | R3 |
| 84 | test-pkg-84 | Band 6.5 – 7.5 | Economics and business | map | opinion (agree or disagree) | an event | R3 |
| 85 | test-pkg-85 | Band 6.5 – 7.5 | Environment and ecology | line | discuss both views | a past experience | R2 |
| 86 | test-pkg-86 | Band 6.5 – 7.5 | Psychology and behaviour | table | advantages and disadvantages | an activity or habit | R2 |
| 87 | test-pkg-87 | Band 6.5 – 7.5 | Food and agriculture | mixed | problem and solution | a book, film or programme | R3 |
| 88 | test-pkg-88 | Band 6.5 – 7.5 | Education and learning | process | two-part question | a skill | R3 |
| 89 | test-pkg-89 | Band 6.5 – 7.5 | Arts and culture | map | opinion (agree or disagree) | a person | R1 |
| 90 | test-pkg-90 | Band 6.5 – 7.5 | Health and medicine | bar | discuss both views | a place | R1 |
| 91 | test-pkg-91 | Band 7.0 – 8.5 | History and archaeology | line | advantages and disadvantages | an object | R2 |
| 92 | test-pkg-92 | Band 7.0 – 8.5 | Space and physics | table | problem and solution | an event | R2 |
| 93 | test-pkg-93 | Band 7.0 – 8.5 | Cities and transport | mixed | two-part question | a past experience | R3 |
| 94 | test-pkg-94 | Band 7.0 – 8.5 | Language and communication | process | opinion (agree or disagree) | an activity or habit | R3 |
| 95 | test-pkg-95 | Band 7.0 – 8.5 | Technology and computing | map | discuss both views | a book, film or programme | R1 |
| 96 | test-pkg-96 | Band 7.0 – 8.5 | Economics and business | bar | advantages and disadvantages | a skill | R1 |
| 97 | test-pkg-97 | Band 7.0 – 8.5 | Environment and ecology | table | problem and solution | a person | R3 |
| 98 | test-pkg-98 | Band 7.0 – 8.5 | Psychology and behaviour | mixed | two-part question | a place | R3 |
| 99 | test-pkg-99 | Band 7.0 – 8.5 | Food and agriculture | process | opinion (agree or disagree) | an object | R1 |
| 100 | test-pkg-100 | Band 7.0 – 8.5 | Education and learning | map | discuss both views | an event | R1 |
| 101 | test-pkg-101 | Band 7.0 – 8.5 | Arts and culture | bar | advantages and disadvantages | a past experience | R2 |
| 102 | test-pkg-102 | Band 7.0 – 8.5 | Health and medicine | line | problem and solution | an activity or habit | R2 |
| 103 | test-pkg-103 | Band 7.0 – 8.5 | History and archaeology | table | two-part question | a book, film or programme | R3 |
| 104 | test-pkg-104 | Band 7.0 – 8.5 | Space and physics | mixed | opinion (agree or disagree) | a skill | R3 |
| 105 | test-pkg-105 | Band 7.0 – 8.5 | Cities and transport | process | discuss both views | a person | R1 |
| 106 | test-pkg-106 | Band 7.0 – 8.5 | Language and communication | map | advantages and disadvantages | a place | R1 |
| 107 | test-pkg-107 | Band 7.0 – 8.5 | Technology and computing | bar | problem and solution | an object | R2 |
| 108 | test-pkg-108 | Band 7.0 – 8.5 | Economics and business | line | two-part question | an event | R2 |
| 109 | test-pkg-109 | Band 7.0 – 8.5 | Environment and ecology | mixed | opinion (agree or disagree) | a past experience | R1 |
| 110 | test-pkg-110 | Band 7.0 – 8.5 | Psychology and behaviour | process | discuss both views | an activity or habit | R1 |
| 111 | test-pkg-111 | Band 7.0 – 8.5 | Food and agriculture | map | advantages and disadvantages | a book, film or programme | R2 |
| 112 | test-pkg-112 | Band 7.0 – 8.5 | Education and learning | bar | problem and solution | a skill | R2 |
| 113 | test-pkg-113 | Band 7.0 – 8.5 | Arts and culture | line | two-part question | a person | R3 |
| 114 | test-pkg-114 | Band 7.0 – 8.5 | Health and medicine | table | opinion (agree or disagree) | a place | R3 |
| 115 | test-pkg-115 | Band 7.0 – 8.5 | History and archaeology | mixed | discuss both views | an object | R1 |
| 116 | test-pkg-116 | Band 7.0 – 8.5 | Space and physics | process | advantages and disadvantages | an event | R1 |
| 117 | test-pkg-117 | Band 7.0 – 8.5 | Cities and transport | map | problem and solution | a past experience | R2 |
| 118 | test-pkg-118 | Band 7.0 – 8.5 | Language and communication | bar | two-part question | an activity or habit | R2 |
| 119 | test-pkg-119 | Band 7.0 – 8.5 | Technology and computing | line | opinion (agree or disagree) | a book, film or programme | R3 |
| 120 | test-pkg-120 | Band 7.0 – 8.5 | Economics and business | table | discuss both views | a skill | R3 |
