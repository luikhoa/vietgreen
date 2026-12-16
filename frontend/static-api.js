'use strict';
// Answers the app's /api/* calls from pre-rendered files, for the static deployment.
//
// Only loaded by the built site: backend/tools/build_static_site.py injects the script tag.
// Served by the Python backend, this file is absent and app.js talks to the real API, so
// there is one frontend rather than two.
//
// Four of the seven endpoints are pre-rendered whole. The three that take arbitrary
// parameters are computed here from observations.json, and each is a deliberate
// reimplementation of SQL in server.py -- which is a risk, so
// backend/tests/test_static_parity.py runs both over the same data for a spread of queries
// and fails if they disagree on a single row.

const STATIC_DATA = 'data/';
const cache = new Map();

async function loadJSON(name) {
  if (!cache.has(name)) {
    cache.set(
      name,
      fetch(STATIC_DATA + name).then((r) => {
        if (!r.ok) throw Error('Could not load ' + name);
        return r.json();
      }),
    );
  }
  return cache.get(name);
}

// The server matches with `LOWER(col) LIKE '%' || q || '%'`, so this has to be LIKE, not
// String.includes. Two differences a search box will actually hit:
//   * % and _ in the typed text are wildcards to SQL and literals to includes(). A bare "%"
//     matches every row in SQL and eleven rows with includes().
//   * LIKE against a NULL column yields NULL, never true, so an absent value must not match.
const likeMatches = (value, needle) => {
  if (value === null || value === undefined || value === '') return false;
  const pattern = needle
    .replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    .replace(/%/g, '.*')
    .replace(/_/g, '.');
  return new RegExp(pattern, 's').test(String(value).toLowerCase());
};

// The query string carries everything as text; observations.json preserves the column types
// the database returned, so `year` arrives as a number. SQL compares these after coercion.
const sameValue = (a, b) => String(a ?? '') === String(b ?? '');

// `parseInt('0') || fallback` discards a legitimate zero, which the server clamps to 1 rather
// than replacing with the default. Only an unparsable value falls back.
//
// One acknowledged divergence: given text that is not a number the server raises ValueError
// and the handler answers 400, while this defaults. The UI never produces that -- it controls
// both parameters -- and a hand-typed URL degrading to page 1 beats a blank page.
const intParam = (raw, fallback) => {
  const parsed = parseInt(raw ?? '', 10);
  return Number.isNaN(parsed) ? fallback : parsed;
};

const FILTER_FIELDS = [
  'company_id',
  'metric_id',
  'unit_id',
  'year',
  'entity',
  'boundary',
  'measurement_type',
];

// Mirrors server.metrics(). observations.json is pre-sorted by year DESC, observation_id,
// which is that query's ORDER BY, so array order is the sort and is not recomputed.
function filterObservations(rows, params) {
  const q = (params.get('q') || '').toLowerCase();
  const matches = rows.filter((row) => {
    for (const field of FILTER_FIELDS) {
      const wanted = params.get(field);
      if (wanted && !sameValue(row[field], wanted)) return false;
    }
    if (q && !likeMatches(row.metric_name_vi, q) && !likeMatches(row.source_metric_name_vi, q)) {
      return false;
    }
    return true;
  });
  const page = Math.max(1, intParam(params.get('page'), 1));
  const limit = Math.min(500, Math.max(1, intParam(params.get('limit'), 25)));
  return {
    rows: matches.slice((page - 1) * limit, page * limit),
    total: matches.length,
    page,
    limit,
  };
}

// Mirrors server.series(): every observation for one company and metric, ordered by year
// then observation_id. Both charts in the app read this, so until it was added here the
// static deployment answered "No pre-rendered data for /api/series" and the Metric Trends
// panel and the overview explorer were dead on the deployed site while fine against the
// backend.
//
// Two details the SQL imposes. ORDER BY year puts NULL first in SQLite, which Array.sort
// does not do on its own -- the chart drops null years anyway, but the parity test compares
// the full ordered id list. And observations.json arrives sorted year DESC, so the order has
// to be recomputed rather than inherited.
function seriesRows(rows, companyId, metricId) {
  if (!companyId || !metricId) return [];
  const nullsFirst = (a, b) => {
    if (a === b) return 0;
    if (a === null || a === undefined) return -1;
    if (b === null || b === undefined) return 1;
    return a < b ? -1 : 1;
  };
  return rows
    .filter((row) => row.company_id === companyId && row.metric_id === metricId)
    .sort((a, b) => nullsFirst(a.year, b.year) || nullsFirst(a.observation_id, b.observation_id));
}

// Mirrors the /api/company-metrics SQL: distinct metrics for one company, ordered by name.
// Deliberately NOT Intl.Collator('vi'), which is linguistically correct and therefore wrong
// here: the build seeds SQLite, whose default BINARY collation compares code points. All
// Vietnamese text is inside the BMP, so plain < over UTF-16 code units gives that same order.
function companyMetrics(rows, companyId) {
  const seen = new Map();
  for (const row of rows) {
    if (row.company_id === companyId && row.metric_id && !seen.has(row.metric_id)) {
      seen.set(row.metric_id, { metric_id: row.metric_id, metric_name_vi: row.metric_name_vi });
    }
  }
  return [...seen.values()].sort((a, b) => {
    const left = a.metric_name_vi || '';
    const right = b.metric_name_vi || '';
    return left < right ? -1 : left > right ? 1 : 0;
  });
}

async function staticApi(path) {
  const url = new URL(path, location.href);
  const params = url.searchParams;
  switch (url.pathname.replace(/^.*\/api\//, '/api/')) {
    case '/api/catalog':
      return loadJSON('catalog.json');
    case '/api/insights': {
      const company = params.get('company_id');
      // Per-company slices exist so a company page does not pull the whole ordered list.
      if (company) {
        return loadJSON('insights/' + encodeURIComponent(company) + '.json').catch(() => []);
      }
      return loadJSON('insights.json');
    }
    case '/api/province-index':
      return loadJSON('province-index.json');
    case '/api/metrics':
      return filterObservations(await loadJSON('observations.json'), params);
    case '/api/company-metrics':
      return companyMetrics(await loadJSON('observations.json'), params.get('company_id') || '');
    case '/api/series':
      return seriesRows(
        await loadJSON('observations.json'),
        params.get('company_id') || '',
        params.get('metric_id') || '',
      );
    default:
      throw Error('No pre-rendered data for ' + url.pathname);
  }
}

if (typeof window !== 'undefined') {
  window.STATIC_API = staticApi;
  // /api/export is a navigation, not a fetch, so app.js asks for the URL rather than the body.
  window.STATIC_EXPORT_URL = (table) =>
    STATIC_DATA + 'export/' + encodeURIComponent(table) + '.csv';
}
if (typeof module !== 'undefined') {
  module.exports = { filterObservations, companyMetrics, seriesRows, likeMatches, sameValue };
}
