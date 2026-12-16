/* The overview composes existing catalog, insights and series APIs. */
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
const direction = (i) =>
  i.change_percent < 0 ? 'Decrease' : i.change_percent > 0 ? 'Increase' : 'No change';
const categoryOf = (i) => by('dim_metric', 'metric_id', i.metric_id).category || 'Not classified';
function pairChart(i, compact = false) {
  const max = Math.max(0, Number(i.from_value), Number(i.to_value)) || 1;
  const y = (v) => 110 - (Number(v) / max) * 75;
  return `<svg class="pair-chart ${compact ? 'compact' : ''}" viewBox="0 0 300 150" role="img" aria-label="${esc(i.from_year)}: ${fmt(i.from_value)}; ${esc(i.to_year)}: ${fmt(i.to_value)} ${esc(i.unit_code)}"><line class="chart-grid" x1="22" y1="110" x2="278" y2="110"/><line class="chart-grid" x1="22" y1="35" x2="278" y2="35"/><path class="chart-line" d="M 42 ${y(i.from_value)} L 258 ${y(i.to_value)}"/><circle class="chart-point" cx="42" cy="${y(i.from_value)}" r="4"/><circle class="chart-point" cx="258" cy="${y(i.to_value)}" r="4"/><text x="42" y="135" text-anchor="middle">${i.from_year}</text><text x="258" y="135" text-anchor="middle">${i.to_year}</text></svg>`;
}
function home() {
  const s = D.summary;
  const review = reviewSegments(),
    claimSplit = claimSegments(),
    cite = citationSegments(),
    ecolabels = D.dim_ecolabel_certificate || [],
    independent = claimSplit[0].count,
    resolving = cite[0].count,
    checks = (D.fact_source_check || []).length,
    extracted = (D.quality.find((r) => r.review_status === 'extracted') || {}).count || 0;
  $('#content').innerHTML =
    `<div class="overview-title"><div><h1>Published environmental disclosure, traced to source</h1><p>Seven Vietnamese companies. Every figure here is linked to the document and page it was read from, and every absence is counted rather than hidden.</p></div><a class="overview-guide" href="#quality">How to read this data</a></div>
 <section class="intelligence-hero" aria-labelledby="featured-heading"><div id="featured-copy"><div class="empty">Loading the latest comparable observation…</div></div><div id="featured-chart" class="featured-chart"></div></section>
 <section class="dataset-strip" aria-label="Dataset coverage"><div><strong>${D.dim_company.length}</strong><span>Companies</span></div><div><strong>${D.dim_product.length}</strong><span>Products</span></div><div><strong>${fmt(s.observations)}</strong><span>Observations</span></div><div><strong>${D.fact_product_sustainability_claim.length}</strong><span>Green claims</span></div><div><strong>${D.dim_report.length + D.dim_source.length}</strong><span>Reports and sources</span></div></section>
 <section class="overview-section" aria-labelledby="ledger-heading"><div class="overview-section-head"><div><h2 id="ledger-heading">What the evidence supports</h2><p>Each line is counted from the loaded data, not written down. Where a figure is zero, the opposite was implemented and came back empty — that is a result, not a missing feature.</p></div><a href="#quality">Method and limits</a></div><div class="ledger">${ledgerRow(
   'Observations',
   s.observations,
   'records',
   review,
   `Read from company reports across ${esc(String(s.first_year))}–${esc(String(s.last_year))}. <b>${fmt(extracted)}</b> were extracted and checked against the source document; the rest need review or were never reported as a number. Extracted does not mean independently verified.`,
 )}${ledgerRow(
   'Green claims',
   D.fact_product_sustainability_claim.length,
   'claims',
   claimSplit,
   `<b>${fmt(independent)} of ${fmt(claimSplit[0].count + claimSplit[1].count)}</b> rest on a publication by anyone other than the company making the claim. Each claim is resolved to the specific source its recorded status names, and the resolver fails loudly rather than guessing.`,
 )}${ledgerRow(
   'Cited sources',
   checks,
   'URLs',
   cite,
   `<b>${fmt(resolving)} of ${fmt(checks)}</b> still lead to the page that was cited. Reaching a server is not the same as the cited material still being there, so a host that moved while keeping its path counts as resolving and a changed path does not.`,
 )}${ledgerRow(
   'Ecolabel register',
   ecolabels.length,
   'certificates',
   null,
   `Nhãn sinh thái Việt Nam is the only third-party environmental certification within reach of this dataset. <b>${fmt(ecolabels.filter((c) => D.dim_company.some((x) => c.holder_name.includes(x.company_name))).length)}</b> of its certificates are held by a company covered here — the scheme does not extend to food and beverage, which is why the claims line above reads as it does.`,
 )}${ledgerRow(
   'Provincial index',
   (D.dim_province || []).length,
   'provinces',
   null,
   `VCCI's Provincial Green Index, held as reference data about provincial government across ${esc(String((D.dim_pgi_component || []).length))} published components. It is joined to nothing above: the reports list legal entities, not production sites. <a href="#provinces">Open the index</a>.`,
 )}</div></section>
 <section class="overview-section" aria-labelledby="coverage-heading"><div class="overview-section-head"><div><h2 id="coverage-heading">Where the coverage runs out</h2><p>Observation counts by company and metric category. Counts describe disclosure, never performance.</p></div><a href="#companies">All companies</a></div>${coverageMatrix()}<p class="explorer-note">${coverageTakeaway()}</p></section>
 <section class="overview-section"><div class="overview-section-head"><div><h2>Insight spotlight</h2><p>Reported changes between consecutive years, same metric, unit and recorded scope. A change is not a sustainability rating.</p></div><a href="#quality">Interpretation guide</a></div><div class="filter-row"><label>Company<select id="if-company" aria-label="Filter insights by company"></select></label><label>Category<select id="if-category" aria-label="Filter insights by category"></select></label><label>Year<select id="if-year" aria-label="Filter insights by reporting year"></select></label><label>Metric<select id="if-metric" aria-label="Filter insights by metric"></select></label><label>Change<select id="if-direction" aria-label="Filter insights by direction"><option value="">All changes</option><option value="increase">Increase</option><option value="decrease">Decrease</option><option value="unchanged">No change</option></select></label></div><div id="spotlight" class="spotlight"><div class="empty">Loading insights…</div></div></section>
 <section class="overview-section explorer-section"><div class="overview-section-head"><div><h2>Explore the reported data</h2><p>One metric, one unit and one recorded scope at a time.</p></div></div><div class="explorer-controls"><label>Company<select id="ex-company"></select></label><label>Metric<select id="ex-metric"></select></label><label>Recorded series<select id="ex-series"></select></label><label>From year<select id="ex-from"></select></label><label>To year<select id="ex-to"></select></label></div><div id="explorer-visual" class="explorer-visual"><div class="empty">Loading observations…</div></div><div id="explorer-note" class="explorer-note"></div></section>
 <section class="overview-section"><div class="overview-section-head"><div><h2>Product evidence</h2><p>Recorded claims and sources are evidence that something was published, not proof of environmental impact.</p></div><a href="#products">All products</a></div><div class="discovery-products">${
   D.dim_product
     .filter((p) => claims(p.product_id).length || sources(p.product_id).length)
     .slice(0, 3)
     .map(
       (p) =>
         `<a href="#product/${esc(p.product_id)}" class="discovery-product">${art(p)}<div><small>${esc(companyName(p.company_id))}</small><h3>${esc(p.product_name)}</h3><p>${claims(p.product_id).length} claims · ${sources(p.product_id).length} sources · ${D.bridge_product_certification.filter((c) => c.product_id === p.product_id).length} certification records</p></div></a>`,
     )
     .join('') || '<div class="empty">No product sources are recorded.</div>'
 }</div></section>
 <section class="transparency"><div><h2>Evidence, in context</h2><p>Records keep the scope and units they were published with. Reporting coverage measures what a company disclosed, not how it performed.</p><a href="#reports">Explore source records</a></div><dl><div><dt>Reporting years in dataset</dt><dd>${s.first_year}–${s.last_year}</dd></div><div><dt>Last data import</dt><dd>${esc(D.imports[0]?.loaded_at || 'Not recorded')}</dd></div><div><dt>Recorded measurement types</dt><dd>${(D.measurement_types || []).map((t) => `${esc(displayCode(t.measurement_type))}: ${fmt(t.count)}`).join(' · ') || 'Not recorded'}</dd></div></dl></section>`;
  loadOverviewInsights();
  setupOverviewExplorer();
}
async function loadOverviewInsights() {
  try {
    const rows = await api('/api/insights');
    if (!$('#spotlight')) return;
    const preferred =
      rows.find((i) =>
        /^(ghg_total|water_withdrawal_total|energy_consumption_total|electricity_consumption)$/.test(
          i.metric_id,
        ),
      ) || rows[0];
    if (preferred) {
      $('#featured-copy').innerHTML =
        `<span class="section-label">A closer look at reported change</span><h2 id="featured-heading">${esc(companyName(preferred.company_id))}</h2><p class="hero-metric">${esc(preferred.metric_name_vi)}</p><div class="featured-change"><strong>${preferred.change_percent === 0 ? '0' : pct(preferred.change_percent)}%</strong><span>${direction(preferred).toLowerCase()}<br>${preferred.from_year} to ${preferred.to_year}</span></div><p>${fmt(preferred.from_value)} to ${fmt(preferred.to_value)} ${esc(preferred.unit_code)}. Reported actuals for ${esc(preferred.entity)} / ${esc(preferred.boundary)}.</p><a class="button" href="${insightHref(preferred)}">Investigate this finding</a>`;
      $('#featured-chart').innerHTML =
        `<div class="chart-caption"><span>Reported values</span><strong>${esc(preferred.unit_code)}</strong></div>${pairChart(preferred)}<small>Source: ${esc(insightSource(preferred))}. Recorded scopes match; comparability is not independently verified.</small>`;
    } else {
      $('#featured-copy').innerHTML =
        '<h2 id="featured-heading">No comparable trend available</h2><p>Explore company observations and their source records.</p><a href="#companies">Explore companies</a>';
    }
    const fill = (id, values, labelFn) => {
      $(id).innerHTML =
        '<option value="">All</option>' +
        values
          .map((v) => `<option value="${esc(v)}">${esc(labelFn ? labelFn(v) : v)}</option>`)
          .join('');
    };
    fill('#if-company', [...new Set(rows.map((i) => i.company_id))], companyName);
    fill('#if-category', [...new Set(rows.map(categoryOf))].sort(), displayCode);
    fill(
      '#if-year',
      [...new Set(rows.map((i) => i.to_year))].sort((a, b) => b - a),
    );
    fill('#if-metric', [...new Set(rows.map((i) => i.metric_id))].sort(), metricName);
    const render = () => {
      let f = rows.filter(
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
      $('#spotlight').innerHTML =
        f
          .slice(0, 4)
          .map(
            (i) =>
              `<article class="spotlight-item"><div><span class="spotlight-company">${esc(companyName(i.company_id))}</span><h3>${esc(i.metric_name_vi)}</h3><p>${direction(i)} from ${i.from_year} to ${i.to_year}</p><small>${fmt(i.from_value)} to ${fmt(i.to_value)} ${esc(i.unit_code)} | ${esc(i.entity)} / ${esc(i.boundary)}</small><details><summary>Source and limitations</summary><p>${esc(insightSource(i))}. ${esc(i.limitations)}</p></details><a href="${insightHref(i)}">Explore this metric</a></div><div class="spotlight-figure"><strong>${pct(i.change_percent)}%</strong>${pairChart(i, true)}</div></article>`,
          )
          .join('') ||
        '<div class="empty">No findings match these filters. Try another selection.</div>';
    };
    document
      .querySelectorAll('.filter-row select')
      .forEach((el) => el.addEventListener('change', render));
    render();
  } catch (e) {
    if ($('#spotlight'))
      $('#spotlight').innerHTML =
        '<div class="error">Findings could not be loaded. Please try again.</div>';
    if ($('#featured-copy'))
      $('#featured-copy').innerHTML =
        '<h2 id="featured-heading">Findings are unavailable</h2><p>Explore the underlying company records.</p><a href="#companies">Explore companies</a>';
  }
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
  companySelect.innerHTML = D.dim_company
    .map((c) => `<option value="${esc(c.company_id)}">${esc(c.company_name)}</option>`)
    .join('');
  const fail = () => {
    if (visual.isConnected)
      visual.innerHTML =
        '<div class="error">Could not load this series. Try another selection.</div>';
  };
  async function loadCompany() {
    const n = ++token;
    visual.innerHTML = '<div class="empty">Loading metrics…</div>';
    const metrics = await api(
      '/api/company-metrics?company_id=' + encodeURIComponent(companySelect.value),
    );
    if (n !== token || !companySelect.isConnected) return;
    metricSelect.innerHTML = metrics
      .map((m) => `<option value="${esc(m.metric_id)}">${esc(m.metric_name_vi)}</option>`)
      .join('');
    const preferred = metrics.find((m) =>
      /^(ghg_total|water_withdrawal_total|energy_consumption_total|electricity_consumption)$/.test(
        m.metric_id,
      ),
    );
    if (preferred) metricSelect.value = preferred.metric_id;
    if (metrics.length) await loadSeries();
    else visual.innerHTML = '<div class="empty">No metrics are recorded for this company.</div>';
  }
  async function loadSeries() {
    const n = ++token;
    visual.innerHTML = '<div class="empty">Loading observations…</div>';
    const rows = await api(
      '/api/series?' +
        new URLSearchParams({ company_id: companySelect.value, metric_id: metricSelect.value }),
    );
    if (n !== token || !companySelect.isConnected) return;
    const map = new Map();
    rows.forEach((r) => {
      let k = JSON.stringify([r.entity, r.boundary, r.unit_id, r.measurement_type]);
      if (!map.has(k)) map.set(k, []);
      map.get(k).push(r);
    });
    groups = [...map.values()].sort((a, b) => b.length - a.length);
    seriesSelect.innerHTML = groups
      .map(
        (g, i) =>
          `<option value="${i}">${esc([g[0].entity, g[0].boundary, g[0].unit_code, g[0].measurement_type].filter(Boolean).join(' / '))}</option>`,
      )
      .join('');
    setYears();
  }
  function setYears() {
    const rows = groups[Number(seriesSelect.value)] || [];
    const years = [...new Set(rows.map((r) => r.year).filter((y) => y !== null))].sort(
      (a, b) => a - b,
    );
    from.innerHTML = to.innerHTML = years.map((y) => `<option value="${y}">${y}</option>`).join('');
    if (years.length) to.value = years[years.length - 1];
    draw();
  }
  function draw() {
    let rows = groups[Number(seriesSelect.value)] || [];
    if (!rows.length) {
      visual.innerHTML = '<div class="empty">No observations are available for this metric.</div>';
      note.innerHTML = '';
      return;
    }
    let minYear = Number(from.value),
      maxYear = Number(to.value);
    if (minYear > maxYear) {
      visual.innerHTML = '<div class="empty">Choose a start year before the end year.</div>';
      note.innerHTML = '';
      return;
    }
    let years = new Map();
    rows
      .filter((r) => r.year >= minYear && r.year <= maxYear)
      .forEach((r) => {
        if (!years.has(r.year)) years.set(r.year, []);
        years.get(r.year).push(r);
      });
    let points = [...years]
      .filter(
        ([y, rs]) =>
          rs.length === 1 &&
          rs[0].value !== null &&
          rs[0].value_qualifier === 'eq' &&
          Number.isFinite(Number(rs[0].value)),
      )
      .map(([y, rs]) => rs[0])
      .sort((a, b) => a.year - b.year);
    let count = [...years.values()].reduce((a, rs) => a + rs.length, 0);
    note.innerHTML = `${points.length} exact, unique values; ${count - points.length} omitted because they are missing, qualified or duplicated. Measurement type: <strong>${esc(rows[0].measurement_type || 'Not recorded')}</strong>. Gaps are not joined. Check the recorded scope and source before interpreting changes.`;
    if (!points.length) {
      visual.innerHTML =
        '<div class="empty">No exact, unique values in this period. Select another scope or period.</div>';
      return;
    }
    let max = Math.max(0, ...points.map((r) => Number(r.value))),
      min = Math.min(0, ...points.map((r) => Number(r.value))),
      span = max - min || 1;
    let first = points[0].year,
      last = points[points.length - 1].year;
    let x = (r) => 65 + (first === last ? 300 : ((r.year - first) * 600) / (last - first)),
      y = (r) => 200 - ((Number(r.value) - min) / span) * 150;
    let path = points
      .map((r, i) => `${i && r.year === points[i - 1].year + 1 ? 'L' : 'M'} ${x(r)} ${y(r)}`)
      .join(' ');
    visual.innerHTML = `<div class="chart-heading"><div><h3>${esc(metricName(metricSelect.value))}</h3><p>${esc(rows[0].entity || 'Scope not recorded')} / ${esc(rows[0].boundary || 'Boundary not recorded')}</p></div><span>${esc(rows[0].unit_code || 'Unit not recorded')}</span></div><svg class="explorer-chart" viewBox="0 0 720 250" role="img" aria-label="Reported values for ${esc(metricName(metricSelect.value))}">${[
      0, 1, 2, 3,
    ]
      .map((i) => {
        let v = min + (span * i) / 3,
          yy = 200 - ((v - min) / span) * 150;
        return `<line class="chart-grid" x1="65" x2="675" y1="${yy}" y2="${yy}"/><text x="55" y="${yy + 4}" text-anchor="end">${fmt(v)}</text>`;
      })
      .join(
        '',
      )}<path class="chart-line" d="${path}"/>${points.map((r) => `<circle class="chart-point" cx="${x(r)}" cy="${y(r)}" r="4"><title>${r.year}: ${fmt(r.value)} ${esc(r.unit_code)}</title></circle><text x="${x(r)}" y="225" text-anchor="middle">${r.year}</text>`).join('')}</svg><details class="explorer-sources"><summary>View observations and source references</summary><div class="tablewrap"><table><thead><tr><th>Year</th><th>Value</th><th>Report</th><th>PDF page</th><th>Review status</th></tr></thead><tbody>${points.map((r) => `<tr><td>${r.year}</td><td>${fmt(r.value)} ${esc(r.unit_code)}</td><td>${str(r.source_file || r.report_id)}</td><td>${str(r.source_page_pdf)}</td><td>${str(r.review_status)}</td></tr>`).join('')}</tbody></table></div></details>`;
  }
  companySelect.onchange = () => loadCompany().catch(fail);
  metricSelect.onchange = () => loadSeries().catch(fail);
  seriesSelect.onchange = setYears;
  from.onchange = to.onchange = draw;
  loadCompany().catch(fail);
}
