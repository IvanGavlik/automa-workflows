# Automa concepts and where to read more

Load before explaining a block or feature, or before answering from memory
about what Automa can do.

Marker key: **[seen]** observed in a real export or run in this repo's
history; **[source]** read in the Automa source; **[unexercised]** described
by the project's docs or inferred, never run here. Unexercised items are
leads to verify, not facts. When you use one, report back what actually
happened so the marker can be promoted.

## Contents

- Mental model
- Data: variables, table, global data
- Templating
- Triggers and scheduling
- Block families
- JavaScript Code block
- Where the authoritative information is
- Re-verification

## Mental model

- A workflow is a directed graph: one Trigger block, then blocks connected
  by edges. Blocks have inputs and outputs; most have one of each. **[seen]**
- Loops are cycles in the graph (an edge back to an earlier block), or loop
  blocks (Loop Data, Loop Elements, Repeat Task, While Loop). **[seen]** for
  the cycle form; loop blocks **[unexercised]** here.
- Blocks with several exits (Conditions) expose one output per path plus a
  `fallback` output. **[seen]**
- A workflow runs inside the browser. It uses the browser's logged-in
  sessions, and only runs while the browser is open. **[seen]**
- The extension has no server side: scheduling is the extension's own
  scheduler. **[unexercised]** for reliability when the browser is closed.

## Data: variables, table, global data

- **Variables**: named values set by blocks ("assign to variable") or by
  JavaScript. Each assignment replaces the previous value. **[seen]**
- **Table**: named columns defined on the workflow (each with an ID and a
  type). Blocks "insert to table" into a column; rows accumulate across the
  run, across loop iterations and pages. Exporting blocks (Google Sheets,
  export data) read the table. **[seen]**
- **Global data**: a JSON object stored with the workflow, readable in
  templates; the place for constants shared across blocks. **[seen]** as a
  field in the export; use in templates **[unexercised]**.
- When a block reads a list (the block's "multiple" option) and inserts it
  to one column, each element becomes a row; two such blocks over the same
  elements in the same order line up row by row. **[seen]**

## Templating

Block text fields accept `{{ ... }}` expressions, for example
`{{variables.name}}`. **[seen]** for `variables`. Others the docs describe
(`globalData`, `loopData`, date helpers) are **[unexercised]**; the
implementation is under `src/workflowEngine/templating/` in the source.

## Triggers and scheduling

The Trigger block has a `type`. `manual` **[seen]**. The source and docs list
others (schedule by interval/time/days/date, keyboard shortcut, context menu,
visiting a URL, on browser startup, element observation) **[unexercised]**;
their field names are in the Trigger block's defaults, which an export
already carries (`interval`, `time`, `days`, `date`, `shortcut`, `url`, ...).
To schedule a workflow, change the trigger type in the editor and read the
resulting export for the exact fields before scripting any change.

## Block families

Block type names are the `label` in exports and the keys of `tasks` in
`src/utils/shared.js`; handlers live in
`src/workflowEngine/blocksHandler/handler*.js`. Seen in exports in this repo:
`trigger`, `new-tab`, `javascript-code`, `attribute-value`, `get-text`,
`delay`, `conditions`, `google-sheets`. **[seen]** The source also lists
handlers for: click/forms/hover and other element interactions, loops, tab
and window control, cookies, clipboard, screenshots, notifications,
webhooks, data mapping/sorting, Google Drive and Sheets, `execute-workflow`
(call another workflow), block groups and packages, and an AI workflow
handler. **[source]**, **[unexercised]**. Open the handler file to see what a
block really does before relying on it.

## JavaScript Code block

- Fields seen: `code`, `context` (`website` runs in the page, which is what
  page functions and `document` need), `timeout`, `runBeforeLoad`,
  `preloadScripts`. **[seen]**
- Helpers available inside the code: `automaNextBlock()` (required to
  finish) and `automaSetVariable(name, value)`. **[seen]** Others may exist
  in the installed version; check `handlerJavascriptCode.js` and the docs.
- Page security policies can block injected code **[unexercised]**; if
  `automaNextBlock` or a page function is "not defined", suspect the wrong
  `context` first.

## Where the authoritative information is

| Need | Where | Status |
|---|---|---|
| Source, issues, releases | `https://github.com/AutomaApp/automa` | reachable |
| Block definitions and default field values | `src/utils/shared.js`, export `tasks` | read |
| What a block does at run time | `src/workflowEngine/blocksHandler/handler<Name>.js` | read |
| Template expressions | `src/workflowEngine/templating/` | listed |
| Official docs | `https://docs.goautoma.com` (older `docs.automa.site` redirects there) | host reachable |
| Shared workflows | `https://www.goautoma.com/marketplace` | host reachable |

Docs notes: the docs site is a client-rendered app that answers HTTP 200 for
any path, so a status code proves nothing about a page; open the site from
its root in a browser and navigate, or read the source instead. Individual
doc page paths were **not** verified.

Reading source without cloning:

```bash
gh api repos/AutomaApp/automa/contents/src/utils/shared.js -H 'Accept: application/vnd.github.raw' > shared.js
gh api repos/AutomaApp/automa/contents/src/workflowEngine/blocksHandler --jq '.[].name'
```

Use a scratch directory for the downloaded file, not the repo.

## Re-verification

- Installed version: the `extVersion` field of any export.
- Latest released version: `gh api repos/AutomaApp/automa/releases/latest --jq .tag_name`.
  A store build can be newer than the latest GitHub release, so a mismatch is
  normal; a block field missing from the source is the signal to check the
  `main` branch instead of the release tag.
- If a path above stops resolving, search the repository tree for the
  constant `export const tasks` rather than trusting this list.
