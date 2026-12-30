"""Regression checks for the shared application shell, against a running instance.

BASE_URL selects the instance, matching http_smoke.py and browser_smoke.py: inside Compose the
stack answers on http://web:8000, from a laptop or CI runner on http://localhost:8000. Point it
at a built dist/ with BASE_URL=http://127.0.0.1:<port>/app to check the static deployment.

Three defects are covered here, each of which shipped past the whole unit suite because none of
them is visible to a unit test:

  * The sidebar was built by renderNav() about eleven hundred lines before setLocale() ran, so
    it was always painted in DEFAULT_LOCALE. An English-first visitor got a Vietnamese rail
    beside English content until they toggled the language twice. test_initial_locale.
  * The breadcrumb concatenated nav[2] -- which is an i18n KEY -- straight into textContent, so
    every page read "Workspace / nav.companies" in both locales. t() never saw the key, so its
    loud-failure path never fired. test_breadcrumb_is_translated.
  * imageOrInitial() carried an inline onerror attribute. Under the deployment's
    `script-src 'self'` that never executes, so a missing image left a broken icon where the
    design promises a typeset "none held". test_no_inline_handlers / test_image_fallback.
"""

import os
import sys

from playwright.sync_api import sync_playwright

BASE = os.getenv('BASE_URL', 'http://localhost:8000').rstrip('/')
FAILURES = []


def check(name, condition, detail=''):
    print(('  ok   ' if condition else '  FAIL ') + name + (f' -- {detail}' if detail else ''))
    if not condition:
        FAILURES.append(name)


def open_page(browser, locale):
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    page.add_init_script(
        f"try {{ localStorage.setItem('vietgreen:lang', '{locale}'); }} catch (e) {{}}"
    )
    page.goto(BASE + '/', wait_until='networkidle')
    page.wait_for_timeout(600)
    return page


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()

    # --- the sidebar must be in the resolved locale on the FIRST paint, with no toggle -----
    for locale, expected, other in (
        ('en', 'Overview', 'Tổng quan'),
        ('vi', 'Tổng quan', 'Overview'),
    ):
        page = open_page(browser, locale)
        nav = page.evaluate("() => document.querySelector('#nav').innerText")
        check(
            f'test_initial_locale[{locale}]: sidebar renders in the resolved locale',
            expected in nav and other not in nav,
            f'nav starts {nav.strip().splitlines()[0]!r}',
        )

        # --- the breadcrumb shows translated labels, never a raw catalogue key -------------
        page.evaluate("() => (location.hash = '#companies')")
        page.wait_for_timeout(500)
        crumb = page.evaluate("() => document.querySelector('#breadcrumb').innerText")
        check(
            f'test_breadcrumb_is_translated[{locale}]: no raw i18n key',
            'nav.' not in crumb and 'shell.' not in crumb,
            repr(crumb),
        )
        check(
            f'test_breadcrumb_is_translated[{locale}]: section label is localised',
            ('Companies' if locale == 'en' else 'Doanh nghiệp') in crumb,
            repr(crumb),
        )

        # --- a record route falls back to the translated profile label --------------------
        page.evaluate("() => (location.hash = '#company/COM002')")
        page.wait_for_timeout(500)
        crumb = page.evaluate("() => document.querySelector('#breadcrumb').innerText")
        check(
            f'test_breadcrumb_is_translated[{locale}]: record route keeps its id',
            'nav.' not in crumb and 'COM002' in crumb,
            repr(crumb),
        )
        page.close()

    page = open_page(browser, 'en')

    # --- switching locale must still re-render the rail in place --------------------------
    page.click('#lang')
    page.wait_for_timeout(600)
    nav = page.evaluate("() => document.querySelector('#nav').innerText")
    check(
        'test_language_switch_rerenders_nav',
        'Tổng quan' in nav,
        f'rail now starts {nav.strip().splitlines()[0]!r}',
    )
    page.click('#lang')
    page.wait_for_timeout(600)

    # --- no inline event-handler attributes anywhere in the rendered DOM ------------------
    for route in ('home', 'companies', 'products', 'claims', 'company/COM002'):
        page.evaluate(f"() => (location.hash = '#{route}')")
        page.wait_for_timeout(900)
        inline = page.evaluate("""() => {
            const names = ['onclick','onerror','onload','onchange','oninput','onsubmit','onkeydown'];
            const hits = [];
            document.querySelectorAll('*').forEach((el) => {
              names.forEach((n) => { if (el.hasAttribute(n)) hits.push(el.tagName + '[' + n + ']'); });
            });
            return hits;
        }""")
        check(f'test_no_inline_handlers[#{route}]', inline == [], str(inline[:4]))

    # --- the image fallback still fires, now via capture-phase delegation ------------------
    page.evaluate("() => (location.hash = '#products')")
    page.wait_for_timeout(900)
    real = page.evaluate("""() => {
        const imgs = [...document.querySelectorAll('img[data-img-fallback]')];
        return {
          total: imgs.length,
          broken: imgs.filter((i) => i.complete && i.naturalWidth === 0).length,
          hidden: imgs.filter((i) => i.hidden).length,
        };
    }""")
    check(
        'test_image_fallback: every real product image still loads',
        real['total'] > 0 and real['broken'] == 0 and real['hidden'] == 0,
        str(real),
    )

    # A path that resolves to nothing must reveal the stand-in, with no inline handler and no
    # repeat entry. Built the same way imageOrInitial() builds it.
    revealed = page.evaluate("""async () => {
        const host = document.createElement('div');
        host.innerHTML =
          '<div class="logo-frame"><img src="/images/logos/__missing__.png" ' +
          'alt="Example" data-img-fallback><span hidden>No photograph held</span></div>';
        document.querySelector('#content').appendChild(host);
        const img = host.querySelector('img');
        const span = host.querySelector('span');
        await new Promise((r) => setTimeout(r, 1200));
        const first = { imgHidden: img.hidden, spanShown: !span.hidden, flag: img.dataset.imgFailed };
        img.dispatchEvent(new Event('error'));           // a second failure must be inert
        await new Promise((r) => setTimeout(r, 120));
        host.remove();
        return { first, stillHidden: first.imgHidden, flagAfter: img.dataset.imgFailed };
    }""")
    check(
        'test_image_fallback: a missing file reveals the typeset stand-in',
        revealed['first']['imgHidden'] and revealed['first']['spanShown'],
        str(revealed['first']),
    )
    check(
        'test_image_fallback: handling is one-shot, no loop',
        revealed['flagAfter'] == '1',
        str(revealed),
    )

    # --- density is a route property, set by the router -----------------------------------
    for route, expected in (
        ('products', 'relaxed'),
        ('product/COM001-P001', 'relaxed'),
        ('companies', 'standard'),
        ('home', 'standard'),
    ):
        page.evaluate(f"() => (location.hash = '#{route}')")
        page.wait_for_timeout(700)
        got = page.evaluate("() => document.documentElement.dataset.density")
        check(f'test_route_density[#{route}]', got == expected, f'got {got!r}')

    # --- interactive targets meet the 44px project target ---------------------------------
    page.evaluate("() => (location.hash = '#company/COM002')")
    page.wait_for_timeout(1600)
    small = page.evaluate("""() => {
        const sel = '.paging button, .close, #lang, #menu, .toolbar input, .toolbar select, nav a';
        return [...document.querySelectorAll(sel)]
          .map((e) => ({ s: e.tagName + '.' + String(e.className).split(' ')[0],
                         h: Math.round(e.getBoundingClientRect().height) }))
          .filter((e) => e.h > 0 && e.h < 44);
    }""")
    check('test_control_targets_meet_44px', small == [], str(small[:4]))

    browser.close()

print()
if FAILURES:
    print(f'FAIL: {len(FAILURES)} shell check(s) failed: {", ".join(FAILURES)}')
    sys.exit(1)
print('PASS: initial locale, breadcrumb translation, language switch, no inline handlers,')
print('      image fallback via capture-phase delegation, route density, 44px targets')
