"""Read-only browser checks against an already-started isolated demo stack."""

from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto('http://web:8000/', wait_until='networkidle')
    page.get_by_role('heading', name='Understand the Data. See the Evidence.').wait_for()
    data = page.evaluate("fetch('/api/catalog').then(r=>r.json())")
    assert len(data['dim_company']) == 7 and data['summary']['observations'] == 2467
    assert any(
        d['source_id'] == 'SRC001' and d['company_id'] == 'COM005'
        for d in data['pipeline_documents']
    )
    page.goto('http://web:8000/#company/COM005', wait_until='networkidle')
    page.get_by_role('heading', name='Vinamilk').wait_for()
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
    page.goto('http://web:8000/#product/COM005-P002', wait_until='networkidle')
    page.get_by_text(
        'Product-level environmental indicators are not available', exact=False
    ).wait_for()
    # PCLM0012's status names a sustainability report, which is this product's SECONDARY
    # source. Showing it proves the card follows the claim-specific link in
    # bridge_claim_source rather than falling back to the product's PRIMARY source.
    page.goto('http://web:8000/#product/COM005-P008', wait_until='networkidle')
    page.get_by_text(
        'Backed by Vinamilk Sustainable Development Report 2023', exact=False
    ).wait_for()
    page.goto('http://web:8000/#claims', wait_until='networkidle')
    page.get_by_text('Each claim is linked to the source that backs it', exact=False).wait_for()
    # Every claim resolves to exactly one source, and every one of those is the subject
    # company's own publication -- the dataset holds no independently verified green claim.
    assert len(data['bridge_claim_source']) == len(data['fact_product_sustainability_claim'])
    assert {r['support_level'] for r in data['bridge_claim_source']} == {'SELF_DECLARED'}
    # The same fact, asked as a question through the UI rather than read off the API.
    page.select_option('#supportfilter', 'THIRD_PARTY')
    assert page.locator('#count').inner_text() == '0 claims'
    page.select_option('#supportfilter', 'SELF_DECLARED')
    assert page.locator('#count').inner_text() == '20 claims'
    # Link health is a point-in-time snapshot, so assert the wiring rather than a verdict:
    # every source carries a checked date, and a claim whose citation moved says so.
    assert len(data['fact_source_check']) == len(data['dim_source'])
    page.goto('http://web:8000/#product/COM005-P008', wait_until='networkidle')
    page.get_by_text('Cited page no longer at this address', exact=False).first.wait_for()
    # The ecolabel register is third-party reference data that joins to nothing here, so
    # assert it is actually rendered rather than silently absent.
    page.goto('http://web:8000/#reports', wait_until='networkidle')
    page.get_by_role('heading', name='Vietnam Ecolabel Register').wait_for()
    page.get_by_text('VN-ECO-2024-001', exact=False).first.wait_for()
    assert len(data['dim_ecolabel_certificate']) == 13
    # The provincial index is reference data about provinces, served by its own endpoint so
    # 882 scores stay out of the first-paint catalog. Assert both halves of that: the
    # dimensions ride along in the catalog, the fact does not, and the panel still renders.
    assert len(data['dim_province']) == 63
    assert 'fact_province_green_index' not in data
    index = page.evaluate("fetch('/api/province-index').then(r=>r.json())")
    assert len(index) == 882, len(index)
    page.goto('http://web:8000/#provinces', wait_until='networkidle')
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
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto('http://web:8000/#companies', wait_until='networkidle')
    page.locator('#menu').click()
    assert 'open' in page.locator('#sidebar').get_attribute('class')
    assert not errors, errors
    browser.close()
print(
    'PASS: desktop/mobile navigation, API evidence, company/product pages, claim-to-source'
    ' evidence, chart exclusions, evidence dialog, provincial index'
)
