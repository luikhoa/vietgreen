import json
import os
import csv
import io
import traceback
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from db import initialize, query, ORDER
from insights import trend_insights

STATIC = Path(__file__).resolve().parent.parent / 'frontend'


def pipeline_documents():
    """Return published evidence only; the optional pipeline may not be installed."""
    if os.getenv('DATABASE_URL'):
        exists = query("SELECT to_regclass('public.pipeline_document_evidence') AS name")[0]['name']
    else:
        exists = query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='pipeline_document_evidence'"
        )
    if not exists:
        return []
    return query("""SELECT d.source_id, d.version_id, d.company_id, d.source_url, d.title,
        d.source_type, d.content_sha256, CAST(d.fetched_at AS TEXT) AS fetched_at,
        CAST(d.published_at AS TEXT) AS published_at, d.page_count, d.extraction_status,
        d.review_status, SUBSTR(p.extracted_text, 1, 600) AS first_page_excerpt
        FROM pipeline_document_evidence d
        LEFT JOIN pipeline.source_pages p ON p.version_id=d.version_id AND p.page_number=1
        ORDER BY d.fetched_at DESC, d.source_id""")


# Facts large enough to pay for their own request. The catalog is the first-paint payload, so
# a table that only one panel reads does not belong in it: fact_environment_metric has
# /api/metrics, fact_province_green_index has /api/province-index.
BULK_FACTS = ('fact_environment_metric', 'fact_province_green_index')

# BE-1. Year coverage has two meanings and the interface must not conflate them.
#
# ``first_year``/``last_year`` span EVERY record, whatever its measurement type, and they keep
# that meaning: five consumers and `test_static_build.js` depend on it. The two ``_actual_``
# bounds are additive and cover ``measurement_type='actual'`` only.
#
# Why that matters in this dataset: SABECO's records run 2019-2040 while its actual
# measurements run 2020-2025. BOTH ends move -- and the 2019 end moves because of a
# ``reported_reduction`` row, not a target. ``measurement_type`` has ten values, so "actuals
# versus targets" is a false binary; 81 rows are non-actual and 72 are neither actual nor
# target. Nothing here infers a type from a year, and a target stays a target when it falls
# inside the actual span (COM005 has targets at 2019 and 2024, inside its 2017-2025 actuals).
#
# These three constants are the single definition of that aggregation. ``public_site.py``
# builds the public site from the same figures and imports them from here, exactly as it
# already imports PROVINCE_INDEX_SQL -- the two surfaces cannot be allowed to drift.
SUMMARY_SQL = """SELECT COUNT(*) AS observations, MIN(year) AS first_year, MAX(year) AS last_year,
        MIN(CASE WHEN measurement_type = 'actual' THEN year END) AS first_actual_year,
        MAX(CASE WHEN measurement_type = 'actual' THEN year END) AS last_actual_year
    FROM fact_environment_metric"""

COMPANY_STATS_SQL = """SELECT company_id, COUNT(*) AS observations,
        COUNT(DISTINCT metric_id) AS metrics, MIN(year) AS first_year, MAX(year) AS last_year,
        MIN(CASE WHEN measurement_type = 'actual' THEN year END) AS first_actual_year,
        MAX(CASE WHEN measurement_type = 'actual' THEN year END) AS last_actual_year
    FROM fact_environment_metric GROUP BY company_id"""

# One row per (company, measurement type, year). 74 rows on the current data, so the whole
# breakdown costs one query -- never one per company.
MEASUREMENT_TYPE_YEARS_SQL = """SELECT company_id, measurement_type, year,
        COUNT(*) AS observations
    FROM fact_environment_metric GROUP BY company_id, measurement_type, year"""


def company_measurement_type_years(rows):
    """Fold the per-(company, type, year) counts into one row per (company, type).

    ``years`` is the sorted set of recorded years, kept discrete on purpose: a min/max pair
    cannot be unfolded again, and targets at 2030 and 2040 are two years, not an eleven-year
    span. A year appears once however many observations it holds.

    ``observations`` counts every record for the pair, a record with no year included, so it
    keeps the meaning it has everywhere else in the catalog. Such a record cannot appear in
    ``years``, so ``observations_without_year`` states how many were set aside rather than
    leaving the difference to be inferred. ``first_year``/``last_year`` are None when a pair
    has no dated record at all -- never 0, and never borrowed from another measurement type.

    Ordering is settled here rather than in SQL because SQLite and Postgres disagree about
    where NULL sorts, and the built catalog must be byte-identical either way.
    """
    folded = {}
    for row in rows:
        key = (row['company_id'], row['measurement_type'])
        entry = folded.setdefault(
            key,
            {
                'company_id': row['company_id'],
                'measurement_type': row['measurement_type'],
                'first_year': None,
                'last_year': None,
                'observations': 0,
                'observations_without_year': 0,
                'years': set(),
            },
        )
        entry['observations'] += row['observations']
        if row['year'] is None:
            entry['observations_without_year'] += row['observations']
        else:
            entry['years'].add(row['year'])
    out = []
    for key in sorted(folded, key=lambda k: (str(k[0]), str(k[1]))):
        entry = folded[key]
        years = sorted(entry['years'])
        entry['years'] = years
        entry['first_year'] = years[0] if years else None
        entry['last_year'] = years[-1] if years else None
        out.append(entry)
    return out


PROVINCE_INDEX_SQL = """SELECT f.edition_year, f.score, f.indicator_count, f.source_file,
        p.province_id, p.province_name, p.province_name_en, p.region_vi, p.region_en,
        c.pgi_component_id, c.component_number, c.component_name_vi, c.component_name_en
    FROM fact_province_green_index f
    JOIN dim_province p ON p.province_id=f.province_id
    JOIN dim_pgi_component c ON c.pgi_component_id=f.pgi_component_id
    ORDER BY f.edition_year DESC, c.component_number, f.score DESC, p.province_id"""


def catalog():
    result = {name: query('SELECT * FROM ' + name) for name in ORDER if name not in BULK_FACTS}
    result['summary'] = query(SUMMARY_SQL)[0]
    result['years'] = query(
        'SELECT year, COUNT(*) AS count FROM fact_environment_metric GROUP BY year ORDER BY year'
    )
    result['company_stats'] = query(COMPANY_STATS_SQL)
    result['company_measurement_type_years'] = company_measurement_type_years(
        query(MEASUREMENT_TYPE_YEARS_SQL)
    )
    result['company_categories'] = (
        query("""SELECT f.company_id, COALESCE(m.category, 'Not classified') AS category,
        COUNT(*) AS observations, SUM(CASE WHEN f.value IS NULL THEN 1 ELSE 0 END) AS missing_values
        FROM fact_environment_metric f LEFT JOIN dim_metric m ON m.metric_id=f.metric_id
        GROUP BY f.company_id, COALESCE(m.category, 'Not classified') ORDER BY f.company_id, observations DESC""")
    )
    result['quality'] = query(
        "SELECT review_status, COUNT(*) AS count FROM fact_environment_metric GROUP BY review_status"
    )
    result['measurement_types'] = query(
        "SELECT measurement_type, COUNT(*) AS count FROM fact_environment_metric GROUP BY measurement_type ORDER BY count DESC"
    )
    result['imports'] = query('SELECT * FROM import_history ORDER BY loaded_at DESC LIMIT 1')
    result['pipeline_documents'] = pipeline_documents()
    return result


def metrics(params):
    where = []
    args = []
    for field in [
        'company_id',
        'metric_id',
        'unit_id',
        'year',
        'entity',
        'boundary',
        'measurement_type',
    ]:
        if params.get(field):
            where.append('f.' + field + ' = ?')
            args.append(params[field][0])
    if params.get('q'):
        where.append('(LOWER(m.metric_name_vi) LIKE ? OR LOWER(f.source_metric_name_vi) LIKE ?)')
        args += ['%' + params['q'][0].lower() + '%'] * 2
    clause = ' WHERE ' + ' AND '.join(where) if where else ''
    page = max(1, int(params.get('page', ['1'])[0]))
    limit = min(500, max(1, int(params.get('limit', ['25'])[0])))
    joins = ' FROM fact_environment_metric f LEFT JOIN dim_metric m ON m.metric_id=f.metric_id LEFT JOIN dim_unit u ON u.unit_id=f.unit_id LEFT JOIN dim_company c ON c.company_id=f.company_id LEFT JOIN dim_report r ON r.report_id=f.report_id'
    count = query('SELECT COUNT(*) AS n' + joins + clause, args)[0]['n']
    rows = query(
        'SELECT f.*, m.metric_name_vi, m.category, u.unit_code, c.company_name, r.source_file, r.report_type, r.report_year'
        + joins
        + clause
        + ' ORDER BY f.year DESC, f.observation_id LIMIT ? OFFSET ?',
        args + [limit, (page - 1) * limit],
    )
    return dict(rows=rows, total=count, page=page, limit=limit)


def series(params):
    if not params.get('company_id') or not params.get('metric_id'):
        return []
    return query(
        'SELECT f.*, u.unit_code, r.report_type, r.source_file FROM fact_environment_metric f LEFT JOIN dim_unit u ON u.unit_id=f.unit_id LEFT JOIN dim_report r ON r.report_id=f.report_id WHERE f.company_id=? AND f.metric_id=? ORDER BY f.year,f.observation_id',
        (params['company_id'][0], params['metric_id'][0]),
    )


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC), **kwargs)

    def send_json(self, data, status=200):
        b = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        url = urlparse(self.path)
        params = parse_qs(url.query)
        try:
            if url.path == '/api/health':
                self.send_json(
                    {
                        'status': 'ok',
                        'database': 'postgresql' if os.getenv('DATABASE_URL') else 'sqlite-preview',
                        'companies': query('SELECT COUNT(*) AS n FROM dim_company')[0]['n'],
                    }
                )
            elif url.path == '/api/catalog':
                self.send_json(catalog())
            elif url.path == '/api/metrics':
                self.send_json(metrics(params))
            elif url.path == '/api/insights':
                rows = query(
                    'SELECT f.*, m.metric_name_vi, u.unit_code, r.source_file FROM fact_environment_metric f LEFT JOIN dim_metric m ON m.metric_id=f.metric_id LEFT JOIN dim_unit u ON u.unit_id=f.unit_id LEFT JOIN dim_report r ON r.report_id=f.report_id'
                )
                result = trend_insights(rows)
                if params.get('company_id'):
                    result = [x for x in result if x['company_id'] == params['company_id'][0]]
                self.send_json(result)
            elif url.path == '/api/company-metrics':
                self.send_json(
                    query(
                        'SELECT DISTINCT f.metric_id, m.metric_name_vi FROM fact_environment_metric f JOIN dim_metric m ON m.metric_id=f.metric_id WHERE f.company_id=? ORDER BY m.metric_name_vi',
                        (params.get('company_id', [''])[0],),
                    )
                )
            elif url.path == '/api/province-index':
                self.send_json(query(PROVINCE_INDEX_SQL))
            elif url.path == '/api/series':
                self.send_json(series(params))
            elif url.path == '/api/export':
                table = params.get('table', ['dim_company'])[0]
                if table not in ORDER:
                    self.send_json({'error': 'Unknown table'}, 400)
                    return
                rows = query('SELECT * FROM ' + table)
                buff = io.StringIO()
                buff.write('\ufeff')
                if rows:
                    w = csv.DictWriter(buff, fieldnames=rows[0])
                    w.writeheader()
                    for r in rows:
                        # Excel formula injection mitigation; original database remains unchanged.
                        w.writerow(
                            {
                                k: "'" + v
                                if isinstance(v, str) and v.startswith(('=', '+', '-', '@'))
                                else v
                                for k, v in r.items()
                            }
                        )
                b = buff.getvalue().encode()
                self.send_response(200)
                self.send_header('Content-Type', 'text/csv; charset=utf-8')
                self.send_header('Content-Disposition', f'attachment; filename="{table}.csv"')
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)
            elif url.path.startswith('/api/'):
                self.send_json({'error': 'Not found'}, 404)
            else:
                super().do_GET()
        except ValueError:
            self.send_json({'error': 'Invalid filter or page'}, 400)
        except Exception:
            traceback.print_exc()
            self.send_json({'error': 'Database request failed; inspect application logs'}, 500)


if __name__ == '__main__':
    initialize()
    port = int(os.getenv('PORT', '8000'))
    print(f'VietGreen ready on port {port}', flush=True)
    ThreadingHTTPServer(('0.0.0.0', port), Handler).serve_forever()
