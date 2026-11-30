---
name: data-pipeline-diagram
description: >-
  Use when someone wants a picture of how a table, view, model or dataset is built from its
  sources, or says "data pipeline diagram", "data diagram", "source to target diagram", "diagram this pipeline",
  "draw the sources and the target", "lineage diagram", "show me where this table comes from",
  "map the joins", "build order", or "left to right diagram".
---

# Data Pipeline Diagram

Turn a short JSON spec into a diagram of how a table is built, read left to right in build
order, with one fixed layout, so every pipeline reads the same way and is easy to explain to
someone else. The layout, colours and line drawing are frozen in `template.html`; you write only
the spec. `scripts/build.py` validates the spec and builds nothing until every required part
is there.

## When to use

- The user asks to diagram, map or picture how a target object is built from its sources.
- They want to review or present which tables are built first, which tables feed other
  tables, how they join, and what was left out.

The diagram describes the build. Changing the build is a separate task.

## What the diagram is

Top to bottom:

1. **Title line** with the as-of date, then a legend of the join keys as coloured chips, and
   the note.
2. **The map**, one column per build step, read left to right. A table that reads no other
   card is step 1. Every other card sits one step after the latest card it reads, so the
   target lands after everything it needs, and a table built from the target lands after it.
   Each column is centred against the tallest. A closed card shows its build order number,
   name, count, a one-line "Built from" and one chip per join key. The arrow sits on the side
   the data moves: "→ account id ×4" is a key the card reads on, from the left; on a starting
   table, "account id →" is a key other cards read it on, to the right. The target card is blue
   and shows its grain. Click a card and it opens in place, growing down
   its column to show the object as stored, "Built from" in full, the note, one chip per read
   ("Subscriptions · subscription id"), then Selected, Filter and Transform. The target opens
   to its object, read chips, note, columns and notes.
3. **Lines** from each card to the cards that read it, ending in an arrowhead on the reader,
   coloured by join key. A read with no key (a union, a roll-up of a whole table) is grey and a
   little thicker. Reads that share a source and key, or a reader and key, are drawn as one
   branching line. A line that spans several steps drops to its own lane just under the
   columns it passes, then comes back up to the reader.
4. **Expand all**, a small button at the right of the legend line, opens every card at once
   and then reads "Collapse all". Use it before a screenshot or PDF so the page carries every
   detail. Printing makes one page the size of the whole diagram, so a wide map is not cut.
5. **Exclusions**: whole sources left out, each with its reason, then "Found, not yet in the
   target" when there are candidates.

Every card starts closed, so the whole map usually fits one screen, and its lines stay on its
header when it opens. Opening a card grows its column downward; every column keeps its
width and the other columns stay where they are. Hovering or focusing a card fades every
line that does not touch it. When the window is too narrow for every step, the
map scrolls sideways and "Scroll sideways for all N steps" shows beside Expand all, so
capture a wide build from a wide window.

## The spec

| Field | Required | What to write |
|---|---|---|
| `title`, `as_of` | yes | Diagram name; the date the diagram describes the build as of, as `YYYY-MM-DD`. |
| `note` | no | One line after the key legend: abbreviations, what the counts refer to. |
| `keys[]` | when any read has `on` | `id` (lowercase), `label` in plain words, `color`. |
| `tables[]` | yes | Every card except the target, in the order the build makes them. Cards in the same step keep this order, top to bottom. |
| `target` | yes | `name`, `object`, `reads[]`, `columns` as `["name", "meaning"]` pairs; optional `short`, `note`, `grain`, `notes[]`. |
| `exclusions` | yes | List of `{name, objects, reason, note?}`, or the string `"none considered"`. |
| `candidates[]` | no | Sources found but not used yet: `{name, objects, note?}`. |

A table card has `id`, `name`, `object`, `selected`, `filter` and `transform`, and optionally
`count`, `raw[]`, `note`, `non_database` and `reads[]`. A read is
`{"from": "<card id or target>", "on": "<key id>"}`.

How to fill them:

- **Which tables get a card.** Every table, view or model the build makes on its way to the
  target, plus any starting table you want to show as its own step. `id` is a short lowercase
  name other cards use to read it.
- **`reads`.** Open each card's build code and add one read per upstream table that is itself
  a card: in dbt, each `ref()` of a card; in plain SQL, each card named in a `FROM` or `JOIN`.
  `from` is that card's `id`, or `"target"` for a table built from the final table. `on` is
  the key this card takes from the card it reads and uses to find its own rows (an events
  card reads an employer card on employee ids, then looks up its raw events with them). When
  the join uses several columns, name the one that identifies the entity, or declare one
  combined key ("order id and ship date"). Leave `on` out when rows flow in without a key
  join: a union, or a roll-up of a whole table. A card that is unioned in and also checked on
  a key gets the one read without `on`; say the check in the reader's `transform` or the
  target's `notes`. A card with no reads is a starting table. Do not number the steps; the
  builder works them out from the reads.
- **`raw`.** Upstream objects that are not cards: the raw tables behind a view, and in dbt
  each `source()` and each `ref()` of a model that has no card. List the object the build
  reads directly (the staging view, when that is what the code names). Fully qualified, as
  stored. The map shows the part after the last dot,
  the full card shows the whole name.
- **`object`.** Copy the name from the build code or the warehouse catalog, fully qualified,
  spelled as stored. For a file, sheet or API, add `"non_database": "file"` (or `"API"`) and
  put the path or endpoint in `object`.
- **`keys`.** One per join key that some read uses. Give them colours in this order:
  `purple`, `teal`, `coral`, `pink`, `blue`, `amber`.
- **`selected`.** The columns read, in plain words.
- **`filter`.** The row filter in plain words, with any date windows. Write `"none"` when the
  build keeps every row, and `"not known"` when your source material does not say; list each
  `"not known"` in the hand-back.
- **`note`** (optional). One muted line under the object name, such as "table, one row per
  account" or "view".
- **`transform`.** What the card does to its rows: deduplicated, summed per order, one line
  per day.
- **`count`** (optional). Rows read and rows kept for the example entity, as `"14 → 6"`, or
  `"kept 6"` when only the kept rows are known. Leave it off when neither is known.
- **The target's own filters and guards** go in `target.notes`, since the target has no
  `filter` or `transform`.
- **`target.short`.** The word used in "Found, not yet in the timeline"; defaults to "target".
- **`exclusions`.** Whole sources considered and left out, each with the reason. A row filter
  belongs in that card's `filter`.
- Backticks in any text render as code.

The builder also refuses reads that go round in a loop, a table that nothing reads (unless it
is built from the target), and a key no read uses. Specs written for the old three-column
layout (`lookups`, `sources`, `uses`, `keys[].from`) get a hint on how to convert: put every
card in `tables` and turn each `uses` into `reads`.

## Build and show it

Save the spec beside the work, in a folder that holds working files that do not ship (for example a
gitignored `.planning/` folder in the project), as `<topic>-diagram.json`. Then:

```bash
python3 <skill-dir>/scripts/build.py <topic>-diagram.json --out <topic>-diagram.html
python3 <skill-dir>/scripts/build.py <topic>-diagram.json --fragment
```

`<skill-dir>` is the folder that holds this `SKILL.md`. The builder needs only Python 3, no
packages.

`--out` writes a standalone page that works offline, in light and dark. `--fragment` prints
the same diagram without the page wrapper, using the host's CSS variables. If the builder
lists problems, fix the spec and run it again; it builds only a complete spec.

To show it: when the session has an inline widget tool such as `mcp__visualize__show_widget`,
pass the `--fragment` output as the widget code. Otherwise open `<topic>-diagram.html` in a browser (`open` on macOS, `xdg-open` on Linux).
Build the standalone file in both cases, so the diagram outlives the chat.

## Example

Accounts are built first, subscriptions read them, invoices read subscriptions, and the
summary reads all three. The summary's read of accounts skips two steps, and subscriptions is
read by two cards.

```json
{
  "title": "Subscription summary",
  "as_of": "2026-11-15",
  "note": "Counts are for the example account.",
  "keys": [
    {"id": "account", "label": "account id", "color": "purple"},
    {"id": "subscription", "label": "subscription id", "color": "teal"}
  ],
  "tables": [
    {
      "id": "accounts",
      "name": "Accounts in scope",
      "count": "1 → 1",
      "object": "WAREHOUSE.CORE.ACCOUNTS",
      "note": "table, one row per account",
      "selected": "account id, country, sales region",
      "filter": "paying accounts, internal test accounts dropped",
      "transform": "none, one row per account"
    },
    {
      "id": "subscriptions",
      "name": "Subscriptions",
      "count": "6 → 3",
      "object": "WAREHOUSE.STAGING.STG_SUBSCRIPTIONS",
      "raw": ["APP_DB.PUBLIC.SUBSCRIPTIONS"],
      "note": "view",
      "reads": [{"from": "accounts", "on": "account"}],
      "selected": "plan, start date, end date, status",
      "filter": "trials dropped, accounts in scope only",
      "transform": "latest version of each subscription"
    },
    {
      "id": "invoices",
      "name": "Invoice totals",
      "count": "14 → 3",
      "object": "WAREHOUSE.INTERMEDIATE.INT_INVOICE_TOTALS",
      "raw": ["WAREHOUSE.RAW.INVOICES"],
      "reads": [{"from": "subscriptions", "on": "subscription"}],
      "selected": "amount, issued date, paid date, status",
      "filter": "issued since 1 January 2024, voided invoices dropped",
      "transform": "summed per subscription into billed, paid and overdue"
    }
  ],
  "target": {
    "name": "Subscription summary",
    "short": "summary",
    "object": "WAREHOUSE.MARTS.SUBSCRIPTION_SUMMARY",
    "note": "Rebuilt every night.",
    "grain": "one row per subscription.",
    "reads": [
      {"from": "subscriptions", "on": "subscription"},
      {"from": "invoices", "on": "subscription"},
      {"from": "accounts", "on": "account"}
    ],
    "columns": [
      ["subscription_id", "the subscription"],
      ["account_id", "who owns it"],
      ["country", "from the account"],
      ["plan", "current plan"],
      ["started_on", "first day billed"],
      ["billed_usd", "total invoiced, dollars"],
      ["paid_usd", "total paid, dollars"],
      ["overdue_usd", "unpaid past the due date"]
    ],
    "notes": ["Next, outside this picture: the finance dashboard reads this table."]
  },
  "exclusions": [
    {"name": "Refunds", "objects": ["WAREHOUSE.RAW.REFUNDS"], "reason": "already netted into invoice amounts."}
  ],
  "candidates": [
    {"name": "Product usage", "objects": ["WAREHOUSE.RAW.FEATURE_EVENTS"], "note": "Keyed by user; the user to account mapping is not built yet."}
  ]
}
```

## Hand-back message

- The paths of the spec and the HTML file, and whether it was also shown inline.
- Anything the spec records as `"not known"`, and any object name you could not confirm as
  stored.
- Findings about the build itself (a suspect filter, a source that looks missing), kept out
  of the diagram.
