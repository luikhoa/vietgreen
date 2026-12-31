'use strict';
let D,
  requestId = 0,
  observations = [],
  page = 1,
  selectedTab = 'overview';
const $ = (s) => document.querySelector(s),
  esc = (v) =>
    String(v ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
const valueFormatter = new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 });
const fmt = (v) => (v === null || v === undefined ? '—' : valueFormatter.format(Number(v)));
const str = (v) => esc(v === null || v === undefined || v === '' ? 'No data available' : v);
const tag = (v, type = '') => `<span class="tag ${type}">${esc(v)}</span>`;
const by = (table, key, id) => D[table].find((x) => x[key] === id) || {};
const company = (id) => by('dim_company', 'company_id', id),
  product = (id) => by('dim_product', 'product_id', id);
const companyName = (id) => company(id).company_name || id;
const assetPath = (v) => {
  if (!v) return '';
  const p = String(v).trim();
  return /^\/images\/(logos|products)\/[A-Za-z0-9._/-]+$/.test(p) && !p.includes('..') ? p : '';
};
// Of the 30 products, 13 carry an image_path and the other 17 carry none at all -- so the
// common case is the no-src branch below, which renders the "none held" frame directly and
// never emits an <img>. The error path is defence for a path that resolves to a missing file.
//
// No inline onerror. The deployment sends `script-src 'self'`, so an inline event handler
// attribute never executes there -- measured: it logs "Executing inline event handler
// violates ... 'script-src'" and the fallback silently stays hidden, leaving a broken image
// exactly where the design promises a typeset absence. The handler lives in JS instead; see
// revealImageFallback() below.
const imageOrInitial = (path, label, kind = 'logo', fallback = '') => {
  const src = assetPath(path);
  const stand = fallback ? esc(fallback) : esc(String(label || '?').slice(0, 1));
  return `<div class="${kind}-frame">${src ? `<img src="${esc(src)}" alt="${esc(label)}" loading="lazy" data-img-fallback>` : ''}<span ${src ? 'hidden' : ''}>${stand}</span></div>`;
};
// Swap a failed image for its typeset stand-in. Idempotent: the data-img-failed flag makes
// this one-shot, so a repeated error event cannot re-enter or loop.
function revealImageFallback(img) {
  if (img.dataset.imgFailed) return;
  img.dataset.imgFailed = '1';
  img.hidden = true;
  const stand = img.nextElementSibling;
  if (stand) stand.hidden = false;
}
// One listener, attached once, for every image the app will ever render.
//
// `error` does not bubble, so a normal delegated listener on document would never see it --
// but it does CAPTURE, which is why the third argument is true. That matters here because
// #content is replaced wholesale on every route change: per-element listeners would die with
// their nodes and have to be re-attached after each render, and a lazy-loaded image that
// fails on scroll would be missed entirely. Capture-phase delegation survives all of it.
//
// Attached at parse time, before the first render, so no image can fail before it exists.
document.addEventListener(
  'error',
  (e) => {
    const target = e.target;
    if (target instanceof HTMLImageElement && target.hasAttribute('data-img-fallback')) {
      revealImageFallback(target);
    }
  },
  true,
);
const stats = (id) =>
  D.company_stats.find((x) => x.company_id === id) || { observations: 0, metrics: 0 };
const products = (id) => D.dim_product.filter((x) => x.company_id === id);
const claims = (id) => D.fact_product_sustainability_claim.filter((x) => x.product_id === id);
const verification = (id) => D.fact_product_verification.find((x) => x.product_id === id) || {};
const I18N = window.VG_I18N;
const tr = (key, vars) => I18N.t(key, vars);
/* BE-1. The span a reader is shown is the REPORTED-ACTUALS span, never the all-record one.
 *
 * `first_year`/`last_year` cover every measurement type -- SABECO's reach 2040 because it
 * published targets -- so printing them under the word "reporting" told the reader a company
 * had reported a figure for 2040. The actual bounds come from the catalog; when they are null
 * the company has records but no reported actual, which is a finding, not missing data, and
 * is never filled in from the all-record bounds.
 *
 * "Reported actuals", not "measured": `measurement_type = 'actual'` separates an achieved
 * figure from a forward-looking target. It asserts nothing about how the figure was obtained
 * or whether anyone checked it.
 *
 * And a span is not continuous coverage. SABECO reports no actual for 2021, so the gap is
 * named rather than left for the range to imply.
 */
function actualYears(companyId) {
  const row = (D.company_measurement_type_years || []).find(
    (r) => r.company_id === companyId && r.measurement_type === 'actual',
  );
  return (row && row.years) || [];
}
function reportedSpan(s) {
  const first = s.first_actual_year,
    last = s.last_actual_year;
  if (first === null || first === undefined || last === null || last === undefined)
    return s.last_year ? tr('span.recordsToOnly', { last: s.last_year }) : tr('span.noActuals');
  const parts = [
    first === last
      ? tr('span.reportedActualsOne', { year: first })
      : tr('span.reportedActuals', { first: first, last: last }),
  ];
  const years = actualYears(s.company_id);
  const missing = [];
  for (let y = first; y <= last; y++) if (years.length && !years.includes(y)) missing.push(y);
  if (missing.length) parts.push(tr('span.gapYears', { years: missing.join(', ') }));
  // Only worth saying when record coverage actually extends past the reported actuals.
  if (s.last_year && s.last_year > last) parts.push(tr('span.recordsTo', { last: s.last_year }));
  return parts.join(' · ');
}
// Resolve the locale before ANY render. Everything below -- renderNav(), the breadcrumb, every
// page function -- reads tr() at call time, so this has to happen first or the first paint is
// in the wrong language. Switching later re-renders in place; see the language block at the end.
I18N.setLocale(I18N.detect());
// Metric labels come from the data, not the catalogue. Vietnamese shows the curated
// metric_name_vi exactly as published; English shows metric_name_en, which dim_metric marks
// as an editorial translation. Neither is invented at render time.
const metricName = (id) => {
  const row = by('dim_metric', 'metric_id', id);
  return (
    (I18N.locale === 'en' ? row.metric_name_en || row.metric_name_vi : row.metric_name_vi) || id
  );
};
// displayCode() used to humanise snake_case at render time. That could only ever produce
// English -- and produced it from the identifier's spelling, so an unlisted value still came
// out as English words inside a Vietnamese page. Every enumerated value is now listed per
// locale in i18n.js; anything unlisted renders as the raw code, which is visibly a code.
const displayCode = (v, domain) =>
  v ? I18N.code(domain || 'review_status', v, v) : tr('code.not_reported');
const displayEvidenceLevel = (v) =>
  v ? I18N.code('evidence_level', v, v) : tr('code.unclassified');
const displaySupportLevel = (v) => (v ? I18N.code('support_level', v, v) : tr('code.unclassified'));
const sources = (id) =>
  D.bridge_product_source
    .filter((x) => x.product_id === id)
    .map((x) => ({ ...by('dim_source', 'source_id', x.source_id), source_role: x.source_role }));
const sourceCheck = (id) => D.fact_source_check.find((x) => x.source_id === id) || {};
const displayLinkOutcome = (v) => (v ? I18N.code('link_outcome', v, v) : tr('code.not_checked'));
// A moved or dead citation is a finding; a working one is reassurance, not a badge. Three
// tones, because the outcomes are three different things: the cited page is still there, it
// has moved and the citation now points at something else, or there is nothing there at all.
const linkTone = (v) =>
  v === 'REACHABLE' || v === 'MOVED_HOST'
    ? 'neutral'
    : v === 'MOVED_PATH'
      ? 'warn'
      : v === undefined || v === null || v === ''
        ? 'neutral'
        : 'broken';
// Reaching a page is not the same as the cited page still being there: a host that moved
// while keeping the path still serves the document, a changed path does not.
const stillResolves = (outcome) => outcome === 'REACHABLE' || outcome === 'MOVED_HOST';
// Extracted is not verified, so it reads as neutral rather than a pass.
const reviewTone = (v) => (v === 'needs_review' ? 'warn' : 'neutral');
const checkedOn = (c) => (c.checked_at ? String(c.checked_at).slice(0, 10) : '');
const shortURL = (v) => {
  try {
    let u = new URL(v),
      tail = (u.pathname + u.search).replace(/\/$/, '');
    return u.host + (tail.length > 30 ? tail.slice(0, 30) + '…' : tail);
  } catch {
    return String(v).slice(0, 40);
  }
};
const linkStatus = (id) => {
  let c = sourceCheck(id);
  if (!c.outcome) return '';
  return `${tag(displayLinkOutcome(c.outcome), linkTone(c.outcome))} <small>checked ${esc(checkedOn(c))}${
    c.final_url
      ? ` · now resolves to <span title="${esc(c.final_url)}">${esc(shortURL(c.final_url))}</span>`
      : ''
  }</small>`;
};
const claimSources = (id) =>
  D.bridge_claim_source
    .filter((x) => x.claim_id === id)
    .map((x) => ({
      ...by('dim_source', 'source_id', x.source_id),
      support_level: x.support_level,
    }));
const safeURL = (v) => {
  try {
    let u = new URL(v);
    return ['https:', 'http:'].includes(u.protocol) ? esc(u.href) : '';
  } catch {
    return '';
  }
};
const sourceLink = (s) =>
  safeURL(s.source_url)
    ? `<a href="${safeURL(s.source_url)}" target="_blank" rel="noopener noreferrer">Open source ↗</a>`
    : '<span class="count">No source URL available</span>';
const kpi = (label, value, detail) =>
  `<div class="card kpi"><div class="label">${label}</div><strong>${value}</strong><small>${detail}</small></div>`;
const heading = (eyebrow, title, sub, action = '') =>
  `<div class="pagehead"><div><div class="eyebrow">${eyebrow}</div><h1>${title}</h1><div class="subtitle">${sub}</div></div>${action}</div>`;
const art = (p) =>
  imageOrInitial(p.image_path, p.product_name, 'product-photo', 'No photograph held');
const options = (rows, key, label, selected, all = 'All') =>
  `<option value="">${all}</option>` +
  rows
    .map(
      (r) =>
        `<option value="${esc(r[key])}" ${r[key] === selected ? 'selected' : ''}>${esc(r[label])}</option>`,
    )
    .join('');
const icon = (name) =>
  `<svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ''}</svg>`;
const nav = [
  ['home', 'layout-dashboard', 'nav.overview'],
  ['companies', 'building-2', 'nav.companies'],
  ['products', 'package-search', 'nav.products'],
  ['claims', 'file-search', 'nav.claims'],
  ['reports', 'files', 'nav.reports'],
  ['provinces', 'map-pin', 'nav.provinces'],
  ['quality', 'shield-check', 'nav.quality'],
];
// docs/SCOPE.md descopes Modules 3 and 6 outright -- "withdrawn rather than deferred", on
// methodological grounds. Labelling them "Planned" would have the interface contradict a
// committed decision, so each carries its actual status.
const notShipped = [
  ['module.consumption', 'shopping-basket', 'label.descoped'],
  ['module.knowledgeGraph', 'network', 'label.partial'],
  ['module.aiAssistant', 'bot', 'label.descoped'],
];
// Rebuilt on every language change, not written once at load: the sidebar is the most
// visible chrome on the page and a stale English nav beside Vietnamese content is exactly
// the mixed-language result the strict rule forbids.
function renderNav() {
  $('#nav').innerHTML =
    nav
      .map(
        ([id, ico, key]) =>
          `<a href="#${id}" data-nav="${id}">${icon(ico)}<span>${esc(tr(key))}</span></a>`,
      )
      .join('') +
    `<div class="nav-caption nav-upcoming">${esc(tr('nav.notInRelease'))}</div>` +
    notShipped
      .map(
        ([key, ico, status]) =>
          `<div class="planned" aria-disabled="true">${icon(ico)}<span>${esc(tr(key))}</span><small>${esc(tr(status))}</small></div>`,
      )
      .join('');
}
renderNav();
$('#menu').innerHTML = icon('menu');
const menuButton = $('#menu'),
  sidebar = $('#sidebar');
document.querySelector('.skip-link').addEventListener('click', (e) => {
  e.preventDefault();
  $('#content').focus();
  $('#content').scrollIntoView();
});
function closeMenu(restoreFocus = false) {
  sidebar.classList.remove('open');
  menuButton.setAttribute('aria-expanded', 'false');
  menuButton.setAttribute('aria-label', 'Open menu');
  if (restoreFocus) menuButton.focus();
}
menuButton.onclick = () => {
  let open = sidebar.classList.toggle('open');
  menuButton.setAttribute('aria-expanded', String(open));
  menuButton.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
};
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && sidebar.classList.contains('open')) closeMenu(true);
});
document.addEventListener('click', (e) => {
  if (
    sidebar.classList.contains('open') &&
    !sidebar.contains(e.target) &&
    !menuButton.contains(e.target)
  )
    closeMenu();
});
$('.close').onclick = () => $('#evidence').close();
if (!('closedBy' in HTMLDialogElement.prototype)) {
  const dialog = $('#evidence');
  let pressedOutside = false;
  const outside = (e) => {
    const r = dialog.getBoundingClientRect();
    return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
  };
  dialog.addEventListener('pointerdown', (e) => {
    pressedOutside = outside(e);
  });
  dialog.addEventListener('pointerup', (e) => {
    if (pressedOutside && outside(e)) dialog.close();
    pressedOutside = false;
  });
}
// The one place the app talks to a server. On the static deployment there is none, and
// static-api.js answers from pre-rendered files instead; that script is injected only into
// the built site, so running against the backend is unchanged.
async function api(path) {
  if (window.STATIC_API) return window.STATIC_API(path);
  let r = await fetch(path);
  if (!r.ok) throw Error((await r.json()).error || 'Could not load data');
  return r.json();
}
const exportUrl = (table) =>
  window.STATIC_EXPORT_URL
    ? window.STATIC_EXPORT_URL(table)
    : '/api/export?table=' + encodeURIComponent(table);
function companyCard(c) {
  let s = stats(c.company_id),
    ps = products(c.company_id);
  // Reporting span, not a quality signal: a company covered for two years and one covered
  // for eight are not comparable, and the card should say so before the counts are read.
  return `<a class="card company-card" href="#company/${encodeURIComponent(c.company_id)}"><div class="company-top">${imageOrInitial(c.logo_path, c.company_name)}<div><h3>${esc(c.company_name)}</h3><small>${str(by('dim_industry', 'industry_id', c.industry_id).industry_name)}</small></div></div><div class="mini-stats"><div><b>${fmt(s.observations)}</b><small>Observations</small></div><div><b>${fmt(ps.length)}</b><small>Products</small></div><div><b>${fmt(s.metrics)}</b><small>Metrics</small></div></div><div class="bottomline"><span>${esc(reportedSpan(s))}</span><span>View profile</span></div></a>`;
}
function productCard(p) {
  let v = verification(p.product_id),
    n = claims(p.product_id).length;
  return `<a class="card product-card" href="#product/${encodeURIComponent(p.product_id)}">${art(p)}<div class="eyebrow">${esc(companyName(p.company_id))}</div><h3>${esc(p.product_name)}</h3><p>${str(p.net_content_or_pack)} · ${str(p.variant)}</p><p>${tag(displayEvidenceLevel(v.environmental_evidence_level), 'neutral')}</p><div class="bottomline"><span>${n ? fmt(n) + (n === 1 ? ' claim' : ' claims') : 'No claims recorded'}</span><span>Details</span></div></a>`;
}
function insightRow(i) {
  let direction =
    i.change_percent < 0 ? 'decreased' : i.change_percent > 0 ? 'increased' : 'was unchanged';
  return `<article class="finding"><div><span class="finding-company">${esc(companyName(i.company_id))}</span><h3>${esc(i.metric_name_vi)} ${direction}${i.change_percent ? ` by ${fmt(Math.abs(i.change_percent))}%` : ''}</h3><p>${i.from_year} to ${i.to_year}: ${fmt(i.from_value)} to ${fmt(i.to_value)} ${esc(i.unit_code)}. ${esc(i.entity)} / ${esc(i.boundary)}.</p><small>Source: ${i.sources.map((s) => esc(s.source_file || s.report_id || 'Report not recorded') + (s.page ? ` (PDF p. ${esc(s.page)})` : '')).join('; ')}. ${esc(i.limitations)}</small></div><a href="#company/${encodeURIComponent(i.company_id)}?${new URLSearchParams({ metric: i.metric_id, entity: i.entity, boundary: i.boundary, unit: i.unit_id, type: i.measurement_type })}">Explore metric</a></article>`;
}
async function loadInsights(target, id) {
  try {
    let rows = await api('/api/insights' + (id ? '?company_id=' + encodeURIComponent(id) : ''));
    if (!target.isConnected) return;
    let seen = new Set();
    let selected = rows
      .filter((row) => {
        let key = id ? row.metric_id : row.company_id;
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
      })
      .slice(0, id ? 3 : 4);
    target.innerHTML =
      selected.map(insightRow).join('') ||
      '<div class="empty">No consecutive, comparable exact observations are available for a trend.</div>';
  } catch (e) {
    if (target.isConnected)
      target.innerHTML =
        '<div class="error">Insights could not be loaded. Explore the underlying observations instead.</div>';
  }
}

function companyList() {
  $('#content').innerHTML =
    heading(
      'Company intelligence',
      'Companies',
      'Review data coverage and explore company environmental profiles.',
    ) +
    `<div class="toolbar"><input id="search" placeholder="Search companies…" aria-label="Search companies"><select id="industry" aria-label="Filter by industry">${options(D.dim_industry, 'industry_id', 'industry_name', '', 'All industries')}</select><span class="count" id="count"></span></div><div class="grid" id="results"></div>`;
  let run = () => {
    let q = $('#search').value.toLowerCase(),
      i = $('#industry').value;
    let rows = D.dim_company.filter(
      (c) => c.company_name.toLowerCase().includes(q) && (!i || c.industry_id === i),
    );
    $('#count').textContent = rows.length + ' companies';
    $('#results').innerHTML =
      rows.map(companyCard).join('') || '<div class="empty">No results found.</div>';
  };
  $('#search').oninput = run;
  $('#industry').onchange = run;
  run();
}
function productList() {
  $('#content').innerHTML =
    heading(
      'Product intelligence',
      'Product Catalog',
      'Product variant records, sustainability claims, and source evidence.',
    ) +
    `<div class="toolbar"><input id="search" placeholder="Search products or brands…" aria-label="Search products"><select id="companyfilter" aria-label="Filter by company">${options(D.dim_company, 'company_id', 'company_name', '', 'All companies')}</select><select id="claimfilter" aria-label="Filter by evidence"><option value="">All records</option><option value="yes">Has claims</option><option value="no">No claims</option></select><span id="count" class="count"></span></div><div class="grid" id="results"></div>`;
  let run = () => {
    let q = $('#search').value.toLowerCase(),
      c = $('#companyfilter').value,
      v = $('#claimfilter').value;
    let rows = D.dim_product.filter(
      (p) =>
        (p.product_name + ' ' + by('dim_brand', 'brand_id', p.brand_id).brand_name)
          .toLowerCase()
          .includes(q) &&
        (!c || p.company_id === c) &&
        (!v || claims(p.product_id).length > 0 === (v === 'yes')),
    );
    $('#count').textContent = rows.length + ' products';
    $('#results').innerHTML =
      rows.map(productCard).join('') || '<div class="empty">No results found.</div>';
  };
  $('#search').oninput = run;
  $('#companyfilter').onchange = run;
  $('#claimfilter').onchange = run;
  run();
}
function tabs(items, fn) {
  $('.tabs').innerHTML = items
    .map(
      ([id, label]) =>
        `<button data-tab="${id}" class="${selectedTab === id ? 'active' : ''}">${label}</button>`,
    )
    .join('');
  document.querySelectorAll('[data-tab]').forEach(
    (b) =>
      (b.onclick = () => {
        selectedTab = b.dataset.tab;
        document
          .querySelectorAll('[data-tab]')
          .forEach((x) => x.classList.toggle('active', x === b));
        fn(selectedTab);
      }),
  );
}
function companyDetail(id) {
  let c = company(id);
  if (!c.company_id) {
    missing();
    return;
  }
  let s = stats(id),
    ps = products(id),
    reports = D.dim_report.filter((x) => x.company_id === id),
    docs = (D.pipeline_documents || []).filter((x) => x.company_id === id);
  $('#content').innerHTML =
    `<section class="hero"><div class="identity">${imageOrInitial(c.logo_path, c.company_name)}<div><div class="eyebrow">Company profile · ${esc(id)}</div><h1>${esc(c.company_name)}</h1><p>${str(by('dim_industry', 'industry_id', c.industry_id).industry_name)} · Vietnam</p>${tag(reportedSpan(s), 'neutral')}</div></div><div class="hero-side"><div class="eyebrow">Evidence and coverage</div><strong>${reports.length} reports</strong><p>${s.metrics} metrics · ${fmt(s.observations)} observations</p><small>Review status is shown for each record</small></div></section><div class="tabs"></div><div class="tabbody" id="tabbody"></div>`;
  let draw = (tab) => {
    if (tab === 'products') {
      $('#tabbody').innerHTML = `<div class="grid">${ps.map(productCard).join('')}</div>`;
      return;
    }
    if (tab === 'reports') {
      $('#tabbody').innerHTML =
        `<div class="card"><h2>Captured Source Documents</h2><div class="note">Automatically extracted evidence is not independent verification of sustainability or certification validity.</div>${docs.map(documentCard).join('') || '<div class="empty">No automated evidence captured for this company yet.</div>'}</div><div class="card" style="margin-top:18px"><h2>Company Reports</h2>${reports.map(reportCard).join('') || '<div class="empty">No reports recorded.</div>'}</div>`;
      return;
    }
    if (tab === 'quality') {
      $('#tabbody').innerHTML =
        `<div class="card"><h2>Data Scope</h2><div class="note">Reported scope is preserved. Do not convert m³/month into annual totals or add intensity metrics to totals.</div><p>Observations may describe a company, facility, initiative, or future target. Check entity, boundary, measurement type, and unit before comparing.</p><a class="button light" href="#quality">View dataset quality →</a></div>`;
      return;
    }
    $('#tabbody').innerHTML =
      `<section class="insight-section company-insights"><div class="sectiontop"><div><h2>Observed changes</h2><p>Comparable reported actuals; select a finding to explore its metric.</p></div></div><div id="company-findings" class="finding-list"><div class="empty">Loading findings…</div></div></section><div class="kpis">${kpi('Environmental Observations', fmt(s.observations), 'Includes multiple scopes')}${kpi('Metrics', s.metrics, 'Distinct metric IDs')}${kpi('Products', ps.length, 'Records in the dataset')}${kpi('Reports', reports.length, 'Registered reports')}</div><section class="card coverage-card"><div class="sectiontop"><div><h2>Environmental Data Coverage</h2><p>Observation counts by category describe disclosure coverage, not environmental performance.</p></div></div><div class="coverage-list">${
        (D.company_categories || [])
          .filter((x) => x.company_id === id)
          .map(
            (x) =>
              `<div class="coverage-item"><strong>${esc(displayCode(x.category, 'category'))}</strong><span>${fmt(x.observations)} observations · ${fmt(x.missing_values)} without numeric values</span></div>`,
          )
          .join('') || '<div class="empty">No observations recorded.</div>'
      }</div><div class="note">Last CSV import: ${str(D.imports[0]?.loaded_at)} · Latest automated document capture: ${str(docs[0]?.fetched_at)}. Neither date independently verifies the data.</div></section><section class="card" style="margin-top:22px"><div class="sectiontop"><div><h2>Metric Trends</h2><p>Select a series with the same unit and scope. Values are not aggregated.</p></div></div><div class="toolbar"><select id="trendmetric" aria-label="Select chart metric"></select><select id="trendseries" aria-label="Select chart scope"></select></div><div id="chart"></div><div id="chartnote"></div></section><section class="card" style="margin-top:22px"><div class="sectiontop"><div><h2>Environmental Observations</h2><p>Select a row to view its evidence and original value. Metric names retain the language used in the source dataset.</p></div></div><div class="toolbar"><input id="metricq" placeholder="Search metrics…" aria-label="Search metrics"><select id="metricyear" aria-label="Filter by year">${options(
        D.years.map((x) => ({ year: String(x.year) })),
        'year',
        'year',
        '',
        'All years',
      )}</select></div><div id="metrictable"></div></section>`;
    page = 1;
    let timer;
    $('#metricq').oninput = () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        page = 1;
        loadMetrics(id);
      }, 200);
    };
    $('#metricyear').onchange = () => {
      page = 1;
      loadMetrics(id);
    };
    loadMetrics(id);
    setupTrend(id);
    loadInsights($('#company-findings'), id);
  };
  tabs(
    [
      ['overview', 'Overview & metrics'],
      ['products', 'Products'],
      ['reports', 'Reports & Evidence'],
      ['quality', 'Data Notes'],
    ],
    draw,
  );
  draw(selectedTab);
}
async function loadMetrics(id) {
  let target = $('#metrictable');
  if (!target) return;
  let token = ++requestId;
  target.innerHTML = '<div class="empty">Loading…</div>';
  try {
    let qs = new URLSearchParams({
      company_id: id,
      page: String(page),
      q: $('#metricq').value,
      year: $('#metricyear').value,
    });
    let res = await api('/api/metrics?' + qs);
    if (token !== requestId || !target.isConnected) return;
    observations = res.rows;
    target.innerHTML = `<div class="tablewrap"><table><thead><tr><th>Metric</th><th class="num">Year</th><th class="num">Value</th><th>Unit</th><th>Scope</th><th>Review</th></tr></thead><tbody>${res.rows.map((r, i) => `<tr class="metricrow" data-row="${i}" tabindex="0" role="button" aria-label="View evidence for ${esc(r.metric_name_vi)}"><td><strong>${esc(r.metric_name_vi)}</strong><br><small>${esc(r.source_metric_name_vi)}</small></td><td class="num">${esc(String(r.year ?? '—'))}</td><td class="num">${esc(qual(r.value_qualifier))} ${fmt(r.value)}</td><td>${esc(r.unit_code)}</td><td>${str(r.entity)}<br><small>${str(r.boundary)} · ${esc(displayCode(r.measurement_type, 'measurement_type'))}</small></td><td>${tag(displayCode(r.review_status, 'review_status'), reviewTone(r.review_status))}</td></tr>`).join('') || '<tr><td colspan="6">No observation matches these filters.</td></tr>'}</tbody></table></div><div class="paging"><span>${fmt(res.total)} observations · page ${res.page} of ${Math.max(1, Math.ceil(res.total / res.limit))}</span><div><button id="prev" ${page === 1 ? 'disabled' : ''}>Previous</button><button id="next" ${page * res.limit >= res.total ? 'disabled' : ''}>Next</button></div></div>`;
    $('#prev').onclick = () => {
      page--;
      loadMetrics(id);
    };
    $('#next').onclick = () => {
      page++;
      loadMetrics(id);
    };
    document.querySelectorAll('[data-row]').forEach((el) => {
      el.onclick = () => showEvidence(observations[el.dataset.row]);
      el.onkeydown = (e) => {
        if (['Enter', ' '].includes(e.key)) {
          e.preventDefault();
          el.click();
        }
      };
    });
  } catch (e) {
    if (target.isConnected) target.innerHTML = `<div class="error">${esc(e.message)}</div>`;
  }
}
const qual = (v) =>
  ({ eq: '', approx: '≈', gt: '>', gte: '≥', not_reported: 'Not reported' })[v] ?? v;
function showEvidence(r) {
  $('#evidence-body').innerHTML =
    `<div class="eyebrow">Observation evidence</div><h2 id="evidence-title">${esc(r.metric_name_vi)}</h2><p>${esc(r.company_name)} · ${r.year} · ${esc(qual(r.value_qualifier))} ${fmt(r.value)} ${esc(r.unit_code)}</p><dl class="dl">${[
      ['Observation ID', r.observation_id],
      ['Report', r.source_file],
      ['PDF Page', r.source_page_pdf],
      ['Printed Page', r.source_page_printed],
      ['Scope', r.entity + ' / ' + r.boundary],
      ['Measurement Type', r.measurement_type],
      ['Original Value', r.raw_value],
      ['Source Unit', r.source_unit],
      ['Method', r.extraction_method],
      ['Status', r.review_status],
      ['Quality Flags', r.quality_flags],
      ['Notes', r.note],
      ['Selection Rule', r.selection_rule],
    ]
      .map(([k, v]) => `<dt>${k}</dt><dd>${str(v)}</dd>`)
      .join(
        '',
      )}</dl><div class="note">Report names and page numbers come from the dataset. The source PDFs are not included in this demo.</div>`;
  $('#evidence').showModal();
}
// A series is separated by company, metric, entity, boundary, unit and measurement type.
// Longest group first, so the panel opens on the richest scope rather than an arbitrary one.
const seriesKey = (r) => JSON.stringify([r.entity, r.boundary, r.unit_id, r.measurement_type]);
function seriesGroups(rows) {
  let groups = new Map();
  rows.forEach((r) => {
    let k = seriesKey(r);
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(r);
  });
  return [...groups.values()].sort((a, b) => b.length - a.length);
}
// What the chart is allowed to plot. A year holding more than one observation is not
// reduced to a single value, a missing or inequality-qualified value is not plotted, and
// nothing is interpolated. drawChart and densestDefault share it so both agree on the
// definition of "plottable".
function chartablePoints(rows) {
  let byYear = new Map();
  rows.forEach((r) => {
    if (!byYear.has(r.year)) byYear.set(r.year, []);
    byYear.get(r.year).push(r);
  });
  return [...byYear]
    .filter(
      ([y, rs]) =>
        y !== null &&
        rs.length === 1 &&
        rs[0].value !== null &&
        rs[0].value_qualifier === 'eq' &&
        Number.isFinite(Number(rs[0].value)),
    )
    .map(([, rs]) => rs[0])
    .sort((a, b) => a.year - b.year);
}
// 481 of this dataset's 1,075 series hold exactly one plottable point, so choosing a default
// metric by name alone routinely opens the panel on a chart that cannot draw a line at all.
// Score the plausible defaults by how many points they can actually plot and open on the
// best one. Bounded to eight metrics, fetched in parallel; on the built site they all come
// out of one already-loaded company shard.
const TREND_CANDIDATES = /ghg|emission|energy|electricity|water|waste|fuel|diesel|recycl/i;
async function densestDefault(id, available) {
  let candidates = available.filter((x) => TREND_CANDIDATES.test(x.metric_id)).slice(0, 8);
  if (!candidates.length) return available[0]?.metric_id;
  let scored = await Promise.all(
    candidates.map(async (x) => {
      let rows = await api(
        '/api/series?' + new URLSearchParams({ company_id: id, metric_id: x.metric_id }),
      );
      return {
        metric_id: x.metric_id,
        best: Math.max(0, ...seriesGroups(rows).map((g) => chartablePoints(g).length)),
      };
    }),
  );
  scored.sort((a, b) => b.best - a.best);
  return scored[0].best > 1 ? scored[0].metric_id : available[0]?.metric_id;
}
async function setupTrend(id) {
  let target = $('#trendmetric');
  try {
    let available = await api('/api/company-metrics?company_id=' + encodeURIComponent(id));
    if (!target.isConnected) return;
    target.innerHTML = available
      .map((x) => `<option value="${esc(x.metric_id)}">${esc(x.metric_name_vi)}</option>`)
      .join('');
    let requested = new URLSearchParams(location.hash.split('?')[1] || '').get('metric');
    if (requested && available.some((x) => x.metric_id === requested)) target.value = requested;
    else {
      let densest = await densestDefault(id, available);
      if (!target.isConnected) return;
      if (densest) target.value = densest;
    }
    let change = async () => {
      let metric = target.value,
        select = $('#trendseries'),
        chart = $('#chart');
      let rows = await api(
        '/api/series?' + new URLSearchParams({ company_id: id, metric_id: metric }),
      );
      if (!target.isConnected || target.value !== metric) return;
      let arrays = seriesGroups(rows);
      select.innerHTML = arrays
        .map(
          (rs, i) =>
            `<option value="${i}">${esc([rs[0].entity, rs[0].boundary, rs[0].unit_code, rs[0].measurement_type].filter(Boolean).join(' · '))}</option>`,
        )
        .join('');
      let params = new URLSearchParams(location.hash.split('?')[1] || '');
      let matching = arrays.findIndex(
        (rs) =>
          rs[0].entity === params.get('entity') &&
          rs[0].boundary === params.get('boundary') &&
          rs[0].unit_id === params.get('unit') &&
          rs[0].measurement_type === params.get('type'),
      );
      if (matching >= 0) select.value = String(matching);
      let draw = () => drawChart(arrays[Number(select.value)] || [], chart);
      select.onchange = draw;
      draw();
    };
    target.onchange = () => change().catch((e) => ($('#chart').textContent = e.message));
    if (available.length) await change();
    else $('#chart').innerHTML = '<div class="empty">No data series available.</div>';
  } catch (e) {
    if (target.isConnected) $('#chart').innerHTML = `<div class="error">${esc(e.message)}</div>`;
  }
}
// Gridline labels need their own precision. The shared fmt() caps at three decimals, which
// collapses an intensity axis spanning 0.0019-0.0805 into four labels that all read "0".
const axisFormat = (span) =>
  new Intl.NumberFormat('en-US', {
    maximumFractionDigits: Math.max(0, Math.min(8, 2 - Math.floor(Math.log10(span || 1)))),
  });
function drawChart(rows, target) {
  let points = chartablePoints(rows);
  let excluded = rows.length - points.length;
  let unit = rows[0]?.unit_code;
  let values = points.map((r) => Number(r.value));
  let lo = Math.min(...values),
    hi = Math.max(...values);
  // Zero-anchored is the honest default, but it flattens a series whose variation is small
  // beside its magnitude: 103m kWh rising to 108m draws as a straight line. Where that would
  // happen, truncate the axis and print the origin -- the rule the provincial bars follow.
  // `hi > lo` matters: a series that never moves (five years all at 100%) has no range to
  // zoom into, and truncating it produced an invented 100-200 axis under a flat line.
  let truncated = points.length > 1 && lo > 0 && hi > lo && hi - lo < hi * 0.3;
  let pad = (hi - lo) * 0.15;
  let min = truncated ? lo - pad : Math.min(0, lo),
    max = truncated ? hi + pad : hi;
  let span = max - min || Math.abs(max) || 1;
  let axis = axisFormat(span);
  $('#chartnote').innerHTML =
    `<div class="note">${fmt(points.length)} exact ${points.length === 1 ? 'point' : 'points'} in this series · ${fmt(excluded)} ${excluded === 1 ? 'observation' : 'observations'} omitted (missing, estimated, inequality-qualified, or more than one value in a year). Unit retained: ${str(unit)}. A break in the line is a year this company published no figure for; the gap is left open rather than interpolated. Future targets, if any, remain in the selected measurement type.</div>` +
    (truncated
      ? `<div class="scale-note">The value axis starts at ${esc(axis.format(min))} ${esc(str(unit))}, not zero, so the year-to-year movement is visible.</div>`
      : '');
  if (!points.length) {
    target.innerHTML =
      '<div class="empty">No unique values qualify for this chart. See the observations table.</div>';
    return;
  }
  let firstYear = points[0].year,
    lastYear = points[points.length - 1].year;
  let x = (i) =>
      65 +
      (lastYear === firstYear
        ? 310
        : ((points[i].year - firstYear) * 620) / (lastYear - firstYear)),
    y = (v) => 185 - ((v - min) / span) * 155;
  let path = points
    .map((r, i) => `${i && r.year === points[i - 1].year + 1 ? 'L' : 'M'} ${x(i)} ${y(r.value)}`)
    .join(' ');
  // Year over year only where the two years are actually adjacent -- a 2021 figure beside a
  // 2024 one is not a change over one year, and labelling it as one would invent a trend.
  let yoy = (i) => {
    if (!i || points[i].year !== points[i - 1].year + 1) return '';
    let prev = Number(points[i - 1].value);
    if (!prev) return '';
    let pct = ((Number(points[i].value) - prev) / Math.abs(prev)) * 100;
    return `\n${pct >= 0 ? '+' : ''}${pct.toFixed(1)}% vs ${points[i - 1].year}`;
  };
  let tip = (r, i) =>
    `${r.year}: ${fmt(r.value)}${unit ? ' ' + unit : ''}` +
    (r.source_page_pdf ? `\nSource: PDF page ${r.source_page_pdf}` : '') +
    (r.source_page_printed ? ` (printed ${r.source_page_printed})` : '') +
    yoy(i);
  let grid = [0, 1, 2, 3]
    .map((i) => {
      let v = min + (span * i) / 3;
      return `<line class="chart-grid" x1="65" x2="710" y1="${y(v)}" y2="${y(v)}"/><text x="56" y="${y(v) + 4}" text-anchor="end">${esc(axis.format(v))}</text>`;
    })
    .join('');
  // The dots are painted last but must not swallow the pointer: each hover band is a
  // transparent full-height rect, so the tooltip answers anywhere in the year's column.
  let bands = points
    .map(
      (r, i) =>
        `<rect x="${x(i) - 16}" y="18" width="32" height="170" fill="transparent"><title>${esc(tip(r, i))}</title></rect>`,
    )
    .join('');
  let marks = points
    .map(
      (r, i) =>
        `<circle class="chart-point" cx="${x(i)}" cy="${y(r.value)}" r="4.5" stroke="var(--surface-1, #fff)" stroke-width="1.5" pointer-events="none"><title>${esc(tip(r, i))}</title></circle><text x="${x(i)}" y="212" text-anchor="middle">${r.year}</text>`,
    )
    .join('');
  target.innerHTML = `<svg class="chart" viewBox="0 0 750 230" aria-label="Value series ${esc(metricName(points[0].metric_id))}${unit ? ', ' + esc(unit) : ''}" role="img">${grid}${unit ? `<text x="65" y="13" class="chart-unit">${esc(unit)}</text>` : ''}<path class="chart-line" d="${path}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>${bands}${marks}</svg>`;
}

function productDetail(id) {
  let p = product(id);
  if (!p.product_id) {
    missing();
    return;
  }
  let v = verification(id),
    cs = claims(id),
    ss = sources(id);
  $('#content').innerHTML =
    `<section class="hero"><div class="identity">${imageOrInitial(p.image_path, p.product_name, 'product-photo')}<div><div class="eyebrow">Product record · ${esc(id)}</div><h1>${esc(p.product_name)}</h1><p><a href="#company/${p.company_id}">${esc(companyName(p.company_id))} ↗</a> · ${str(p.net_content_or_pack)}</p>${tag(by('dim_product_category', 'product_category_id', p.product_category_id).category || 'Products')} ${tag(p.variant || 'Variant', 'neutral')}</div></div><div class="hero-side"><div class="eyebrow">Evidence coverage</div><strong>${ss.length} sources</strong><p>${cs.length} claims recorded</p>${tag(displayEvidenceLevel(v.environmental_evidence_level), 'neutral')}</div></section><div class="tabs"></div><div id="tabbody" class="tabbody"></div>`;
  let draw = (tab) => {
    if (tab === 'sources') {
      $('#tabbody').innerHTML =
        `<div class="card"><h2>Sources & Evidence</h2>${ss.map(sourceCard).join('') || '<div class="empty">No sources available.</div>'}</div>`;
      return;
    }
    if (tab === 'claims') {
      $('#tabbody').innerHTML =
        `<div class="card"><h2>Sustainability Claims</h2><div class="note warn">These are claims from published sources. Source status does not represent an independent environmental impact assessment.</div>${cs.map(claimCard).join('') || '<div class="empty">No claims in the dataset.</div>'}</div>`;
      return;
    }
    if (tab === 'quality') {
      $('#tabbody').innerHTML =
        `<div class="card"><h2>Verification Status</h2><div class="note">This status describes the recorded source review, not independent verification of environmental impact.</div><dl class="dl">${[
          ['Status', v.verification_status],
          ['Environmental Evidence Level', v.environmental_evidence_level],
          ['Verified On', v.verified_at],
          ['Source Date', v.source_revision_or_publish_date],
          ['Quality Flags', v.quality_flags],
          ['Notes', v.quality_note],
        ]
          .map(([k, val]) => `<dt>${k}</dt><dd>${str(val)}</dd>`)
          .join('')}</dl></div>`;
      return;
    }
    let certs = D.bridge_product_certification.filter((x) => x.product_id === id),
      awards = D.bridge_product_award.filter((x) => x.product_id === id);
    $('#tabbody').innerHTML =
      `<div class="row"><div class="card"><h2>Product Information</h2><dl class="dl">${[
        ['Brand', by('dim_brand', 'brand_id', p.brand_id).brand_name],
        ['Variant', p.variant],
        ['Size / Pack', p.net_content_or_pack],
        ['Packaging', p.packaging],
        ['Ingredients / Materials', p.ingredients_materials],
        ['Specifications', p.key_specs],
        ['Alcohol by Volume (%)', p.alcohol_abv_pct],
        ['Record Grain', p.record_grain],
      ]
        .map(([k, val]) => `<dt>${k}</dt><dd>${str(val)}</dd>`)
        .join(
          '',
        )}</dl></div><div><div class="card"><h2>Environmental Evidence</h2><p>${tag(displayEvidenceLevel(v.environmental_evidence_level), 'neutral')}</p><p class="subtitle">${str(v.quality_note)}</p><div class="note warn">Product-level environmental indicators are not available in this dataset. Company metrics are not a product footprint.</div></div><div class="card" style="margin-top:18px"><h3>Company Profile</h3><p class="subtitle">View environmental metrics and reports for ${esc(companyName(p.company_id))}.</p><a class="button light" href="#company/${p.company_id}">View profile →</a></div></div></div><div class="row"><div class="card"><h2>Certifications & Scope</h2>${certs.map((x) => `<div class="claim"><h3>${esc(by('dim_certification', 'certification_id', x.certification_id).certification_name)}</h3>${tag(x.certification_scope, 'neutral')}<p>${str(x.evidence_text)}</p></div>`).join('') || '<div class="empty">No certifications in the dataset.</div>'}</div><div class="card"><h2>Awards</h2>${awards.map((x) => `<div class="claim"><h3>${esc(by('dim_award', 'award_id', x.award_id).award_name)}</h3>${tag(x.award_scope, 'neutral')}<p>${str(x.evidence_text)}</p></div>`).join('') || '<div class="empty">No awards recorded.</div>'}</div></div><div class="card"><h2>Sustainability Claims</h2>${cs.slice(0, 3).map(claimCard).join('') || '<div class="empty">No product claims.</div>'}</div>`;
  };
  tabs(
    [
      ['overview', 'Overview'],
      ['claims', 'Sustainability Claims'],
      ['sources', 'Sources & Evidence'],
      ['quality', 'Data Quality'],
    ],
    draw,
  );
  draw(selectedTab);
}
function documentCard(d) {
  return `<div class="source-item"><h3>${str(d.title)}</h3><p>${str(d.source_type)} · ${fmt(d.page_count)} pages · fetched ${str(d.fetched_at)}</p><p>${tag(displayCode(d.extraction_status), 'neutral')} ${tag('Automatically extracted; not reviewed', 'warn')}</p>${sourceLink({ source_url: d.source_url })}<details><summary>Source details and extracted first-page text</summary><p>SHA-256: ${esc(d.content_sha256)}</p><pre>${str(d.first_page_excerpt)}</pre></details></div>`;
}
function sourceCard(s) {
  return `<div class="source-item"><h3>${str(s.source_title)}</h3><p>${str(s.source_type)} ${s.source_role ? '· ' + str(s.source_role) : ''}</p><p>${linkStatus(s.source_id)}</p>${sourceLink(s)}</div>`;
}
function claimCard(c) {
  let backing = claimSources(c.claim_id),
    context = sources(c.product_id).filter(
      (s) => !backing.some((b) => b.source_id === s.source_id),
    );
  return `<div class="claim"><h3>${esc(c.claim_text)}</h3><p>Scope: ${str(c.claim_scope)} · recorded status: ${str(c.claim_status)}</p><p>${backing
    .map((s) =>
      tag(displaySupportLevel(s.support_level), s.support_level === 'THIRD_PARTY' ? '' : 'warn'),
    )
    .join(' ')}</p>${
    backing.length
      ? backing
          .map(
            (s) =>
              `<p>Backed by ${str(s.source_title)} (${str(s.source_type)})</p><p>${linkStatus(s.source_id)} ${sourceLink(s)}</p>`,
          )
          .join('')
      : '<p>No source in the dataset is linked to this claim. The claim is recorded; its backing is not.</p>'
  }${context.length ? `<details><summary>Other sources recorded for this product (${context.length})</summary>${context.map(sourceCard).join('')}</details>` : ''}</div>`;
}
function reportCard(r) {
  return `<div class="source-item"><h3>${str(r.source_file)}</h3><p>${esc(companyName(r.company_id))} · ${esc(r.report_type)} · ${r.report_year}</p><small>ID ${esc(r.report_id)} · Source PDF not included</small></div>`;
}
// Counted rather than written down, so the sentences stay true as evidence changes.
function supportSummary() {
  let total = D.bridge_claim_source.length,
    independent = D.bridge_claim_source.filter((x) => x.support_level === 'THIRD_PARTY').length;
  if (!total) return 'No claim is linked to a source yet.';
  return `Each claim is linked to the source that backs it. ${independent} of ${total} rest on an independent publication; the other ${total - independent} rest on the subject company's own publication.`;
}
// A site migration that keeps the path still leads to the cited document, so it is not
// counted here. A changed path or a dead link is: the address in the citation no longer
// returns what was cited.
function citationSummary() {
  let checks = D.fact_source_check || [];
  if (!checks.length) return '';
  let lost = new Set(
      checks
        .filter((c) => c.outcome !== 'REACHABLE' && c.outcome !== 'MOVED_HOST')
        .map((c) => c.source_id),
    ),
    affected = D.bridge_claim_source.filter((x) => lost.has(x.source_id)).length,
    when = checkedOn(checks[0]);
  if (!lost.size) return `Every cited source still resolved when last checked on ${when}.`;
  return `${lost.size} of ${checks.length} cited sources no longer resolve to the address recorded for them, affecting ${affected} of ${D.bridge_claim_source.length} claims. Last checked ${when}. Reaching a page is not the same as the claim still being on it.`;
}
// Why the independent-publication count above is zero: the only third-party environmental
// certification within reach does not cover this sector. Counted, so it corrects itself if
// the register ever grows to include one of these companies.
function ecolabelSummary() {
  let reg = D.dim_ecolabel_certificate || [];
  if (!reg.length) return '';
  let holders = new Set(reg.map((c) => c.holder_name)).size,
    years = [...new Set(reg.map((c) => c.decision_date.slice(0, 4)))].sort(),
    studied = new Set(D.dim_company.map((c) => c.company_name)),
    overlap = reg.filter((c) => [...studied].some((n) => c.holder_name.includes(n))).length;
  return `Nhãn sinh thái Việt Nam, the national ecolabel, is the only third-party environmental certification this dataset can reach. Its register holds ${reg.length} certificates (${years.join('-')}) across ${holders} holders, every one of them plastic packaging, and ${overlap === 0 ? 'none is held by a company covered here' : overlap + ' are held by a company covered here'}. The scheme does not currently extend to food and beverage, so no claim above could be backed by it even in principle.`;
}
// ---------------------------------------------------------------------------------------
// Counted summaries, shared by the overview and the panels.
//
// Every figure below is derived from the loaded data, never written into the template.
// Counts drift on each ingest, and a number typed into a sentence goes stale without
// anything failing. Where a count is zero that is the finding, so it is rendered at the
// same weight as a count that is not.

// `i` is only ever a bar segment or a legend swatch in this interface.
const REVIEW_TONE = { extracted: 'ok', needs_review: 'caution', not_reported: 'quiet' };
function reviewSegments() {
  return [...D.quality]
    .sort((a, b) => b.count - a.count)
    .map((r) => ({
      tone: REVIEW_TONE[r.review_status] || 'quiet',
      count: r.count,
      label: displayCode(r.review_status, 'review_status'),
    }));
}
function claimSegments() {
  let rows = D.bridge_claim_source || [],
    independent = rows.filter((x) => x.support_level === 'THIRD_PARTY').length;
  return [
    { tone: 'ok', count: independent, label: tr('label.independent') },
    { tone: 'caution', count: rows.length - independent, label: tr('label.selfPublished') },
  ];
}
function citationSegments() {
  let checks = D.fact_source_check || [],
    resolves = checks.filter((c) => stillResolves(c.outcome)).length,
    moved = checks.filter((c) => c.outcome === 'MOVED_PATH').length;
  return [
    { tone: 'ok', count: resolves, label: tr('label.citedPageStillThere') },
    { tone: 'caution', count: moved, label: tr('label.citedPageMoved') },
    {
      tone: 'broken',
      count: checks.length - resolves - moved,
      label: tr('label.nothingAtAddress'),
    },
  ];
}
// Widths are computed here, so the bare interpolation is this file's own arithmetic.
const segmentBar = (segments, total) =>
  // An empty track under a count that is not a proportion reads as "0% of something".
  total && segments.some((s) => s.count > 0)
    ? `<div class="ledger-bar">${segments
        .filter((s) => s.count > 0)
        .map(
          (s) =>
            `<i class="${s.tone}" style="width:${(s.count / total) * 100}%" title="${esc(s.label)}: ${fmt(s.count)}"></i>`,
        )
        .join('')}</div>`
    : '';
const legend = (segments) =>
  `<div class="legend">${segments
    .map(
      (s) =>
        `<span class="legend-item"><i class="${s.tone}"></i>${esc(s.label)} <b class="figure">${fmt(s.count)}</b></span>`,
    )
    .join('')}</div>`;
// `note` is caller-supplied markup: callers escape every value they interpolate into it.
const ledgerRow = (label, figure, unit, segments, note) =>
  `<div class="ledger-row"><div class="ledger-label">${esc(label)}</div><div><b class="ledger-figure">${fmt(figure)} <em>${esc(unit)}</em></b>${segmentBar(segments || [], figure)}</div><p class="ledger-note">${note}</p></div>`;

// The coverage matrix: seven companies against the ten metric categories, counts in the
// cells. Rendered as a table because that is what it is -- and because a table gives the
// sticky header, the scroll container and the row hover without inventing any of them.
// Shading is a four-step ramp on the count; the count is printed too, so the reading never
// depends on telling two greens apart. An empty cell is the point of the panel.
function coverageMatrix() {
  let categories = [...new Set((D.company_categories || []).map((x) => x.category))].sort();
  let cell = (companyId, category) =>
    (D.company_categories || []).find((x) => x.company_id === companyId && x.category === category);
  let peak = Math.max(1, ...(D.company_categories || []).map((x) => x.observations));
  let step = (n) =>
    n === 0 ? 0 : n / peak > 0.5 ? 4 : n / peak > 0.2 ? 3 : n / peak > 0.05 ? 2 : 1;
  return `<div class="tablewrap"><table class="matrix"><thead><tr><th>${esc(tr('col.company'))}</th>${categories
    .map((c) => `<th class="num">${esc(displayCode(c, 'category'))}</th>`)
    .join(
      '',
    )}<th class="num">${esc(tr('col.observations'))}</th><th class="num">${esc(tr('col.products'))}</th></tr></thead><tbody>${D.dim_company
    .map((c) => {
      let s = stats(c.company_id),
        ps = products(c.company_id).length;
      return `<tr><td><a href="#company/${encodeURIComponent(c.company_id)}">${esc(c.company_name)}</a></td>${categories
        .map((cat) => {
          let hit = cell(c.company_id, cat);
          let n = hit ? hit.observations : 0;
          return `<td class="num cell cell-${step(n)}" title="${esc(c.company_name)} · ${esc(displayCode(cat, 'category'))}: ${esc(n ? tr('matrix.cellCount', { n: fmt(n) }) : tr('matrix.cellNone'))}">${n ? fmt(n) : '<span class="none">–</span>'}</td>`;
        })
        .join(
          '',
        )}<td class="num"><b class="figure">${fmt(s.observations)}</b></td><td class="num ${ps ? '' : 'cell-0'}">${ps ? `<b class="figure">${fmt(ps)}</b>` : '<span class="none">–</span>'}</td></tr>`;
    })
    .join('')}</tbody></table></div>`;
}
// Said in words, because the matrix shows the shape and a reader still needs the reading.
function coverageTakeaway() {
  let counts = D.dim_company.map((c) => stats(c.company_id).observations).sort((a, b) => a - b);
  let low = counts[0],
    high = counts[counts.length - 1];
  let noProducts = D.dim_company.filter((c) => products(c.company_id).length === 0);
  let categories = new Set((D.company_categories || []).map((x) => x.category));
  let gaps = D.dim_company.reduce(
    (n, c) =>
      n +
      [...categories].filter(
        (cat) =>
          !(D.company_categories || []).some(
            (x) => x.company_id === c.company_id && x.category === cat,
          ),
      ).length,
    0,
  );
  // Composed, not concatenated: Vietnamese puts the clause order differently, and the
  // English original needed has/have agreement that the phrasing now avoids entirely.
  return esc(
    tr('matrix.takeaway', {
      ratio: Math.round(high / Math.max(1, low)),
      low: fmt(low),
      high: fmt(high),
      pairs: fmt(D.dim_company.length * categories.size),
      gaps: fmt(gaps),
      noProducts: noProducts.length
        ? tr('matrix.noProducts', { names: noProducts.map((c) => c.company_name).join(', ') })
        : '',
    }),
  );
}

function ecolabelCard(c) {
  return `<div class="source-item"><h3>${str(c.product_name)}</h3><p>${str(c.holder_name)}</p><p>${tag(str(c.certificate_code), 'neutral')} ${tag('Valid to ' + str(c.valid_until))}</p><small>${str(c.decision_number)} · ${str(c.decision_date)} · ${esc(c.certified_material)}</small></div>`;
}
// The Provincial Green Index is reference data about provinces, not about the companies in
// this dataset, and the two are deliberately not joined -- see provinceScopeNote(). It arrives
// from its own endpoint rather than the catalog because 882 scores should not be in the
// first-paint payload for a panel most visits never open.
let provinceIndex = null;
async function loadProvinceIndex() {
  if (!provinceIndex) provinceIndex = await api('/api/province-index');
  return provinceIndex;
}
function provinceEditionNote(rows, edition) {
  let counts = (e) =>
    JSON.stringify(
      [
        ...new Set(
          rows
            .filter((r) => String(r.edition_year) === String(e) && r.indicator_count)
            .map((r) => r.component_number + ':' + r.indicator_count),
        ),
      ].sort(),
    );
  let editions = [...new Set(rows.map((r) => String(r.edition_year)))].sort(),
    moved = editions.filter((e, i) => i > 0 && counts(e) !== counts(editions[i - 1]));
  return `VCCI rebuilt the indicator set between editions${
    moved.length ? ' (' + moved.join(' and ') + ')' : ''
  }, so these scores are ${editions.length} separate cross-sections, not a time series. Ranking provinces against each other within ${edition} is sound; reading one province's score across editions is mostly a measure of VCCI's methodology changing, so the dashboard does not chart it.`;
}
function provinceScopeNote() {
  return "PGI scores a provincial government's environmental governance, as reported by businesses operating there. It is not a score for any company, and nothing here is joined to the companies above: the annual reports publish lists of legal entities rather than lists of production sites, so a company-to-province link could not be sourced evenly enough to publish.";
}
// PGI scores cluster tightly -- the 2024 overall index runs 20.7 to 29.0 -- so scaling the
// bars from zero renders 63 near-identical full-width bars and the ranking becomes
// unreadable. The track spans the observed range instead, with a small margin so the last
// province still has a visible bar. A truncated baseline overstates differences unless the
// reader is told, so provinceScaleNote() prints the endpoints directly above the list.
const PGI_MARGIN = 0.08;
const pgiScale = (scores) => {
  let low = Math.min(...scores),
    high = Math.max(...scores),
    pad = (high - low) * PGI_MARGIN || 1;
  return { low, high, floor: low - pad };
};
function provinceScaleNote(scale, count) {
  return `<div class="scale-note"><span>Bar axis starts at <b>${fmt(Math.round(scale.floor * 100) / 100)}</b>, not zero</span><span>${fmt(count)} provinces · published range <b>${fmt(scale.low)}</b> to <b>${fmt(scale.high)}</b></span></div>`;
}
function provinceRow(r, rank, scale) {
  let span = scale.high - scale.floor || 1;
  let width = Math.max(1.5, ((Number(r.score) - scale.floor) / span) * 100);
  return `<div class="bar-row" title="${esc(r.province_name_en + ' · ' + r.region_en)}"><span><b class="rank">${rank}</b>${esc(r.province_name)}</span><div class="bar-track"><i style="width:${width}%"></i></div><b>${fmt(r.score)}</b></div>`;
}
async function provincesPage() {
  let mine = requestId;
  $('#content').innerHTML =
    heading(
      'Provincial context',
      'Provincial Green Index',
      "VCCI's environmental governance score for all 63 provinces, held as published reference data.",
    ) + '<div class="loading">Loading the provincial index…</div>';
  let rows;
  try {
    rows = await loadProvinceIndex();
  } catch (e) {
    if (mine === requestId) $('#content').innerHTML = `<div class="error">${esc(e.message)}</div>`;
    return;
  }
  if (mine !== requestId || !rows.length) {
    if (mine === requestId)
      $('#content').innerHTML = '<div class="empty">No provincial data.</div>';
    return;
  }
  let editions = [...new Set(rows.map((r) => String(r.edition_year)))].sort().reverse(),
    components = [...new Map(rows.map((r) => [r.pgi_component_id, r])).values()].sort(
      (a, b) => a.component_number - b.component_number,
    ),
    regions = [...new Set(rows.map((r) => r.region_en))].sort();
  $('#content').innerHTML =
    heading(
      'Provincial context',
      'Provincial Green Index',
      `${fmt(rows.length)} published scores: ${fmt(new Set(rows.map((r) => r.province_id)).size)} provinces, ${fmt(editions.length)} editions, ${fmt(components.length)} components. Reference data about provincial government, not about the companies in this dataset.`,
    ) +
    `<div class="note warn">${esc(provinceEditionNote(rows, editions[0]))}</div><div class="note">${esc(provinceScopeNote())}</div><div class="toolbar"><select id="edition" aria-label="PGI edition">${editions
      .map((e) => `<option value="${esc(e)}">${esc(e)} edition</option>`)
      .join('')}</select><select id="component" aria-label="Index or component">${components
      .map((c) => `<option value="${esc(c.pgi_component_id)}">${esc(c.component_name_en)}</option>`)
      .join(
        '',
      )}</select><select id="region" aria-label="Filter by region"><option value="">All regions</option>${regions
      .map((r) => `<option value="${esc(r)}">${esc(r)}</option>`)
      .join(
        '',
      )}</select><span id="count" class="count"></span></div><div id="pgi-meta"></div><div id="results"></div>`;
  let run = () => {
    let edition = $('#edition').value,
      componentId = $('#component').value,
      region = $('#region').value,
      picked = rows.filter(
        (r) =>
          String(r.edition_year) === edition &&
          r.pgi_component_id === componentId &&
          (!region || r.region_en === region),
      );
    // 2023 publishes no overall index, so that pairing is legitimately empty.
    if (!picked.length) {
      $('#count').textContent = '0 provinces';
      $('#pgi-meta').innerHTML = '';
      $('#results').innerHTML = `<div class="empty">The ${esc(
        edition,
      )} edition does not publish this score. The overall index is published for ${esc(
        [
          ...new Set(
            rows
              .filter((r) => String(r.component_number) === '0')
              .map((r) => String(r.edition_year)),
          ),
        ]
          .sort()
          .join(' and '),
      )} only.</div>`;
      return;
    }
    let sorted = [...picked].sort((a, b) => Number(b.score) - Number(a.score)),
      scale = pgiScale(sorted.map((r) => Number(r.score))),
      indicators = sorted[0].indicator_count;
    $('#count').textContent = sorted.length + ' provinces';
    $('#pgi-meta').innerHTML = `<div class="note">${esc(
      indicators
        ? `Built from ${indicators} indicators in the ${edition} edition. Comparable with the other provinces listed here, not with the same component in another edition.`
        : `The published overall index for ${edition}. VCCI totals it from unrounded inputs, so it is not exactly the sum of the four components shown separately here.`,
    )} Source: ${esc(sorted[0].source_file)}</div>`;
    $('#results').innerHTML =
      provinceScaleNote(scale, sorted.length) +
      sorted.map((r, i) => provinceRow(r, i + 1, scale)).join('');
  };
  $('#edition').onchange = run;
  $('#component').onchange = run;
  $('#region').onchange = run;
  run();
}
// The two headline results of the claim-verification work, set as fractions because the
// denominator is the point: 0 of 20 is a measurement that was implemented and came back
// empty, not a feature that was never built.
function claimFindingHero() {
  let backing = D.bridge_claim_source || [],
    independent = backing.filter((x) => x.support_level === 'THIRD_PARTY').length,
    checks = D.fact_source_check || [],
    resolving = checks.filter((c) => stillResolves(c.outcome)).length;
  let ratio = (num, den, caption) =>
    `<div class="ratio"><span class="ratio-num">${fmt(num).padStart(fmt(den).length, '\u2007')} / ${fmt(den)}</span><span class="ratio-den">${esc(caption)}</span></div>`;
  return `<section class="finding-hero"><div>${ratio(
    independent,
    backing.length,
    'claims rest on a publication by someone other than the company making them',
  )}${ratio(
    resolving,
    checks.length,
    'cited sources still lead to the page that was cited',
  )}</div><div><h2>What stands behind a green claim</h2><p>${esc(supportSummary())}</p><p>${esc(citationSummary())}</p></div></section>`;
}

function claimsPage() {
  $('#content').innerHTML =
    heading(
      'Evidence explorer',
      'Green Claims',
      'Search sustainability claims by product and review their evidence scope.',
    ) +
    claimFindingHero() +
    `${ecolabelSummary() ? `<div class="note">${esc(ecolabelSummary())}</div>` : ''}<div class="note warn">No automated green score is calculated. Claims are extracted from published sources and are not a life-cycle assessment result.</div><div class="toolbar"><input id="search" placeholder="Search claim text…" aria-label="Search claims"><select id="companyfilter" aria-label="Filter by company">${options(D.dim_company, 'company_id', 'company_name', '', 'All companies')}</select><select id="supportfilter" aria-label="Filter by who published the backing source"><option value="">Any backing source</option><option value="THIRD_PARTY">Independent publication</option><option value="SELF_DECLARED">Company's own publication</option><option value="none">No source linked</option></select><span id="count" class="count"></span></div><div id="results"></div>`;
  let run = () => {
    let q = $('#search').value.toLowerCase(),
      co = $('#companyfilter').value,
      sup = $('#supportfilter').value,
      cs = D.fact_product_sustainability_claim.filter((c) => {
        let backing = claimSources(c.claim_id);
        return (
          c.claim_text.toLowerCase().includes(q) &&
          (!co || product(c.product_id).company_id === co) &&
          (!sup ||
            (sup === 'none' ? !backing.length : backing.some((s) => s.support_level === sup)))
        );
      });
    $('#count').textContent =
      cs.length === D.fact_product_sustainability_claim.length
        ? fmt(cs.length) + ' claims'
        : `${fmt(cs.length)} of ${fmt(D.fact_product_sustainability_claim.length)} claims`;
    $('#results').innerHTML = cs.length
      ? `<div class="card">${cs
          .map(
            (c) =>
              `<div class="claim-group"><div class="eyebrow">${esc(companyName(product(c.product_id).company_id))} · <a href="#product/${encodeURIComponent(c.product_id)}">${esc(product(c.product_id).product_name)}</a></div>${claimCard(c)}</div>`,
          )
          .join('')}</div>`
      : '<div class="empty">No claim matches these filters. Every claim in the dataset is listed when the filters are cleared.</div>';
  };
  $('#search').oninput = run;
  $('#companyfilter').onchange = run;
  $('#supportfilter').onchange = run;
  run();
}
function reportsPage() {
  let checks = D.fact_source_check || [],
    cite = citationSegments(),
    ecolabels = D.dim_ecolabel_certificate || [];
  $('#content').innerHTML =
    heading(
      'Sources & research data',
      'Reports, Sources & Dataset',
      'Where every figure came from, whether the citation still works, and how to take the data away.',
    ) +
    `<section class="overview-section" style="margin-top:0"><div class="overview-section-head"><div><h2>Citation health</h2><p>Every source URL was fetched and recorded on one date. A link check is not a check that the claim is still on the page.</p></div></div><div class="ledger">${ledgerRow(
      'Cited sources',
      checks.length,
      'URLs checked',
      cite,
      // citationSummary() already names the check date; repeating it here said it twice.
      esc(citationSummary() || 'No source has been link-checked yet.'),
    )}${ledgerRow(
      'Company reports',
      D.dim_report.length,
      'documents',
      null,
      `Annual and sustainability reports registered against ${esc(String(D.dim_company.length))} companies. Page numbers are recorded for each observation; the source PDFs themselves are not distributed with this site.`,
    )}${ledgerRow(
      'Ecolabel register',
      ecolabels.length,
      'certificates',
      null,
      esc(ecolabelSummary() || 'The national ecolabel register is not loaded.'),
    )}</div>${legend(cite)}</section>
    <section class="overview-section"><div class="overview-section-head"><div><h2>Take the data</h2><p>UTF-8 CSV, exactly the table as the database holds it.</p></div></div><div class="toolbar"><select id="exporttable" aria-label="Select a table to export as CSV">${Object.keys(
      D,
    )
      .filter((x) => x.startsWith('dim_') || x.startsWith('fact_') || x.startsWith('bridge_'))
      .concat(['fact_environment_metric'])
      .map((n) => `<option>${esc(n)}</option>`)
      .join(
        '',
      )}</select><button class="primary" id="export">Download CSV</button></div><div class="note">Strings beginning with a formula character are prefixed in the exported file, so opening it in Excel cannot execute them.</div></section>
    <section class="overview-section"><div class="overview-section-head"><div><h2>Browse the record</h2><p>Search across product sources, company reports and the ecolabel register at once.</p></div></div><div class="toolbar"><input id="search" placeholder="Search sources, reports or certificates…" aria-label="Search sources"><span id="count" class="count"></span></div><div class="row"><section class="card"><h2>Product sources</h2><div id="source-results"></div></section><section class="card"><h2>Company reports</h2><div id="report-results"></div></section></div><section class="card"><h2>Vietnam Ecolabel register</h2><p class="subtitle">Nhãn sinh thái Việt Nam — the ministry's own register, held as third-party reference. No company covered here appears in it.</p><div id="ecolabel-results"></div></section></section>`;
  $('#export').onclick = () => {
    location.href = exportUrl($('#exporttable').value);
  };
  let run = () => {
    let q = $('#search').value.toLowerCase();
    let sources = D.dim_source.filter((x) =>
        (x.source_title + ' ' + x.source_type).toLowerCase().includes(q),
      ),
      reports = D.dim_report.filter((x) =>
        (x.source_file + ' ' + companyName(x.company_id)).toLowerCase().includes(q),
      ),
      certs = ecolabels.filter((x) =>
        (x.product_name + ' ' + x.holder_name + ' ' + x.certificate_code).toLowerCase().includes(q),
      );
    $('#count').textContent =
      `${sources.length} sources · ${reports.length} reports · ${certs.length} certificates`;
    $('#source-results').innerHTML =
      sources.map(sourceCard).join('') ||
      '<div class="empty">No source matches that text. Clear the box to see all ' +
        D.dim_source.length +
        '.</div>';
    $('#report-results').innerHTML =
      reports.map(reportCard).join('') ||
      '<div class="empty">No report matches that text. Clear the box to see all ' +
        D.dim_report.length +
        '.</div>';
    $('#ecolabel-results').innerHTML =
      certs.map(ecolabelCard).join('') ||
      '<div class="empty">No certificate matches that text. Clear the box to see all ' +
        ecolabels.length +
        '.</div>';
  };
  $('#search').oninput = run;
  run();
}
function qualityPage() {
  let split = reviewSegments(),
    levels = Object.entries(
      D.fact_product_verification.reduce(
        (acc, v) => (
          (acc[v.environmental_evidence_level] = (acc[v.environmental_evidence_level] || 0) + 1),
          acc
        ),
        {},
      ),
    ).sort((a, b) => b[1] - a[1]),
    types = D.measurement_types || [];
  $('#content').innerHTML =
    heading(
      'Data transparency',
      'Data Quality & Scope',
      'What the dataset records about its own reliability. Read this before using a figure.',
    ) +
    `<section class="overview-section" style="margin-top:0"><div class="overview-section-head"><div><h2>How the observations were reviewed</h2><p>Review status describes handling, not accuracy. Extracted means a value was read from a source document and checked against it — not that the figure was independently verified.</p></div></div><div class="ledger">${ledgerRow(
      'Observations',
      D.summary.observations,
      'records',
      split,
      tr('quality.spanNote', {
        companies: fmt(D.dim_company.length),
        firstActual: D.summary.first_actual_year,
        lastActual: D.summary.last_actual_year,
        first: D.summary.first_year,
        last: D.summary.last_year,
      }),
    )}</div>${legend(split)}</section>
    <section class="overview-section"><div class="overview-section-head"><div><h2>What each observation measures</h2><p>An observation may be an achieved figure, a future target, a design capacity or a reported saving. These are not comparable with one another, so the column that separates them is shown in full.</p></div></div><div class="card">${types
      .map(
        (t) =>
          `<div class="bar-row"><span>${esc(displayCode(t.measurement_type, 'measurement_type'))}</span><div class="bar-track"><i style="width:${(t.count / Math.max(...types.map((x) => x.count))) * 100}%"></i></div><b>${fmt(t.count)}</b></div>`,
      )
      .join(
        '',
      )}<div class="note">Bars are scaled against the largest category, which is the only way the nine small ones are visible at all.</div></div></section>
    <section class="overview-section"><div class="overview-section-head"><div><h2>Product-level environmental evidence</h2><p>What kind of evidence exists for each of the ${esc(String(D.dim_product.length))} product records. Most of it is not environmental.</p></div></div><div class="card">${levels
      .map(
        ([level, n]) =>
          `<div class="bar-row"><span>${esc(displayEvidenceLevel(level))}</span><div class="bar-track"><i style="width:${(n / D.fact_product_verification.length) * 100}%"></i></div><b>${fmt(n)}</b></div>`,
      )
      .join(
        '',
      )}<div class="note">${esc(String(levels.filter(([l]) => /^NO_PRODUCT_GREEN_EVIDENCE$/.test(l)).reduce((n, [, c]) => n + c, 0)))} of ${esc(String(D.fact_product_verification.length))} product records carry no product-level environmental evidence at all. Company-level figures are not a substitute: they cover a whole business, not one product.</div></div></section>
    <section class="overview-section"><div class="overview-section-head"><div><h2>How to read these records</h2><p>Four rules the data imposes on its own interpretation.</p></div></div><div class="row"><div class="card"><h3>Values and units are preserved</h3><p>Nothing is converted or summed across units, and qualifiers are kept. An unreported value shows as “—”, never as zero.</p><h3>Series are scope-aware</h3><p>A series is separated by company, metric, entity, boundary, unit and measurement type. A year holding more than one observation is not reduced to a single value.</p></div><div class="card"><h3>Certifications carry their scope</h3><p>A certification is shown with the scope recorded for it, and is never assumed to cover the whole product.</p><h3>No score is produced</h3><p>There is no green score, no company ranking and no life-cycle assessment here. Coverage counts describe what was published, not how a company performed.</p></div></div><div class="note">Last loaded ${esc(D.imports[0]?.loaded_at || 'Unknown')}. Each import validates primary keys, references and numeric types before writing.</div></section>`;
}
function missing() {
  $('#content').innerHTML =
    '<div class="empty">Record not found. <a href="#home">Back to overview →</a></div>';
}
async function route() {
  if (!D) return;
  requestId++;
  selectedTab = 'overview';
  let [name, id] = (location.hash.slice(1).split('?')[0] || 'home').split('/'),
    active = name === 'company' ? 'companies' : name === 'product' ? 'products' : name;
  document.querySelectorAll('[data-nav]').forEach((a) => {
    let selected = a.dataset.nav === active;
    a.classList.toggle('active', selected);
    if (selected) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  });
  // Density is a property of the route, not of a component: MASTER 5.6 assigns the two
  // consumer-facing product surfaces the relaxed variant and everything else the standard
  // one. Setting it here means no page function has to know about density, and no component
  // is redefined -- only the five tokens in [data-density] change.
  document.documentElement.dataset.density =
    name === 'products' || name === 'product' ? 'relaxed' : 'standard';
  let sectionKey = nav.find((n) => n[0] === active)?.[2];
  $('#breadcrumb').textContent =
    tr('shell.workspace') +
    ' / ' +
    (sectionKey ? tr(sectionKey) : tr('nav.profile')) +
    (id ? ' / ' + id : '');
  closeMenu();
  try {
    (
      ({
        home,
        companies: companyList,
        products: productList,
        company: () => companyDetail(id),
        product: () => productDetail(id),
        claims: claimsPage,
        provinces: provincesPage,
        reports: reportsPage,
        quality: qualityPage,
      })[name] || missing
    )();
    window.scrollTo(0, 0);
  } catch (e) {
    $('#content').innerHTML = `<div class="error">${esc(e.message)}</div>`;
  }
}
window.addEventListener('hashchange', route);

// --- language -------------------------------------------------------------------------
// Resolve the locale before the first render, so nothing is ever painted in one language
// and swapped to the other. Switching re-renders in place: the dashboard is hash-routed, so
// the viewer keeps the exact record they were looking at.
I18N.apply();
function paintLangButton() {
  let button = $('#lang');
  if (!button) return;
  let other = I18N.locale === 'vi' ? 'en' : 'vi';
  button.textContent = I18N.STRINGS[other]['lang.' + other];
  button.setAttribute('lang', other);
}
paintLangButton();
if ($('#lang')) {
  $('#lang').onclick = () => {
    I18N.setLocale(I18N.locale === 'vi' ? 'en' : 'vi');
    I18N.apply();
    renderNav();
    paintLangButton();
    if (D) route();
  };
}

api('/api/catalog')
  .then((d) => {
    D = d;
    route();
  })
  .catch((e) => {
    // The listener is attached rather than written as an onclick attribute: the deployment
    // sends a Content-Security-Policy with `script-src 'self'`, which blocks inline handlers,
    // and a Retry button that does nothing is worse than no Retry button.
    $('#content').innerHTML =
      `<div class="error"><h2>${esc(tr('error.couldNotConnect'))}</h2><p>${esc(e.message)}</p><button class="primary" id="retry">${esc(tr('action.retry'))}</button></div>`;
    $('#retry').onclick = () => location.reload();
  });
