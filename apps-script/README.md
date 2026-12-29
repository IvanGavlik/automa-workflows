# apps-script

`append-rows.gs` is a small Google Apps Script web app that appends scraped
rows to the HZZ spreadsheet.

## Which jobs use it

All fifteen jobs in `../jobs/`. Each ends with an HTTP Request block that POSTs
its rows here, with its own tab name:

| Job | Tab |
|---|---|
| `HZZ daily jobs` | `Sheet1` |
| `HZZ-daily-ekonomisti` | `HZZ-ekonomisti` |
| `HZZ-daily-trgovci` | `HZZ-trgovci` |
| `hzz-daily-director` | `HZZ-direktori` |
| `selekcija-gov-daily` | `selekcija-gov` (columns `title,location,link`) |
| `PGZ-natjecaji-daily` | `PGZ` (columns `title,type,published,deadline,body,link`) |
| `Grad-Rijeka-natjecaji-daily` | `Grad-Rijeka` (`title,link`; first listing page only) |
| `KD-cistoca-natjecaji-daily` | `KD-cistoca` (`title,link`) |
| `Uniri-natjecaji-daily` | `Sveucilite` (columns `title,link,date`; current and previous month) |
| `Autotrolej-natjecaji-daily` | `autotrolej` (columns `title,link,date`; date is the page's last update) |
| `Rijeka-plus-natjecaji-daily` | `Rijeka-plus` (`title` only) |
| `Euremotejobs-daily` | `EuropeanRemote-2` (`posted,title,company,countries,croatia,salary,link`; jobs from today and yesterday, repeats not removed) |
| `EURES-daily` | `EURES` (`title,link,flag`; search results from the last day, repeats not removed) |
| `GermanTechJobs-remote-daily` | `germantechjobs` (`title,link,ad`, where `ad` is `yes` for training ads; remote jobs with the English filter, repeats not removed). Scheduled daily at 09:00 |
| `Arbeitnow-remote-daily` | `arbeitnow` (`title,link`; remote and English-speaking jobs from today and yesterday, repeats not removed). Scheduled daily at 09:00 |

## What it does

Receives `{"tab": "...", "rows": [{"title": "...", "link": "..."}]}` and
appends the rows to that tab. It writes a `title,link` header if the tab is
empty, skips blank rows, and returns `{ok, appended, firstRow}` or an error.
It can only append, only to the fifteen tabs above, and at most 2000 rows per
call. Column order per tab is set in `TAB_COLUMNS` (default `title,link`).

## Problem it solves

Automa's built-in Google Sheets block sends data through `api.automa.site`.
On 2026-12-19 that server's TLS certificate had expired
(`ERR_CERT_DATE_INVALID`), so every run failed with "Failed to fetch" and
nothing reached the sheet. This script bypasses it: Automa posts straight to
Google, with no Automa server, sign-in, or service-account sharing involved.

## Where it is installed

Inside the target Google Sheet (currently `hzz`), as a script bound to that
spreadsheet. It must be created from that sheet's own **Extensions -> Apps
Script** menu, not from script.google.com, because the script writes with
`SpreadsheetApp.getActive()`, which only works for a bound script. The tabs
named in `ALLOWED_TABS` must exist in that sheet.

## Install

1. Open the spreadsheet, then **Extensions -> Apps Script**.
2. Select everything in the editor (`Ctrl+A`), delete it, paste the contents
   of `append-rows.gs`, and save (`Ctrl+S`).
3. Click **Deploy -> New deployment**, then the gear next to "Select type" ->
   **Web app**. Set **Execute as: Me** and **Who has access: Anyone**, then **Deploy**.
4. Approve the permission prompt. If Google says the app is unverified, choose
   **Advanced -> Go to project** (it is your own script).
5. Copy the **Web app URL** (ends in `/exec`) and open it in a browser. You
   should see `{"ok":true,"service":"hzz append endpoint",...}`.
6. In each job file in `../jobs/`, set the HTTP Request block's `url` to that
   URL, then re-import the jobs into Automa (Automa keeps its own copy of each job).

## Update

After editing the script, use **Deploy -> Manage deployments -> pencil ->
Version: New version -> Deploy**. The URL stays the same, so nothing else
needs to change; just run the job again.

## If the URL changed (new deployment)

**Deploy -> New deployment** creates a new `/exec` URL. The jobs still point at
the old one (which keeps serving the old code), so:

1. Copy the new Web app URL and open it in a browser; expect `{"ok":true,...}`.
2. Put it in each job file in `../jobs/`: replace the old URL in the HTTP
   Request block's `url` in all fifteen files.
3. Re-upload (import) the fifteen files into Automa. Automa keeps its own copy,
   so editing the files on disk changes nothing until you re-import. Delete or
   overwrite the old copies so you do not run a stale job.
4. Run a job again and check **Log -> Data**: `sheetResponse` should show
   `"ok": true` with `appended` and `firstRow`, then check the tab in the sheet.
5. Optional: archive the old deployment under **Manage deployments** so
   nothing keeps posting to it.
6. Commit the updated job files.

## Moving to another spreadsheet

Repeat **Install** from the new sheet's **Extensions -> Apps Script**. The URL
changes, so update the fifteen jobs and re-import them. Make sure the new sheet
has the tabs listed in `ALLOWED_TABS`.

## Security

The URL is the only protection: anyone who has it can append rows to those
tabs (nothing more). Keep it private. Add a shared-secret check before
putting the jobs in a shared repo.
