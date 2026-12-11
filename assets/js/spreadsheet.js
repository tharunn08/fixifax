/* FixiFax — number → URL spreadsheet checker. Runs entirely in the browser. */
(function () {
  'use strict';

  var tool = document.getElementById('sheet-tool');
  if (!tool) return;
  var fileInput = document.getElementById('sheet-file');
  var text = document.getElementById('sheet-text');
  var results = document.getElementById('sheet-results');
  var summary = document.getElementById('sheet-summary');
  var tbody = document.getElementById('sheet-rows');
  var download = document.getElementById('sheet-download');
  var checkedRows = [];

  var SAMPLE = 'fax_number,webhook_url\n+1 (555) 010-2020,https://api.yourapp.com/fax/inbound/billing\n+15550102021,https://api.yourapp.com/fax/inbound/referrals\n5550102022,https://api.yourapp.com/fax/inbound/records\n+15550102021,http://api.yourapp.com/fax/inbound/duplicate';

  /* RFC 4180 CSV parser (quotes, commas, CRLF). Also accepts ; or tab separated files. */
  function parseCSV(input) {
    var src = input.replace(/^﻿/, '');
    var firstLine = src.split(/\r?\n/)[0] || '';
    var sep = (firstLine.match(/;/g) || []).length > (firstLine.match(/,/g) || []).length ? ';'
      : (firstLine.indexOf('\t') !== -1 && firstLine.indexOf(',') === -1 ? '\t' : ',');
    var rows = [], row = [], field = '', inQuotes = false;
    for (var i = 0; i < src.length; i++) {
      var ch = src[i];
      if (inQuotes) {
        if (ch === '"') {
          if (src[i + 1] === '"') { field += '"'; i++; } else { inQuotes = false; }
        } else { field += ch; }
      } else if (ch === '"') { inQuotes = true; }
      else if (ch === sep) { row.push(field); field = ''; }
      else if (ch === '\n' || ch === '\r') {
        if (ch === '\r' && src[i + 1] === '\n') i++;
        row.push(field); rows.push(row); row = []; field = '';
      } else { field += ch; }
    }
    if (field !== '' || row.length) { row.push(field); rows.push(row); }
    return rows.filter(function (r) { return r.some(function (c) { return c.trim() !== ''; }); });
  }

  function checkNumber(raw) {
    var v = raw.trim();
    if (!v) return { value: '', error: 'Fax number is missing' };
    var cleaned = v.replace(/[\s().\-\/]/g, '');
    if (/^00\d+$/.test(cleaned)) cleaned = '+' + cleaned.slice(2);
    if (/^\+\d{8,15}$/.test(cleaned)) return { value: cleaned };
    if (/^\d{10}$/.test(cleaned)) return { value: cleaned, warning: 'Add the country code, e.g. +1' + cleaned + ' for the US' };
    if (/^\d{11,15}$/.test(cleaned)) return { value: '+' + cleaned, warning: 'Assumed international format: +' + cleaned };
    return { value: v, error: 'Not a valid fax number' };
  }

  function checkUrl(raw) {
    var v = raw.trim();
    if (!v) return { value: '', error: 'Webhook URL is missing' };
    var u;
    try { u = new URL(v); } catch (e) { return { value: v, error: 'Not a valid URL' }; }
    if (u.protocol !== 'https:') return { value: v, error: 'Must start with https://' };
    if (u.username || u.password) return { value: v, error: 'Remove the username/password from the URL' };
    if (/^(localhost|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(u.hostname)) return { value: v, error: 'Must be a public address, not a local one' };
    if (v.length > 2048) return { value: v, error: 'URL is too long' };
    return { value: u.href };
  }

  function run(input) {
    var rows = parseCSV(input);
    tbody.innerHTML = '';
    checkedRows = [];
    if (!rows.length) {
      results.hidden = false;
      summary.className = 'result-summary is-error';
      summary.textContent = 'No rows found. Add at least one fax number and URL.';
      download.disabled = true;
      return;
    }
    var start = 0, numCol = 0, urlCol = 1;
    var head = rows[0].map(function (c) { return c.trim().toLowerCase(); });
    if (head.some(function (c) { return /number|fax|did|phone|url|webhook|endpoint/.test(c); })) {
      start = 1;
      head.forEach(function (c, i) {
        if (/url|webhook|endpoint/.test(c)) urlCol = i;
        else if (/number|fax|did|phone/.test(c)) numCol = i;
      });
    }
    var seen = {}, ok = 0, warn = 0, bad = 0;
    for (var r = start; r < rows.length; r++) {
      var n = checkNumber(rows[r][numCol] || '');
      var u = checkUrl(rows[r][urlCol] || '');
      var problems = [], notes = [];
      if (n.error) problems.push(n.error);
      if (u.error) problems.push(u.error);
      if (!n.error && seen[n.value]) problems.push('Duplicate of row ' + seen[n.value]);
      if (!n.error && !seen[n.value]) seen[n.value] = r + 1;
      if (n.warning) notes.push(n.warning);
      var state = problems.length ? 'error' : (notes.length ? 'warning' : 'ok');
      if (state === 'error') bad++; else if (state === 'warning') warn++; else ok++;
      checkedRows.push({ number: n.value, url: u.value, state: state });

      var tr = document.createElement('tr');
      tr.className = 'row-' + state;
      [String(r + 1), n.value, u.value].forEach(function (t) {
        var td = document.createElement('td'); td.textContent = t; tr.appendChild(td);
      });
      var res = document.createElement('td');
      var pill = document.createElement('span');
      pill.className = 'tag ' + (state === 'error' ? 'tag-red' : state === 'warning' ? 'tag-amber' : 'tag-green');
      pill.textContent = state === 'error' ? 'Fix needed' : state === 'warning' ? 'Check' : 'OK';
      res.appendChild(pill);
      if (problems.length || notes.length) {
        var msg = document.createElement('div');
        msg.className = 'row-msg';
        msg.textContent = problems.concat(notes).join('. ');
        res.appendChild(msg);
      }
      tr.appendChild(res);
      tbody.appendChild(tr);
    }
    var total = ok + warn + bad;
    results.hidden = false;
    summary.className = 'result-summary ' + (bad ? 'is-error' : warn ? 'is-warning' : 'is-ok');
    summary.textContent = total + ' row' + (total !== 1 ? 's' : '') + ' checked: ' + ok + ' OK, ' + warn + ' to check, ' + bad + ' to fix.' +
      (bad ? ' Fix the red rows, then check again.' : ' Ready to download and send.');
    download.disabled = bad > 0 || total === 0;
  }

  document.getElementById('sheet-check').addEventListener('click', function () { run(text.value); });
  document.getElementById('sheet-sample').addEventListener('click', function () { text.value = SAMPLE; run(SAMPLE); });
  fileInput.addEventListener('change', function () {
    var f = fileInput.files && fileInput.files[0];
    if (!f) return;
    if (f.size > 5 * 1024 * 1024) { text.value = ''; run(''); summary.textContent = 'That file is larger than 5 MB. Split it into smaller files.'; return; }
    var reader = new FileReader();
    reader.onload = function () { text.value = String(reader.result || ''); run(text.value); };
    reader.readAsText(f);
  });
  download.addEventListener('click', function () {
    var esc = function (v) { return /[",\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    var csv = 'fax_number,webhook_url\r\n' + checkedRows.filter(function (r) { return r.state !== 'error'; })
      .map(function (r) { return esc(r.number) + ',' + esc(r.url); }).join('\r\n') + '\r\n';
    var blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'fixifax-number-map.csv';
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
  });
})();
