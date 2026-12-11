/* FixiFax — status page. Component status comes from /status/status.json (edited by the
   operations team); the "Website & contact form" row is checked live from the browser. */
(function () {
  'use strict';

  var LABELS = {
    operational: 'Operational',
    degraded: 'Degraded performance',
    partial_outage: 'Partial outage',
    major_outage: 'Major outage',
    maintenance: 'Under maintenance',
    unknown: 'Unknown'
  };
  var SEVERITY = { operational: 0, maintenance: 1, degraded: 2, partial_outage: 3, major_outage: 4, unknown: 2 };

  var banner = document.getElementById('status-banner');
  if (!banner) return;
  var list = document.getElementById('status-list');
  var headline = document.getElementById('status-headline');
  var updated = document.getElementById('status-updated');
  var incidentsBox = document.getElementById('status-incidents');

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function row(name, status, note) {
    var li = el('li', 'status-item');
    var left = el('div', 'status-name');
    left.appendChild(el('span', '', name));
    if (note) left.appendChild(el('small', 'status-note', note));
    var pill = el('span', 'status-pill status-' + status, LABELS[status] || LABELS.unknown);
    li.appendChild(left);
    li.appendChild(pill);
    return li;
  }

  function fmt(iso) {
    var d = new Date(iso);
    if (isNaN(d)) return '';
    return d.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
  }

  var siteCheck = fetch('/api/health.php', { cache: 'no-store', headers: { Accept: 'application/json' } })
    .then(function (r) {
      return r.json().then(function (d) { return r.ok && d && d.ok ? 'operational' : 'degraded'; });
    })
    .catch(function () { return 'degraded'; });

  var data = fetch('/status/status.json', { cache: 'no-store' })
    .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });

  Promise.all([data, siteCheck]).then(function (res) {
    var d = res[0], site = res[1];
    var components = (d.components || []).map(function (c) {
      return { name: c.name, status: LABELS[c.status] ? c.status : 'unknown', note: c.note || '' };
    });
    components.push({ name: 'Website & contact form', status: site, note: 'Checked live from your browser' });

    list.innerHTML = '';
    var worst = 'operational';
    components.forEach(function (c) {
      list.appendChild(row(c.name, c.status, c.note));
      if (SEVERITY[c.status] > SEVERITY[worst]) worst = c.status;
    });

    banner.setAttribute('data-state', worst);
    headline.textContent = worst === 'operational' ? 'All systems operational'
      : worst === 'maintenance' ? 'Scheduled maintenance in progress'
      : worst === 'major_outage' ? 'Major outage — we are working on it'
      : 'Some systems are affected';
    updated.textContent = d.updated ? 'Last updated ' + fmt(d.updated) : '';

    incidentsBox.innerHTML = '';
    var incidents = d.incidents || [];
    if (!incidents.length) {
      incidentsBox.appendChild(el('p', 'incident-empty', 'No incidents reported.'));
    } else {
      incidents.forEach(function (inc) {
        var card = el('article', 'incident');
        card.appendChild(el('h3', '', inc.title || 'Incident'));
        var meta = el('p', 'incident-meta', [inc.status ? inc.status : '', inc.started ? 'Started ' + fmt(inc.started) : '', inc.resolved ? 'Resolved ' + fmt(inc.resolved) : ''].filter(Boolean).join(' · '));
        card.appendChild(meta);
        (inc.updates || []).forEach(function (u) {
          var p = el('p', 'incident-update');
          if (u.time) p.appendChild(el('strong', '', fmt(u.time) + ' — '));
          p.appendChild(document.createTextNode(u.text || ''));
          card.appendChild(p);
        });
        incidentsBox.appendChild(card);
      });
    }
  }).catch(function () {
    banner.setAttribute('data-state', 'unknown');
    headline.textContent = 'Status information is temporarily unavailable';
    updated.textContent = 'Please try again shortly, or contact sales@ixitek.com.';
  });
})();
