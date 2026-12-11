/* FixiFax — site behaviour.
   No dependencies. Loaded with `defer`. */
(function () {
  'use strict';

  /* Every "Contact Sales" / "Select Plan" action opens the contact form, which delivers
     to sales@ixitek.com. The plan is passed along so the form is pre-filled. */
  var CONTACT_PAGE = '/contact/';

  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ------------------------------------------------------------------
     Pricing plans — unchanged from the original site.
     ------------------------------------------------------------------ */
  var plans = {
    starter:      { name: 'Starter',      blocks: 1,    pages: 10000,  monthly: 150,  sub: 'Low-volume teams',    popular: false },
    professional: { name: 'Professional', blocks: 5,    pages: 50000,  monthly: 750,  sub: 'Growing businesses',  popular: true },
    business:     { name: 'Business',     blocks: 20,   pages: 200000, monthly: 3000, sub: 'High-volume ops',     popular: false },
    enterprise:   { name: 'Enterprise',   blocks: null, pages: null,   monthly: null, sub: 'Custom blocks & SLA', popular: false }
  };

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function renderPricing() {
    var container = document.getElementById('pricingCards');
    if (!container) return;
    container.innerHTML = '';
    var order = ['starter', 'professional', 'business', 'enterprise'];

    order.forEach(function (key, i) {
      var p = plans[key];
      var price = p.monthly === null ? 'Custom' : '$' + p.monthly.toLocaleString('en-US');
      var pagesTxt = p.pages === null ? 'Custom volume' : p.pages.toLocaleString('en-US') + ' pages';
      var blocksTxt = p.blocks === null ? 'Custom blocks' : p.blocks + ' block' + (p.blocks !== 1 ? 's' : '') + ' (' + pagesTxt + ')';
      var isEnterprise = key === 'enterprise';
      var volumeTxt = p.pages === null
        ? 'Custom fax page volume (custom blocks)'
        : p.pages.toLocaleString('en-US') + ' fax pages/mo (' + p.blocks + ' block' + (p.blocks !== 1 ? 's' : '') + ')';

      var card = document.createElement('article');
      card.className = 'card reveal' + (p.popular ? ' popular' : '');
      card.setAttribute('data-delay', String(i));
      card.setAttribute('aria-labelledby', 'plan-' + key);

      card.innerHTML =
        (p.popular ? '<div class="popular-tag">Most Popular</div>' : '') +
        '<h3 id="plan-' + key + '">' + escapeHtml(p.name) + '</h3>' +
        '<div class="sub">' + escapeHtml(p.sub) + '</div>' +
        '<div class="price">' + escapeHtml(price) + (p.monthly === null ? '' : '<span class="mo">/mo</span>') + '</div>' +
        '<div class="pages">' + escapeHtml(blocksTxt) + '</div>' +
        '<ul class="features">' +
          '<li><span class="ok" aria-hidden="true">✓</span><span>' + escapeHtml(volumeTxt) + '</span></li>' +
          '<li><span class="ok" aria-hidden="true">✓</span><span>No per-page overage — buy whole blocks</span></li>' +
          '<li><span class="ok" aria-hidden="true">✓</span><span>Webhook PDF delivery</span></li>' +
          '<li><span class="ok" aria-hidden="true">✓</span><span>API access</span></li>' +
          '<li><span class="ok" aria-hidden="true">✓</span><span>Bring your own carrier</span></li>' +
          '<li' + (!isEnterprise ? ' class="no"' : '') + '>' +
            '<span class="' + (isEnterprise ? 'ok' : 'no-mark') + '" aria-hidden="true">' + (isEnterprise ? '✓' : '✗') + '</span>' +
            '<span>HIPAA / BAA' + (!isEnterprise ? ' (Enterprise)' : '') + '</span>' +
            '<span class="visually-hidden">' + (isEnterprise ? ' — included' : ' — not included') + '</span>' +
          '</li>' +
        '</ul>' +
        '<a class="btn ' + (p.popular ? 'btn-primary' : 'btn-secondary') + ' plan-btn" href="' + CONTACT_PAGE + '?plan=' + key + '">' +
          (isEnterprise ? 'Contact Sales' : 'Select Plan') +
        '</a>';

      container.appendChild(card);
    });
  }

  /* ------------------------------------------------------------------
     FAQ accordion — one item open at a time (as on the original site).
     Buttons carry aria-expanded / aria-controls; arrow keys move focus.
     ------------------------------------------------------------------ */
  function initFAQ() {
    var buttons = Array.prototype.slice.call(document.querySelectorAll('.faq-q'));
    if (!buttons.length) return;

    function setOpen(btn, open) {
      var item = btn.closest('.faq-item');
      item.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    buttons.forEach(function (btn, index) {
      btn.addEventListener('click', function () {
        var wasOpen = btn.getAttribute('aria-expanded') === 'true';
        buttons.forEach(function (b) { setOpen(b, false); });
        if (!wasOpen) setOpen(btn, true);
      });
      btn.addEventListener('keydown', function (e) {
        var next = null;
        if (e.key === 'ArrowDown') next = buttons[(index + 1) % buttons.length];
        else if (e.key === 'ArrowUp') next = buttons[(index - 1 + buttons.length) % buttons.length];
        else if (e.key === 'Home') next = buttons[0];
        else if (e.key === 'End') next = buttons[buttons.length - 1];
        if (next) { e.preventDefault(); next.focus(); }
      });
    });
  }

  /* ------------------------------------------------------------------
     Mobile navigation
     ------------------------------------------------------------------ */
  function initMobileNav() {
    var toggle = document.querySelector('.nav-toggle');
    var menu = document.getElementById('mobile-menu');
    if (!toggle || !menu) return;

    function close(returnFocus) {
      if (menu.hidden) return;
      menu.hidden = true;
      toggle.setAttribute('aria-expanded', 'false');
      toggle.setAttribute('aria-label', 'Open menu');
      if (returnFocus) toggle.focus();
    }
    function open() {
      menu.hidden = false;
      toggle.setAttribute('aria-expanded', 'true');
      toggle.setAttribute('aria-label', 'Close menu');
    }

    toggle.addEventListener('click', function () {
      if (menu.hidden) open(); else close(false);
    });
    menu.addEventListener('click', function (e) {
      if (e.target.closest('a')) close(false);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !menu.hidden) close(true);
    });
    document.addEventListener('click', function (e) {
      if (!menu.hidden && !menu.contains(e.target) && !toggle.contains(e.target)) close(false);
    });
    window.addEventListener('resize', function () {
      if (window.innerWidth > 1180) close(false);
    });
  }

  /* ------------------------------------------------------------------
     Header shadow on scroll + active section in the navigation
     ------------------------------------------------------------------ */
  function initHeader() {
    var header = document.querySelector('.site-header');
    if (header) {
      var onScroll = function () { header.classList.toggle('is-scrolled', window.scrollY > 4); };
      onScroll();
      window.addEventListener('scroll', onScroll, { passive: true });
    }

    if (!('IntersectionObserver' in window)) return;
    var navLinks = Array.prototype.slice.call(document.querySelectorAll('.primary-nav a, .mobile-menu ul a'));
    var ids = ['how-it-works', 'pricing', 'comparison', 'faq'];
    var sections = ids.map(function (id) { return document.getElementById(id); }).filter(Boolean);

    function setActive(id) {
      navLinks.forEach(function (a) {
        var on = a.getAttribute('href') === '#' + id;
        a.classList.toggle('is-active', on);
        if (on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
      });
    }

    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) setActive(entry.target.id);
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    sections.forEach(function (s) { spy.observe(s); });

    // Clear the highlight when back in the hero or down in the CTA/footer.
    var clearOn = [document.querySelector('.hero'), document.getElementById('contact')].filter(Boolean);
    var clearSpy = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) { if (entry.isIntersecting) setActive(null); });
    }, { rootMargin: '-45% 0px -50% 0px' });
    clearOn.forEach(function (s) { clearSpy.observe(s); });
  }

  /* ------------------------------------------------------------------
     Scroll-triggered reveal (skipped when reduced motion is requested)
     ------------------------------------------------------------------ */
  function initReveal() {
    var els = Array.prototype.slice.call(document.querySelectorAll('.reveal'));
    if (reduceMotion || !('IntersectionObserver' in window)) {
      els.forEach(function (el) { el.classList.add('is-visible'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    els.forEach(function (el) { io.observe(el); });

    // Anything already scrolled past (e.g. after following a #link) shows at once.
    requestAnimationFrame(function () {
      els.forEach(function (el) {
        if (el.getBoundingClientRect().bottom < 0) el.classList.add('is-visible');
      });
    });
  }

  /* ------------------------------------------------------------------
     Savings calculator — FixiFax: $150 per 10,000-page block per month,
     whole blocks. Bundled providers: entry plan per number, its included
     pages, $0.10 per extra page (figures from the comparison table).
     ------------------------------------------------------------------ */
  var BLOCK_PAGES = 10000;
  var BLOCK_PRICE = 150;
  var BUNDLED = {
    faxplus: { label: 'Fax.Plus Basic', monthly: 6.99, included: 200, overage: 0.10 },
    myfax: { label: 'MyFax Home Office', monthly: 12, included: 200, overage: 0.10 },
    efax: { label: 'eFax Personal', monthly: 18.99, included: 200, overage: 0.10 }
  };

  function money(n) {
    var rounded = Math.round(n * 100) / 100;
    var opts = rounded % 1 === 0 ? { maximumFractionDigits: 0 } : { minimumFractionDigits: 2, maximumFractionDigits: 2 };
    return '$' + rounded.toLocaleString('en-US', opts);
  }
  function num(el, min) {
    var v = parseFloat(el.value);
    return isFinite(v) && v >= min ? v : min;
  }

  function initCalculator() {
    var form = document.getElementById('calc-form');
    if (!form) return;
    var $ = function (id) { return document.getElementById(id); };
    var pages = $('calc-pages'), range = $('calc-pages-range'), numbers = $('calc-numbers'),
        carrier = $('calc-carrier'), compare = $('calc-compare'), current = $('calc-current'),
        currentField = $('calc-current-field');

    function update() {
      var p = Math.max(1, Math.round(num(pages, 1)));
      var n = Math.max(1, Math.round(num(numbers, 1)));
      var c = num(carrier, 0);
      var blocks = Math.max(1, Math.ceil(p / BLOCK_PAGES));
      var service = blocks * BLOCK_PRICE;
      var total = service + c;

      var other, otherLabel;
      if (compare.value === 'current') {
        other = num(current, 0);
        otherLabel = 'Your current monthly bill';
      } else {
        var b = BUNDLED[compare.value];
        var extra = Math.max(0, p - n * b.included);
        other = n * b.monthly + extra * b.overage;
        otherLabel = b.label + ' (estimate: ' + n.toLocaleString('en-US') + ' × ' + money(b.monthly) + ' + ' + extra.toLocaleString('en-US') + ' extra pages × $0.10)';
      }
      currentField.hidden = compare.value !== 'current';

      $('calc-blocks').textContent = blocks.toLocaleString('en-US') + ' block' + (blocks !== 1 ? 's' : '');
      $('calc-capacity').textContent = '(' + (blocks * BLOCK_PAGES).toLocaleString('en-US') + ' pages/mo)';
      $('calc-fixifax').textContent = money(service);
      $('calc-carrier-out').textContent = money(c);
      $('calc-total').textContent = money(total);
      $('calc-compare-label').textContent = otherLabel;
      $('calc-compare-out').textContent = money(other);
      var diff = other - total;
      var verdict = $('calc-verdict');
      verdict.classList.toggle('is-saving', diff > 0.004);
      verdict.classList.toggle('is-cost', diff < -0.004);
      verdict.textContent = diff > 0.004 ? 'Estimated saving: ' + money(diff) + ' per month (' + money(diff * 12) + ' a year)'
        : diff < -0.004 ? 'At this volume FixiFax costs ' + money(-diff) + ' more per month'
        : 'About the same monthly cost';
      $('calc-custom').hidden = p <= 500000;
    }

    range.addEventListener('input', function () { pages.value = range.value; update(); });
    pages.addEventListener('input', function () {
      var v = Math.round(num(pages, 1));
      range.value = String(Math.min(Math.max(v, 1000), 1000000));
      update();
    });
    [numbers, carrier, compare, current].forEach(function (el) {
      el.addEventListener('input', update);
      el.addEventListener('change', update);
    });
    form.addEventListener('submit', function (e) { e.preventDefault(); });
    update();
  }

  /* Copy-to-clipboard buttons (e.g. the sales email on the contact page) */
  function initCopyButtons() {
    Array.prototype.slice.call(document.querySelectorAll('[data-copy]')).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var text = btn.getAttribute('data-copy');
        var status = btn.parentElement.parentElement.querySelector('.copy-status');
        var done = function (ok) {
          if (status) status.textContent = ok ? 'Copied ' + text + ' to your clipboard.' : 'Select and copy: ' + text;
          btn.textContent = ok ? 'Copied' : 'Copy';
          setTimeout(function () { btn.textContent = 'Copy'; }, 2500);
        };
        if (navigator.clipboard && window.isSecureContext) {
          navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
        } else {
          var ta = document.createElement('textarea');
          ta.value = text; ta.setAttribute('readonly', ''); ta.className = 'visually-hidden';
          document.body.appendChild(ta); ta.select();
          var ok = false;
          try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
          document.body.removeChild(ta);
          done(ok);
        }
      });
    });
  }

  /* ------------------------------------------------------------------
     Wide tables: fade the right edge while there is more to scroll to
     ------------------------------------------------------------------ */
  function initTableScroll() {
    Array.prototype.slice.call(document.querySelectorAll('.table-card')).forEach(function (card) {
      var scroller = card.querySelector('.table-scroll');
      if (!scroller) return;
      var update = function () {
        var more = scroller.scrollLeft + scroller.clientWidth < scroller.scrollWidth - 2;
        card.classList.toggle('can-scroll-right', more);
      };
      update();
      scroller.addEventListener('scroll', update, { passive: true });
      window.addEventListener('resize', update);
    });
  }

  function init() {
    renderPricing();
    initFAQ();
    initMobileNav();
    initHeader();
    initTableScroll();
    initCalculator();
    initCopyButtons();
    initReveal();
    requestAnimationFrame(function () { document.body.classList.add('is-loaded'); });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
