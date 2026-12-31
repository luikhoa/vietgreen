"""Regression checks for the two home surfaces, against a running instance.

BASE_URL points at the DASHBOARD, exactly as in shell_smoke.py: http://localhost:8000 for the
Python backend, or http://127.0.0.1:<port>/app for a built dist/. PUBLIC_URL points at a built
dist/ ROOT and enables the public-front-page checks, which are skipped without it -- the Python
backend serves the dashboard, never the pre-rendered site.

What this exists to hold:

  * **No featured company (AC-14).** The overview opened with a dark hero whose <h2> was one
    company's name, picked by a regex over four metric ids, and its findings list was the
    first four rows of an ordered 1,402-row table -- which in practice meant four cards from
    whichever company reports most. Both are selection on a platform whose stated method
    refuses it. test_no_company_in_headings / test_one_comparison_per_company.
  * **No figure is written into the prose (AC-21).** Every count the coverage summary prints
    is checked against /api/catalog here, so a hardcoded number fails rather than quietly
    going stale on the next ingest. test_coverage_summary_matches_catalog.
  * **Chart text is not inside a scaled viewBox (AC-5).** 11px declared inside
    `viewBox="0 0 750 230"` renders at 4.53px on a 375 viewport. test_no_svg_label_text.
  * **Every figure carries its furniture (AC-10)** -- caption, unit, axis base, and for the
    series chart the omission count, none of it collapsed. test_figure_furniture.
  * **The public front page says what the site is, and shows every company.** It shipped
    with six ledger rows and seven companies, so HABECO was absent from the front page with
    nothing to say it had been dropped. test_public_* below.
"""

import os
import sys

from playwright.sync_api import sync_playwright

BASE = os.getenv('BASE_URL', 'http://localhost:8000').rstrip('/')
PUBLIC = os.getenv('PUBLIC_URL', '').rstrip('/')
FAILURES = []


def check(name, condition, detail=''):
    print(('  ok   ' if condition else '  FAIL ') + name + (f' -- {detail}' if detail else ''))
    if not condition:
        FAILURES.append(name)


def open_app(browser, locale):
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    page.add_init_script(
        f"try {{ localStorage.setItem('vietgreen:lang', '{locale}'); }} catch (e) {{}}"
    )
    page.goto(BASE + '/', wait_until='networkidle')
    page.wait_for_timeout(2500)
    return page


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = open_app(browser, 'en')

    catalog = page.evaluate(
        '(p) => (window.STATIC_API ? window.STATIC_API(p) : fetch(p).then((r) => r.json()))',
        '/api/catalog',
    )
    names = [c['company_name'] for c in catalog['dim_company']]

    # --- no company occupies a heading on the overview ------------------------------------
    headings = page.evaluate(
        "() => [...document.querySelectorAll('h1, h2')].map((h) => h.innerText.trim())"
    )
    hit = [h for h in headings if any(n in h for n in names)]
    check('test_no_company_in_headings', hit == [], str(hit))

    # --- every coverage-summary figure is the catalog's own count -------------------------
    figures = page.evaluate("""() => {
        const out = {};
        document.querySelectorAll('.coverage-figures > div').forEach((d) => {
          out[d.querySelector('dt').innerText.trim()] = d.querySelector('dd').innerText.trim();
        });
        return out;
    }""")
    expected = {
        'Companies': len(catalog['dim_company']),
        'Environmental observations': catalog['summary']['observations'],
        'Distinct metrics': len(catalog['dim_metric']),
        'Products': len(catalog['dim_product']),
        'Green claims': len(catalog['fact_product_sustainability_claim']),
        'Source documents': len(catalog['dim_source']),
    }
    for label, value in expected.items():
        check(
            f'test_coverage_summary_matches_catalog[{label}]',
            figures.get(label) == f'{value:,}',
            f'rendered {figures.get(label)!r}, catalog says {value:,}',
        )

    # The dateline must name the catalog's own bounds and its own actual count, not a range
    # typed into the sentence.
    dateline = page.evaluate("() => document.querySelector('.coverage-dateline').innerText")
    actual = next(
        t['count'] for t in catalog['measurement_types'] if t['measurement_type'] == 'actual'
    )
    check(
        'test_dateline_is_queried',
        str(catalog['summary']['first_year']) in dateline
        and str(catalog['summary']['last_year']) in dateline
        and f'{actual:,}' in dateline,
        repr(dateline),
    )
    # BE-1. The dateline must name the reported-actuals span as well as record coverage:
    # 'records dated 2017-2040' alone implies somebody reported a figure for 2040.
    check(
        'test_dateline_separates_actuals_from_record_coverage',
        str(catalog['summary']['first_actual_year']) in dateline
        and str(catalog['summary']['last_actual_year']) in dateline,
        repr(dateline),
    )

    # --- one comparison per company, every company present --------------------------------
    companies = page.evaluate(
        "() => [...document.querySelectorAll('.spotlight-company')].map((e) => e.innerText.trim())"
    )
    check(
        'test_one_comparison_per_company',
        len(companies) == len(set(companies)) and len(companies) > 1,
        str(companies),
    )

    # --- chart labels are HTML, not text inside a scaled viewBox --------------------------
    svg_text = page.evaluate(
        "() => document.querySelectorAll('.pair-chart text, .explorer-chart text').length"
    )
    check('test_no_svg_label_text', svg_text == 0, f'{svg_text} <text> nodes inside a scaled SVG')

    tiny = page.evaluate("""() => [...document.querySelectorAll('.plot-xs span, .plot-ys span')]
        .filter((e) => parseFloat(getComputedStyle(e).fontSize) < 11.95).length""")
    labels = page.evaluate("() => document.querySelectorAll('.plot-xs span, .plot-ys span').length")
    check(
        'test_axis_labels_meet_12px',
        labels > 0 and tiny == 0,
        f'{labels} labels, {tiny} under 12px',
    )

    # --- every figure carries caption, unit and axis base; the series chart its omissions --
    caps = page.evaluate(
        "() => [...document.querySelectorAll('figure figcaption')].map((e) => e.innerText)"
    )
    check(
        'test_figure_furniture: every figure is captioned', len(caps) > 0, f'{len(caps)} captions'
    )
    check(
        'test_figure_furniture: captions are numbered',
        all(c.strip().startswith('Figure ') for c in caps),
        str([c[:24] for c in caps if not c.strip().startswith('Figure ')][:3]),
    )
    check(
        'test_figure_furniture: every caption states its unit',
        all('Unit retained' in c for c in caps),
        str([c[:60] for c in caps if 'Unit retained' not in c][:2]),
    )
    # The axis base used to be repeated verbatim on all seven pair captions, where it is
    # true by construction and carried no information after the first reading. It is stated
    # once for the section now, and the series chart -- whose axis CAN be truncated -- still
    # states its own. Both halves are asserted, so the invariant cannot simply go missing.
    section_axis = page.evaluate(
        "() => [...document.querySelectorAll('.band-change .note')].map((e) => e.innerText).join(' ')"
    )
    check(
        'test_figure_furniture: the axis base is stated once for the comparison section',
        'axis' in section_axis.lower(),
        repr(section_axis[-80:]),
    )
    check(
        'test_figure_furniture: the series chart states its own axis base',
        any('axis starts' in c for c in caps),
        str([c[:60] for c in caps][:1]),
    )
    series_cap = [c for c in caps if 'omitted' in c]
    check(
        'test_figure_furniture: the series chart states its omission count',
        len(series_cap) == 1 and 'exact points' in series_cap[0],
        str(series_cap[:1]),
    )

    # --- module doors reach the implemented routes ----------------------------------------
    doors = page.evaluate(
        "() => [...document.querySelectorAll('.module-card')].map((a) => a.getAttribute('href'))"
    )
    check(
        'test_module_doors',
        doors == ['#companies', '#products', '#claims', '#reports', '#provinces', '#quality'],
        str(doors),
    )
    page.click('.module-card')
    page.wait_for_timeout(700)
    check(
        'test_module_door_navigates',
        page.evaluate('() => location.hash') == '#companies',
        page.evaluate('() => location.hash'),
    )
    page.close()

    # --- the overview is fully translated, both ways --------------------------------------
    for locale, expected_h1 in (
        ('vi', 'Dữ liệu môi trường đã công bố'),
        ('en', 'Published environmental disclosure'),
    ):
        page = open_app(browser, locale)
        h1 = page.evaluate("() => document.querySelector('h1').innerText")
        check(f'test_overview_locale[{locale}]', expected_h1 in h1, repr(h1))
        keys = page.evaluate(
            "() => (document.body.innerText.match(/\\b(home|nav|col|label|chart|empty)\\.[a-zA-Z]+/g) || [])"
        )
        check(f'test_no_raw_keys[{locale}]', keys == [], str(keys[:4]))
        page.close()

    # --- the public front page ------------------------------------------------------------
    if PUBLIC:
        page = browser.new_page(viewport={'width': 1280, 'height': 900})
        page.goto(PUBLIC + '/', wait_until='networkidle')
        text = page.evaluate('() => document.body.innerText')
        # OD-B / Hero A. The hero has to answer four questions before anything else on the
        # page: what this is, what is in it, what can be explored, and how a figure is
        # traced -- plus the refusals, which are what keep the first four honest.
        hero = page.evaluate("() => document.querySelector('.hero').innerText")
        check(
            'test_public_hero_states_identity',
            'environmental data observatory' in hero.lower(),
            repr(hero.splitlines()[0]),
        )
        check(
            'test_public_hero_states_traceability',
            'traced to the page' in hero.lower() or 'back to the sentence' in hero.lower(),
            'the hero explains how a figure is traced',
        )
        check(
            'test_public_hero_states_refusals',
            'No score' in hero and 'No ranking' in hero,
            'the hero states what the instrument refuses to produce',
        )
        # Coverage is in the hero, queried, not two screens down.
        hero_counts = page.evaluate(
            "() => [...document.querySelectorAll('.hero-coverage dd')].map((e) => e.innerText.trim())"
        )
        check(
            'test_public_hero_states_coverage',
            f'{len(names):,}' in hero_counts and len(hero_counts) == 6,
            str(hero_counts),
        )
        # The finding keeps every part of its argument, in its own section.
        finding = page.evaluate("() => document.querySelector('.finding-block').innerText")
        check(
            'test_public_finding_section',
            'self-declared' in finding and 'THIRD_PARTY' in finding and 'misconduct' in finding,
            'finding, schema evidence and the misconduct distinction all present',
        )
        # BE-1. The public company pages used to print the all-record span under the word
        # "Reporting", so SABECO read 2019-2040 while its reported actuals stop in 2025. The
        # span shown is now the reported-actuals one; what it excludes is named by measurement
        # type and by individual year, never collapsed into "targets"; and because a span is
        # not continuous coverage, the years inside it that hold no actual are named too.
        page.goto(PUBLIC + '/explore/companies', wait_until='networkidle')
        cards = page.evaluate("""() => [...document.querySelectorAll('.card')].map((c) => ({
            title: (c.querySelector('h3') || {}).innerText || '',
            body: (c.querySelector('p') || {}).innerText || ''}))""")
        sabeco = [c for c in cards if 'SABECO' in c['title']]
        check(
            'test_public_company_card_shows_measured_years',
            bool(sabeco) and '2020' in sabeco[0]['body'] and '2040' not in sabeco[0]['body'],
            str(sabeco[:1]),
        )
        page.goto(PUBLIC + '/explore/companies/COM004', wait_until='networkidle')
        detail = page.evaluate('() => document.body.innerText')
        check(
            'test_public_company_page_states_the_reported_actuals_span',
            'Reported actuals' in detail and '2020' in detail and 'Measured years' not in detail,
            'the stat is labelled reported actuals, not measured and not reporting',
        )
        check(
            'test_public_company_page_does_not_imply_continuous_coverage',
            'no actual was reported for 2021' in detail
            and 'not a guarantee of continuous coverage' in detail,
            'COM004 has no actual for 2021 and the page says so',
        )
        check(
            'test_public_company_page_names_the_other_measurement_types',
            'reported reduction' in detail
            and 'target 2030, 2040' in detail
            and 'before the reported actuals' in detail,
            'the excluded records are named by type and by year',
        )
        page.goto(PUBLIC + '/', wait_until='networkidle')
        text = page.evaluate('() => document.body.innerText')
        check(
            'test_public_states_its_limits',
            'What this cannot tell you' in text,
            'limits section present',
        )
        check('test_public_route_index', 'Where to look' in text, 'route index present')
        ledger = page.evaluate(
            "() => [...document.querySelectorAll('.finding-company')].map((e) => e.innerText.trim())"
        )
        check(
            'test_public_ledger_covers_every_company',
            sorted(ledger) == sorted(names) if len(ledger) else False,
            f'ledger {sorted(ledger)} vs companies {sorted(names)}',
        )
        # A decrease is not an improvement: direction must not be encoded as good or bad.
        tones = page.evaluate("""() => [...new Set([...document.querySelectorAll('.delta')]
            .map((e) => getComputedStyle(e).color))]""")
        check('test_public_delta_is_not_colour_coded', len(tones) == 1, str(tones))
        page.close()
    else:
        print('  skip  public front page -- set PUBLIC_URL to a built dist/ root')

    browser.close()

print()
if FAILURES:
    print(f'FAIL: {len(FAILURES)} home check(s) failed: {", ".join(FAILURES)}')
    sys.exit(1)
print('PASS: no featured company, queried coverage figures, HTML axis labels at 12px,')
print('      figure furniture, module doors, both locales, and the public front page')
