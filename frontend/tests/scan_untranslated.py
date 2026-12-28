"""Render every dashboard route in Vietnamese and report English prose still on the page.

A progress meter for the strict bilingual rule, not a pass/fail gate -- it is heuristic, and
it cannot tell chrome from data. Run it against a built dist/:

    python3 -m http.server 8420 --directory dist &
    python3 frontend/tests/scan_untranslated.py http://localhost:8420/app

What it flags that is CORRECT and must stay English (or stay as it is) in both languages:
  * proper names -- company, brand, member entity, facility and report titles
    ("Yellow Tungsten Oxide - Rev. 02", "Thuc_Pham_Sua_TH_JSC")
  * warehouse identifiers -- COM005, RPT022, bridge_product_award
  * coded values not yet in i18n.js CODES (PRODUCT_IDENTITY_ONLY, DIRECT_PRODUCT)
  * dim_source.source_type and dim_province.region_en, which are English *data*

Everything else it flags is chrome that still needs a catalogue key. Baseline when the
catalogue was first wired: 327 lines. Drive it down to the irreducible data set above.
"""

import re
import sys
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8420/app'
ROUTES = [
    'home',
    'companies',
    'products',
    'claims',
    'reports',
    'provinces',
    'quality',
    'company/COM005',
    'product/COM005-P002',
]
# Vietnamese uses these; a run of words with none of them and no digits is likely English.
VN = 'àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ'
VN += VN.upper()
PROPER = re.compile(
    r'^(VietGreen|HABECO|SABECO|Vinamilk|Masan|GRI|PGI|ISO|QCVN|CSV|PDF|URL|SHA|UTF|APT|BTO|YTO|ST)'
)


def suspicious(text):
    out = []
    for line in {ln.strip() for ln in text.split('\n')}:
        if len(line) < 14 or any(c in VN for c in line):
            continue
        words = [w for w in re.findall(r"[A-Za-z][A-Za-z'’-]+", line) if len(w) > 2]
        if len(words) >= 3 and not PROPER.match(line):
            out.append(line[:110])
    return out


with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page()
    pg.goto(BASE + '/', wait_until='networkidle')
    pg.evaluate("() => window.VG_I18N.setLocale('vi')")
    total = {}
    for r in ROUTES:
        pg.goto(f'{BASE}/#{r}', wait_until='networkidle')
        pg.wait_for_timeout(500)
        txt = pg.evaluate("() => document.querySelector('#content').innerText")
        bad = suspicious(txt)
        if bad:
            total[r] = bad
    b.close()
n = sum(len(v) for v in total.values())
for r, lines in total.items():
    print(f'--- #{r}  ({len(lines)})')
    for item in lines[:6]:
        print("   ", item)
print(f'\nTOTAL suspected-English lines on Vietnamese pages: {n}')
