# Exported workflow JSON

Load before reading or editing an exported workflow file.

Everything here was read from real exports unless marked **[unexercised]**.
Re-derive from the file in front of you; versions differ (check `extVersion`).

## Contents

- Top level
- Blocks (nodes)
- Edges
- Table
- Settings and secrets
- Safe editing recipe
- Things the checker cannot see

## Top level

A single JSON object, written minified on one line by the extension:

| Key | Meaning |
|---|---|
| `extVersion`, `version` | extension version that wrote it |
| `name`, `icon`, `description` | metadata |
| `table` | array of column definitions (below) |
| `drawflow` | the graph: `nodes`, `edges`, plus editor view state (`position`, `viewport`, `zoom`) |
| `settings` | run settings (error handling, logging, context, token field) |
| `globalData` | a **string** holding JSON text, not an object |
| `includedWorkflows` | workflows bundled for `execute-workflow` blocks |

## Blocks (nodes)

`drawflow.nodes[]` entries:

- `id`: unique string. Trigger ids may end with `-`; do not "tidy" them.
- `label`: the block type (`trigger`, `new-tab`, `javascript-code`,
  `attribute-value`, `get-text`, `delay`, `conditions`, `google-sheets`, ...).
- `type`: editor component (`BlockBasic`, `BlockDelay`, `BlockConditions`).
  It is not the same thing as `label`; copy both from an existing block of
  that type.
- `position`: `{x, y}` for the canvas only.
- `data`: the block's settings. Always has `disableBlock`; `description` is
  the human label shown on the canvas and the best handle for finding a block.

Field notes by block (field names as seen):

- **trigger**: `data.type` (`manual` seen), plus schedule/shortcut fields
  present but inactive.
- **new-tab**: `url`, `waitTabLoaded`, `onError` object.
- **javascript-code**: `code` (a string with `\n` escapes), `context`
  (`website`), `timeout`.
- **attribute-value**: `selector`, `findBy` (`cssSelector`), `attributeName`,
  `multiple`, `waitForSelector`, `waitSelectorTimeout`, `saveData`,
  `dataColumn` (a column **ID**, not its name), `assignVariable`,
  `variableName`.
- **get-text**: same selector fields, `saveData`, `dataColumn` (column ID).
- **delay**: `time`, stored as a string of milliseconds.
- **conditions**: `data.conditions[]` is an array of paths; each path has an
  `id`, a `name`, and nested `conditions` made of `items`
  (value / compare / value triples, compare type such as `eq`). Each path's
  `id` appears in an edge handle (below).
- **google-sheets**: `type` (`append`), `spreadsheetId`, `range`,
  `dataFrom` (`data-columns`), `keysAsFirstRow`, `InsertDataOption`.
  `keysAsFirstRow: true` writes the column names as a row **every run**.

## Edges

`drawflow.edges[]` entries:

- `source`, `target`: block ids.
- `sourceHandle`: `<sourceId>-output-1` for ordinary blocks. For a
  Conditions block it is `<id>-output-<pathId>` per path, or
  `<id>-output-fallback`.
- `targetHandle`: `<targetId>-input-1`.
- `id`: composed from the above; `sourceX/Y`, `targetX/Y` are canvas
  geometry only.

A loop is an edge whose target is an earlier block. Handles must match the
source/target ids exactly; a mismatched handle imports silently as a
disconnected block **[unexercised]**.

## Table

`table[]`: `{ "id": "<short id>", "name": "<column name>", "type": "string" }`.
Blocks reference the **id**. Renaming a column (name only) is safe; deleting
a column or changing an id breaks every block that points to it.

## Settings and secrets

`settings` holds run behaviour (`onError`, `saveLog`, `execContext`,
`restartTimes`, ...) and a field named `aipowerToken` that must stay empty in
anything committed. `globalData` is plain text and is committed with the file.

## Safe editing recipe

```python
import json, sys
src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src, encoding="utf-8"))
nodes = {n["id"]: n for n in d["drawflow"]["nodes"]}
# ... change fields on nodes[...]["data"] ...
json.dump(d, open(dst, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
```

Run it with `python3 -I script.py SRC DST` from a directory that does not
contain the workflow file's neighbours, then `automa_check.py check DST`.
Adding a block means: a new unique `id`, a node copied from an existing
block of the same type with fresh `id`, and edges whose handles embed the new
id. Importing a hand-added block **[unexercised]**; ask the person to
confirm it appears connected on the canvas before the first run.

## Things the checker cannot see

- Whether a selector matches the live page.
- Whether a delay is long enough.
- Whether the target spreadsheet has the expected headers or permissions.
- Whether the block fields are valid for the installed version beyond the
  ones it compares with the file's own blocks.
