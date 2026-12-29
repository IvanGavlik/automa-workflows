/**
 * Append-only endpoint for the Automa HZZ jobs.
 *
 * Bound to the spreadsheet (Extensions -> Apps Script). Deploy as a web app:
 *   Execute as: Me      Who has access: Anyone
 * The deployment URL is what the jobs POST to, so treat it as private.
 *
 * Request body (text/plain containing JSON):
 *   { "tab": "HZZ-trgovci", "rows": [ {"title": "...", "link": "..."}, ... ] }
 * `rows` may also be an array of arrays.
 *
 * selekcija-gov rows are {title, location, link}; PGZ rows are
 * {title, type, published, deadline, body, link}; EuropeanRemote-2 rows are
 * {posted, title, company, countries, croatia, salary, link}; germantechjobs rows are
 * {title, link, ad}; the other tabs {title, link}.
 * It can only append to the tabs listed in ALLOWED_TABS, never edits or
 * deletes, and rejects more than MAX_ROWS rows per call.
 */
var ALLOWED_TABS = ['Sheet1', 'HZZ-ekonomisti', 'HZZ-trgovci', 'HZZ-direktori', 'selekcija-gov', 'PGZ', 'Grad-Rijeka', 'KD-cistoca', 'Sveucilite', 'autotrolej', 'Rijeka-plus', 'EuropeanRemote-2', 'EURES', 'germantechjobs', 'arbeitnow'];
var COLUMNS = ['title', 'link'];
// Tabs with their own column order; every other tab uses COLUMNS.
var TAB_COLUMNS = {
  'selekcija-gov': ['title', 'location', 'link'],
  'PGZ': ['title', 'type', 'published', 'deadline', 'body', 'link'],
  'Sveucilite': ['title', 'link', 'date'],
  'autotrolej': ['title', 'link', 'date'],
  'Rijeka-plus': ['title'],
  'EuropeanRemote-2': ['posted', 'title', 'company', 'countries', 'croatia', 'salary', 'link'],
  'EURES': ['title', 'link', 'flag'],
  'germantechjobs': ['title', 'link', 'ad']
};
// Automa may key table rows by column id instead of column name.
var COLUMN_IDS = ['ncayG', 'rMfqS'];
var MAX_ROWS = 2000;

function doPost(e) {
  try {
    var body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    if (ALLOWED_TABS.indexOf(body.tab) === -1) {
      return json_({ ok: false, error: 'tab not allowed: ' + body.tab });
    }
    var rows = body.rows;
    if (!Array.isArray(rows)) {
      return json_({ ok: false, error: 'rows must be an array, got ' + typeof rows });
    }
    if (rows.length === 0) return json_({ ok: false, error: 'no rows received' });
    if (rows.length > MAX_ROWS) {
      return json_({ ok: false, error: 'too many rows: ' + rows.length });
    }

    var cols = TAB_COLUMNS[body.tab] || COLUMNS;
    var n = cols.length;
    var values = rows.map(function (r) {
      var out = [];
      for (var i = 0; i < n; i++) {
        var v = Array.isArray(r) ? r[i] : (r[cols[i]] != null ? r[cols[i]] : r[COLUMN_IDS[i]]);
        out.push(v == null ? '' : String(v));
      }
      return out;
    });
    var sample = JSON.stringify(rows[0] === undefined ? null : rows[0]).slice(0, 300);
    values = values.filter(function (v) { return v.join('') !== ''; });
    if (values.length === 0) {
      return json_({ ok: false, error: 'all ' + rows.length + ' rows were empty', sample: sample });
    }

    var lock = LockService.getScriptLock();
    lock.waitLock(30000);
    try {
      var sheet = SpreadsheetApp.getActive().getSheetByName(body.tab);
      if (!sheet) return json_({ ok: false, error: 'tab not found: ' + body.tab });
      var last = sheet.getLastRow();
      if (last === 0) {
        sheet.getRange(1, 1, 1, n).setValues([cols]);
        last = 1;
      }
      sheet.getRange(last + 1, 1, values.length, n).setValues(values);
      return json_({ ok: true, appended: values.length, tab: body.tab, firstRow: last + 1, sample: sample });
    } finally {
      lock.releaseLock();
    }
  } catch (err) {
    return json_({ ok: false, error: String(err), stack: String(err && err.stack).slice(0, 400) });
  }
}

// Open the deployment URL in a browser to check it is live.
function doGet() {
  return json_({ ok: true, service: 'hzz append endpoint', tabs: ALLOWED_TABS });
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
