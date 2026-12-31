"""Read-only browser checks against an already-started isolated demo stack.

BASE_URL selects the instance, matching backend/tests/e2e/http_smoke.py: inside Compose the
stack answers on http://web:8000, from a CI runner or a laptop on http://localhost:8000.

Unit tests never execute app.js, so this is the only thing that runs the rendering code.
Three bugs have shipped past a green suite and been caught only here: an integer compared
against a string literal so an empty state read "published for only.", a `new Set` over row
objects that never deduped, and /api/series missing from the static adapter.
"""

import os

from playwright.sync_api import sync_playwright

BASE = os.getenv('BASE_URL', 'http://web:8000').rstrip('/')
# The pipeline services sit behind Compose's `pipeline` profile, so pipeline_documents is
# empty on the core stack. Same gate as http_smoke.py, for the same reason.
PIPELINE_EXPECTED = os.getenv('VIETGREEN_PIPELINE') == '1'

# Ask for an endpoint the way the app does. Against the Python backend that is a real
# request; against a built dist/ there is no server to answer, and static-api.js serves it
# from pre-rendered files. Going through this door means one file checks both deployments.
API = '(p) => (window.STATIC_API ? window.STATIC_API(p) : fetch(p).then((r) => r.json()))'

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    # Pin the locale. Vietnamese is the dashboard's default, and every assertion below names
    # an English string -- so without this the suite would be testing which language loaded
    # rather than what the page renders. Set before any document runs, so nothing is painted
    # in one language and re-rendered in the other.
    page.add_init_script("try { localStorage.setItem('vietgreen:lang', 'en'); } catch (e) {}")
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(BASE + '/', wait_until='networkidle')
    page.get_by_role(
        'heading', name='Published environmental disclosure, traced to source'
    ).wait_for()
    data = page.evaluate(API, '/api/catalog')
    assert len(data['dim_company']) == 7 and data['summary']['observations'] == 2751
    if PIPELINE_EXPECTED:
        assert any(
            d['source_id'] == 'SRC001' and d['company_id'] == 'COM005'
            for d in data['pipeline_documents']
        )
    page.goto(BASE + '/#company/COM005', wait_until='networkidle')
    page.get_by_role('heading', name='Vinamilk').wait_for()
    if PIPELINE_EXPECTED:
        page.get_by_role('button', name='Reports & Evidence').click()
        page.get_by_text(
            'Clean Label Project - Vinamilk certified product listing', exact=True
        ).wait_for()
        page.get_by_text('Automatically extracted; not reviewed', exact=True).wait_for()
        page.get_by_role('button', name='Overview & metrics').click()
    page.get_by_role('heading', name='Environmental Data Coverage').wait_for()
    assert page.locator('.coverage-item').count() > 0
    page.locator('#metrictable table').wait_for()
    page.locator('.metricrow').first.click()
    assert page.locator('dialog[open]').count() == 1
    page.locator('.close').click()
    # A competing approximate observation in 2021 must exclude that year entirely;
    # the remaining 2020 and 2024 points are positioned according to elapsed time.
    result = page.evaluate("""() => {
      const chart=document.querySelector('#chart');
      const base={metric_id:'test',unit_code:'kg',value_qualifier:'eq'};
      drawChart([{...base,year:2020,value:1},{...base,year:2021,value:2},
                 {...base,year:2021,value:3,value_qualifier:'approx'},
                 {...base,year:2024,value:4}],chart);
      return {points:chart.querySelectorAll('circle').length, note:document.querySelector('#chartnote').textContent};
    }""")
    assert result['points'] == 2 and '2 observations omitted' in result['note'], result
    spacing = page.evaluate("""() => {
      const base={metric_id:'test',unit_code:'kg',value_qualifier:'eq'};
      drawChart([{...base,year:2020,value:1},{...base,year:2021,value:2},
                 {...base,year:2024,value:4}],document.querySelector('#chart'));
      return Array.from(document.querySelectorAll('#chart circle'), p => Number(p.getAttribute('cx')));
    }""")
    assert abs((spacing[1] - spacing[0]) / (spacing[2] - spacing[1]) - 1 / 3) < 0.001, spacing
    page.goto(BASE + '/#product/COM005-P002', wait_until='networkidle')
    page.get_by_text(
        'Product-level environmental indicators are not available', exact=False
    ).wait_for()
    # PCLM0012's status names a sustainability report, which is this product's SECONDARY
    # source. Showing it proves the card follows the claim-specific link in
    # bridge_claim_source rather than falling back to the product's PRIMARY source.
    page.goto(BASE + '/#product/COM005-P008', wait_until='networkidle')
    page.get_by_text(
        'Backed by Vinamilk Sustainable Development Report 2023', exact=False
    ).wait_for()
    page.goto(BASE + '/#claims', wait_until='networkidle')
    page.get_by_text('Each claim is linked to the source that backs it', exact=False).wait_for()
    # Every claim resolves to exactly one source, and every one of those is the subject
    # company's own publication -- the dataset holds no independently verified green claim.
    assert len(data['bridge_claim_source']) == len(data['fact_product_sustainability_claim'])
    assert {r['support_level'] for r in data['bridge_claim_source']} == {'SELF_DECLARED'}
    # The same fact, asked as a question through the UI rather than read off the API.
    page.select_option('#supportfilter', 'THIRD_PARTY')
    assert page.locator('#count').inner_text() == '0 of 20 claims'
    page.select_option('#supportfilter', 'SELF_DECLARED')
    assert page.locator('#count').inner_text() == '20 claims'
    # Link health is a point-in-time snapshot, so assert the wiring rather than a verdict:
    # every source carries a checked date, and a claim whose citation moved says so.
    assert len(data['fact_source_check']) == len(data['dim_source'])
    page.goto(BASE + '/#product/COM005-P008', wait_until='networkidle')
    page.get_by_text('Cited page no longer at this address', exact=False).first.wait_for()
    # The ecolabel register is third-party reference data that joins to nothing here, so
    # assert it is actually rendered rather than silently absent.
    page.goto(BASE + '/#reports', wait_until='networkidle')
    page.get_by_role('heading', name='Vietnam Ecolabel register').wait_for()
    page.get_by_text('VN-ECO-2024-001', exact=False).first.wait_for()
    assert len(data['dim_ecolabel_certificate']) == 13
    # The provincial index is reference data about provinces, served by its own endpoint so
    # 882 scores stay out of the first-paint catalog. Assert both halves of that: the
    # dimensions ride along in the catalog, the fact does not, and the panel still renders.
    assert len(data['dim_province']) == 63
    assert 'fact_province_green_index' not in data
    index = page.evaluate(API, '/api/province-index')
    assert len(index) == 882, len(index)
    page.goto(BASE + '/#provinces', wait_until='networkidle')
    page.get_by_text('VCCI rebuilt the indicator set between editions', exact=False).wait_for()
    page.get_by_text('It is not a score for any company', exact=False).wait_for()
    page.locator('.bar-row').first.wait_for()
    assert page.locator('#count').inner_text() == '63 provinces'
    # 2023 publishes its four components but no overall index, so that pairing is empty by
    # design and must explain itself rather than render an empty list.
    page.select_option('#edition', '2023')
    page.get_by_text('does not publish this score', exact=False).wait_for()
    page.select_option('#component', label='Environmental Leadership')
    page.locator('.bar-row').first.wait_for()
    assert page.locator('#count').inner_text() == '63 provinces'
    # The coverage matrix is the overview's answer to "where does the evidence run out", so
    # assert both halves: a cell for every company-and-category pair that has observations,
    # and a visibly empty cell (cell-0) for every pair that has none. A matrix with no empty
    # cells would mean the panel is silently filling gaps in.
    page.goto(BASE + '/#home', wait_until='networkidle')
    page.locator('table.matrix').wait_for()
    assert page.locator('table.matrix tbody tr').count() == len(data['dim_company'])
    categories = {c['category'] for c in data['company_categories']}
    filled = sum(page.locator(f'.matrix .cell.cell-{shade}').count() for shade in range(1, 5))
    assert filled == len(data['company_categories']), filled
    assert page.locator('.matrix .cell.cell-0').count() == (
        len(data['dim_company']) * len(categories) - len(data['company_categories'])
    )
    # /api/series backs both charts. It is computed in static-api.js on the built site, and
    # was missing there for a release: the panel rendered "No pre-rendered data".
    series = page.evaluate(API, '/api/series?company_id=COM002&metric_id=total_energy')
    assert len(series) > 1 and series == sorted(
        series, key=lambda r: (r['year'], r['observation_id'])
    )
    page.goto(BASE + '/#provinces', wait_until='networkidle')
    # Scores cluster between 20 and 29, so the bars do not start at zero. That is only
    # honest if the axis origin is printed, and only useful if the spread is visible.
    page.locator('.scale-note').wait_for()
    assert 'not zero' in page.locator('.scale-note').inner_text()
    widths = page.evaluate(
        "Array.from(document.querySelectorAll('.bar-track i'), (b) => parseFloat(b.style.width))"
    )
    assert widths[0] > 95 and widths[-1] < 20, (widths[0], widths[-1])
    assert page.locator('.bar-row .rank').first.inner_text() == '1'

    # BE-1. A company card's span is its REPORTED-ACTUALS span. SABECO's records reach 2040
    # because it published targets, and the card used to print that under "Reporting" -- which
    # asserted a figure nobody reported. Record coverage is still shown, but as a separate
    # clause, and only where it actually extends past the reported actuals.
    page.goto(BASE + '/#companies', wait_until='networkidle')
    page.locator('.company-card').first.wait_for()
    cards = page.evaluate("""() => [...document.querySelectorAll('.company-card')].map((c) => ({
        name: c.querySelector('h3').innerText.trim(),
        span: c.querySelector('.bottomline span').innerText.trim()}))""")
    assert len(cards) == 7, cards
    sabeco = next(c for c in cards if c['name'] == 'SABECO')
    assert '2020' in sabeco['span'] and '2025' in sabeco['span'], sabeco
    assert '2019' not in sabeco['span'], f'reported actuals must not start at 2019: {sabeco}'
    # A span is not continuous coverage: SABECO reports no actual for 2021 and must say so.
    assert '2021' in sabeco['span'], f'the gap year must be named: {sabeco}'
    assert 'measured' not in sabeco['span'].lower(), f'"actual" is not "measured": {sabeco}'
    assert '2040' in sabeco['span'], f'the record end is still disclosed: {sabeco}'
    others = [c for c in cards if c['name'] != 'SABECO']
    assert all('2040' not in c['span'] for c in others), others
    assert all(c['span'] for c in cards), 'every card states a span'
    catalog = page.evaluate(
        '(p) => (window.STATIC_API ? window.STATIC_API(p) : fetch(p).then((r) => r.json()))',
        '/api/catalog',
    )
    stats = {r['company_id']: r for r in catalog['company_stats']}
    for row in stats.values():
        if row['first_actual_year'] is None:
            continue
        assert (
            row['first_year']
            <= row['first_actual_year']
            <= row['last_actual_year']
            <= row['last_year']
        ), row
    years = {
        (r['company_id'], r['measurement_type']): r
        for r in catalog['company_measurement_type_years']
    }
    assert years[('COM004', 'target')]['years'] == [2030, 2040], years[('COM004', 'target')]
    assert years[('COM005', 'target')]['years'] == [2019, 2024], years[('COM005', 'target')]

    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto(BASE + '/#companies', wait_until='networkidle')
    page.locator('#menu').click()
    assert 'open' in page.locator('#sidebar').get_attribute('class')
    assert not errors, errors
    browser.close()
print(
    'PASS: desktop/mobile navigation, API evidence, company/product pages, claim-to-source'
    ' evidence, chart exclusions, evidence dialog, coverage matrix gaps, ordered series,'
    ' provincial index and its non-zero bar axis, and reported-actuals labelling'
)
