/* FixiFax — contact form (Contact Sales page). Works without JavaScript too:
   the form then posts normally and the server redirects to /contact/thank-you/. */
(function () {
  'use strict';

  var form = document.getElementById('contact-form');
  if (!form) return;

  var statusBox = document.getElementById('form-status');
  var submit = document.getElementById('cf-submit');
  var success = document.getElementById('form-success');
  var params = new URLSearchParams(window.location.search);

  // Prefill from the button that brought the visitor here (?plan=…&topic=…)
  var plan = params.get('plan');
  var topic = params.get('topic');
  var planSel = document.getElementById('cf-plan');
  var topicSel = document.getElementById('cf-topic');
  if (plan && planSel.querySelector('option[value="' + CSS.escape(plan) + '"]')) planSel.value = plan;
  if (!topic && plan) topic = plan === 'enterprise' ? 'enterprise' : 'plan';
  if (topic && topicSel.querySelector('option[value="' + CSS.escape(topic) + '"]')) topicSel.value = topic;

  document.getElementById('cf-started').value = String(Date.now());
  document.getElementById('cf-source').value = (document.referrer && document.referrer.indexOf(location.origin) === 0)
    ? document.referrer.replace(location.origin, '') : '';

  var rules = {
    name: function (v) { return v.trim().length >= 2 ? '' : 'Please enter your full name.'; },
    email: function (v) { return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.trim()) ? '' : 'Please enter a valid email address.'; },
    company: function (v) { return v.trim().length >= 2 ? '' : 'Please enter your company name.'; },
    phone: function (v) { return !v.trim() || /^[0-9+().\-\s]{6,40}$/.test(v.trim()) ? '' : 'Please enter a valid phone number, or leave it empty.'; },
    topic: function (v) { return v ? '' : 'Please choose what you need help with.'; },
    pages: function (v) { return !v.trim() || /^\d{1,9}$/.test(v.trim()) ? '' : 'Please enter a whole number of pages, or leave it empty.'; },
    message: function (v) { return v.trim().length >= 10 ? '' : 'Please tell us a little more (at least 10 characters).'; }
  };

  function setError(name, msg) {
    var input = form.elements[name];
    var err = document.getElementById('cf-' + name + '-error');
    if (!input || !err) return;
    if (msg) {
      input.setAttribute('aria-invalid', 'true');
      err.textContent = msg;
      err.hidden = false;
    } else {
      input.removeAttribute('aria-invalid');
      err.textContent = '';
      err.hidden = true;
    }
  }

  function validate() {
    var first = null;
    Object.keys(rules).forEach(function (name) {
      var msg = rules[name](form.elements[name].value);
      setError(name, msg);
      if (msg && !first) first = form.elements[name];
    });
    return first;
  }

  Object.keys(rules).forEach(function (name) {
    var el = form.elements[name];
    el.addEventListener('blur', function () { if (el.value) setError(name, rules[name](el.value)); });
    el.addEventListener('input', function () { if (el.getAttribute('aria-invalid')) setError(name, rules[name](el.value)); });
  });

  function showStatus(kind, html) {
    statusBox.className = 'form-status form-status-' + kind;
    statusBox.innerHTML = html;
    statusBox.hidden = false;
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    statusBox.hidden = true;
    var first = validate();
    if (first) {
      first.focus();
      showStatus('error', 'Please check the highlighted fields.');
      return;
    }
    submit.disabled = true;
    submit.classList.add('is-loading');
    var label = submit.innerHTML;
    submit.textContent = 'Sending…';

    fetch(form.action, {
      method: 'POST',
      body: new FormData(form),
      headers: { 'Accept': 'application/json' },
      credentials: 'same-origin'
    }).then(function (res) {
      return res.json().catch(function () { return { ok: false }; }).then(function (data) { return { status: res.status, data: data }; });
    }).then(function (r) {
      if (r.data && r.data.ok) {
        document.getElementById('success-email').textContent = form.elements.email.value.trim();
        document.getElementById('success-ref').textContent = r.data.reference || '—';
        form.hidden = true;
        success.hidden = false;
        success.focus();
        success.scrollIntoView({ behavior: 'smooth', block: 'center' });
        return;
      }
      if (r.data && r.data.errors) {
        Object.keys(r.data.errors).forEach(function (k) { setError(k, r.data.errors[k]); });
      }
      var msg = (r.data && r.data.message) ? r.data.message : 'Your enquiry could not be sent.';
      showStatus('error', escapeHtml(msg) + ' You can also email <a href="mailto:sales@ixitek.com">sales@ixitek.com</a>.');
    }).catch(function () {
      showStatus('error', 'We could not reach the server. Check your connection and try again, or email <a href="mailto:sales@ixitek.com">sales@ixitek.com</a>.');
    }).then(function () {
      submit.disabled = false;
      submit.classList.remove('is-loading');
      submit.innerHTML = label;
    });
  });

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
})();
