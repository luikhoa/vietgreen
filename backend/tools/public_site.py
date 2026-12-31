#!/usr/bin/env python3
"""Render the public site: real HTML at clean URLs, one file per route.

This is the surface a link or a search result lands on. The dashboard in ``frontend/`` is a
hash-routed single page -- excellent for exploring 2,751 observations, useless as a search
result, because every route is the same document and the same title. So the public site is
pre-rendered here: one directory per route, each with a complete ``index.html`` carrying its
own title, description, canonical URL and content. No client-side routing, no data fetch on
first paint, nothing to hydrate.

    /                       one finding, three doors, the reported-changes ledger
    /check/...              what backs a green label           (consumer entry)
    /explore/...            companies, products, metrics, PGI  (researcher entry)
    /method/...             provenance, limits, citation health
    /about
    /app/                   the existing dashboard, untouched

Every figure on every page is queried from the database at build time. None is written into
the prose by hand -- ``docs/`` records two occasions where a remembered count shipped wrong,
and a public page is a worse place to learn that lesson than a thesis chapter.

The copy is bound by ``.claude/skills/evidence-guardrails``: no score, no ranking, no verdict
on any claim. Where a count is zero it is stated as a measurement, with its date and its
reason, because "0 of 20 claims are third-party verified" is this dataset's strongest result
and must not read as an unbuilt feature.
"""

import html
import json
import re
from datetime import date, datetime

# The dashboard's own stylesheet is one layer by decree (see frontend/style.css). This site is
# a second surface rather than a second layer: it shares tokens.css and defines its own rules
# in frontend/public/site.css, so neither file overrides the other.
CSS = '/site.css'

NO_HOLDER = '<span class="muted">No product in this dataset holds it</span>'

SECTIONS = [
    ('/check', 'Check a label'),
    ('/explore', 'Explore the data'),
    ('/method', 'Method'),
    ('/about', 'About'),
]


def esc(value):
    """Escape for both text and attributes; None renders as an em dash, not 'None'."""
    if value is None or value == '':
        return '—'
    return html.escape(str(value), quote=True)


def num(value, places=0):
    if value is None:
        return '—'
    return f'{float(value):,.{places}f}' if places else f'{int(value):,}'


# Unit typography, display only (OD-C). m3 and m2 are the same units written in ASCII
# because that is what the sources and the exports use; superscripting them on screen is
# notation, not translation. dim_unit.unit_code, the API, the CSV exports and every
# as-published field are untouched. hL_beer and kW_reported stay verbatim: the first encodes
# what is measured in its denominator and the second records that a figure is as-reported
# rather than derived, so neither can be prettified without asserting something.
def unit_label(value):
    return re.sub(
        r'\b(N?m)([23])\b',
        lambda m: m.group(1) + ('\u00b3' if m.group(2) == '3' else '\u00b2'),
        str(value or ''),
    )


def signed(value, places=1):
    return ('+' if value > 0 else '') + f'{value:,.{places}f}'


def human_date(value):
    """'2026-12-11T11:01:41+00:00' -> '11 December 2026'. Dates are evidence here."""
    if not value:
        return 'an unrecorded date'
    stamp = str(value)[:10]
    try:
        parsed = datetime.strptime(stamp, '%Y-%m-%d')
        return f'{parsed.day} {parsed.strftime("%B %Y")}'
    except ValueError:
        return stamp


# Vietnamese is set in the UI sans, never the display serif: the oldstyle serifs in
# --font-display ("Iowan Old Style", Palatino, Book Antiqua) have incomplete Vietnamese
# diacritic coverage, so a heading set in them falls back mid-string on exactly the names this
# dataset is made of. The lang attribute is what assistive technology needs anyway.
def vi(value):
    return f'<span lang="vi" class="vi">{esc(value)}</span>'


def chip(label, tone='quiet'):
    return f'<span class="chip chip-{tone}">{esc(label)}</span>'


def panel(title, body, lead=None, anchor=None):
    ident = f' id="{anchor}"' if anchor else ''
    intro = f'<p class="lead">{lead}</p>' if lead else ''
    return f'<section class="panel"{ident}><h2>{esc(title)}</h2>{intro}{body}</section>'


def note(body):
    """A caveat that belongs beside the number it qualifies, not in a footnote."""
    return f'<p class="note">{body}</p>'


def absence(body):
    """A measured zero. Typeset at the weight of a present value -- see tokens.css."""
    return f'<p class="absence">{body}</p>'


def table(headers, rows, caption=None, classes=''):
    head = ''.join(
        '<th scope="col"{cls}>{label}</th>'.format(
            cls=' class="num"' if right else '', label=esc(label)
        )
        for label, right in headers
    )
    body = ''.join('<tr>' + ''.join(cells) + '</tr>' for cells in rows)
    cap = f'<caption>{caption}</caption>' if caption else ''
    empty = '' if rows else '<tr><td colspan="99" class="empty">No records.</td></tr>'
    return (
        f'<div class="table-wrap"><table class="{classes}">{cap}'
        f'<thead><tr>{head}</tr></thead><tbody>{body}{empty}</tbody></table></div>'
    )


def stat(value, label, detail=None):
    extra = f'<small>{detail}</small>' if detail else ''
    return f'<div class="stat"><b>{value}</b><span>{esc(label)}</span>{extra}</div>'


def card(href, eyebrow, title, body, action='Open'):
    return (
        f'<a class="card" href="{esc(href)}"><span class="eyebrow">{esc(eyebrow)}</span>'
        f'<h3>{title}</h3><p>{body}</p><span class="card-go">{esc(action)}</span></a>'
    )


def breadcrumb(trail):
    """Real links, and the structured-data twin Google reads for the result snippet."""
    items = ' <span aria-hidden="true">/</span> '.join(
        f'<a href="{esc(href)}">{esc(label)}</a>' if href else f'<span>{esc(label)}</span>'
        for label, href in trail
    )
    return f'<nav class="crumbs" aria-label="Breadcrumb">{items}</nav>'


class Site:
    """Queries once, renders many. Nothing here recomputes what the API already computes."""

    def __init__(self, db, server, insights, base_url):
        self.db = db
        self.base_url = base_url.rstrip('/')
        self.insights = insights
        self.pages = []

        q = db.query
        self.companies = q('SELECT * FROM dim_company ORDER BY company_name')
        self.industries = {r['industry_id']: r for r in q('SELECT * FROM dim_industry')}
        self.products = q('SELECT * FROM dim_product ORDER BY product_id')
        self.brands = {r['brand_id']: r for r in q('SELECT * FROM dim_brand')}
        self.categories = {
            r['product_category_id']: r for r in q('SELECT * FROM dim_product_category')
        }
        self.claims = q('SELECT * FROM fact_product_sustainability_claim ORDER BY claim_id')
        self.claim_sources = q('SELECT * FROM bridge_claim_source ORDER BY claim_source_id')
        self.sources = {r['source_id']: r for r in q('SELECT * FROM dim_source')}
        self.checks = {r['source_id']: r for r in q('SELECT * FROM fact_source_check')}
        self.certifications = q('SELECT * FROM dim_certification ORDER BY certification_name')
        self.awards = q('SELECT * FROM dim_award ORDER BY award_name')
        self.product_certs = q('SELECT * FROM bridge_product_certification')
        self.product_awards = q('SELECT * FROM bridge_product_award')
        self.product_sources = q('SELECT * FROM bridge_product_source')
        self.verifications = {
            r['product_id']: r for r in q('SELECT * FROM fact_product_verification')
        }
        self.ecolabel = q('SELECT * FROM dim_ecolabel_certificate ORDER BY certificate_code')
        self.reports = q('SELECT * FROM dim_report ORDER BY company_id, report_year, report_id')
        self.metrics = q('SELECT * FROM dim_metric ORDER BY category, metric_name_vi')
        # BE-1: the same SQL the API serves, imported rather than restated. This file used
        # to carry its own copy of both aggregates, which is how the public company pages came
        # to print 2019-2040 for SABECO while the dataset's actual measurements stop in 2025.
        self.company_stats = {r['company_id']: r for r in q(server.COMPANY_STATS_SQL)}
        self.summary = q(server.SUMMARY_SQL)[0]
        self.type_years = server.company_measurement_type_years(
            q(server.MEASUREMENT_TYPE_YEARS_SQL)
        )
        self.company_type_years = {}
        for row in self.type_years:
            self.company_type_years.setdefault(row['company_id'], {})[row['measurement_type']] = row
        self.review = {
            r['review_status']: r['count']
            for r in q(
                'SELECT review_status, COUNT(*) AS count FROM fact_environment_metric'
                ' GROUP BY review_status'
            )
        }
        self.pgi = q(server.PROVINCE_INDEX_SQL)
        self.company_by_id = {r['company_id']: r for r in self.companies}
        self.product_by_id = {r['product_id']: r for r in self.products}

    # ------------------------------------------------------- reporting-year presentation

    def reported_span(self, stats):
        """The reported-actuals span, or a statement that there is none.

        "Reported actuals", never "measured": ``measurement_type = 'actual'`` separates an
        achieved figure from a forward-looking target and asserts nothing about how the figure
        was obtained or whether anyone checked it.

        Never falls back to the all-record bounds: a company with records but no actuals has
        published no actual figure at all, and saying '2019-2040' would assert one.
        ``esc(None)`` would render an em dash, which reads as missing data rather than as a
        finding.
        """
        first, last = stats.get('first_actual_year'), stats.get('last_actual_year')
        if first is None or last is None:
            return 'No reported actuals'
        return f'{esc(first)}&ndash;{esc(last)}' if first != last else f'{esc(first)}'

    def actual_gap_note(self, company_id, stats):
        """A span is not continuous coverage, and the range alone cannot say so.

        SABECO's actuals run 2020-2025 but nothing was reported for 2021, so the bare span
        implies six years of data where five exist. The years are named, not counted.
        """
        first, last = stats.get('first_actual_year'), stats.get('last_actual_year')
        if first is None or last is None:
            return ''
        row = self.company_type_years.get(company_id, {}).get('actual')
        years = set(row['years']) if row else set()
        missing = [y for y in range(first, last + 1) if y not in years]
        held = len(years & set(range(first, last + 1)))
        total = last - first + 1
        if not missing:
            return (
                f'Every year from {esc(first)} to {esc(last)} carries at least one reported actual.'
            )
        listed = ', '.join(str(y) for y in missing)
        return (
            f'{held} of those {total} years carry a reported actual; no actual was reported'
            f' for {listed}. A span is not a guarantee of continuous coverage.'
        )

    def other_years_note(self, company_id, stats):
        """What the actual span leaves out, by measurement type and by year.

        The types are named from the data rather than split into 'targets' and 'the rest':
        SABECO's record span starts a year before its actuals because of a reported_reduction,
        not a target, and a span line that mentioned only targets would leave that 2019
        unexplained. Years are listed individually -- 2030 and 2040 are two years.
        """
        types = self.company_type_years.get(company_id, {})
        first, last = stats.get('first_actual_year'), stats.get('last_actual_year')

        def placement(year):
            if first is None or last is None:
                return 'outside'
            if year < first:
                return 'before'
            if year > last:
                return 'beyond'
            return 'within'

        parts = []
        for measurement_type in sorted(types):
            if measurement_type == 'actual':
                continue
            row = types[measurement_type]
            label = esc(measurement_type.replace('_', ' '))
            if not row['years']:
                parts.append(f'{label} (year not recorded)')
                continue
            years = ', '.join(str(y) for y in row['years'])
            places = {placement(y) for y in row['years']}
            # MASTER 7.5: a placement label is applied per year, never to the block. It
            # collapses into one clause only where it is true of every year listed --
            # SABECO's reported_reduction years straddle the span, and saying 'outside'
            # of all six of them would be false for five.
            if places == {'within'}:
                parts.append(f'{label} {years}')
            elif len(places) == 1:
                parts.append(f'{label} {years} &mdash; {places.pop()} the reported actuals')
            else:
                parts.append(
                    label
                    + ' '
                    + ', '.join(
                        str(y)
                        if placement(y) == 'within'
                        else f'{y} ({placement(y)} the reported actuals)'
                        for y in row['years']
                    )
                )
        if not parts:
            return ''
        count = stats.get('observations', 0) - types.get('actual', {}).get('observations', 0)
        noun = 'record carries' if count == 1 else 'records carry'
        return f'{num(count)} further {noun} another measurement type: ' + '; '.join(parts) + '.'

    # ---------------------------------------------------------------- derived figures

    @property
    def claim_support(self):
        """Counted, never asserted. The schema carries THIRD_PARTY; the data fills none."""
        levels = {}
        for row in self.claim_sources:
            levels[row['support_level']] = levels.get(row['support_level'], 0) + 1
        return levels

    @property
    def link_health(self):
        outcomes = {}
        for row in self.checks.values():
            outcomes[row['outcome']] = outcomes.get(row['outcome'], 0) + 1
        moved = outcomes.get('MOVED_PATH', 0) + outcomes.get('MOVED_HOST', 0)
        # MOVED_HOST and MOVED_PATH are not the same finding and must not be summed into a
        # "still resolves" figure. A host that moved while keeping the path still serves the
        # cited document; a changed path means the cited page is gone and the server answered
        # with something else. The dashboard, docs/ and the thesis all draw the line here
        # (frontend/app.js::stillResolves), and this file has to agree with them or the same
        # deployment publishes two different numbers for its own second-biggest finding.
        still_cited = outcomes.get('REACHABLE', 0) + outcomes.get('MOVED_HOST', 0)
        return {
            'total': len(self.checks),
            'reachable': outcomes.get('REACHABLE', 0),
            'moved': moved,
            'moved_path': outcomes.get('MOVED_PATH', 0),
            'moved_host': outcomes.get('MOVED_HOST', 0),
            # Every address that answered at all, including the ones that answered with a
            # different page. True, but not a measure of evidence surviving.
            'answered': outcomes.get('REACHABLE', 0) + moved,
            # The citation still leads to the document it cited.
            'still_cited': still_cited,
            'shifted': len(self.checks) - still_cited,
            'failed': len(self.checks) - outcomes.get('REACHABLE', 0) - moved,
            'checked_at': min((r['checked_at'] for r in self.checks.values()), default=None),
            'outcomes': outcomes,
        }

    @property
    def ecolabel_overlap(self):
        """Holders on the national register that are also companies studied here."""
        studied = {r['company_name'].lower() for r in self.companies}
        return sum(1 for r in self.ecolabel if r['holder_name'].lower() in studied)

    def claims_for(self, product_id):
        return [c for c in self.claims if c['product_id'] == product_id]

    def source_for_claim(self, claim_id):
        for row in self.claim_sources:
            if row['claim_id'] == claim_id:
                return row
        return None

    def company_products(self, company_id):
        return [p for p in self.products if p['company_id'] == company_id]

    def headline_changes(self, limit):
        """One comparison per company, newest first.

        `limit` is a cap, not a shortlist. Called with fewer than the number of companies it
        silently drops whichever company sorts last, which is a selection nobody decided and
        nobody can see: the home page shipped with six rows and seven companies, and HABECO
        was missing from the public front page for that reason alone. The caller passes the
        company count, so the rule is "every company, once".
        """
        seen, picked = set(), []
        for row in self.insights:
            if row['company_id'] in seen:
                continue
            seen.add(row['company_id'])
            picked.append(row)
            if len(picked) == limit:
                break
        return picked

    def home_payload(self):
        """data/home.json -- the contract the home page is rendered from.

        Kept small deliberately: it is the only payload a visitor needs for the landing page,
        and the page itself is pre-rendered from this same dict, so the file exists for reuse
        rather than for first paint.
        """
        support = self.claim_support
        health = self.link_health
        return {
            'generated_at': date.today().isoformat(),
            'headline': {
                'claims': len(self.claims),
                'self_declared': support.get('SELF_DECLARED', 0),
                'third_party': support.get('THIRD_PARTY', 0),
            },
            'counts': {
                'companies': len(self.companies),
                'products': len(self.products),
                'observations': self.summary['observations'],
                'metrics': len(self.metrics),
                'reports': len(self.reports),
                'sources': len(self.sources),
                'claims': len(self.claims),
                'provinces': len({r['province_id'] for r in self.pgi}),
                'ecolabel_certificates': len(self.ecolabel),
            },
            'coverage': {
                'first_year': self.summary['first_year'],
                'last_year': self.summary['last_year'],
                'first_actual_year': self.summary['first_actual_year'],
                'last_actual_year': self.summary['last_actual_year'],
                'extracted': self.review.get('extracted', 0),
                'needs_review': self.review.get('needs_review', 0),
                'not_reported': self.review.get('not_reported', 0),
            },
            'links': {
                'checked_at': health['checked_at'],
                'total': health['total'],
                'reachable': health['reachable'],
                'moved': health['moved'],
                'moved_path': health['moved_path'],
                'still_cited': health['still_cited'],
                'shifted': health['shifted'],
                'failed': health['failed'],
            },
            'ecolabel': {
                'certificates': len(self.ecolabel),
                'held_by_studied_companies': self.ecolabel_overlap,
            },
            'changes': [
                {
                    'company_id': row['company_id'],
                    'company': self.company_by_id[row['company_id']]['company_name'],
                    'metric_name_vi': row['metric_name_vi'],
                    'from_year': row['from_year'],
                    'to_year': row['to_year'],
                    'from_value': row['from_value'],
                    'to_value': row['to_value'],
                    'change_percent': round(row['change_percent'], 2),
                    'unit_code': row['unit_code'],
                    'entity': row['entity'],
                    'boundary': row['boundary'],
                    'source': row['sources'][0].get('source_file') if row['sources'] else None,
                    'page': row['sources'][0].get('page') if row['sources'] else None,
                }
                for row in self.headline_changes(len(self.companies))
            ],
        }

    # ---------------------------------------------------------------- chrome

    def page(self, path, title, description, body, section=None, jsonld=None, script=False):
        self.pages.append(
            {
                'path': path,
                'title': title,
                'description': description,
                'body': body,
                'section': section,
                'jsonld': jsonld,
                'script': script,
            }
        )

    def render(self, page):
        # The root's canonical keeps its slash; every other route is canonical without a
        # trailing one, which is what vercel.json's trailingSlash:false serves.
        canonical = self.base_url + (page['path'] if page['path'] != '/' else '/')
        nav = ''.join(
            '<a href="{href}"{current}>{label}</a>'.format(
                href=href,
                label=esc(label),
                current=' aria-current="page"' if page['section'] == href else '',
            )
            for href, label in SECTIONS
        )
        jsonld = (
            f'<script type="application/ld+json">{json.dumps(page["jsonld"])}</script>'
            if page['jsonld']
            else ''
        )
        script = '<script src="/site.js" defer></script>' if page['script'] else ''
        full_title = (
            'VietGreen — evidence behind Vietnam’s green claims'
            if page['path'] == '/'
            else f'{page["title"]} · VietGreen'
        )
        return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{esc(full_title)}</title>
    <meta name="description" content="{esc(page['description'])}" />
    <link rel="canonical" href="{esc(canonical)}" />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="VietGreen" />
    <meta property="og:title" content="{esc(full_title)}" />
    <meta property="og:description" content="{esc(page['description'])}" />
    <meta property="og:url" content="{esc(canonical)}" />
    <!-- No og:image: there is no raster share card in brand/, and the SVG wordmark is not one
         (the major platforms do not render SVG previews). Pointing at a file that is not
         there produces a blank card, which is worse than the text-only summary card. -->
    <meta name="twitter:card" content="summary" />
    <link rel="icon" href="/brand/icon.svg" type="image/svg+xml" />
    <link rel="stylesheet" href="{CSS}" />
    {jsonld}
  </head>
  <body>
    <a class="skip" href="#main">Skip to content</a>
    <header class="masthead">
      <div class="wrap masthead-in">
        <a class="wordmark" href="/" aria-label="VietGreen home"
          ><img src="/brand/logo-dark.svg" alt="VietGreen" width="150" height="34"
        /></a>
        <nav class="mainnav" aria-label="Main">{nav}</nav>
        <a class="dashlink" href="/app/">Dashboard</a>
      </div>
    </header>
    <main id="main">{page['body']}</main>
    <footer class="siteft">
      <div class="wrap">
        <p>
          <strong>VietGreen</strong> — a research instrument over published Vietnamese
          sustainability disclosure. Published information is not a product life-cycle
          assessment, and nothing here ranks or scores a company.
        </p>
        <nav aria-label="Footer">
          <a href="/explore/downloads">Data &amp; citation</a>
          <a href="/method/limits">What this cannot tell you</a>
          <a href="/method/quality">Citation health</a>
          <a href="/app/">Full dashboard</a>
        </nav>
      </div>
    </footer>
    {script}
  </body>
</html>
"""

    # ---------------------------------------------------------------- pages

    def build_all(self):
        self.home()
        self.check_hub()
        self.labels()
        self.ecolabel_page()
        self.claims_index()
        self.claim_pages()
        self.explore_hub()
        self.companies_index()
        self.company_pages()
        self.products_index()
        self.product_pages()
        self.metrics_page()
        self.provinces_page()
        self.downloads()
        self.method_hub()
        self.provenance()
        self.limits()
        self.quality()
        self.about()
        self.not_found()
        return self.pages

    def home(self):
        home = self.home_payload()
        counts, head, health = home['counts'], home['headline'], home['links']

        # OD-B / Hero A. The page used to open on the self-declared-claims result, which is
        # the dataset's strongest finding and 20 of its 2,751 records -- so the largest type
        # on the site described 0.7% of it, and a first-time visitor had no way to learn what
        # VietGreen is. The hero is the instrument; the finding is what the instrument
        # produced, and it now has a section of its own directly below, in full.
        #
        # Every figure is read from the payload. A public page is the worst place for a
        # remembered count, and docs/ records two that shipped wrong.
        coverage_cells = [
            (num(counts['observations']), 'Environmental observations'),
            (num(counts['metrics']), 'Distinct metrics'),
            (num(counts['companies']), 'Companies'),
            (num(counts['products']), 'Products'),
            (num(counts['claims']), 'Green claims'),
            (num(counts['sources']), 'Source documents'),
        ]
        coverage = ''.join(
            f'<div><dd>{value}</dd><dt>{esc(label)}</dt></div>' for value, label in coverage_cells
        )

        hero = f"""<section class="hero">
  <div class="wrap hero-in">
    <p class="hero-ident">Vietnamese environmental data observatory</p>
    <h1>What {num(counts['companies'])} Vietnamese companies published about their own
      environmental performance &mdash; traced to the page it came from.</h1>
    <p class="hero-sub">
      VietGreen reads published sustainability and annual reports one page at a time and keeps
      every figure with the document, page, unit and recorded scope it was published with. You
      can follow any number on this site back to the sentence it was read from.
    </p>
    <dl class="hero-coverage">{coverage}</dl>
    <p class="hero-dateline">
      Reported actuals {esc(self.summary['first_actual_year'])}&ndash;{esc(self.summary['last_actual_year'])};
      record coverage {esc(self.summary['first_year'])}&ndash;{esc(self.summary['last_year'])} once
      target years and other measurement types are counted &middot; {num(counts['reports'])} company
      reports &middot; citations last checked {esc(human_date(health['checked_at']))}
    </p>
    <p class="hero-actions">
      <a class="btn" href="/explore">Explore the data</a>
      <a class="btn btn-ghost" href="/check">Check a label</a>
      <a class="btn btn-ghost" href="/method">Read the method</a>
    </p>
    <p class="hero-refusals">
      No score. No ranking. Not a life-cycle assessment. Coverage counts describe what a
      company disclosed, never how it performed.
    </p>
  </div>
</section>"""

        # The finding, promoted out of the hero and given the room it needed. The three
        # distinctions the owner asked to keep separate are stated as three separate
        # sentences: self-declaration, absence of third-party verification, and the fact that
        # neither is evidence of misconduct.
        finding = f"""<section class="wrap finding-block">
  <h2 class="section-h">Research finding</h2>
  <p class="finding-head">All {num(head['claims'])} green claims in this dataset are self-declared.</p>
  <div class="finding-body">
    <div>
      <p>
        Every claim recorded on these {num(counts['products'])} products was traced to the one
        document its recorded status names, and in all {num(head['claims'])} cases that document
        is published by the company making the claim. <b>{num(head['third_party'])} of
        {num(head['claims'])}</b> rest on a publication by an independent party.
      </p>
      <p>
        That zero is a measurement, not a missing feature. The data model carries a
        <code>THIRD_PARTY</code> support level &mdash; the schema can express independent
        verification, and the evidence did not fill it. The resolver fails loudly rather than
        guessing, so a claim with an ambiguous source stops the build instead of being counted.
      </p>
      {note('Self-declared is not the same as unverified, and neither is evidence of misconduct. A self-declared claim may be entirely accurate; what this dataset records is who published the document behind it, not whether the underlying statement is true. Nothing here establishes that any company has misrepresented anything.')}
      <p class="more">
        <a class="btn" href="/check/claims">See the {num(head['claims'])} claims</a>
        <a class="btn btn-ghost" href="/method/provenance">How a claim is traced</a>
      </p>
    </div>
    <aside class="finding-figures" aria-label="Supporting measurements">
      <div class="is-finding"><dd>{num(head['claims'])} / {num(head['claims'])}</dd><dt>Green claims that are self-declared</dt></div>
      <div><dd>{num(health['still_cited'])} / {num(health['total'])}</dd><dt>Citations that still lead to the cited page</dt></div>
      <div><dd>{num(home['ecolabel']['held_by_studied_companies'])} / {num(home['ecolabel']['certificates'])}</dd><dt>National ecolabel certificates held by a company studied here</dt></div>
      <p class="hero-card-note">
        Counted when this page was built. Citations checked
        {esc(human_date(health['checked_at']))}; {num(health['shifted'])} of
        {num(health['total'])} no longer lead to the page that was cited. The national ecolabel
        covers plastic packaging only, which is why no claim here could be backed by it.
      </p>
    </aside>
  </div>
</section>"""

        doors = f"""<section class="wrap doors-wrap">
  <h2 class="section-h">Who this is for</h2>
  <div class="doors">
    {card('/check', 'Shoppers and journalists', 'Check a label', f'What actually backs the green claim on a product — the document, the page, and who published it. {num(counts["claims"])} claims on {num(counts["products"])} products.', 'Check a label')}
    {card('/explore', 'Researchers and analysts', 'Explore the data', f'{num(counts["observations"])} observations across {num(counts["companies"])} companies and {num(counts["metrics"])} metrics. Every row cites its report and page. CSV and citation included.', 'Explore the data')}
    {card('/method', 'Anyone citing this', 'How this works', 'Document → page → extracted row, the refusals built into the method, and what the citations resolved to when last checked.', 'Read the method')}
  </div>
</section>"""

        rows = ''.join(
            f"""<article class="finding">
  <div class="finding-main">
    <p class="finding-company">{esc(row['company'])}</p>
    <h3>{vi(row['metric_name_vi'])}</h3>
    <p class="finding-figure">
      <span class="fig">{num(row['from_value'], 2)}</span> &rarr; <span class="fig">{num(row['to_value'], 2)}</span>
      {esc(unit_label(row['unit_code']))}
      <span class="delta">{'&#8595;' if row['change_percent'] < 0 else '&#8593;' if row['change_percent'] > 0 else '&#8594;'} {esc(signed(row['change_percent']))}%</span>
    </p>
    <p class="finding-scope">{esc(row['from_year'])} &rarr; {esc(row['to_year'])} &middot; {esc(row['entity'])} &middot; {esc(row['boundary'])}</p>
    <p class="finding-source">Source: {esc(row['source'])}{f' (PDF p. {esc(row["page"])})' if row['page'] else ''}</p>
  </div>
  <a class="finding-go" href="/explore/companies/{esc(row['company_id'])}">Company</a>
</article>"""
            for row in home['changes']
        )

        ledger = f"""<section class="wrap">
  <h2 class="section-h">Reported changes</h2>
  <p class="lead">
    Year-on-year changes computed only where two consecutive years report the same metric, for
    the same entity, boundary and unit, as exact actual values. One comparison per company,
    most recent first; a company with no eligible comparison is not listed and is not invented.
    Everything else is refused rather than estimated.
  </p>
  <div class="ledger">{rows}</div>
  {note('A reported change is not a performance assessment. Matching recorded scope does not establish that the underlying methodologies are comparable, and a decrease is not automatically an improvement.')}
  <p class="more"><a class="btn btn-ghost" href="/explore/companies">All {num(counts['companies'])} companies</a></p>
</section>"""

        # Every public surface, with the count that is actually behind it. The three doors
        # above say which third of the site is yours; this says what is in each room. Counts
        # are queried, so a route that grows or empties says so without an edit here.
        routes = [
            ('/explore/companies', 'Companies', f'{num(counts["companies"])} profiles'),
            ('/explore/products', 'Products', f'{num(counts["products"])} records'),
            ('/explore/metrics', 'Metrics', f'{num(counts["metrics"])} metrics'),
            (
                '/explore/provinces',
                'Provincial Green Index',
                f'{num(counts["provinces"])} provinces',
            ),
            ('/check/claims', 'Green claims', f'{num(counts["claims"])} claims'),
            (
                '/check/labels',
                'Labels and awards',
                f'{num(len(self.certifications))} schemes &middot; {num(len(self.awards))} awards',
            ),
            (
                '/check/ecolabel',
                'National ecolabel register',
                f'{num(counts["ecolabel_certificates"])} certificates',
            ),
            ('/method/provenance', 'How a figure is traced', 'Document, page, row'),
            (
                '/method/quality',
                'Citation health',
                f'{num(health["still_cited"])} of {num(health["total"])} still resolve',
            ),
            (
                '/explore/downloads',
                'Download and cite',
                f'{num(len(self.db.ORDER))} tables as CSV',
            ),
        ]
        index = """<section class="wrap">
  <h2 class="section-h">Where to look</h2>
  <ul class="routelist">{items}</ul>
</section>""".format(
            items=''.join(
                f'<li><a href="{esc(href)}"><span>{esc(label)}</span>'
                f'<small>{detail}</small></a></li>'
                for href, label, detail in routes
            )
        )

        # Stated as its own section rather than left to accumulate in footnotes. Each line is
        # a limit the data imposes, not a disclaimer, and each is counted from the data.
        spread = sorted(r['observations'] for r in self.company_stats.values())
        ratio = round(spread[-1] / max(1, spread[0])) if spread else 0
        limits = f"""<section class="wrap">
  <h2 class="section-h">What this cannot tell you</h2>
  <ul class="limits">
    <li><b>Whether a product is good for the environment.</b> A recorded claim is evidence that something was published, and a certification is a scheme a product was admitted to. Neither is a measured outcome, and nothing here is a life-cycle assessment.</li>
    <li><b>How one company compares with another.</b> The most-covered company here holds about {num(ratio)} times as many observations as the least-covered, and a company that publishes more is not a company that performs better. No score and no ranking is produced from these counts.</li>
    <li><b>Whether a reported figure is accurate.</b> {num(home['coverage']['extracted'])} of {num(counts['observations'])} observations were checked against the source document they came from. That is a check that the figure was read correctly, not that it was measured correctly.</li>
  </ul>
  <p class="more"><a class="btn btn-ghost" href="/method/limits">The full list of refusals</a></p>
</section>"""

        self.page(
            '/',
            'VietGreen',
            f'A Vietnamese environmental data observatory: {num(counts["observations"])} '
            f'source-linked observations across {num(counts["companies"])} companies and '
            f'{num(counts["metrics"])} metrics, every figure traced to a document and page. '
            f'No score, no ranking.',
            hero + finding + doors + index + ledger + limits,
            jsonld={
                '@context': 'https://schema.org',
                '@type': 'WebSite',
                'name': 'VietGreen',
                'url': self.base_url + '/',
                'description': 'Vietnamese environmental data observatory: published corporate '
                'disclosure traced to the document and page it was read from. No score, no '
                'ranking, no life-cycle assessment.',
            },
        )

    def check_hub(self):
        support = self.claim_support
        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Check a label', None)])}
  <h1>Check a label</h1>
  <p class="lead">
    This site cannot tell you whether a product is good for the environment, and will not
    pretend to. What it can do is show you exactly what stands behind a green claim: which
    document makes it, who published that document, what page it is on, and whether anyone
    independent checked it.
  </p>
  <div class="doors">
    {card('/check/claims', f'{num(len(self.claims))} records', 'Product claims', f'Every sustainability claim recorded on these {num(len(self.products))} products, with the one source each was traced to.', 'See claims')}
    {card('/check/labels', f'{num(len(self.certifications))} schemes', 'Labels and awards', 'What each certification and award on these products actually certifies — and what it does not.', 'See labels')}
    {card('/check/ecolabel', f'{num(len(self.ecolabel))} certificates', "Vietnam's national ecolabel", 'The government register, in full — and why none of it backs the products on this site.', 'See the register')}
  </div>
  {panel('What the labels on these products are worth', absence(f'<strong>{num(support.get("SELF_DECLARED", 0))} of {num(len(self.claims))}</strong> claims are self-declared: the supporting document is published by the company making the claim. <strong>{num(support.get("THIRD_PARTY", 0))}</strong> are verified by an independent party.') + note('A certification held by a product is a scheme the product has been admitted to, which is a different thing from a verified environmental outcome. Certification scope is recorded where the source states it; it is never inferred from the company.'), lead='Each claim was resolved to one source document by matching the wording of its recorded status against the source types held for that product. Where the wording matched nothing, or more than one thing, the build fails rather than guessing.')}
</div>"""
        self.page(
            '/check',
            'Check a label',
            'What backs the green claim on a product: the document, the page, who published '
            'it, and whether anyone independent checked it.',
            body,
            section='/check',
        )

    def labels(self):
        cert_rows = []
        for cert in self.certifications:
            holders = [
                r for r in self.product_certs if r['certification_id'] == cert['certification_id']
            ]
            products = sorted(
                {
                    self.product_by_id[r['product_id']]['product_name']
                    for r in holders
                    if r['product_id'] in self.product_by_id
                }
            )
            cert_rows.append(
                [
                    f'<th scope="row">{esc(cert["certification_name"])}</th>',
                    f'<td>{esc(cert["certification_type"])}</td>',
                    f'<td class="num">{num(len(holders))}</td>',
                    '<td>' + (esc('; '.join(products)) if products else NO_HOLDER) + '</td>',
                ]
            )
        award_rows = []
        for award in self.awards:
            holders = [r for r in self.product_awards if r['award_id'] == award['award_id']]
            award_rows.append(
                [
                    f'<th scope="row">{esc(award["award_name"])}</th>',
                    f'<td>{esc(award["award_type"])}</td>',
                    f'<td class="num">{num(len(holders))}</td>',
                ]
            )
        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Check a label', '/check'), ('Labels and awards', None)])}
  <h1>Labels and awards</h1>
  <p class="lead">
    {num(len(self.certifications))} certification schemes and {num(len(self.awards))} awards
    appear on the products recorded here. This page says what each one is, and how many of
    these products hold it. It does not rate them against each other.
  </p>
  {panel('Certification schemes', table([('Scheme', False), ('What it certifies', False), ('Products holding it', True), ('Which products', False)], cert_rows))}
  {panel('Awards', table([('Award', False), ('Type', False), ('Products holding it', True)], award_rows), lead='An award is a competitive or promotional distinction. Several of these are quality or taste awards with no environmental criterion at all, which is precisely why they are listed apart from certifications rather than totalled with them.')}
  {note('Holding a certification is evidence that a scheme admitted a product, recorded here with the scope the source states. It is not evidence of a measured environmental outcome, and a scheme covering a farm or a management system does not transfer to the packaged product unless the source says so.')}
</div>"""
        self.page(
            '/check/labels',
            'Labels and awards',
            f'The {num(len(self.certifications))} certification schemes and '
            f'{num(len(self.awards))} awards held by products in the VietGreen dataset, with '
            'what each certifies and how many products hold it.',
            body,
            section='/check',
        )

    def ecolabel_page(self):
        rows = [
            [
                f'<th scope="row">{esc(row["certificate_code"])}</th>',
                f'<td>{vi(row["product_name"])}</td>',
                f'<td>{vi(row["holder_name"])}</td>',
                f'<td>{vi(row["certified_material"])}</td>',
                f'<td class="num">{esc(row["valid_until"])}</td>',
            ]
            for row in self.ecolabel
        ]
        materials = sorted({r['certified_material'].split()[0] for r in self.ecolabel})
        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Check a label', '/check'), ('National ecolabel', None)])}
  <h1>Vietnam's national ecolabel register</h1>
  <p class="lead">
    Vietnam operates a government ecolabel — Nhãn sinh thái Việt Nam — awarded by the Ministry
    of Natural Resources and Environment. The full register held here has
    {num(len(self.ecolabel))} live certificates.
  </p>
  {absence(f'<strong>{num(self.ecolabel_overlap)} of {num(len(self.ecolabel))}</strong> are held by any of the {num(len(self.companies))} companies studied on this site.')}
  <p>
    That absence is the finding, not a gap in the data. Every certificate on the register
    covers plastic packaging — carrier bags and film above a thickness threshold, with a
    recycled content share. No food, beverage, dairy or aquaculture product is eligible under
    the scheme as it currently stands, so no green claim in this dataset could be backed by
    the national ecolabel even in principle.
  </p>
  {panel('The register in full', table([('Certificate', False), ('Product', False), ('Holder', False), ('Certified material', False), ('Valid until', True)], rows), lead=f'Projected from the published register. Materials covered: {esc(", ".join(materials))}.')}
  {note('This table is deliberately not joined to the companies or products elsewhere on this site. None of the holders is one of them, so a join would produce an empty relationship that looks like a missing one.')}
</div>"""
        self.page(
            '/check/ecolabel',
            "Vietnam's national ecolabel register",
            f'All {num(len(self.ecolabel))} certificates on Vietnam’s national ecolabel '
            'register — and why the scheme, which covers plastic packaging only, backs no '
            'green claim in this dataset.',
            body,
            section='/check',
        )

    def claims_index(self):
        rows = []
        for claim in self.claims:
            product = self.product_by_id[claim['product_id']]
            company = self.company_by_id[product['company_id']]
            link = self.source_for_claim(claim['claim_id'])
            rows.append(
                [
                    f'<th scope="row"><a href="/check/claims/{esc(claim["claim_id"])}">{esc(claim["claim_id"])}</a></th>',
                    f'<td>{esc(company["company_name"])}<br><small>{esc(product["product_name"])}</small></td>',
                    f'<td>{esc(claim["claim_text"][:140])}{"…" if len(claim["claim_text"]) > 140 else ""}</td>',
                    f'<td>{esc(claim["claim_scope"])}</td>',
                    f'<td>{chip(link["support_level"].replace("_", " ").lower() if link else "no source resolved", "caution" if link else "broken")}</td>',
                ]
            )
        support = self.claim_support
        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Check a label', '/check'), ('Product claims', None)])}
  <h1>Product claims</h1>
  <p class="lead">
    Every sustainability claim recorded on the {num(len(self.products))} products in this
    dataset, each traced to the single source document that makes it.
  </p>
  {absence(f'<strong>{num(support.get("SELF_DECLARED", 0))} of {num(len(self.claims))}</strong> are self-declared. <strong>{num(support.get("THIRD_PARTY", 0))}</strong> are independently verified.')}
  {table([('Claim', False), ('Product', False), ('What is claimed', False), ('Scope', False), ('Support', False)], rows)}
  {note('A claim is recorded as the source states it. Nothing on this page asserts that a claim is true or false — that judgement needs evidence this instrument does not collect, and making it from a company’s own document would reproduce the problem it studies.')}
</div>"""
        self.page(
            '/check/claims',
            'Product claims',
            f'All {num(len(self.claims))} sustainability claims recorded on products in the '
            'VietGreen dataset, each traced to its source document and support level.',
            body,
            section='/check',
        )

    def claim_pages(self):
        for claim in self.claims:
            product = self.product_by_id[claim['product_id']]
            company = self.company_by_id[product['company_id']]
            link = self.source_for_claim(claim['claim_id'])
            source = self.sources.get(link['source_id']) if link else None
            check = self.checks.get(link['source_id']) if link else None
            evidence = []
            if source:
                evidence.append(
                    panel(
                        'The document behind this claim',
                        table(
                            [('Field', False), ('Value', False)],
                            [
                                [
                                    '<th scope="row">Source type</th>',
                                    f'<td>{esc(source["source_type"])}</td>',
                                ],
                                [
                                    '<th scope="row">Title</th>',
                                    f'<td>{vi(source["source_title"])}</td>',
                                ],
                                [
                                    '<th scope="row">URL</th>',
                                    f'<td class="brk"><a href="{esc(source["source_url"])}" rel="nofollow noopener">{esc(source["source_url"])}</a></td>',
                                ],
                                [
                                    '<th scope="row">Last checked</th>',
                                    f'<td>{esc(human_date(check["checked_at"]) if check else None)} · {chip(check["outcome"].replace("_", " ").lower() if check else "not checked", "ok" if check and check["outcome"] == "REACHABLE" else "caution" if check else "quiet")}</td>',
                                ],
                                [
                                    '<th scope="row">How it was matched</th>',
                                    f'<td>{esc(link["match_basis"].replace("_", " ").lower())}</td>',
                                ],
                            ],
                        ),
                        lead='Resolved by matching the wording of the claim’s recorded status '
                        'against the source types held for this product. One match is '
                        'required; none and several both fail the build.',
                    )
                )
            else:
                evidence.append(absence('No source document resolved for this claim.'))

            body = f"""<div class="wrap narrow">
  {breadcrumb([('Home', '/'), ('Check a label', '/check'), ('Product claims', '/check/claims'), (claim['claim_id'], None)])}
  <p class="eyebrow">{esc(company['company_name'])} · <a href="/explore/products/{esc(product['product_id'])}">{esc(product['product_name'])}</a></p>
  <h1>{esc(claim['claim_scope'].capitalize())} claim</h1>
  <blockquote class="claim-text">{esc(claim['claim_text'])}</blockquote>
  <p class="claim-status">
    Recorded status: <em>{esc(claim['claim_status'])}</em>
    {chip(link['support_level'].replace('_', ' ').lower() if link else 'no source resolved', 'caution' if link else 'broken')}
  </p>
  {''.join(evidence)}
  {note('Self-declared means the supporting document is published by the company making the claim. That is not an accusation — most product sustainability information in any market is self-declared — but it is not independent verification, and the two should not be read as equivalent.')}
</div>"""
            self.page(
                f'/check/claims/{claim["claim_id"]}',
                f'{claim["claim_scope"].capitalize()} claim · {product["product_name"]}',
                f'{company["company_name"]} claim on {product["product_name"]}: '
                f'{claim["claim_text"][:120]}',
                body,
                section='/check',
                jsonld={
                    k: v
                    for k, v in {
                        '@context': 'https://schema.org',
                        '@type': 'Claim',
                        'text': claim['claim_text'],
                        'appearance': {'@type': 'CreativeWork', 'url': source['source_url']}
                        if source
                        else None,
                    }.items()
                    if v is not None
                },
            )

    def explore_hub(self):
        counts = {
            'companies': len(self.companies),
            'products': len(self.products),
            'metrics': len(self.metrics),
            'provinces': len({r['province_id'] for r in self.pgi}),
        }
        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Explore the data', None)])}
  <h1>Explore the data</h1>
  <p class="lead">
    {num(self.summary['observations'])} environmental observations extracted from
    {num(len(self.reports))} company reports, {num(len(self.products))} products with their
    claims and certifications, and the provincial governance index as reference data. Every
    row carries the report and page it came from.
  </p>
  <form class="search" role="search" autocomplete="off">
    <label for="q">Search companies, products, claims, metrics and provinces</label>
    <input type="search" id="q" name="q" placeholder="Vinamilk · nước thải · ASC · Đồng Tháp" />
    <div id="results" class="results" role="status" aria-live="polite"></div>
    <noscript><p class="note">Search needs JavaScript. The indexes below are complete without it.</p></noscript>
  </form>
  <div class="doors">
    {card('/explore/companies', f'{num(counts["companies"])} companies', 'Companies', 'Reporting coverage, metrics, reported changes and the reports behind them.', 'Browse')}
    {card('/explore/products', f'{num(counts["products"])} products', 'Products', 'Packaging, claims, certifications and the sources held for each.', 'Browse')}
    {card('/explore/metrics', f'{num(counts["metrics"])} metrics', 'Metric catalogue', 'Every metric name as it appears in the original Vietnamese, grouped by category.', 'Browse')}
    {card('/explore/provinces', f'{num(counts["provinces"])} provinces', 'Provincial context', "VCCI's Provincial Green Index, as published, with its editions kept apart.", 'Browse')}
    {card('/explore/downloads', f'{num(len(self.db.ORDER))} tables', 'Download &amp; cite', 'Every table as CSV, the pre-rendered JSON, and how to cite this dataset.', 'Download')}
    {card('/app/', 'Deep dive', 'Full dashboard', 'Filter all observations, chart a metric over time, and open the evidence panel for any row.', 'Open dashboard')}
  </div>
  {note('Coverage counts describe how much a company reported, not how well it performed. A company with eight years of disclosure and one with two are not comparable on count, and nothing here ranks them.')}
</div>"""
        self.page(
            '/explore',
            'Explore the data',
            f'{num(self.summary["observations"])} source-linked environmental observations '
            f'from {num(len(self.companies))} Vietnamese companies, {num(len(self.products))} '
            'products with claims and certifications, and provincial reference data.',
            body,
            section='/explore',
            script=True,
        )

    def companies_index(self):
        cards = []
        for company in self.companies:
            stats = self.company_stats.get(company['company_id'], {})
            industry = self.industries.get(company['industry_id'], {})
            span = self.reported_span(stats)
            cards.append(
                card(
                    f'/explore/companies/{company["company_id"]}',
                    industry.get('industry_name', 'Industry not recorded'),
                    esc(company['company_name']),
                    f'{num(stats.get("observations", 0))} observations · '
                    f'{num(stats.get("metrics", 0))} metrics · {span}',
                    'Open profile',
                )
            )
        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Explore the data', '/explore'), ('Companies', None)])}
  <h1>Companies</h1>
  <p class="lead">
    {num(len(self.companies))} companies, {num(self.summary['observations'])} observations.
    Reported actuals span {esc(self.summary['first_actual_year'])}&ndash;{esc(self.summary['last_actual_year'])};
    record coverage reaches {esc(self.summary['last_year'])} once target years and other
    measurement types are counted. Each span below is that company&rsquo;s reported actuals,
    and a span does not mean every year within it carries a record.
  </p>
  <div class="doors">{''.join(cards)}</div>
  {note('Observation and metric counts describe reporting coverage only. They are not a sustainability score, and the companies are not ranked.')}
</div>"""
        self.page(
            '/explore/companies',
            'Companies',
            f'The {num(len(self.companies))} Vietnamese companies in the VietGreen dataset, '
            'with reporting coverage and the source reports behind each.',
            body,
            section='/explore',
        )

    def company_pages(self):
        for company in self.companies:
            cid = company['company_id']
            stats = self.company_stats.get(cid, {})
            industry = self.industries.get(company['industry_id'], {})
            changes = [r for r in self.insights if r['company_id'] == cid]
            reports = [r for r in self.reports if r['company_id'] == cid]
            products = self.company_products(cid)

            change_rows = [
                [
                    f'<th scope="row">{vi(row["metric_name_vi"])}</th>',
                    f'<td class="num">{esc(row["from_year"])}→{esc(row["to_year"])}</td>',
                    f'<td class="num">{num(row["from_value"], 2)}</td>',
                    f'<td class="num">{num(row["to_value"], 2)}</td>',
                    f'<td class="num"><span class="delta">{"&#8595;" if row["change_percent"] < 0 else "&#8593;" if row["change_percent"] > 0 else "&#8594;"} {esc(signed(row["change_percent"]))}%</span></td>',
                    f'<td>{esc(row["unit_code"])}<br><small>{esc(row["entity"])} · {esc(row["boundary"])}</small></td>',
                ]
                for row in changes[:25]
            ]
            report_rows = [
                [
                    f'<th scope="row">{esc(row["source_file"])}</th>',
                    f'<td>{esc(row["report_type"])}</td>',
                    f'<td class="num">{esc(row["report_year"])}</td>',
                ]
                for row in reports
            ]
            product_list = (
                '<ul class="linklist">'
                + ''.join(
                    f'<li><a href="/explore/products/{esc(p["product_id"])}">{esc(p["product_name"])}</a>'
                    f'<small>{esc(p["net_content_or_pack"])}</small></li>'
                    for p in products
                )
                + '</ul>'
                if products
                else absence('No products recorded for this company.')
            )

            body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Explore the data', '/explore'), ('Companies', '/explore/companies'), (company['company_name'], None)])}
  <p class="eyebrow">{esc(industry.get('industry_name'))}</p>
  <h1>{esc(company['company_name'])}</h1>
  <div class="stats">
    {stat(num(stats.get('observations', 0)), 'Observations')}
    {stat(num(stats.get('metrics', 0)), 'Distinct metrics')}
    {stat(self.reported_span(stats), 'Reported actuals')}
    {stat(num(len(reports)), 'Source reports')}
  </div>
  {note('Reporting coverage, not performance. A longer span means more was disclosed, not that more was achieved.')}
  {note(self.actual_gap_note(company['company_id'], stats)) if self.actual_gap_note(company['company_id'], stats) else ''}
  {note(self.other_years_note(company['company_id'], stats)) if self.other_years_note(company['company_id'], stats) else ''}
  {panel(f'Reported changes ({num(len(changes))})', table([('Metric', False), ('Years', True), ('From', True), ('To', True), ('Change', True), ('Unit and scope', False)], change_rows) if changes else absence('No comparison in this company&rsquo;s data meets the test: two consecutive years, one observation each, exact actual values, same entity, boundary and unit.'), lead='Computed only between consecutive years with matching recorded scope and unit. Targets and savings figures are excluded, because a target is not an achieved value.')}
  {panel(f'Source reports ({num(len(reports))})', table([('File', False), ('Type', True), ('Year', True)], report_rows), lead='Report names and page numbers are references recorded during extraction. The PDFs themselves are not redistributed here.')}
  {panel(f'Products ({num(len(products))})', product_list)}
  <p class="more"><a class="btn btn-ghost" href="/app/#company/{esc(cid)}">Open {esc(company['company_name'])} in the full dashboard</a></p>
</div>"""
            self.page(
                f'/explore/companies/{cid}',
                company['company_name'],
                f'{company["company_name"]}: {num(stats.get("observations", 0))} environmental '
                f'observations across {num(stats.get("metrics", 0))} metrics from '
                f'{num(len(reports))} published reports, each traced to a page.',
                body,
                section='/explore',
            )

    def products_index(self):
        cards = []
        for product in self.products:
            company = self.company_by_id[product['company_id']]
            claims = self.claims_for(product['product_id'])
            cards.append(
                card(
                    f'/explore/products/{product["product_id"]}',
                    esc(company['company_name']),
                    esc(product['product_name']),
                    f'{esc(product["net_content_or_pack"])} · '
                    + (
                        f'{num(len(claims))} claim{"s" if len(claims) != 1 else ""} recorded'
                        if claims
                        else 'No claims recorded'
                    ),
                    'Open product',
                )
            )
        with_claims = len({c['product_id'] for c in self.claims})
        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Explore the data', '/explore'), ('Products', None)])}
  <h1>Products</h1>
  <p class="lead">
    {num(len(self.products))} packaged products from {num(len(self.companies))} companies,
    with the claims, certifications and source documents recorded for each.
  </p>
  {absence(f'<strong>{num(with_claims)} of {num(len(self.products))}</strong> products carry a recorded sustainability claim. The remainder are held with no green claim found on their official pages, which is a result rather than an omission.')}
  <div class="doors">{''.join(cards)}</div>
</div>"""
        self.page(
            '/explore/products',
            'Products',
            f'{num(len(self.products))} Vietnamese packaged products with their recorded '
            'sustainability claims, certifications, awards and source documents.',
            body,
            section='/explore',
        )

    def product_pages(self):
        for product in self.products:
            pid = product['product_id']
            company = self.company_by_id[product['company_id']]
            brand = self.brands.get(product['brand_id'], {})
            category = self.categories.get(product['product_category_id'], {})
            claims = self.claims_for(pid)
            certs = [r for r in self.product_certs if r['product_id'] == pid]
            awards = [r for r in self.product_awards if r['product_id'] == pid]
            srcs = [r for r in self.product_sources if r['product_id'] == pid]
            verification = self.verifications.get(pid, {})

            image = (
                f'<img class="shot" src="{esc(product["image_path"])}" alt="{esc(product["product_name"])}" loading="lazy" width="320" height="320" />'
                if product.get('image_path')
                else '<div class="shot shot-empty"><span>No photograph held</span></div>'
            )
            claim_items = (
                ''.join(
                    f'<li><a href="/check/claims/{esc(c["claim_id"])}">{esc(c["claim_text"][:160])}'
                    f'{"…" if len(c["claim_text"]) > 160 else ""}</a>'
                    f'<small>{esc(c["claim_scope"])} · {esc(c["claim_status"])}</small></li>'
                    for c in claims
                )
                if claims
                else ''
            )
            cert_rows = [
                [
                    f'<th scope="row">{esc(next((x["certification_name"] for x in self.certifications if x["certification_id"] == r["certification_id"]), r["certification_id"]))}</th>',
                    f'<td>{esc(r["certification_scope"])}</td>',
                    f'<td>{esc(r["evidence_text"])}</td>',
                ]
                for r in certs
            ]
            source_rows = []
            for row in srcs:
                source = self.sources.get(row['source_id'], {})
                check = self.checks.get(row['source_id'])
                source_rows.append(
                    [
                        f'<th scope="row">{esc(row["source_role"])}</th>',
                        f'<td>{esc(source.get("source_type"))}<br><small>{vi(source.get("source_title"))}</small></td>',
                        f'<td class="brk"><a href="{esc(source.get("source_url"))}" rel="nofollow noopener">{esc(source.get("source_url"))}</a></td>',
                        f'<td>{chip(check["outcome"].replace("_", " ").lower() if check else "not checked", "ok" if check and check["outcome"] == "REACHABLE" else "caution" if check else "quiet")}</td>',
                    ]
                )

            body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Explore the data', '/explore'), ('Products', '/explore/products'), (product['product_name'], None)])}
  <div class="product-head">
    {image}
    <div>
      <p class="eyebrow"><a href="/explore/companies/{esc(company['company_id'])}">{esc(company['company_name'])}</a> · {esc(brand.get('brand_name'))}</p>
      <h1>{esc(product['product_name'])}</h1>
      <p class="lead">{esc(category.get('category'))} · {esc(category.get('subcategory'))}</p>
      <dl class="facts">
        <dt>Pack</dt><dd>{esc(product['net_content_or_pack'])}</dd>
        <dt>Packaging</dt><dd>{esc(product['packaging'])}</dd>
        <dt>Variant</dt><dd>{esc(product['variant'])}</dd>
        <dt>Evidence level</dt><dd>{chip(verification.get('environmental_evidence_level', 'not assessed').replace('_', ' ').lower(), 'quiet')}</dd>
      </dl>
    </div>
  </div>
  {panel(f'Sustainability claims ({num(len(claims))})', f'<ul class="linklist">{claim_items}</ul>' if claims else absence('No sustainability claim was found on this product&rsquo;s official sources. Recorded as a measured absence, not as missing data.'))}
  {panel(f'Certifications ({num(len(certs))})', table([('Scheme', False), ('Scope as stated', False), ('Evidence', False)], cert_rows) if certs else absence('No certification recorded for this product.'), lead='Scope is recorded as the source states it. A farm- or system-level certification is not attributed to the packaged product.')}
  {panel(f'Awards ({num(len(awards))})', '<ul class="linklist">' + ''.join(f'<li>{esc(next((x["award_name"] for x in self.awards if x["award_id"] == r["award_id"]), r["award_id"]))}<small>{esc(next((x["award_type"] for x in self.awards if x["award_id"] == r["award_id"]), ""))}</small></li>' for r in awards) + '</ul>' if awards else absence('No award recorded for this product.'))}
  {panel(f'Sources held ({num(len(srcs))})', table([('Role', False), ('Type and title', False), ('URL', False), ('Last check', False)], source_rows), lead='These sources are associated with the product, not with any individual claim. The claim-to-source link is derived separately and shown on each claim page.')}
  {note(esc(verification.get('quality_note')) if verification.get('quality_note') else 'No extraction note recorded for this product.')}
</div>"""
            self.page(
                f'/explore/products/{pid}',
                product['product_name'],
                f'{product["product_name"]} by {company["company_name"]}: '
                f'{num(len(claims))} recorded sustainability claims, {num(len(certs))} '
                f'certifications and {num(len(srcs))} source documents.',
                body,
                section='/explore',
            )

    def metrics_page(self):
        groups = {}
        for metric in self.metrics:
            groups.setdefault(metric['category'] or 'Not classified', []).append(metric)
        blocks = []
        for category, metrics in sorted(groups.items()):
            items = ''.join(
                f'<li id="{esc(m["metric_id"])}">{vi(m["metric_name_vi"])}'
                f'<small>{esc(m["metric_id"])}</small></li>'
                for m in metrics
            )
            blocks.append(
                f'<section class="metric-group"><h2>{esc(category)} '
                f'<span class="count">{num(len(metrics))}</span></h2>'
                f'<ul class="metric-list">{items}</ul></section>'
            )
        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Explore the data', '/explore'), ('Metric catalogue', None)])}
  <h1>Metric catalogue</h1>
  <p class="lead">
    All {num(len(self.metrics))} metrics, kept in the original Vietnamese exactly as the
    reports write them. No English translation is composed around a source name: the name is
    the record, and translating it would quietly change what was measured.
  </p>
  {note('Metric names were consolidated across reports where the wording matched; the number of name and unit variants seen for each is kept in the data and exported with it. Values are filtered and charted in the full dashboard.')}
  {''.join(blocks)}
</div>"""
        self.page(
            '/explore/metrics',
            'Metric catalogue',
            f'All {num(len(self.metrics))} environmental metrics in the VietGreen dataset, in '
            'the original Vietnamese, grouped by category.',
            body,
            section='/explore',
        )

    def provinces_page(self):
        editions = sorted({r['edition_year'] for r in self.pgi}, reverse=True)
        latest = editions[0]
        overall = sorted(
            [
                r
                for r in self.pgi
                if r['edition_year'] == latest and str(r['component_number']) == '0'
            ],
            key=lambda r: -r['score'],
        )
        published_overall = sorted(
            {str(r['edition_year']) for r in self.pgi if str(r['component_number']) == '0'}
        )
        if overall:
            lo = min(r['score'] for r in overall)
            hi = max(r['score'] for r in overall)
            rows = [
                [
                    f'<td class="num">{index + 1}</td>',
                    f'<th scope="row">{vi(row["province_name"])}</th>',
                    f'<td>{esc(row["region_en"])}</td>',
                    f'<td class="num">{num(row["score"], 2)}</td>',
                    f'<td class="bar-cell"><span class="bar" style="width:{max(2, (row["score"] - lo) / (hi - lo) * 100):.1f}%"></span></td>',
                ]
                for index, row in enumerate(overall)
            ]
            ranking = table(
                [('#', True), ('Province', False), ('Region', False), ('Score', True), ('', False)],
                rows,
            )
            scale = note(
                f'Bars are scaled between the lowest and highest published score in this '
                f'edition ({num(lo, 2)}–{num(hi, 2)}), not from zero. Scores cluster tightly, '
                f'and a zero baseline renders {num(len(overall))} near-identical full-width '
                f'bars that hide the only variation there is.'
            )
        else:
            ranking = absence(f'The {esc(latest)} edition publishes no overall index.')
            scale = ''

        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Explore the data', '/explore'), ('Provincial context', None)])}
  <h1>Provincial context</h1>
  <p class="lead">
    VCCI's Provincial Green Index (PGI) scores the environmental governance of Vietnam's
    {num(len({r['province_id'] for r in self.pgi}))} provincial governments, across
    {num(len({r['pgi_component_id'] for r in self.pgi if str(r['component_number']) != '0'}))}
    components and {num(len(editions))} editions. It is held here as published reference data.
  </p>
  {note('<strong>The editions are not a time series.</strong> VCCI rebuilt the indicator set between every edition — one component went from 7 indicators to 15 — so a province’s apparent movement between editions mostly measures the instrument changing, not the governance. The editions are therefore shown one at a time and never joined into a trend.')}
  {panel(f'{esc(latest)} edition, as published', ranking + scale, lead=f'This is VCCI’s own published ranking for one edition, displayed as published. Overall index published for: {esc(", ".join(published_overall))}.')}
  {absence('There is deliberately <strong>no</strong> link between these provinces and the companies on this site. The annual reports list legal entities rather than production sites, so a company-to-province join would mix facility addresses, subsidiary addresses and registered offices with no way for a reader to tell which row was which.')}
  {note('The published overall index is never recomputed or summed from components here: for the 2022 edition the published overall differs from the sum of its published components by up to 0.15, so a recomputed figure would silently disagree with VCCI.')}
</div>"""
        self.page(
            '/explore/provinces',
            'Provincial context',
            "VCCI's Provincial Green Index for Vietnam's 63 provinces, held as published "
            'reference data — with its editions kept apart rather than joined into a trend.',
            body,
            section='/explore',
        )

    def downloads(self):
        rows = [
            [
                f'<th scope="row"><a href="/data/export/{esc(name)}.csv" download>{esc(name)}.csv</a></th>',
                f'<td class="num">{num(self.db.query("SELECT COUNT(*) AS n FROM " + name)[0]["n"])}</td>',
            ]
            for name in self.db.ORDER
        ]
        year = date.today().year
        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Explore the data', '/explore'), ('Download and cite', None)])}
  <h1>Download and cite</h1>
  <p class="lead">
    Every table is published as UTF-8 CSV, and the API responses the dashboard reads are
    published as JSON. Nothing is behind a form.
  </p>
  {
            panel(
                'Tables',
                table([('Table', False), ('Rows', True)], rows),
                lead='Dimension, fact and bridge tables exactly as the warehouse holds them, with a byte-order mark so Vietnamese text opens correctly in Excel.',
            )
        }
  {
            panel(
                'Pre-rendered JSON',
                '<ul class="linklist">'
                + ''.join(
                    f'<li><a href="{esc(href)}">{esc(label)}</a><small>{esc(detail)}</small></li>'
                    for href, label, detail in [
                        (
                            '/data/home.json',
                            'home.json',
                            'The figures on this site&rsquo;s front page',
                        ),
                        (
                            '/data/catalog.json',
                            'catalog.json',
                            'All dimensions, bridges and the summary aggregates',
                        ),
                        (
                            '/data/insights.json',
                            'insights.json',
                            'Every computed year-on-year change, with its sources and limitations',
                        ),
                        (
                            '/data/province-index.json',
                            'province-index.json',
                            'The Provincial Green Index, joined to provinces and components',
                        ),
                        (
                            '/data/observations/index.json',
                            'observations/',
                            'The fact table, one file per company',
                        ),
                    ]
                )
                + '</ul>',
            )
        }
  {
            panel(
                'How to cite',
                f'''<p>Cite the underlying sources as well as this dataset. Each observation carries the report file name and PDF page it was extracted from; each claim carries the URL of the document that makes it.</p>
  <pre class="cite"><code>VietGreen ({year}). Vietnamese sustainability disclosure dataset:
  {num(self.summary['observations'])} environmental observations from {num(len(self.reports))} published reports,
  {num(len(self.products))} products and {num(len(self.claims))} product sustainability claims.
  Retrieved from {esc(self.base_url)}</code></pre>''',
            )
        }
  {
            note(
                'The dataset is cleared for public release. Source documents themselves are not redistributed — they are referenced by file name, page and, for product sources, by URL.'
            )
        }
</div>"""
        self.page(
            '/explore/downloads',
            'Download and cite',
            f'Download all {num(len(self.db.ORDER))} VietGreen tables as CSV, the '
            'pre-rendered JSON payloads, and how to cite the dataset and its sources.',
            body,
            section='/explore',
            jsonld={
                '@context': 'https://schema.org',
                '@type': 'Dataset',
                'name': 'VietGreen: Vietnamese sustainability disclosure dataset',
                'description': f'{self.summary["observations"]} environmental observations '
                f'from {len(self.reports)} published Vietnamese company reports, '
                f'{len(self.products)} products with sustainability claims, certifications '
                'and source documents, and provincial governance reference data.',
                'url': self.base_url + '/explore/downloads',
                'distribution': [
                    {
                        '@type': 'DataDownload',
                        'encodingFormat': 'text/csv',
                        'contentUrl': f'{self.base_url}/data/export/{name}.csv',
                    }
                    for name in self.db.ORDER
                ],
            },
        )

    def method_hub(self):
        body = f"""<div class="wrap">
  {breadcrumb([('Home', '/'), ('Method', None)])}
  <h1>How this works</h1>
  <p class="lead">
    This is a provenance instrument, not a rating agency. Its claim to be useful rests
    entirely on one property: every figure can be followed back to a published document, a
    page, and a recorded extraction method — and where it cannot, the figure is refused rather
    than estimated.
  </p>
  <div class="doors">
    {card('/method/provenance', 'The chain', 'Document to row', 'How a PDF becomes an observation with a page reference, and what is checked along the way.', 'Read')}
    {card('/method/limits', 'The refusals', 'What this cannot tell you', 'The comparisons, scores and links this instrument deliberately does not produce, and why.', 'Read')}
    {card('/method/quality', 'The evidence', 'Citation health', 'Whether every source document still resolves, measured and dated.', 'Read')}
  </div>
</div>"""
        self.page(
            '/method',
            'How this works',
            'How VietGreen traces every published figure back to a document and page, and '
            'what it refuses to assert.',
            body,
            section='/method',
        )

    def provenance(self):
        total = self.summary['observations']
        body = f"""<div class="wrap narrow">
  {breadcrumb([('Home', '/'), ('Method', '/method'), ('Document to row', None)])}
  <h1>From document to row</h1>
  <p class="lead">
    Every one of the {num(total)} observations on this site began as a line in a published
    PDF. This is what happens in between.
  </p>
  <ol class="steps">
    <li><h2>A source is registered</h2><p>{num(len(self.reports))} company reports and {num(len(self.sources))} product source documents are registered with their origin. Product sources keep their URL; company reports keep their file name.</p></li>
    <li><h2>Content is versioned by hash</h2><p>Each fetched document is stored with a SHA-256 of its content, so a silent re-publication is visible as a new version rather than an untracked change.</p></li>
    <li><h2>Figures are extracted with their location</h2><p>An observation records the metric name as printed in Vietnamese, the value, the unit, the reporting entity, the organisational boundary, the measurement type, and the PDF page it was read from.</p></li>
    <li><h2>Scope is kept, not flattened</h2><p>Entity, boundary and measurement type stay as separate recorded fields. This is what makes a later comparison refusable: two figures for the same metric with different boundaries are never silently added together.</p></li>
    <li><h2>Extraction status is recorded per row</h2><p>{num(self.review.get('extracted', 0))} rows extracted, {num(self.review.get('needs_review', 0))} flagged for review, {num(self.review.get('not_reported', 0))} recorded as not reported by the company. A row flagged for review is still published, with its flag, rather than dropped.</p></li>
    <li><h2>The build refuses to guess</h2><p>Loading the data validates every foreign key, rejects duplicate keys, and checks that a product and its brand belong to the same company and that an observation and its report do too. The claim-to-source resolver fails the build if a claim's wording matches no source type, or more than one.</p></li>
  </ol>
  {note('Report names and page numbers are references recorded at extraction, not links to hosted PDFs. The documents belong to their publishers and are not redistributed here.')}
</div>"""
        self.page(
            '/method/provenance',
            'From document to row',
            'How a published Vietnamese sustainability PDF becomes a source-linked '
            'observation: registration, content hashing, extraction with page references, '
            'and the validation that refuses to guess.',
            body,
            section='/method',
        )

    def limits(self):
        support = self.claim_support
        body = f"""<div class="wrap narrow">
  {breadcrumb([('Home', '/'), ('Method', '/method'), ('What this cannot tell you', None)])}
  <h1>What this cannot tell you</h1>
  <p class="lead">
    These are not gaps waiting to be filled. Each one is a decision, taken because the
    alternative would be a confident answer that the evidence does not support — which is the
    failure this project exists to study.
  </p>
  {panel('It will not score or rank a company', '<p>There is no composite index, no league table and no risk grade. Self-reported environmental data arrives with inconsistent organisational boundaries and reporting methods; ranking it would convert that inconsistency into a number that looks authoritative and is not. Coverage counts on this site describe how much a company disclosed, never how well it performed.</p>')}
  {panel('It will not judge whether a claim is true', f'<p>Each of the {num(len(self.claims))} claims is recorded as its source states it, with the document behind it and whether that document is independent. {num(support.get("SELF_DECLARED", 0))} are self-declared. Deciding whether a self-declared claim is accurate would require evidence this instrument does not collect — and inferring it from the company&rsquo;s own document would reproduce the problem.</p>')}
  {panel('It will not infer a product footprint from company data', '<p>A company-level emissions or water figure cannot be divided down to a packaged product without allocation assumptions that the reports do not supply. No per-product carbon figure is published here, and a company certification is never attributed to a product unless the product&rsquo;s own source states it.</p>')}
  {panel('It will not connect companies to provinces', '<p>The Provincial Green Index is held as reference data with no link to the companies studied. The reports list legal entities rather than production sites, so such a link would mix facility addresses with registered offices and no reader could tell which row was which. The omission is recorded, along with the shape a defensible version would need.</p>')}
  {panel('It will not read a trend across PGI editions', '<p>VCCI rebuilt the indicator set between editions. A province showing a five-fold rise across two editions is mostly reporting a change in what was asked, so editions are displayed separately and never fitted into a direction.</p>')}
  {panel('It will not answer in prose', '<p>There is no chatbot over this data, and that is deliberate. A generated answer cannot carry the provenance guarantee the rest of the system is built on: it is not reproducible run to run, not diffable, and not something a test can gate. Fluent output under uncertainty is the mechanism of greenwashing, which makes it poor ground for an instrument built to examine it. A retrieval-only interface that returns stored rows with their citations and generates no prose remains legitimate, and is not called an assistant.</p>')}
</div>"""
        self.page(
            '/method/limits',
            'What this cannot tell you',
            'The scores, rankings, product footprints, inferred links and generated answers '
            'VietGreen deliberately does not produce — and the reasoning behind each refusal.',
            body,
            section='/method',
        )

    def quality(self):
        health = self.link_health
        rows = [
            [
                f'<th scope="row">{esc(outcome.replace("_", " ").lower())}</th>',
                f'<td class="num">{num(count)}</td>',
                f'<td>{esc({"REACHABLE": "Fetched directly, HTTP 200.", "MOVED_PATH": "Still reachable, but the publisher moved it within the same site.", "MOVED_HOST": "Still reachable at a different host.", "NOT_FOUND": "The document is no longer at the recorded address."}.get(outcome, "Recorded outcome."))}</td>',
            ]
            for outcome, count in sorted(health['outcomes'].items(), key=lambda kv: -kv[1])
        ]
        body = f"""<div class="wrap narrow">
  {breadcrumb([('Home', '/'), ('Method', '/method'), ('Citation health', None)])}
  <h1>Citation health</h1>
  <p class="lead">
    A citation that no longer resolves is a finding about the evidence, not a broken link on a
    website. All {num(health['total'])} product source URLs are fetched and the outcome
    recorded as a dated snapshot. Reaching a server is not the same as the cited material
    still being there: {num(health['moved_path'])} addresses answered with a different page,
    which is counted here as the citation having shifted, not as it holding.
  </p>
  <div class="stats">
    {stat(num(health['still_cited']) + ' of ' + num(health['total']), 'Still lead to the cited page', esc(human_date(health['checked_at'])))}
    {stat(num(health['reachable']), 'Fetched directly')}
    {stat(num(health['moved_path']), 'Answered at a different page')}
    {stat(num(health['failed']), 'No longer found')}
  </div>
  {table([('Outcome', False), ('Sources', True), ('What it means', False)], rows)}
  {note('The check makes live network requests, so it runs by hand rather than in continuous integration, and the snapshot is committed. Running it on a schedule would make the published dataset depend on the state of someone else&rsquo;s web server.')}
  {panel('Extraction review status', table([('Status', False), ('Observations', True)], [[f'<th scope="row">{esc(key.replace("_", " "))}</th>', f'<td class="num">{num(value)}</td>'] for key, value in sorted(self.review.items(), key=lambda kv: -kv[1])]), lead='Rows flagged for review are published with their flag rather than withheld, so the amount of uncertainty in the dataset is itself visible and countable.')}
</div>"""
        self.page(
            '/method/quality',
            'Citation health',
            f'All {num(health["total"])} source URLs in the VietGreen dataset, fetched and '
            'recorded as a dated snapshot — including the ones that moved or no longer '
            'resolve.',
            body,
            section='/method',
        )

    def about(self):
        body = f"""<div class="wrap narrow">
  {breadcrumb([('Home', '/'), ('About', None)])}
  <h1>About VietGreen</h1>
  <p class="lead">
    VietGreen is a research instrument over published Vietnamese sustainability disclosure. It
    holds {num(self.summary['observations'])} environmental observations from
    {num(len(self.reports))} company reports, {num(len(self.products))} products with their
    claims and certifications, and provincial governance data — each figure traced to the
    document and page it came from.
  </p>
  <p>
    It was built to test a narrow question: how much of what Vietnamese companies publish
    about their environmental performance can be followed back to a source, and what happens
    to the remainder. The answer is mostly in the negative results — that every product claim
    in the set is self-declared, that the national ecolabel covers a material none of these
    products use, that a provincial index cannot be read as a trend. Those results only count
    because the opposite was implemented first and came back empty.
  </p>
  {
            panel(
                'Who it is for',
                '''<ul class="plain">
    <li><strong>Researchers and journalists</strong> — every row cites its report and page, every table downloads as CSV, and the figures a page states are computed from the data rather than written into the prose.</li>
    <li><strong>People checking a product</strong> — the claims section shows what stands behind a green label without telling you what to buy.</li>
    <li><strong>Sustainability and reporting teams</strong> — what peers disclose, in what detail, and how well their own citations hold up.</li>
  </ul>''',
            )
        }
  {
            panel(
                'How it is built',
                f'''<p>A Python data layer loads {num(len(self.db.ORDER))} validated tables, a small API serves them, and this public site plus a {num(self.summary['observations'])}-row dashboard are pre-rendered as static files. There is no database and no server-side code behind the deployed site — every response was computed by the same functions that serve it live, then written to a file.</p>
  <p>Generated tables are rebuilt by deterministic builders and continuous integration fails if a rebuild changes a single byte, so the published data and the code that produces it cannot drift apart.</p>''',
            )
        }
  {
            panel(
                'Scope',
                '''<p>Of six modules in the originating vision document, four are addressed and two are formally withdrawn on methodological grounds: a consumption observatory, which needs consumer-side data this method cannot obtain, and a conversational assistant, which cannot carry the provenance guarantee. Both are withdrawn rather than deferred.</p>''',
            )
        }
  <p class="more"><a class="btn" href="/explore/downloads">Download the data</a> <a class="btn btn-ghost" href="/method/limits">Read the limits</a></p>
</div>"""
        self.page(
            '/about',
            'About',
            'VietGreen is a provenance-first research instrument over published Vietnamese '
            'sustainability disclosure — what it holds, who it is for, and how it is built.',
            body,
            section='/about',
        )

    def not_found(self):
        body = """<div class="wrap narrow">
  <h1>Not found</h1>
  <p class="lead">That address does not exist on this site.</p>
  <p class="more">
    <a class="btn" href="/">Home</a>
    <a class="btn btn-ghost" href="/explore">Explore the data</a>
    <a class="btn btn-ghost" href="/check">Check a label</a>
  </p>
</div>"""
        self.page('/404', 'Not found', 'That address does not exist on this site.', body)

    # ---------------------------------------------------------------- search index

    def search_index(self):
        """Only things that are a real page. A result that leads nowhere is worse than none."""
        entries = []
        for company in self.companies:
            stats = self.company_stats.get(company['company_id'], {})
            entries.append(
                {
                    'n': company['company_name'],
                    'u': f'/explore/companies/{company["company_id"]}',
                    't': 'Company',
                    's': f'{stats.get("observations", 0):,} observations',
                }
            )
        for product in self.products:
            entries.append(
                {
                    'n': product['product_name'],
                    'u': f'/explore/products/{product["product_id"]}',
                    't': 'Product',
                    's': self.company_by_id[product['company_id']]['company_name'],
                }
            )
        for claim in self.claims:
            product = self.product_by_id[claim['product_id']]
            entries.append(
                {
                    'n': claim['claim_text'][:90],
                    'u': f'/check/claims/{claim["claim_id"]}',
                    't': 'Claim',
                    's': product['product_name'],
                }
            )
        for metric in self.metrics:
            entries.append(
                {
                    'n': metric['metric_name_vi'],
                    'u': f'/explore/metrics#{metric["metric_id"]}',
                    't': 'Metric',
                    's': metric['category'] or 'Not classified',
                }
            )
        seen = set()
        for row in self.pgi:
            if row['province_id'] in seen:
                continue
            seen.add(row['province_id'])
            entries.append(
                {
                    'n': row['province_name'],
                    'u': '/explore/provinces',
                    't': 'Province',
                    's': row['region_en'],
                }
            )
        for cert in self.certifications:
            entries.append(
                {
                    'n': cert['certification_name'],
                    'u': '/check/labels',
                    't': 'Certification',
                    's': cert['certification_type'],
                }
            )
        return entries

    def sitemap(self):
        urls = ''.join(
            f'<url><loc>{html.escape(self.base_url + (p["path"] if p["path"] != "/" else "/"))}</loc>'
            f'<priority>{"1.0" if p["path"] == "/" else "0.8" if p["path"].count("/") == 1 else "0.6"}</priority></url>'
            for p in self.pages
            if p['path'] != '/404'
        )
        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f'{urls}</urlset>\n'
        )

    def robots(self):
        # /app/ is the hash-routed dashboard: one document for every route, so a crawler can
        # only ever index it as a single untitled page. The public pages above are the
        # indexable twin of exactly that content.
        #
        # /data/ holds the pre-rendered API payloads, which are machinery rather than pages --
        # except the CSV exports, which are the published dataset and the thing a researcher
        # should be able to find. The more specific Allow wins on longest-match.
        return (
            'User-agent: *\n'
            'Allow: /\n'
            'Allow: /data/export/\n'
            'Disallow: /app/\n'
            'Disallow: /data/\n\n'
            f'Sitemap: {self.base_url}/sitemap.xml\n'
        )


def build(out, db, server, insights, base_url):
    """Write every public page, plus robots.txt and sitemap.xml. Returns the page count."""
    site = Site(db, server, insights, base_url)
    pages = site.build_all()
    for page in pages:
        if page['path'] == '/404':
            target = out / '404.html'
        elif page['path'] == '/':
            target = out / 'index.html'
        else:
            target = out / page['path'].strip('/') / 'index.html'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(site.render(page), encoding='utf-8')
    (out / 'sitemap.xml').write_text(site.sitemap(), encoding='utf-8')
    (out / 'robots.txt').write_text(site.robots(), encoding='utf-8')
    return site, len(pages)
