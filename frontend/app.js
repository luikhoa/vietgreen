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
const imageOrInitial = (path, label, kind = 'logo') => {
  const src = assetPath(path);
  return `<div class="${kind}-frame">${src ? `<img src="${esc(src)}" alt="${esc(label)}" loading="lazy" onerror="this.hidden=true;this.nextElementSibling.hidden=false">` : ''}<span ${src ? 'hidden' : ''}>${kind === 'product-photo' ? '◇' : esc(String(label || '?').slice(0, 1))}</span></div>`;
};
const stats = (id) =>
  D.company_stats.find((x) => x.company_id === id) || { observations: 0, metrics: 0 };
const products = (id) => D.dim_product.filter((x) => x.company_id === id);
const claims = (id) => D.fact_product_sustainability_claim.filter((x) => x.product_id === id);
const verification = (id) => D.fact_product_verification.find((x) => x.product_id === id) || {};
const metricName = (id) => by('dim_metric', 'metric_id', id).metric_name_vi || id;
const displayCode = (v) =>
  String(v || 'Not reported')
    .replaceAll('_', ' ')
    .replace(/\b[a-z]/g, (m) => m.toUpperCase());
const displayEvidenceLevel = (v) =>
  ({
    NO_PRODUCT_GREEN_EVIDENCE: 'No product-level environmental evidence',
    TECHNICAL_PRODUCT_ONLY: 'Technical product information only',
  })[v] || displayCode(v || 'Unclassified');
const displaySupportLevel = (v) =>
  ({
    SELF_DECLARED: "Company's own publication",
    THIRD_PARTY: 'Independent publication',
  })[v] || displayCode(v || 'Unclassified');
const sources = (id) =>
  D.bridge_product_source
    .filter((x) => x.product_id === id)
    .map((x) => ({ ...by('dim_source', 'source_id', x.source_id), source_role: x.source_role }));
const sourceCheck = (id) => D.fact_source_check.find((x) => x.source_id === id) || {};
const displayLinkOutcome = (v) =>
  ({
    REACHABLE: 'Link resolves',
    MOVED_HOST: 'Site moved, same page',
    MOVED_PATH: 'Cited page no longer at this address',
    NOT_FOUND: 'Link is dead',
    SERVER_ERROR: 'Source server erroring',
    UNREACHABLE: 'Could not reach source',
  })[v] || displayCode(v || 'Not checked');
// A moved or dead citation is a finding; a working one is reassurance, not a badge.
const linkTone = (v) => (v === 'REACHABLE' ? 'neutral' : v === 'MOVED_HOST' ? '' : 'warn');
const checkedOn = (c) => (c.checked_at ? String(c.checked_at).slice(0, 10) : '');
const linkStatus = (id) => {
  let c = sourceCheck(id);
  if (!c.outcome) return '';
  return `${tag(displayLinkOutcome(c.outcome), linkTone(c.outcome))}<small> · checked ${esc(checkedOn(c))}${
    c.final_url ? ' · now resolves to ' + esc(c.final_url) : ''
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
  p.image_path
    ? imageOrInitial(p.image_path, p.product_name, 'product-photo')
    : `<div class="product-art"><div class="pack">${esc(companyName(p.company_id).split(' ')[0].slice(0, 7))}</div><small>Image coming soon</small></div>`;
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
  ['home', 'layout-dashboard', 'Overview'],
  ['companies', 'building-2', 'Companies'],
  ['products', 'package-search', 'Products'],
  ['claims', 'file-search', 'Green Claims'],
  ['reports', 'files', 'Reports & Sources'],
  ['provinces', 'map-pin', 'Provincial Context'],
  ['quality', 'shield-check', 'Data Quality'],
];
$('#nav').innerHTML =
  nav
    .map(
      ([id, ico, name]) => `<a href="#${id}" data-nav="${id}">${icon(ico)}<span>${name}</span></a>`,
    )
    .join('') +
  '<div class="nav-caption nav-upcoming">Coming next</div>' +
  [
    ['Consumption', 'shopping-basket'],
    ['Knowledge Graph', 'network'],
    ['AI Assistant', 'bot'],
  ]
    .map(
      ([n, ico]) =>
        `<div class="planned" aria-disabled="true">${icon(ico)}<span>${n}</span><small>Planned</small></div>`,
    )
    .join('');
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
  return `<a class="card company-card" href="#company/${c.company_id}"><div class="company-top">${imageOrInitial(c.logo_path, c.company_name)}<div><h3>${esc(c.company_name)}</h3><small>${str(by('dim_industry', 'industry_id', c.industry_id).industry_name)}</small></div></div><div class="mini-stats"><div><b>${fmt(s.observations)}</b><small>OBSERVATIONS</small></div><div><b>${ps.length}</b><small>PRODUCTS</small></div><div><b>${s.metrics}</b><small>METRICS</small></div></div><div class="bottomline">${tag('Published data available')}<span>View profile ↗</span></div></a>`;
}
function productCard(p) {
  let v = verification(p.product_id);
  return `<a class="card product-card" href="#product/${p.product_id}">${art(p)}<div class="eyebrow">${esc(companyName(p.company_id))}</div><h3>${esc(p.product_name)}</h3><p>${str(p.net_content_or_pack)} · ${str(p.variant)}</p><div class="bottomline">${tag(claims(p.product_id).length + ' claims', claims(p.product_id).length ? '' : 'neutral')}<span>Details ↗</span></div><div style="margin-top:9px">${tag(displayEvidenceLevel(v.environmental_evidence_level), 'neutral')}</div></a>`;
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
    `<section class="hero"><div class="identity">${imageOrInitial(c.logo_path, c.company_name)}<div><div class="eyebrow">COMPANY PROFILE · ${id}</div><h1>${esc(c.company_name)}</h1><p>${str(by('dim_industry', 'industry_id', c.industry_id).industry_name)} · Vietnam</p>${tag('Published data')}${' '}${tag(s.first_year && s.last_year ? s.first_year + '–' + s.last_year : 'No reporting years', 'neutral')}</div></div><div class="hero-side"><div class="eyebrow">EVIDENCE & COVERAGE</div><strong>${reports.length} reports</strong><p>${s.metrics} metrics · ${fmt(s.observations)} observations</p><small>Review status is shown for each record</small></div></section><div class="tabs"></div><div class="tabbody" id="tabbody"></div>`;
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
              `<div class="coverage-item"><strong>${esc(displayCode(x.category))}</strong><span>${fmt(x.observations)} observations · ${fmt(x.missing_values)} without numeric values</span></div>`,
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
    target.innerHTML = `<div class="tablewrap"><table><thead><tr><th>Metric</th><th>Year</th><th>Value</th><th>Unit</th><th>Scope</th><th>Review Status</th></tr></thead><tbody>${res.rows.map((r, i) => `<tr class="metricrow" data-row="${i}" tabindex="0" role="button" aria-label="View evidence for ${esc(r.metric_name_vi)}"><td><strong>${esc(r.metric_name_vi)}</strong><br><small>${esc(r.source_metric_name_vi)}</small></td><td>${r.year}</td><td>${esc(qual(r.value_qualifier))} ${fmt(r.value)}</td><td>${esc(r.unit_code)}</td><td>${str(r.entity)}<br><small>${str(r.boundary)} · ${str(r.measurement_type)}</small></td><td>${tag(r.review_status || 'Not reviewed', 'neutral')}</td></tr>`).join('') || '<tr><td colspan="6">No data available.</td></tr>'}</tbody></table></div><div class="paging"><span>${res.total} observations · Page ${res.page}/${Math.max(1, Math.ceil(res.total / res.limit))}</span><div><button id="prev" ${page === 1 ? 'disabled' : ''}>← Previous</button><button id="next" ${page * res.limit >= res.total ? 'disabled' : ''}>Next →</button></div></div>`;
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
    `<div class="eyebrow">OBSERVATION EVIDENCE</div><h2 id="evidence-title">${esc(r.metric_name_vi)}</h2><p>${esc(r.company_name)} · ${r.year} · ${esc(qual(r.value_qualifier))} ${fmt(r.value)} ${esc(r.unit_code)}</p><dl class="dl">${[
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
async function setupTrend(id) {
  let target = $('#trendmetric');
  try {
    let available = await api('/api/company-metrics?company_id=' + encodeURIComponent(id));
    if (!target.isConnected) return;
    target.innerHTML = available
      .map((x) => `<option value="${esc(x.metric_id)}">${esc(x.metric_name_vi)}</option>`)
      .join('');
    let preferred = available.find((x) =>
      /ghg_total|electricity_consumption|water_withdrawal_total|energy_consumption_total/.test(
        x.metric_id,
      ),
    );
    let requested = new URLSearchParams(location.hash.split('?')[1] || '').get('metric');
    if (requested && available.some((x) => x.metric_id === requested)) target.value = requested;
    else if (preferred) target.value = preferred.metric_id;
    let change = async () => {
      let metric = target.value,
        select = $('#trendseries'),
        chart = $('#chart');
      let rows = await api(
        '/api/series?' + new URLSearchParams({ company_id: id, metric_id: metric }),
      );
      if (!target.isConnected || target.value !== metric) return;
      const key = (r) => JSON.stringify([r.entity, r.boundary, r.unit_id, r.measurement_type]);
      let groups = new Map();
      rows.forEach((r) => {
        let k = key(r);
        if (!groups.has(k)) groups.set(k, []);
        groups.get(k).push(r);
      });
      let arrays = [...groups.values()].sort((a, b) => b.length - a.length);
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
function drawChart(rows, target) {
  let byYear = new Map();
  rows.forEach((r) => {
    if (!byYear.has(r.year)) byYear.set(r.year, []);
    byYear.get(r.year).push(r);
  });
  let points = [...byYear]
    .filter(
      ([y, rs]) =>
        y !== null &&
        rs.length === 1 &&
        rs[0].value !== null &&
        rs[0].value_qualifier === 'eq' &&
        Number.isFinite(Number(rs[0].value)),
    )
    .map(([y, rs]) => rs[0])
    .sort((a, b) => a.year - b.year);
  let excluded = rows.length - points.length;
  $('#chartnote').innerHTML =
    `<div class="note">${points.length} exact points in this series · ${excluded} observations omitted (missing, estimated, inequality-qualified, or multiple values in a year). Unit retained: ${str(rows[0]?.unit_code)}. Future targets, if any, remain in the selected measurement type.</div>`;
  if (!points.length) {
    target.innerHTML =
      '<div class="empty">No unique values qualify for this chart. See the observations table.</div>';
    return;
  }
  let max = Math.max(...points.map((r) => r.value)),
    min = Math.min(0, ...points.map((r) => r.value)),
    span = max - min || 1;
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
  target.innerHTML = `<svg class="chart" viewBox="0 0 750 230" aria-label="Value series ${esc(metricName(points[0].metric_id))}" role="img">${[
    0, 1, 2, 3,
  ]
    .map((i) => {
      let v = min + (span * i) / 3;
      return `<line x1="65" x2="710" y1="${y(v)}" y2="${y(v)}" stroke="#eaf0e3"/><text x="56" y="${y(v) + 4}" text-anchor="end">${fmt(v)}</text>`;
    })
    .join(
      '',
    )}<path d="${path}" fill="none" stroke="#56825b" stroke-width="2.5"/>${points.map((r, i) => `<circle cx="${x(i)}" cy="${y(r.value)}" r="4" fill="#417a4a"><title>${r.year}: ${fmt(r.value)} ${esc(r.unit_code)}</title></circle><text x="${x(i)}" y="212" text-anchor="middle">${r.year}</text>`).join('')}</svg>`;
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
    `<section class="hero"><div class="identity">${imageOrInitial(p.image_path, p.product_name, 'product-photo')}<div><div class="eyebrow">PRODUCT DETAIL · ${esc(id)}</div><h1>${esc(p.product_name)}</h1><p><a href="#company/${p.company_id}">${esc(companyName(p.company_id))} ↗</a> · ${str(p.net_content_or_pack)}</p>${tag(by('dim_product_category', 'product_category_id', p.product_category_id).category || 'Products')} ${tag(p.variant || 'Variant', 'neutral')}</div></div><div class="hero-side"><div class="eyebrow">EVIDENCE COVERAGE</div><strong>${ss.length} sources</strong><p>${cs.length} claims recorded</p>${tag(displayEvidenceLevel(v.environmental_evidence_level), 'neutral')}</div></section><div class="tabs"></div><div id="tabbody" class="tabbody"></div>`;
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
  return `<div class="claim"><h3>${esc(c.claim_text)}</h3><p>Scope: ${str(c.claim_scope)}</p>${backing
    .map((s) =>
      tag(displaySupportLevel(s.support_level), s.support_level === 'THIRD_PARTY' ? '' : 'warn'),
    )
    .join(' ')}<p>Recorded claim status: ${str(c.claim_status)}.</p>${
    backing.length
      ? `<p>Backed by ${backing.map((s) => `${str(s.source_title)} (${str(s.source_type)})`).join('; ')}</p>${backing.map((s) => linkStatus(s.source_id)).join(' ')}${backing.map(sourceLink).join(' ')}`
      : '<p>No source in the dataset is linked to this claim; additional evidence is needed.</p>'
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
function provinceRow(r, best) {
  // Bars are scaled against the leader in the current filter, not against the component's
  // theoretical maximum, so the spread stays readable -- PGI scores cluster tightly.
  let width = best ? Math.max(1, (Number(r.score) / best) * 100) : 0;
  return `<div class="bar-row" title="${esc(r.province_name_en + ' · ' + r.region_en)}"><span>${esc(r.province_name)}</span><div class="bar-track"><i style="width:${width}%"></i></div><b>${fmt(r.score)}</b></div>`;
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
      "VCCI's environmental governance score for all 63 provinces, held as published reference data.",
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
      best = Number(sorted[0].score),
      indicators = sorted[0].indicator_count;
    $('#count').textContent = sorted.length + ' provinces';
    $('#pgi-meta').innerHTML = `<div class="note">${esc(
      indicators
        ? `Built from ${indicators} indicators in the ${edition} edition. Comparable with the other provinces listed here, not with the same component in another edition.`
        : `The published overall index for ${edition}. VCCI totals it from unrounded inputs, so it is not exactly the sum of the four components shown separately here.`,
    )} Source: ${esc(sorted[0].source_file)}</div>`;
    $('#results').innerHTML = sorted.map((r) => provinceRow(r, best)).join('');
  };
  $('#edition').onchange = run;
  $('#component').onchange = run;
  $('#region').onchange = run;
  run();
}
function claimsPage() {
  $('#content').innerHTML =
    heading(
      'Evidence explorer',
      'Green Claims',
      'Search sustainability claims by product and review their evidence scope.',
    ) +
    `<div class="note warn">No automated green score is calculated. Claims are extracted from sources and are not an LCA result.</div><div class="note">${esc(supportSummary())}</div>${citationSummary() ? `<div class="note warn">${esc(citationSummary())}</div>` : ''}${ecolabelSummary() ? `<div class="note">${esc(ecolabelSummary())}</div>` : ''}<div class="toolbar"><input id="search" placeholder="Search claim text…" aria-label="Search claims"><select id="companyfilter" aria-label="Filter by company">${options(D.dim_company, 'company_id', 'company_name', '', 'All companies')}</select><select id="supportfilter" aria-label="Filter by who published the backing source"><option value="">Any backing source</option><option value="THIRD_PARTY">Independent publication</option><option value="SELF_DECLARED">Company's own publication</option><option value="none">No source linked</option></select><span id="count" class="count"></span></div><div id="results"></div>`;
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
    $('#count').textContent = cs.length + ' claims';
    $('#results').innerHTML =
      cs
        .map(
          (c) =>
            `<div class="card" style="margin-bottom:14px"><div class="eyebrow">${esc(companyName(product(c.product_id).company_id))}</div><a href="#product/${c.product_id}"><h3>${esc(product(c.product_id).product_name)} ↗</h3></a>${claimCard(c)}</div>`,
        )
        .join('') || '<div class="empty">No results found.</div>';
  };
  $('#search').oninput = run;
  $('#companyfilter').onchange = run;
  $('#supportfilter').onchange = run;
  run();
}
function reportsPage() {
  $('#content').innerHTML =
    heading(
      'Sources & research data',
      'Reports, Sources & Dataset',
      'Review provenance and download data currently served from the database.',
    ) +
    `<div class="kpis">${kpi('Company Reports', D.dim_report.length, 'Registered environmental reports')}${kpi('Product Sources', D.dim_source.length, 'URLs in source catalog')}${kpi(
      'Citations Resolving',
      (D.fact_source_check || []).filter(
        (c) => c.outcome === 'REACHABLE' || c.outcome === 'MOVED_HOST',
      ).length +
        '/' +
        (D.fact_source_check || []).length,
      (D.fact_source_check || []).length
        ? 'Last checked ' + checkedOn(D.fact_source_check[0])
        : 'Not yet checked',
    )}${kpi('Environmental Metrics', D.dim_metric.length, 'Metric dictionary')}${kpi('Units', D.dim_unit.length, 'Original units retained')}</div><section class="card"><div class="sectiontop"><div><h2>Export Dataset</h2><p>UTF-8 CSV · current data from the database</p></div></div><div class="toolbar"><select id="exporttable" aria-label="Select a table to export as CSV">${Object.keys(
      D,
    )
      .filter((x) => x.startsWith('dim_') || x.startsWith('fact_') || x.startsWith('bridge_'))
      .concat(['fact_environment_metric'])
      .map((n) => `<option>${n}</option>`)
      .join(
        '',
      )}</select><button class="primary" id="export">Download CSV ↓</button></div><div class="note">For Excel safety, strings beginning with formula characters are prefixed in the exported file.</div></section><div class="toolbar"><input id="search" placeholder="Search sources or reports…" aria-label="Search sources"></div><div class="row"><section class="card"><h2>Product Sources</h2><div id="source-results"></div></section><section class="card"><h2>Company Reports</h2><div id="report-results"></div></section></div><section class="card"><h2>Vietnam Ecolabel Register</h2><p class="subtitle">Nhãn sinh thái Việt Nam — the ministry's own register of certified products. Held as third-party reference; no company in this dataset appears in it.</p><div id="ecolabel-results"></div></section>`;
  $('#export').onclick = () => {
    location.href = exportUrl($('#exporttable').value);
  };
  let run = () => {
    let q = $('#search').value.toLowerCase();
    $('#source-results').innerHTML =
      D.dim_source
        .filter((x) => (x.source_title + ' ' + x.source_type).toLowerCase().includes(q))
        .map(sourceCard)
        .join('') || '<div class="empty">No results found.</div>';
    $('#ecolabel-results').innerHTML =
      (D.dim_ecolabel_certificate || [])
        .filter((x) =>
          (x.product_name + ' ' + x.holder_name + ' ' + x.certificate_code)
            .toLowerCase()
            .includes(q),
        )
        .map(ecolabelCard)
        .join('') || '<div class="empty">No results found.</div>';
    $('#report-results').innerHTML =
      D.dim_report
        .filter((x) => (x.source_file + ' ' + companyName(x.company_id)).toLowerCase().includes(q))
        .map(reportCard)
        .join('') || '<div class="empty">No results found.</div>';
  };
  $('#search').oninput = run;
  run();
}
function qualityPage() {
  $('#content').innerHTML =
    heading(
      'Data transparency',
      'Data Quality & Scope',
      'Review data status and limitations before using it.',
    ) +
    `<div class="row"><div class="card"><h2>Observation Review Status</h2>${D.quality.map((r) => `<div class="bar-row"><span>${esc(displayCode(r.review_status))}</span><div class="bar-track"><i style="width:${(r.count / D.summary.observations) * 100}%"></i></div><b>${fmt(r.count)}</b></div>`).join('')}<div class="note">“Extracted” means data has been extracted; it does not mean it has been independently verified.</div></div><div class="card"><h2>Product Evidence Levels</h2>${Object.entries(
      D.fact_product_verification.reduce(
        (acc, v) => (
          (acc[v.environmental_evidence_level] = (acc[v.environmental_evidence_level] || 0) + 1),
          acc
        ),
        {},
      ),
    )
      .map(
        ([k, n]) =>
          `<div class="source-item">${tag(k, 'neutral')}<p>${n} product records</p></div>`,
      )
      .join(
        '',
      )}</div></div><div class="card"><h2>Display Principles</h2><div class="claim"><h3>Preserve Values and Units</h3><p>Do not convert or sum across units, or discard qualifiers. Unreported values appear as “—”.</p></div><div class="claim"><h3>Scope-Aware Trend Series</h3><p>Series are separated by company, metric, entity, boundary, unit, and measurement type. Years with multiple observations are not reduced to one value.</p></div><div class="claim"><h3>Sources and Certification Scope</h3><p>Certifications and awards are shown with their recorded scope. A certification is not assumed to apply to the entire product.</p></div><div class="claim"><h3>Research Data</h3><p>The dataset includes 2030/2040, which may be future targets. Check the measurement type before comparing. No LCA assessment or green score is provided.</p></div><div class="note">Last loaded: ${esc(D.imports[0]?.loaded_at || 'Unknown')}. Imports validate primary keys, references, and numeric types before writing.</div></div>`;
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
  $('#breadcrumb').textContent =
    'Workspace / ' + (nav.find((n) => n[0] === active)?.[2] || 'Profile') + (id ? ' / ' + id : '');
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
api('/api/catalog')
  .then((d) => {
    D = d;
    route();
  })
  .catch((e) => {
    $('#content').innerHTML =
      `<div class="error"><h2>Could not connect to the data</h2><p>${esc(e.message)}</p><button class="primary" onclick="location.reload()">Retry</button></div>`;
  });
