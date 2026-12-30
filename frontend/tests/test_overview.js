const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const context = {
  Intl,
  URLSearchParams,
  Number,
  Math,
  String,
  encodeURIComponent,
  esc: (v) =>
    String(v ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    ),
  fmt: (v) => new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 }).format(Number(v)),
};
vm.createContext(context);
vm.runInContext(fs.readFileSync('frontend/overview.js', 'utf8'), context);
const insight = {
  company_id: 'C1',
  metric_id: 'water',
  entity: 'site',
  boundary: 'plant',
  unit_id: 'm3',
  measurement_type: 'actual',
  from_year: 2022,
  to_year: 2023,
  from_value: 100,
  to_value: 80,
  unit_code: 'm³',
  change_percent: -20,
  sources: [{ source_file: 'report.pdf', page: '12' }],
};
context.insight = insight;
assert.match(vm.runInContext('pairChart(insight)', context), /2022: 100; 2023: 80 m³/);
assert.match(
  vm.runInContext('insightHref(insight)', context),
  /metric=water.*entity=site.*boundary=plant.*unit=m3.*type=actual/,
);
assert.match(vm.runInContext('insightSource(insight)', context), /report\.pdf, PDF p\. 12/);
assert.equal(vm.runInContext('direction(insight)', context), 'Decrease');
assert.equal(vm.runInContext('pct(78.81234)', context), '78.8');

// The year labels left the SVG: declared at 11px inside a viewBox they rendered at 4.53px on
// a 375 viewport. They are HTML over the plot now, so the SVG must carry no <text> at all and
// the two years must appear as positioned spans instead.
const chart = vm.runInContext('pairChart(insight)', context);
assert.ok(!/<text/.test(chart), 'pairChart must not put label text inside the scaled SVG');
assert.match(chart, /<div class="plot-xs"[^>]*>.*2022.*2023/s);
assert.match(chart, /viewBox="0 0 300 120"/, 'viewBox must match .pair-chart aspect-ratio');

// One comparison per company: a rule, not a shortlist. Every company with an eligible row
// appears exactly once, which is what keeps #home free of an accidental featured company.
const rows = [
  { company_id: 'A', n: 1 },
  { company_id: 'A', n: 2 },
  { company_id: 'B', n: 3 },
  { company_id: 'C', n: 4 },
  { company_id: 'C', n: 5 },
  { company_id: 'D', n: 6 },
  { company_id: 'E', n: 7 },
];
context.rows = rows;
assert.deepEqual(
  vm.runInContext('oneEach(rows).map((r) => r.n)', context),
  [1, 3, 4, 6, 7],
  'one row per company, in arrival order',
);
// Narrowed to a single company the reader has already chosen who they are looking at, so the
// remainder is filled from that same company rather than leaving one lonely card.
assert.deepEqual(
  vm.runInContext("oneEach(rows.filter((r) => r.company_id === 'A')).map((r) => r.n)", context),
  [1, 2],
  'a single-company set is filled from that company, never from another',
);
assert.deepEqual(vm.runInContext('oneEach([])', context), [], 'an empty set stays empty');

// OD-A depends on these two helpers being exactly what the chart plots and exactly what
// identifies a series, so both are pinned here. eligiblePoints keeps one row per year, an
// exact unqualified value, a finite number -- a doubled year is dropped whole, because a
// year with two conflicting rows has no single value to plot.
context.sr = [
  { year: 2020, value: 10, value_qualifier: 'eq' },
  { year: 2021, value: 11, value_qualifier: 'eq' },
  { year: 2021, value: 12, value_qualifier: 'eq' }, // doubled year -> neither row counts
  { year: 2022, value: 13, value_qualifier: 'lt' }, // qualified -> not exact
  { year: 2023, value: null, value_qualifier: 'eq' }, // no value
  { year: 2024, value: 'n/a', value_qualifier: 'eq' }, // not finite
];
assert.deepEqual(
  vm.runInContext('eligiblePoints(sr).map((r) => r.year)', context),
  [2020],
  'eligible points are unique-year, exact, unqualified and finite',
);
// The series identity must not shift with the display locale: scopeLabel translates the
// measurement type and prettifies the unit, so grouping and ordering use the raw key.
context.row = insight;
assert.equal(
  vm.runInContext('scopeKey(row)', context),
  '["site","plant","m3","actual"]',
  'scopeKey is the raw entity/boundary/unit_id/measurement_type tuple',
);

console.log(
  'PASS: overview chart values, source, scope drill-down, percentage formatting,\n' +
    '      HTML axis labels outside the scaled SVG, one-comparison-per-company selection,\n' +
    '      the charting rule, and the locale-independent series key',
);
