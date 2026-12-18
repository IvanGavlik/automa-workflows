---
name: automa-workflows
description: "Reads, explains, edits, debugs and reviews Automa (browser-automation extension) workflows exported as .json, and helps build new ones. Load when the task mentions Automa, an .automa.json file, workflow blocks, Automa's table or global data, JavaScript Code blocks inside Automa, scheduling browser automations, or when a workflow in this repo's jobs/ folder must be changed."
metadata:
  type: internal
---

# Automa workflows

Automa is a browser extension where a workflow is a graph of blocks. Claude
cannot run it: the person exports, imports, runs and reads logs. Claude's job
is to explain, edit the exported JSON safely, and interpret what the person
reports back.

This skill carries method, not facts about any one site. Workflows already
built live in `jobs/` in this repo; read them for patterns that worked before
designing anything new, and take structure from them, not their selectors,
URLs or IDs.

## Reference files

- `references/concepts-and-sources.md` — load before explaining how a block,
  variable, table or loop behaves, and before answering from memory about an
  Automa feature: it says where the authoritative documentation and source
  are and which claims were exercised in practice.
- `references/workflow-json.md` — load before reading or editing any
  exported workflow file.
- `scripts/automa_check.py` — run `summary` to read a workflow and `check`
  before handing any edited file back (commands below).

## Rules that apply every time

1. **Automa's format and block set change between versions.** Read the
   file's `extVersion` first, and treat anything not seen in a real export
   or in the source as unverified. Confirm a block's fields against a block
   of that type already present in an export, or against `tasks` in
   `src/utils/shared.js` in the Automa repository, never from memory.
2. **Look before editing.** `python3 -I scripts/automa_check.py summary FILE`
   shows the graph, columns and blocks. A minified one-line JSON file is not
   readable any other way.
3. **Never overwrite the only copy.** Write the edit to a new file name
   (`NAME.edit.json`), run `check`, hand it over, and replace the original
   only after the person has imported it and a test run behaved.
4. **Keep edits minimal.** Change fields in place. Do not delete, rename or
   regenerate block IDs; every edge refers to them by ID and by handle name.
   For large structural changes, say that rebuilding in the editor is safer
   than hand-editing JSON.
5. **No secrets in a workflow file.** Tokens, API keys, passwords and cookies
   must not be written into it; `check` fails on the ones it can recognise,
   including `settings.aipowerToken`. Identifiers that are not secret but are
   specific (a spreadsheet ID) belong in Global data when the repo is shared.
6. **Test small before the full run.** Give the person a cheap test first
   (cap the loop at two iterations, point at a scratch sheet), name what to
   look at in the run log, and only then remove the cap.
7. **State what you could not verify.** Claude cannot see the live page or
   the run. When a selector, delay or page behaviour is assumed, say so and
   ask for the run log, the element's outer HTML, or a screenshot.

## Edit procedure

1. `summary` the file; restate in one or two sentences what the workflow does.
2. Say what will change and why, in terms of blocks (by `description` or ID).
3. Edit a copy by loading the JSON, changing fields, and dumping it
   compactly (`separators=(',', ':')`, `ensure_ascii=False`), which is how
   Automa writes it. Do not hand-edit a one-line 10 KB file with text
   replacement.
4. `python3 -I scripts/automa_check.py check NEW.json` — fix every FAIL;
   read every WARN and either fix it or say why it stays.
5. Hand over: the new file path, the list of changed blocks, the test to run,
   and what a good result looks like.
6. After the person reports the run, update the repo copy and commit it only
   when they confirm it worked.

## Commands

```bash
python3 -I skills/automa-workflows/scripts/automa_check.py summary "jobs/<file>.json"
python3 -I skills/automa-workflows/scripts/automa_check.py check   "jobs/<file>.json"
```

`check` exits 1 on any FAIL, 0 otherwise. It reads the file and never
modifies it.

## Generic pitfalls (exercised in practice)

- A **variable keeps only its latest value**. Anything collected across
  loop iterations or pages must go into the **table** (a block's "insert to
  table" setting with a defined column), not a variable.
- Pagination and "open category" links on server-rendered pages are often
  `javascript:` links. A plain Click block may select the element and do
  nothing; run the click from a JavaScript Code block in the page context
  (`element.click()`), then wait for the reload.
- A JavaScript Code block never finishes until it calls `automaNextBlock()`.
  Values it hands to later blocks go through `automaSetVariable(name, value)`.
- After any action that reloads or navigates, the next block needs a delay
  or a "wait for selector"; otherwise it runs against the old page.
- A loop is a connection back to an earlier block plus a Conditions block
  whose fallback output leaves the loop. Nothing else stops it.
- Export once at the end of the loop, not per iteration, when the target is
  a spreadsheet.
- Appending to a spreadsheet adds rows on every run; plan deduplication
  before scheduling a daily run.

Re-verify any of these against the person's installed version when a run
disagrees with them.
