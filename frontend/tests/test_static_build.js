// Run: node frontend/tests/test_static_build.js (after building dist/).
//
// test_static_parity.py proves the JS filters agree with the SQL. This proves the other half:
// that a built dist/ answers every call app.js makes, using only files that are actually
// there. It runs static-api.js with fetch pointed at the build directory, so a missing or
// misnamed file fails here rather than in a browser on the day of a demo.
//
// It also checks the shape of the deployment itself: the dashboard under /app/, the public
// site's pages at the clean URLs that are shared and indexed, and the fact table present as
// per-company shards rather than one 2.4 MB file.

const fs = require('fs');
const path = require('path');
const assert = require('assert');

// $DIST overrides the location so the build can be checked wherever it was written. That is
// not a convenience on this machine: the repository sits in an iCloud Drive folder, and
// iCloud races the build's `rmtree` by resurrecting just-deleted directories under a " 2"
// suffix, which leaves a real route without its index.html. Build somewhere outside iCloud
// and point this at it. Linux CI and the platform build are unaffected.
const DIST = process.env.DIST
  ? path.resolve(process.env.DIST)
  : path.join(__dirname, '..', '..', 'dist');
if (!fs.existsSync(DIST)) {
  console.error('build not found at ' + DIST + '. Run: python3 backend/tools/build_static_site.py');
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
  const html = fs.readFileSync(path.join(DIST, 'app', 'index.html'), 'utf8');
  assert.match(html, /<script src="\/app\/static-api\.js"><\/script>/, 'adapter not injected');
  // Deployed, the dashboard answers at /app/ with trailingSlash:false, so a visitor at /app
  // resolves relative references against the root. Its assets must be absolute or the page
  // loads unstyled and scriptless for exactly the people who typed the shorter URL.
  for (const ref of ['/app/style.css', '/app/icons.js', '/app/overview.js', '/app/app.js']) {
    assert.ok(html.includes(ref), 'dashboard asset not absolute: ' + ref);
  }
  assert.ok(
    !/(src|href)="(?![/#]|https?:)[^"]+"/.test(html),
    'no relative asset reference may survive in the built dashboard index',
  );
  assert.ok(
    html.indexOf('static-api.js') < html.indexOf('app.js'),
    'adapter must load before app.js',
  );

  // The fact table must be sharded, not whole: the single file is what the split removed,
  // and leaving it behind would mean the deployment still ships 2.4 MB to render one company.
  assert.ok(
    !fs.existsSync(path.join(DIST, 'data', 'observations.json')),
    'observations.json must not survive the split into shards',
  );
  const manifest = JSON.parse(
    fs.readFileSync(path.join(DIST, 'data', 'observations', 'index.json'), 'utf8'),
  );
  assert.ok(manifest.length > 1, 'shard manifest names the companies');
  for (const company of manifest) {
    assert.ok(
      fs.existsSync(path.join(DIST, 'data', 'observations', company + '.json')),
      'shard missing for ' + company,
    );
  }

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

  // Every shard in the manifest belongs to a company the catalog knows, and vice versa:
  // a company page that loaded a shard nobody wrote would 404 in the browser only.
  const catalogCompanies = catalog.dim_company.map((c) => c.company_id).sort();
  assert.deepStrictEqual(
    manifest.slice().sort(),
    catalogCompanies.filter((id) => manifest.includes(id)),
    'shards and catalog companies agree',
  );

  // home.json is the contract the public front page is rendered from. The budget is the
  // point of it -- a landing page payload that grows past 10 KB has stopped being one.
  const homeBytes = fs.statSync(path.join(DIST, 'data', 'home.json')).size;
  assert.ok(homeBytes < 10240, 'home.json is ' + homeBytes + ' bytes, budget is 10240');
  const home = JSON.parse(fs.readFileSync(path.join(DIST, 'data', 'home.json'), 'utf8'));
  assert.strictEqual(
    home.counts.observations,
    catalog.summary.observations,
    'home.json agrees with the catalog on the observation count',
  );
  assert.strictEqual(home.counts.companies, catalog.dim_company.length);
  assert.strictEqual(
    home.headline.self_declared + home.headline.third_party,
    home.headline.claims,
    'every claim is accounted for by a support level',
  );
  assert.ok(home.changes.length > 0, 'home.json carries reported changes');

  // The public site is the half a search result or a shared link lands on, so every route
  // that is linked has to be a real file. A clean URL that 404s is the whole point missed.
  const routes = [
    'index.html',
    '404.html',
    'sitemap.xml',
    'robots.txt',
    'site.css',
    'site.js',
    'tokens.css',
    'check/index.html',
    'check/labels/index.html',
    'check/ecolabel/index.html',
    'check/claims/index.html',
    'explore/index.html',
    'explore/companies/index.html',
    'explore/products/index.html',
    'explore/metrics/index.html',
    'explore/provinces/index.html',
    'explore/downloads/index.html',
    'method/index.html',
    'method/provenance/index.html',
    'method/limits/index.html',
    'method/quality/index.html',
    'about/index.html',
  ];
  for (const route of routes) {
    assert.ok(fs.existsSync(path.join(DIST, route)), 'public route missing: ' + route);
  }
  for (const company of catalog.dim_company) {
    const page = path.join(DIST, 'explore', 'companies', company.company_id, 'index.html');
    assert.ok(fs.existsSync(page), 'company page missing: ' + company.company_id);
  }
  for (const product of catalog.dim_product) {
    const page = path.join(DIST, 'explore', 'products', product.product_id, 'index.html');
    assert.ok(fs.existsSync(page), 'product page missing: ' + product.product_id);
  }
  for (const claim of catalog.fact_product_sustainability_claim) {
    const page = path.join(DIST, 'check', 'claims', claim.claim_id, 'index.html');
    assert.ok(fs.existsSync(page), 'claim page missing: ' + claim.claim_id);
  }

  // Each page has to carry its own title, description and canonical, or the clean URLs buy
  // nothing: a shared link would preview as whatever the home page says.
  const home_html = fs.readFileSync(path.join(DIST, 'index.html'), 'utf8');
  const company_html = fs.readFileSync(
    path.join(DIST, 'explore', 'companies', catalog.dim_company[0].company_id, 'index.html'),
    'utf8',
  );
  for (const [name, markup] of [
    ['home', home_html],
    ['company', company_html],
  ]) {
    assert.match(markup, /<title>[^<]{10,}<\/title>/, name + ' has a title');
    assert.match(
      markup,
      /<meta name="description" content="[^"]{30,}"/,
      name + ' has a description',
    );
    assert.match(
      markup,
      /<link rel="canonical" href="https?:\/\/[^"]+"/,
      name + ' has a canonical',
    );
  }
  assert.notStrictEqual(
    home_html.match(/<title>([^<]*)<\/title>/)[1],
    company_html.match(/<title>([^<]*)<\/title>/)[1],
    'pages must not share one title',
  );
  assert.ok(
    !/<script src="\/site\.js"/.test(home_html),
    'the home page ships no JavaScript; only /explore loads the search',
  );

  // Vietnamese names must not be set in the display serif -- those faces have incomplete
  // diacritic coverage, so the markup tags them for the UI sans and for screen readers.
  assert.match(company_html, /lang="vi" class="vi"/, 'Vietnamese text is tagged');

  const sitemap = fs.readFileSync(path.join(DIST, 'sitemap.xml'), 'utf8');
  assert.ok(
    sitemap.includes('/explore/companies/' + catalog.dim_company[0].company_id),
    'sitemap lists company pages',
  );
  assert.ok(!sitemap.includes('/404'), 'sitemap must not advertise the error page');
  const robots = fs.readFileSync(path.join(DIST, 'robots.txt'), 'utf8');
  assert.match(robots, /Disallow: \/app\//, 'the hash-routed dashboard stays out of the index');
  assert.match(robots, /Sitemap: https?:\/\//, 'robots.txt points at the sitemap');

  console.log(
    'PASS: built site answers catalog, metrics paging, per-company insights, ' +
      'company-metrics and ordered series, serves the provincial index separately, ' +
      'exports resolve, adapter is injected before app.js, the fact table ships as ' +
      manifest.length +
      ' shards, home.json is ' +
      homeBytes +
      ' bytes, and every public route is a real page with its own metadata',
  );
})().catch((e) => {
  console.error('FAIL:', e.message);
  process.exit(1);
});
