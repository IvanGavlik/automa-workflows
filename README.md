# automa-workflows

Browser automations built with [Automa](https://github.com/AutomaApp/automa), a
low-code browser extension where a task is a graph of connected blocks.

## Layout

```
jobs/     exported workflows (.automa.json), one file per automation
skills/   Claude Code skill for reading, editing and checking those files
```

## Use a workflow

1. Install the Automa extension in Chrome or Firefox.
2. In Automa open **Workflows → Import** and choose the `.json` file.
3. Open the workflow and reconnect your Google account in the Google Sheets
   block (the connection is not stored in the file).
4. Run it once by hand and check the run's **Log → Data** tab before
   scheduling it.

## Update a workflow

1. Change it in the Automa editor.
2. Export it (the `⋮` menu on the workflow, then **Export**) and replace the file in `jobs/`.
3. Check it, then commit:

```bash
python3 -I skills/automa-workflows/scripts/automa_check.py check "jobs/<file>.json"
```

`check` fails on broken connections, missing table columns, JavaScript blocks
that never call `automaNextBlock()`, and secrets. It never modifies the file.

## Claude skill

`skills/automa-workflows/` teaches Claude how Automa works and how to edit
exported workflows safely. Copy or link it into `~/.claude/skills/` to use it
from any project.

## Notes

- Do not commit tokens or API keys. The workflow file holds its settings in
  plain text.
- `PGZ-natjecaji-daily` does not scrape the page: pgz.hr fills its list through an
  AJAX call (`admin-ajax.php`, `action=natjecaji_page`), which the job calls
  directly for the current and previous month. If the site changes that call,
  the job sends nothing and reports the reason in `scrapeError`.
- Automa's file format can change between versions; the exporting version is
  in the `extVersion` field.
