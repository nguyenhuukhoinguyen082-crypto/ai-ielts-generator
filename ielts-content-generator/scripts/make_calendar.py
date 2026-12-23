#!/usr/bin/env python3
"""Write library/calendar-120.md: one slot per default day so 120 packages do not repeat in shape.

  make_calendar.py > ../library/calendar-120.md
"""
DOMAINS = ["Environment and ecology", "Health and medicine", "Technology and computing", "Education and learning",
           "Cities and transport", "Psychology and behaviour", "History and archaeology", "Economics and business",
           "Arts and culture", "Language and communication", "Food and agriculture", "Space and physics"]
CHARTS = ["bar", "line", "table", "mixed", "process", "map"]
T2 = ["opinion (agree or disagree)", "discuss both views", "advantages and disadvantages", "problem and solution", "two-part question"]
CUE = ["a person", "a place", "an object", "an event", "a past experience", "an activity or habit", "a book, film or programme", "a skill"]
RECIPES = {"R1": "5 tfng, 3 matching_headings, 3 sentence/summary, 2 mcq",
           "R2": "5 ynng, 4 matching_info, 4 summary/short_answer",
           "R3": "4 tfng, 3 mcq (1 may be multi_mcq), 3 short_answer, 3 sentence"}
def tier(d): return ["Band 5.5 – 6.5", "Band 6.0 – 7.0", "Band 6.5 – 7.5", "Band 7.0 – 8.5"][(d - 1) // 30]
rows = []
for d in range(1, 121):
    shift = (d - 1) // 12                      # every 12 days the chart and recipe cycles move on by one
    chart = CHARTS[((d - 1) + shift) % 6]
    recipe = ((d - 1) // 2 + shift) % 3 + 1
    rows.append(f"| {d} | test-pkg-{d:02d} | {tier(d)} | {DOMAINS[((d-1)*5) % 12]} | {chart} | {T2[(d+1) % 5]} | {CUE[(d-1) % 8]} | R{recipe} |")
print("""# 120-day default library plan (Reading, Writing, Speaking; no Listening)

Each row is a slot. The slot fixes the shape. The AI chooses the specific topic inside the domain, and that topic must not appear in `usedTopics`.

`id` is `test-pkg-NN` and `testNumber` is the day. Change both if the app already numbers its tests another way.

## Reading recipes

| Recipe | Mix of 13 questions |
|---|---|
""" + "\n".join(f"| {k} | {v} |" for k, v in RECIPES.items()) + """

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
|---|---|---|---|---|---|---|---|""")
print("\n".join(rows))
