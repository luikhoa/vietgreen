// Run: node frontend/tests/test_static_build.js (after building dist/).
//
// test_static_parity.py proves the JS filters agree with the SQL. This proves the other half:
// that a built dist/ answers every call app.js makes, using only files that are actually
// there. It runs static-api.js with fetch pointed at the build directory, so a missing or
// misnamed file fails here rather than in a browser on the day of a demo.

const fs = require('fs');
const path = require('path');
const assert = require('assert');

const DIST = path.join(__dirname, '..', '..', 'dist');
if (!fs.existsSync(DIST)) {
  console.error('dist/ not found. Run: python3 backend/tools/build_static_site.py');
  process.exit(1);
}

// Serve the build directory the way a CDN would: a path either exists or 404s.
global.location = { href: 'https://example.test/' };
global.fetch = async (url) => {
  const rel = decodeURIComponent(String(url).replace(/^https:\/\/example\.test\//, ''));
  const file = path.join(DIST, rel);
  if (!file.startsWith(DIST) || !fs.existsSync(file)) return { ok: false, status: 404 };
  return { ok: true, status: 200, json: async () => JSON.parse(fs.readFileSync(file, 'utf8')) };
};
global.window = {};

require(path.join(__dirname, '..', 'static-api.js'));
const api = global.window.STATIC_API;

(async () => {
  // index.html must load the adapter, or the built site silently calls an API that is not
  // there. The tag is injected by the build, not present in frontend/index.html.
  const html = fs.readFileSync(path.join(DIST, 'index.html'), 'utf8');
  assert.match(html, /<script src="static-api\.js"><\/script>/, 'adapter not injected');
  assert.ok(
    html.indexOf('static-api.js') < html.indexOf('app.js'),
    'adapter must load before app.js',
  );

  const catalog = await api('/api/catalog');
  assert.ok(catalog.dim_company.length > 0, 'catalog has companies');
  assert.ok(catalog.summary.observations > 0, 'catalog has a summary');
  assert.ok(Array.isArray(catalog.dim_ecolabel_certificate), 'catalog carries newer tables');

  // Default paging, and the total agreeing with the catalog's own count, is the check that
  // observations.json is the whole fact table and not a truncated copy.
  const first = await api('/api/metrics?page=1');
  assert.strictEqual(first.limit, 25);
  assert.strictEqual(first.rows.length, 25);
  assert.strictEqual(first.total, catalog.summary.observations, 'metrics total == catalog total');

  const paged = await api('/api/metrics?page=2&limit=10');
  assert.strictEqual(paged.rows.length, 10);
  assert.notStrictEqual(paged.rows[0].observation_id, first.rows[0].observation_id);

  // Rows must arrive enriched; the table renders metric_name_vi and unit_code directly.
  for (const field of ['metric_name_vi', 'unit_code', 'company_name', 'category']) {
    assert.ok(field in first.rows[0], 'observations are enriched with ' + field);
  }

  // Every company in the catalog needs its insight slice present, or a company page throws.
  for (const company of catalog.dim_company) {
    const insights = await api('/api/insights?company_id=' + company.company_id);
    assert.ok(Array.isArray(insights), 'insights for ' + company.company_id);
    for (const row of insights) {
      assert.strictEqual(row.company_id, company.company_id, 'slice is filtered');
    }
    const metrics = await api('/api/company-metrics?company_id=' + company.company_id);
    assert.ok(Array.isArray(metrics), 'company-metrics for ' + company.company_id);
  }

  // The provincial index is pre-rendered whole and must not have leaked into the catalog --
  // 882 scores in the first-paint payload is exactly what the separate endpoint avoids.
  const provinces = await api('/api/province-index');
  assert.ok(provinces.length > 0, 'province index is pre-rendered');
  assert.ok(!('fact_province_green_index' in catalog), 'index must stay out of the catalog');
  assert.ok(Array.isArray(catalog.dim_province), 'but its dimensions are in the catalog');
  for (const field of ['province_name', 'component_number', 'edition_year', 'score']) {
    assert.ok(field in provinces[0], 'province index is joined with ' + field);
  }
  // The overall index exists for some editions and not others; the panel relies on that.
  const overall = new Set(
    provinces.filter((r) => String(r.component_number) === '0').map((r) => String(r.edition_year)),
  );
  const all = new Set(provinces.map((r) => String(r.edition_year)));
  assert.ok(overall.size > 0 && overall.size < all.size, 'some edition publishes no overall');

  // /api/series backs the Metric Trends panel and the overview explorer. It shipped missing
  // from the adapter once, and the built site answered "No pre-rendered data for
  // /api/series" while the same page worked fine against the Python backend.
  const series = await api('/api/series?company_id=COM002&metric_id=total_energy');
  assert.ok(series.length > 1, 'series returns rows');
  for (let i = 1; i < series.length; i++) {
    const [prev, next] = [series[i - 1], series[i]];
    assert.ok(
      prev.year < next.year ||
        (prev.year === next.year && prev.observation_id < next.observation_id),
      'series is ordered by year then observation_id',
    );
  }
  assert.deepStrictEqual(await api('/api/series?company_id=COM002'), [], 'both params required');

  // A company with no computed insights must give [] rather than an unhandled 404.
  assert.deepStrictEqual(await api('/api/insights?company_id=NOPE'), []);

  // Export is a navigation, so the adapter returns a URL; the file behind it must exist.
  for (const table of [
    'dim_company',
    'fact_environment_metric',
    'dim_ecolabel_certificate',
    'fact_province_green_index',
  ]) {
    const url = global.window.STATIC_EXPORT_URL(table);
    assert.ok(fs.existsSync(path.join(DIST, url)), 'export file missing: ' + url);
  }

  await assert.rejects(() => api('/api/health'), /No pre-rendered data/);

  console.log(
    'PASS: built site answers catalog, metrics paging, per-company insights, ' +
      'company-metrics and ordered series, serves the provincial index separately, ' +
      'exports resolve, adapter is injected before app.js',
  );
})().catch((e) => {
  console.error('FAIL:', e.message);
  process.exit(1);
});
