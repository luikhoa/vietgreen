/* The overview composes existing catalog, insights and series APIs.
 *
 * It is the dataset's front door, so two rules shape everything below.
 *
 * Every figure is queried, never written. There is not one count, year or range typed into
 * a sentence in this file: each arrives as an i18n {placeholder} filled from D or from an
 * API response (AC-21). A number typed into prose goes stale on the next ingest without
 * anything failing, and docs/ already records two that shipped wrong from memory.
 *
 * No single company is given a position that implies selection (AC-14). The page used to
 * open with a dark hero naming one company and its headline change, chosen by a regex over
 * four metric ids -- on a platform whose stated method refuses ranking. The aggregate
 * coverage summary replaces it, and the three arbitrarily sliced product cards that sat
 * lower down are replaced by entry points to the modules themselves.
 */
const percentFormatter = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 });
const pct = (v) => percentFormatter.format(Math.abs(v));
const insightHref = (i) =>
  `#company/${encodeURIComponent(i.company_id)}?${new URLSearchParams({ metric: i.metric_id, entity: i.entity, boundary: i.boundary, unit: i.unit_id, type: i.measurement_type })}`;
const insightSource = (i) =>
  i.sources
    .map(
      (s) =>
        `${esc(s.source_file || s.report_id || 'Report not recorded')}${s.page ? `, PDF p. ${esc(s.page)}` : ''}`,
    )
    .join('; ');
// Returns the English classifier, not a display string: it is what the direction filter
// matches on and what test_overview.js asserts. The label a reader sees comes from
// directionLabel() below, which is translated.
const direction = (i) =>
  i.change_percent < 0 ? 'Decrease' : i.change_percent > 0 ? 'Increase' : 'No change';
const directionLabel = (i) =>
  tr(
    i.change_percent < 0
      ? 'label.decrease'
      : i.change_percent > 0
        ? 'label.increase'
        : 'label.noChange',
  );
const categoryOf = (i) => by('dim_metric', 'metric_id', i.metric_id).category || 'Not classified';

/* Unit typography, display only (OD-C).
 *
 * m3 and m² are the same unit written two ways; the CSV carries the ASCII spelling because
 * that is what the source documents and the exports use. Superscripting it on screen is
 * notation, not translation, and it is applied nowhere but the rendered page -- the stored
 * value, the API response, the CSV export and the evidence dialog's as-published fields are
 * untouched.
 *
 * Deliberately narrow. Only a bare m3/m2 or the Nm3 of a normalised volume is rewritten.
 * hL_beer and kW_reported stay verbatim: the first encodes what is being measured in its
 * denominator and the second records that the figure is as-reported rather than derived, so
 * neither can be prettified without asserting something about the measurement.
 */
const unitLabel = (v) =>
  String(v ?? '').replace(/\b(N?m)([23])\b/g, (whole, stem, digit) =>
    digit === '3' ? stem + '\u00b3' : stem + '\u00b2',
  );

/* One comparison per company, in the order the API returned them -- the same rule the
 * public site uses for its own ledger. It is a rule, not a shortlist: every company that
 * has an eligible comparison appears, and no company appears twice, so nothing on this
 * page can read as a pick.
 *
 * When the filters narrow the set to one or two companies the reader has already chosen
 * who they are looking at, and one card is too thin a result, so the remainder is filled
 * from those same companies up to `floor`. That fill can only ever deepen a selection the
 * reader made; it cannot create a cross-company one.
 */
function oneEach(rows, floor = 4) {
  const seen = new Set();
  const first = rows.filter((r) => !seen.has(r.company_id) && seen.add(r.company_id));
  if (first.length >= floor) return first;
  const rest = rows.filter((r) => !first.includes(r));
  return first.concat(rest.slice(0, floor - first.length));
}

/* Two-point comparison plot.
 *
 * The SVG carries geometry only. Its <text> labels used to scale with the viewBox, which is
 * how 11px declared text rendered at 4.53px on a phone (audit D4, MASTER 8.3) -- so the year
 * labels are HTML now, positioned over the plot in percentage units and set at --t-xs like
 * any other text on the page. aspect-ratio on .pair-chart matches the viewBox exactly, so
 * uniform scaling fills the box with no letterboxing and a percentage maps to the user-space
 * coordinate it names.
 *
 * Deliberately free of tr(): test_overview.js runs this file in a bare vm context with no
 * i18n, and the only text this function emits is a four-digit year.
 */
function pairChart(i, compact = false) {
  const max = Math.max(0, Number(i.from_value), Number(i.to_value)) || 1;
  const y = (v) => 110 - (Number(v) / max) * 75;
  const at = (x) => `${((x / 300) * 100).toFixed(2)}%`;
  return `<div class="pair${compact ? ' compact' : ''}"><svg class="pair-chart" viewBox="0 0 300 120" role="img" aria-label="${esc(i.from_year)}: ${fmt(i.from_value)}; ${esc(i.to_year)}: ${fmt(i.to_value)} ${esc(i.unit_code)}"><line class="chart-grid" x1="22" y1="110" x2="278" y2="110"/><line class="chart-grid" x1="22" y1="35" x2="278" y2="35"/><path class="chart-line" d="M 42 ${y(i.from_value)} L 258 ${y(i.to_value)}"/><circle class="chart-point" cx="42" cy="${y(i.from_value)}" r="4"/><circle class="chart-point" cx="258" cy="${y(i.to_value)}" r="4"/></svg><div class="plot-xs" aria-hidden="true"><span style="left:${at(42)}">${esc(i.from_year)}</span><span style="left:${at(258)}">${esc(i.to_year)}</span></div></div>`;
}

// ---------------------------------------------------------------------------------------
// Counted once, read by every band below. Nothing here is a literal.
function overviewCounts() {
  const types = D.measurement_types || [];
  const actual = (types.find((t) => t.measurement_type === 'actual') || {}).count || 0;
  const total = D.summary.observations;
  return {
    companies: D.dim_company.length,
    products: D.dim_product.length,
    metrics: D.dim_metric.length,
    claims: D.fact_product_sustainability_claim.length,
    sources: D.dim_source.length,
    reports: D.dim_report.length,
    provinces: (D.dim_province || []).length,
    components: (D.dim_pgi_component || []).length,
    ecolabels: (D.dim_ecolabel_certificate || []).length,
    linkedSources: (D.bridge_claim_source || []).length,
    types: types.length,
    statuses: (D.quality || []).length,
    observations: total,
    actual: actual,
    other: total - actual,
    first: D.summary.first_year,
    last: D.summary.last_year,
    firstActual: D.summary.first_actual_year,
    lastActual: D.summary.last_actual_year,
  };
}

/* The coverage summary (MASTER 7.6) -- aggregate, dataset-wide, no entity named.
 *
 * The dateline states the range the RECORDS carry, which is not the range of reported
 * actuals: a minority of rows are targets, capacities and reported reductions, and the
 * target years run past the last reported year. Both facts are stated, and both are
 * counted. Printing an actuals-only span here would need a bound /api/catalog does not
 * expose; rather than infer one, the Task 10A report raises it as BE-1.
 */
function coverageSummary(c) {
  const figures = [
    [tr('nav.companies'), c.companies],
    [tr('home.summary.observations'), c.observations],
    [tr('home.summary.metrics'), c.metrics],
    [tr('nav.products'), c.products],
    [tr('home.summary.claims'), c.claims],
    [tr('home.summary.sources'), c.sources],
  ];
  return `<section class="coverage-summary" aria-labelledby="coverage-summary-h"><h2 id="coverage-summary-h" class="band-label">${esc(tr('home.summary.h'))}</h2><dl class="coverage-figures">${figures
    .map(
      ([label, value]) => `<div><dt>${esc(label)}</dt><dd class="figure">${fmt(value)}</dd></div>`,
    )
    .join('')}</dl><p class="coverage-dateline">${esc(
    c.firstActual === null || c.firstActual === undefined
      ? tr('home.summary.spanNoActuals', { first: c.first, last: c.last })
      : tr('home.summary.spanActuals', {
          firstActual: c.firstActual,
          lastActual: c.lastActual,
          first: c.first,
          last: c.last,
        }),
  )} ${esc(
    tr('home.summary.actuals', {
      actual: fmt(c.actual),
      total: fmt(c.observations),
      other: fmt(c.other),
    }),
  )}</p><p class="coverage-note">${esc(tr('home.summary.note'))}</p></section>`;
}

/* Entry points to the implemented modules, built from the sidebar's own `nav` array so the
 * two cannot drift. Every card carries a counted line: a door with a number on it says what
 * is behind it, and the number is the one the module itself will show.
 */
function moduleGrid() {
  const DESC = {
    companies: 'home.module.companies',
    products: 'home.module.products',
    claims: 'home.module.claims',
    reports: 'home.module.reports',
    provinces: 'home.module.provinces',
    quality: 'home.module.quality',
  };
  return `<div class="module-grid">${nav
    .filter(([id]) => DESC[id])
    .map(
      ([id, ico, key]) =>
        `<a class="module-card" href="#${id}">${icon(ico)}<h3>${esc(tr(key))}</h3><p>${esc(tr(DESC[id]))}</p></a>`,
    )
    .join('')}</div>`;
}

function methodStrip(c) {
  const types = (D.measurement_types || [])
    .map((t) => `${esc(displayCode(t.measurement_type, 'measurement_type'))} ${fmt(t.count)}`)
    .join(' / ');
  const rows = [
    [tr('home.method.years'), `${esc(String(c.first))}-${esc(String(c.last))}`],
    [tr('home.method.import'), esc(D.imports[0]?.loaded_at || tr('code.not_recorded'))],
    [tr('home.method.types'), types || esc(tr('code.not_recorded'))],
  ];
  return `<section class="method-strip" id="sec-method" aria-labelledby="method-strip-h"><div><h2 id="method-strip-h">${esc(tr('home.method.h'))}</h2><p>${esc(tr('home.method.p'))}</p><a href="#reports">${esc(tr('action.exploreSources'))}</a></div><dl>${rows
    .map(([dt, dd]) => `<div><dt>${esc(dt)}</dt><dd>${dd}</dd></div>`)
    .join('')}</dl></section>`;
}

/* In-page navigation.
 *
 * The overview is six sections and several screens tall; the sidebar highlights "Overview"
 * for all of it, so a reader had no way to jump and no way to tell where they were. This is
 * a <nav> of real anchors -- it works with JavaScript off, it is one tab stop per section,
 * and the current section is marked with aria-current rather than colour alone.
 */
const SECTIONS = [
  ['sec-modules', 'home.modules.h'],
  ['sec-explorer', 'home.explorer.h'],
  ['sec-evidence', 'home.supports.h'],
  ['sec-coverage', 'home.runsOut.h'],
  ['sec-changes', 'home.changes.h'],
  ['sec-method', 'home.method.h'],
];
function sectionNav() {
  return `<nav class="pagenav" aria-label="${esc(tr('nav.onThisPage'))}"><span class="pagenav-label">${esc(tr('nav.onThisPage'))}</span><ul>${SECTIONS.map(
    ([id, key]) => `<li><a href="#home" data-sec="${id}">${esc(tr(key))}</a></li>`,
  ).join('')}</ul></nav>`;
}
let sectionSpy = null;
function setupSectionNav() {
  if (sectionSpy) sectionSpy.disconnect();
  const links = [...document.querySelectorAll('.pagenav a[data-sec]')];
  if (!links.length) return;
  // Real anchors would put a second hash in the address bar and fight the router, which owns
  // location.hash. These scroll directly instead, and scroll-margin-top in the stylesheet
  // keeps the heading clear of the sticky header and this bar (WCAG 2.4.11).
  links.forEach((a) => {
    a.onclick = (e) => {
      e.preventDefault();
      const target = document.getElementById(a.dataset.sec);
      if (!target) return;
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      // Move focus as well as the viewport: a scroll alone leaves a keyboard user where
      // they were, reading one place and tabbing in another.
      target.setAttribute('tabindex', '-1');
      target.focus({ preventScroll: true });
    };
  });
  if (!('IntersectionObserver' in window)) return;
  const mark = (id) =>
    links.forEach((a) =>
      a.dataset.sec === id
        ? a.setAttribute('aria-current', 'true')
        : a.removeAttribute('aria-current'),
    );
  sectionSpy = new IntersectionObserver(
    (entries) => {
      const visible = entries
        .filter((x) => x.isIntersecting)
        .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
      if (visible) mark(visible.target.id);
    },
    { rootMargin: '-96px 0px -70% 0px', threshold: 0 },
  );
  SECTIONS.forEach(([id]) => {
    const el = document.getElementById(id);
    if (el) sectionSpy.observe(el);
  });
}

function home() {
  const c = overviewCounts();
  const review = reviewSegments(),
    claimSplit = claimSegments(),
    cite = citationSegments(),
    independent = claimSplit[0].count,
    linked = claimSplit[0].count + claimSplit[1].count,
    resolving = cite[0].count,
    checks = (D.fact_source_check || []).length,
    extracted = (D.quality.find((r) => r.review_status === 'extracted') || {}).count || 0;
  // An emphasised ratio is composed through home.ratio, so "0 of 20" and "0 tren 20" each
  // keep their own word order instead of being stitched together from fragments. These
  // notes are markup by contract -- ledgerRow()'s last argument is documented as such --
  // and the sentence comes from this repository's own catalogue, with nothing spliced into
  // it but fmt()-formatted numbers. There is no untrusted value here for esc() to defend.
  const withRatio = (key, a, b, vars) =>
    tr(
      key,
      Object.assign({ ratio: `<b>${esc(tr('home.ratio', { a: fmt(a), b: fmt(b) }))}</b>` }, vars),
    );
  const ecolabelHeld = (D.dim_ecolabel_certificate || []).filter((e) =>
    D.dim_company.some((x) => e.holder_name.includes(x.company_name)),
  ).length;

  $('#content').innerHTML =
    `<div class="overview-title"><div><h1>${esc(tr('home.h1'))}</h1><p>${esc(tr('home.lead', { companies: fmt(c.companies) }))}</p></div><a class="overview-guide" href="#quality">${esc(tr('home.guide'))}</a></div>
 ${coverageSummary(c)}
 ${sectionNav()}
 <div class="band band-tools">
  <section class="overview-section" id="sec-modules" aria-labelledby="modules-heading"><div class="overview-section-head"><div><h2 id="modules-heading">${esc(tr('home.modules.h'))}</h2><p>${esc(tr('home.modules.p', { count: fmt(nav.length - 1) }))}</p></div></div>${moduleGrid()}</section>
  <section class="overview-section explorer-section" id="sec-explorer" aria-labelledby="explorer-heading"><div class="overview-section-head"><div><h2 id="explorer-heading">${esc(tr('home.explorer.h'))}</h2><p>${esc(tr('home.explorer.p'))}</p></div></div><div class="explorer-controls"><label>${esc(tr('col.company'))}<select id="ex-company" aria-label="${esc(tr('filter.byCompany'))}"></select></label><label>${esc(tr('home.filter.metric'))}<select id="ex-metric" aria-label="${esc(tr('home.filter.byMetric'))}"></select></label><label>${esc(tr('home.explorer.series'))}<select id="ex-series" aria-label="${esc(tr('chart.selectScope'))}"></select></label><label>${esc(tr('filter.fromYear'))}<select id="ex-from"></select></label><label>${esc(tr('filter.toYear'))}<select id="ex-to"></select></label></div><p id="ex-selection" class="ex-selection"></p><p class="note">${esc(tr('home.explorer.rule'))}</p><div id="explorer-visual" class="explorer-visual"><div class="loading">${esc(tr('home.explorer.loadingObs'))}</div></div><div id="explorer-note" class="explorer-note"></div></section>
 </div>
 <div class="band">
  <section class="overview-section" id="sec-evidence" aria-labelledby="ledger-heading"><div class="overview-section-head"><div><h2 id="ledger-heading">${esc(tr('home.supports.h'))}</h2><p>${esc(tr('home.supports.p'))}</p></div><a href="#quality">${esc(tr('home.supports.link'))}</a></div><div class="ledger">${ledgerRow(
    tr('home.ledger.observations'),
    c.observations,
    tr('home.ledger.observationsUnit'),
    review,
    tr('home.ledger.observationsNote', {
      first: c.first,
      last: c.last,
      extracted: fmt(extracted),
    }),
  )}${ledgerRow(
    tr('home.summary.claims'),
    c.claims,
    tr('home.ledger.claimsUnit'),
    claimSplit,
    withRatio('home.ledger.claimsNote', independent, linked),
  )}${ledgerRow(
    tr('home.ledger.sources'),
    checks,
    tr('home.ledger.sourcesUnit'),
    cite,
    withRatio('home.ledger.sourcesNote', resolving, checks),
  )}${ledgerRow(
    tr('home.ledger.ecolabel'),
    c.ecolabels,
    tr('home.ledger.ecolabelUnit'),
    null,
    tr('home.ledger.ecolabelNote', { held: `<b>${fmt(ecolabelHeld)}</b>` }),
  )}${ledgerRow(
    tr('home.ledger.pgi'),
    c.provinces,
    tr('home.ledger.pgiUnit'),
    null,
    `${tr('home.ledger.pgiNote', { components: fmt(c.components) })} <a href="#provinces">${esc(tr('action.openIndex'))}</a>`,
  )}</div></section>
  <section class="overview-section" id="sec-coverage" aria-labelledby="coverage-heading"><div class="overview-section-head"><div><h2 id="coverage-heading">${esc(tr('home.runsOut.h'))}</h2><p>${esc(tr('home.runsOut.p'))}</p></div><a href="#companies">${esc(tr('home.runsOut.link'))}</a></div>${coverageMatrix()}<p class="scale-note">${esc(tr('matrix.ramp'))}</p><p class="explorer-note">${coverageTakeaway()}</p></section>
 </div>
 <div class="band band-change">
  <section class="overview-section" id="sec-changes" aria-labelledby="changes-heading"><div class="overview-section-head"><div><h2 id="changes-heading">${esc(tr('home.changes.h'))}</h2><p>${esc(tr('home.changes.p'))}</p></div><a href="#quality">${esc(tr('home.changes.link'))}</a></div><div class="filter-row"><label>${esc(tr('col.company'))}<select id="if-company" aria-label="${esc(tr('filter.byCompany'))}"></select></label><label>${esc(tr('home.filter.category'))}<select id="if-category" aria-label="${esc(tr('home.filter.byCategory'))}"></select></label><label>${esc(tr('col.year'))}<select id="if-year" aria-label="${esc(tr('filter.byYear'))}"></select></label><label>${esc(tr('home.filter.metric'))}<select id="if-metric" aria-label="${esc(tr('home.filter.byMetric'))}"></select></label><label>${esc(tr('home.filter.change'))}<select id="if-direction" aria-label="${esc(tr('home.filter.byDirection'))}"><option value="">${esc(tr('filter.allChanges'))}</option><option value="increase">${esc(tr('label.increase'))}</option><option value="decrease">${esc(tr('label.decrease'))}</option><option value="unchanged">${esc(tr('label.noChange'))}</option></select></label></div><p class="note">${esc(tr('home.figure.pairNote'))} ${esc(tr('home.figure.axisZeroAll'))}</p><p id="spotlight-count" class="explorer-note" aria-live="polite"></p><div id="spotlight" class="spotlight"><div class="loading">${esc(tr('home.changes.loading'))}</div></div></section>
 </div>
 ${methodStrip(c)}`;
  setupSectionNav();
  loadOverviewInsights();
  setupOverviewExplorer();
  markScrollableTables();
}

async function loadOverviewInsights() {
  try {
    const rows = await api('/api/insights');
    if (!$('#spotlight')) return;
    const fill = (id, values, labelFn, all) => {
      $(id).innerHTML =
        `<option value="">${esc(all)}</option>` +
        values
          .map((v) => `<option value="${esc(v)}">${esc(labelFn ? labelFn(v) : v)}</option>`)
          .join('');
    };
    fill(
      '#if-company',
      [...new Set(rows.map((i) => i.company_id))],
      companyName,
      tr('filter.allCompanies'),
    );
    fill(
      '#if-category',
      [...new Set(rows.map(categoryOf))].sort(),
      (v) => displayCode(v, 'category'),
      tr('home.filter.allCategories'),
    );
    fill(
      '#if-year',
      [...new Set(rows.map((i) => i.to_year))].sort((a, b) => b - a),
      null,
      tr('filter.allYears'),
    );
    fill(
      '#if-metric',
      [...new Set(rows.map((i) => i.metric_id))].sort(),
      metricName,
      tr('home.filter.allMetrics'),
    );
    const render = () => {
      const f = rows.filter(
        (i) =>
          (!$('#if-company').value || i.company_id === $('#if-company').value) &&
          (!$('#if-category').value || categoryOf(i) === $('#if-category').value) &&
          (!$('#if-year').value || String(i.to_year) === $('#if-year').value) &&
          (!$('#if-metric').value || i.metric_id === $('#if-metric').value) &&
          (!$('#if-direction').value ||
            ($('#if-direction').value === 'increase'
              ? i.change_percent > 0
              : $('#if-direction').value === 'decrease'
                ? i.change_percent < 0
                : i.change_percent === 0)),
      );
      const shown = oneEach(f);
      // The old rule -- the first four rows of an ordered list of 1,402 -- put four cards
      // from the same company on the front page, which is selection by accident on a
      // platform that refuses it (AC-14). One comparison per company covers every company
      // that has one, and the rule is stated next to the count rather than inferred.
      $('#spotlight-count').textContent =
        tr('home.changes.showing', { shown: fmt(shown.length), total: fmt(f.length) }) +
        ' ' +
        tr('home.changes.rule');
      // Each comparison is a figure, and MASTER 8.2 makes the furniture mandatory: a
      // numbered caption, the unit and the axis base, none of it collapsible. The rule
      // governing what was left out is identical for all of them, so it is stated once for
      // the section instead of four times in four narrow columns.
      $('#spotlight').innerHTML =
        shown
          .map(
            (i, n) =>
              `<figure class="spotlight-item"><div><span class="spotlight-company">${esc(companyName(i.company_id))}</span><h3>${esc(i.metric_name_vi)}</h3><p>${esc(
                tr('home.changes.span', {
                  direction: directionLabel(i),
                  from: i.from_year,
                  to: i.to_year,
                }),
              )}</p><p class="spotlight-values figure">${fmt(i.from_value)} &rarr; ${fmt(i.to_value)} ${esc(unitLabel(i.unit_code))}</p><small>${esc(i.entity)} / ${esc(i.boundary)} &middot; ${esc(displayCode(i.measurement_type, 'measurement_type'))}</small><details><summary>${esc(tr('home.changes.sourceSummary'))}</summary><p>${esc(insightSource(i))}. ${esc(i.limitations)}</p></details><a href="${insightHref(i)}">${esc(tr('action.exploreMetric'))}</a></div><div class="spotlight-plot"><strong class="figure">${esc(pct(i.change_percent))}%</strong>${pairChart(i, true)}</div><figcaption>${esc(
                tr('home.figure.caption', {
                  n: n + 1,
                  metric: i.metric_name_vi,
                  company: companyName(i.company_id),
                  from: i.from_year,
                  to: i.to_year,
                }),
              )} ${esc(tr('chart.unitKept', { unit: unitLabel(i.unit_code) }))}</figcaption></figure>`,
          )
          .join('') || `<div class="empty">${esc(tr('empty.noFindingsMatch'))}</div>`;
    };
    document
      .querySelectorAll('.filter-row select')
      .forEach((el) => el.addEventListener('change', render));
    render();
  } catch (e) {
    if ($('#spotlight'))
      $('#spotlight').innerHTML = `<div class="error">${esc(tr('error.findingsFailed'))}</div>`;
    if ($('#spotlight-count')) $('#spotlight-count').textContent = '';
  }
}

/* The charting rule, in one place.
 *
 * Unchanged from what draw() has always applied: one row for the year, an exact value, no
 * inequality qualifier, a finite number. Nothing is interpolated, averaged or filled. It is
 * lifted out of draw() only so the default-series chooser can count the same points the
 * chart will actually plot, rather than guessing from raw row counts.
 */
function eligiblePoints(rows) {
  const years = new Map();
  rows.forEach((r) => {
    if (!years.has(r.year)) years.set(r.year, []);
    years.get(r.year).push(r);
  });
  return [...years]
    .filter(
      ([, rs]) =>
        rs.length === 1 &&
        rs[0].value !== null &&
        rs[0].value_qualifier === 'eq' &&
        Number.isFinite(Number(rs[0].value)),
    )
    .map(([, rs]) => rs[0])
    .sort((a, b) => a.year - b.year);
}
const scopeLabel = (r) =>
  [
    r.entity,
    r.boundary,
    unitLabel(r.unit_code),
    displayCode(r.measurement_type, 'measurement_type'),
  ]
    .filter(Boolean)
    .join(' / ');
/* The identity of a series, as the data states it.
 *
 * scopeLabel is for reading -- it normalises m3 to m3 with a superscript and translates the
 * measurement type, so it differs between locales. Grouping and ordering use this instead,
 * so the default series is the same series in Vietnamese as in English.
 */
const scopeKey = (r) => JSON.stringify([r.entity, r.boundary, r.unit_id, r.measurement_type]);

/* Wide tables scroll inside their wrapper; nothing said so.
 *
 * At 375 the coverage matrix is 680px of table in a 289px box, and six of its ten metric
 * categories were simply invisible -- a reader could conclude the dataset has four. This
 * marks any wrapper whose content overflows and names how many columns are off-screen
 * (MASTER 7.2). Re-measured on resize, because the overflow appears and disappears with
 * the viewport.
 */
function markScrollableTables() {
  const apply = () => {
    document.querySelectorAll('.tablewrap').forEach((w) => {
      const table = w.querySelector('table');
      // A wrapper inside a closed <details> measures 0 wide and every header cell sits at
      // x=0, which read as "all columns hidden". Nothing is hidden there -- the table is
      // not displayed at all; the toggle listener below re-measures when it opens.
      if (!table || !w.clientWidth) {
        w.classList.remove('tablewrap--scrollable');
        const stale = w.nextElementSibling;
        if (stale && stale.classList.contains('scroll-hint')) stale.hidden = true;
        return;
      }
      const over = w.scrollWidth > w.clientWidth + 1;
      w.classList.toggle('tablewrap--scrollable', over);
      let hint = w.nextElementSibling;
      if (!hint || !hint.classList.contains('scroll-hint')) {
        hint = document.createElement('p');
        hint.className = 'scroll-hint';
        w.after(hint);
      }
      // Columns fully past the right edge, counted from the header cells themselves rather
      // than estimated from a width ratio.
      const edge = w.getBoundingClientRect().right;
      const hidden = [...table.querySelectorAll('thead th')].filter(
        (th) => th.getBoundingClientRect().left >= edge - 1,
      ).length;
      hint.textContent = over && hidden ? tr('table.scrollHint', { n: hidden }) : '';
      hint.hidden = !(over && hidden);
    });
  };
  apply();
  document.querySelectorAll('details').forEach((d) => (d.ontoggle = () => setTimeout(apply, 0)));
  clearTimeout(markScrollableTables.timer);
  window.removeEventListener('resize', markScrollableTables.onResize || (() => {}));
  markScrollableTables.onResize = () => {
    clearTimeout(markScrollableTables.timer);
    markScrollableTables.timer = setTimeout(apply, 150);
  };
  window.addEventListener('resize', markScrollableTables.onResize);
}

async function setupOverviewExplorer() {
  const companySelect = $('#ex-company'),
    metricSelect = $('#ex-metric'),
    seriesSelect = $('#ex-series'),
    from = $('#ex-from'),
    to = $('#ex-to'),
    visual = $('#explorer-visual'),
    note = $('#explorer-note');
  if (!companySelect) return;
  let token = 0,
    groups = [];
  // Alphabetical, so "the first company" is a stated rule rather than CSV insertion order.
  const ordered = [...D.dim_company].sort((a, b) =>
    String(a.company_name).localeCompare(String(b.company_name), 'en'),
  );
  companySelect.innerHTML = ordered
    .map((c) => `<option value="${esc(c.company_id)}">${esc(c.company_name)}</option>`)
    .join('');
  const fail = () => {
    if (visual.isConnected)
      visual.innerHTML = `<div class="error">${esc(tr('error.seriesFailed'))}</div>`;
  };
  async function loadCompany() {
    const n = ++token;
    visual.innerHTML = `<div class="loading">${esc(tr('home.explorer.loadingMetrics'))}</div>`;
    const metrics = await api(
      '/api/company-metrics?company_id=' + encodeURIComponent(companySelect.value),
    );
    if (n !== token || !companySelect.isConnected) return;
    metricSelect.innerHTML = metrics
      .map((m) => `<option value="${esc(m.metric_id)}">${esc(metricName(m.metric_id))}</option>`)
      .join('');
    if (!metrics.length) {
      visual.innerHTML = `<div class="empty">${esc(tr('empty.noMetricsForCompany'))}</div>`;
      return;
    }
    // OD-A / A3, as approved: the first company alphabetically, then THAT COMPANY'S series
    // with the greatest number of eligible, exact, unique charted points -- ranked across
    // every series the company has, not within a metric chosen first.
    //
    // The first implementation of this ranked metrics by their comparison count and then
    // took the best series inside the winning metric. That is a different rule. Measured
    // against the dataset it agrees for only 2 of the 7 companies, and for Vinh Hoan it
    // opened a 2-point series when a 3-point one existed.
    //
    // It counts evidence and never judges it: nothing is preferred for being an
    // improvement, a large change or an interesting metric. Ties go to the series with more
    // records, then to the raw scope key -- not the rendered label, which is translated.
    const preferred = await defaultSeries(metrics);
    if (n !== token || !companySelect.isConnected) return;
    if (preferred) metricSelect.value = preferred.metric_id;
    await loadSeries(preferred);
  }
  /* Rank every series this company holds, in at most two requests.
   *
   * /api/metrics is the only endpoint that returns a whole company at once, and the largest
   * company holds 793 observations, so limit=500 pages through it twice. Asking /api/series
   * once per metric would be 140 requests for Vinamilk; the static build answers this from
   * that company's single shard.
   */
  async function defaultSeries(metrics) {
    const ids = new Set(metrics.map((m) => m.metric_id));
    const rows = [];
    try {
      for (let page = 1; page <= 20; page++) {
        const res = await api(
          '/api/metrics?' +
            new URLSearchParams({
              company_id: companySelect.value,
              limit: '500',
              page: String(page),
            }),
        );
        if (!res || !res.rows || !res.rows.length) break;
        rows.push(...res.rows);
        if (rows.length >= res.total) break;
      }
    } catch (e) {
      return null; // fall through to the first metric the API returned
    }
    const map = new Map();
    rows.forEach((r) => {
      if (!ids.has(r.metric_id)) return;
      const k = r.metric_id + '\u0000' + scopeKey(r);
      if (!map.has(k)) map.set(k, []);
      map.get(k).push(r);
    });
    const best = [...map.entries()]
      .map(([sort, rs]) => ({
        metric_id: rs[0].metric_id,
        key: scopeKey(rs[0]),
        points: eligiblePoints(rs).length,
        records: rs.length,
        sort,
      }))
      .sort(
        (a, b) => b.points - a.points || b.records - a.records || (a.sort < b.sort ? -1 : 1),
      )[0];
    return best && best.points ? best : null;
  }

  async function loadSeries(preferred) {
    const n = ++token;
    visual.innerHTML = `<div class="loading">${esc(tr('home.explorer.loadingObs'))}</div>`;
    const rows = await api(
      '/api/series?' +
        new URLSearchParams({ company_id: companySelect.value, metric_id: metricSelect.value }),
    );
    if (n !== token || !companySelect.isConnected) return;
    const map = new Map();
    rows.forEach((r) => {
      const k = scopeKey(r);
      if (!map.has(k)) map.set(k, []);
      map.get(k).push(r);
    });
    // Most eligible points first, then most records, then the raw scope key. Three keys,
    // none of which looks at the values themselves or at the display locale, so the order
    // is stable and reproducible and no series is promoted for what it shows.
    groups = [...map.entries()]
      .map(([key, rs]) => ({ key, rs, points: eligiblePoints(rs).length }))
      .sort((a, b) => b.points - a.points || b.rs.length - a.rs.length || (a.key < b.key ? -1 : 1))
      .map((g) => g.rs);
    seriesSelect.innerHTML = groups
      .map((g, i) => `<option value="${i}">${esc(scopeLabel(g[0]))}</option>`)
      .join('');
    // The default series is matched by key rather than assumed to be first: it was ranked
    // across the whole company, and this list only covers one metric.
    if (preferred) {
      const i = groups.findIndex((g) => scopeKey(g[0]) === preferred.key);
      if (i >= 0) seriesSelect.value = String(i);
    }
    setYears();
  }
  // A <select> clips its own value: #ex-series needs 372px in a 293px box at 1440 and is
  // cut off at every viewport, in both languages. The scope is the one thing a reader must
  // be able to check before trusting the line -- these series are deliberately NOT
  // comparable across scopes -- so both the metric and the scope are written out in full
  // below the controls, as text, with no hover and no truncation.
  function writeSelection() {
    const el = $('#ex-selection');
    if (!el) return;
    const rows = groups[Number(seriesSelect.value)] || [];
    const scope = rows.length ? scopeLabel(rows[0]) : '';
    el.innerHTML =
      `<span><b>${esc(tr('home.explorer.selectedMetric'))}:</b> ${esc(metricName(metricSelect.value))}</span>` +
      (scope
        ? `<span><b>${esc(tr('home.explorer.selectedScope'))}:</b> <span class="figure">${esc(scope)}</span></span>`
        : '');
  }

  function setYears() {
    const rows = groups[Number(seriesSelect.value)] || [];
    const years = [...new Set(rows.map((r) => r.year).filter((y) => y !== null))].sort(
      (a, b) => a - b,
    );
    from.innerHTML = to.innerHTML = years.map((y) => `<option value="${y}">${y}</option>`).join('');
    if (years.length) to.value = years[years.length - 1];
    writeSelection();
    draw();
  }
  function draw() {
    const rows = groups[Number(seriesSelect.value)] || [];
    if (!rows.length) {
      visual.innerHTML = `<div class="empty">${esc(tr('empty.noObservationsForMetric'))}</div>`;
      note.innerHTML = '';
      return;
    }
    const minYear = Number(from.value),
      maxYear = Number(to.value);
    if (minYear > maxYear) {
      visual.innerHTML = `<div class="empty">${esc(tr('filter.yearOrder'))}</div>`;
      note.innerHTML = '';
      return;
    }
    const inRange = rows.filter((r) => r.year >= minYear && r.year <= maxYear);
    // Same rule as always, now shared with the default-series chooser (MASTER 8.4): one row
    // for the year, exact, unqualified, finite. Nothing interpolated or averaged.
    const points = eligiblePoints(inRange);
    const count = inRange.length;
    // AC-10: the omission count is not optional and not collapsible. It belongs with the
    // figure it describes, so when a figure renders it goes into the figcaption; the
    // standalone note carries it only on the paths where there is no figure to caption.
    const omissions = `${esc(tr('chart.points', { points: fmt(points.length) }))} &middot; ${esc(tr('chart.omitted', { excluded: fmt(count - points.length) }))}.`;
    if (!points.length) {
      visual.innerHTML = `<div class="empty">${esc(tr('chart.noQualifying'))}</div>`;
      note.innerHTML = `${omissions} ${esc(tr('home.explorer.scopeWarning'))}`;
      return;
    }
    note.innerHTML = '';
    const max = Math.max(0, ...points.map((r) => Number(r.value))),
      min = Math.min(0, ...points.map((r) => Number(r.value))),
      span = max - min || 1;
    const first = points[0].year,
      last = points[points.length - 1].year;
    // One fixed aspect ratio cannot be right at 291px and at 1044px: the same 720x250 box
    // gave 209px per point on a desktop and a 101px-tall sliver on a phone. The viewBox
    // grows taller at narrow widths and the element's aspect-ratio is set from the SAME
    // numbers, which is the invariant the percentage-positioned HTML labels depend on.
    const VH = window.innerWidth <= 750 ? 430 : 250;
    const base = VH - 50,
      plotH = VH - 100;
    const x = (r) => 65 + (first === last ? 300 : ((r.year - first) * 600) / (last - first)),
      y = (r) => base - ((Number(r.value) - min) / span) * plotH;
    const path = points
      .map((r, i) => `${i && r.year === points[i - 1].year + 1 ? 'L' : 'M'} ${x(r)} ${y(r)}`)
      .join(' ');
    // Axis labels are HTML over the plot, not <text> inside it -- see pairChart().
    // .plot-xs--thin drops every second year label at narrow widths in CSS, so the labels
    // thin out responsively without this function having to know the viewport.
    const gridlines = [0, 1, 2, 3].map((i) => {
      const v = min + (span * i) / 3;
      return { v: v, y: base - ((v - min) / span) * plotH };
    });
    const metricLabel = metricName(metricSelect.value);
    const unit = rows[0].unit_code || tr('empty.unitNotRecorded');
    visual.innerHTML = `<figure class="figure"><div class="chart-heading"><div><h3>${esc(metricLabel)}</h3><p>${esc(rows[0].entity || tr('empty.scopeNotRecorded'))} / ${esc(rows[0].boundary || tr('empty.boundaryNotRecorded'))}</p></div><span class="figure">${esc(unitLabel(unit))}</span></div><div class="plot"><svg class="explorer-chart" style="aspect-ratio:720/${VH}" viewBox="0 0 720 ${VH}" role="img" aria-label="${esc(metricLabel)} ${esc(unit)}">${gridlines
      .map((g) => `<line class="chart-grid" x1="65" x2="675" y1="${g.y}" y2="${g.y}"/>`)
      .join('')}<path class="chart-line" d="${path}"/>${points
      .map(
        (r) =>
          `<circle class="chart-point" cx="${x(r)}" cy="${y(r)}" r="4"><title>${r.year}: ${fmt(r.value)} ${esc(unitLabel(r.unit_code))}</title></circle>`,
      )
      .join('')}</svg><div class="plot-ys" aria-hidden="true">${gridlines
      .map((g) => `<span style="top:${((g.y / VH) * 100).toFixed(2)}%">${fmt(g.v)}</span>`)
      .join(
        '',
      )}</div><div class="plot-xs${points.length > 6 ? ' plot-xs--thin' : ''}" aria-hidden="true">${points
      .map((r) => `<span style="left:${((x(r) / 720) * 100).toFixed(2)}%">${r.year}</span>`)
      .join('')}</div></div><figcaption>${esc(
      tr('home.figure.caption', {
        n: 1,
        metric: metricLabel,
        company: companyName(companySelect.value),
        from: points[0].year,
        to: points[points.length - 1].year,
      }),
    )} ${esc(tr('chart.unitKept', { unit: unitLabel(unit) }))} ${esc(
      min === 0
        ? tr('home.figure.axisZero')
        : tr('chart.axisFrom', { value: fmt(min), unit: unitLabel(unit) }),
    )} ${omissions}</figcaption><details class="figure-method"><summary>${esc(
      tr('home.explorer.methodNotes'),
    )}</summary><p>${esc(tr('chart.gapMeaning'))}</p><p>${esc(tr('home.explorer.scopeOrder'))}</p></details></figure><details class="explorer-sources"><summary>${esc(
      tr('home.explorer.sources'),
    )}</summary><div class="tablewrap"><table><thead><tr><th>${esc(tr('col.year'))}</th><th>${esc(tr('col.value'))}</th><th>${esc(tr('col.report'))}</th><th>${esc(tr('col.pdfPage'))}</th><th>${esc(tr('col.reviewStatus'))}</th></tr></thead><tbody>${points
      .map(
        (r) =>
          `<tr><td>${r.year}</td><td class="figure">${fmt(r.value)} ${esc(unitLabel(r.unit_code))}</td><td>${str(r.source_file || r.report_id)}</td><td>${str(r.source_page_pdf)}</td><td>${esc(displayCode(r.review_status, 'review_status'))}</td></tr>`,
      )
      .join('')}</tbody></table></div></details>`;
    markScrollableTables();
  }
  companySelect.onchange = () => loadCompany().catch(fail);
  metricSelect.onchange = () => loadSeries().catch(fail);
  seriesSelect.onchange = setYears;
  from.onchange = to.onchange = draw;
  loadCompany().catch(fail);
}
