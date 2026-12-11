#!/usr/bin/env python3
"""Check whether the URLs in dim_source still resolve, and record the result.

Every environmental claim in this dataset rests on a cited source, and every one of those
citations is a URL on a company's own website. A URL is not a durable record: pages are
rewritten, product lines are retired, and a 'sustainability' page can quietly become a
redirect to a homepage. Until now nothing recorded whether the evidence a claim points at is
still there, or when anyone last looked.

This writes ``fact_source_check`` -- one row per dim_source row, replaced on each run, the
same latest-snapshot shape ``fact_product_verification`` uses.

What a REACHABLE result does and does not mean
-----------------------------------------------
It means the URL answered. It does **not** mean the claim is still supported by what is now
at that address: a product page can return 200 long after the sustainability wording has been
edited out. Proving continued support needs content comparison, which this does not attempt.
The column is called ``reachable`` rather than ``verified`` for that reason, and REDIRECTED is
kept separate from REACHABLE precisely because a silent redirect to a homepage is the usual
way a citation rots while still returning 200.

Why this is not in CI
---------------------
It makes real network requests, so its output depends on the state of eleven third-party
websites at the moment it runs. It is not reproducible and must never be wired into the
``git diff --exit-code -- backend/data/`` gate the way build_seed.py is. Run it deliberately,
read the diff, and commit the snapshot.

    python backend/tools/check_source_links.py            # check all, write the snapshot
    python backend/tools/check_source_links.py --dry-run  # check, print, write nothing
    python backend/tools/check_source_links.py --limit 5  # first 5 only, for a smoke test
"""

import argparse
import csv
import io
import ssl
import sys
import time
import urllib.error
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

DATA = Path(__file__).resolve().parent.parent / 'data'
OUTPUT = 'fact_source_check'

FIELDS = (
    'source_check_id',
    'source_id',
    'checked_at',
    'outcome',
    'reachable',
    'http_status',
    'final_url',
    'content_type',
    'detail',
)

# The same identifying agent backend/pipeline/processing.py uses for evidence capture. We
# keep identifying ourselves honestly rather than impersonating a browser.
#
# Accept is not optional padding. urllib sends no Accept header at all, and SABECO's WAF
# answers a request without one with 403 -- which this tool would otherwise have recorded as
# eight unreachable sources when curl reaches every one of them with this exact user agent.
# A missing Accept header is a malformed request on our side, not evidence that has gone.
HEADERS = {
    'User-Agent': 'VietGreenResearch/1.0 (evidence capture)',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9,vi;q=0.8',
}
TIMEOUT = 30
# Enough to confirm a body exists without pulling whole PDFs over the wire.
PROBE_BYTES = 2048
# Courtesy gap between two requests to the same host. Hosts are interleaved, so in practice
# most requests wait less than this.
HOST_DELAY = 1.0

# Outcomes where the server answered, but not at the address the dataset cites.
MOVED = {'MOVED_HOST', 'MOVED_PATH'}


def ssl_context():
    """The platform trust store, falling back to certifi when there is not one.

    A python.org macOS build leaves both cafile and capath unset until its separate
    certificate installer is run, and then every https host fails verification -- which would
    be recorded here as 49 unreachable sources rather than as the local misconfiguration it
    is. The Debian-based images already have a store and are unaffected.

    Note what this does *not* do: verification is never disabled. A tool whose entire job is
    confirming that evidence is still where a citation says it is must not skip the one check
    that proves it reached the right server.
    """
    paths = ssl.get_default_verify_paths()
    if paths.cafile or paths.capath:
        return ssl.create_default_context()
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


def default_opener(request, timeout):
    return urlopen(request, timeout=timeout, context=ssl_context())


def classify(source_url, final_url, status):
    """One of six outcomes. The two 'moved' cases are kept apart on purpose.

    A host-only move is a site migration: the same document is still at the same path, and
    the citation still leads to the evidence. A path move is not -- the cited page is gone
    and the site is resolving the old address to something else, which may or may not still
    carry the claim. Collapsing both into one 'redirected' bucket would overstate the first
    and understate the second.
    """
    if status in (404, 410):
        return 'NOT_FOUND'
    if status >= 500:
        return 'SERVER_ERROR'
    if status >= 400:
        return 'UNREACHABLE'
    before, after = urlparse(source_url), urlparse(final_url)
    if _path(before) != _path(after):
        return 'MOVED_PATH'
    if _host(before) != _host(after):
        return 'MOVED_HOST'
    return 'REACHABLE'


def _host(parts):
    return parts.netloc.lower().removeprefix('www.')


def _path(parts):
    # %-escaping and a trailing slash are not a move; the path itself is.
    return unquote(parts.path).rstrip('/')


def check_url(url, opener=default_opener):
    """Return (outcome, http_status, final_url, content_type, detail) for one URL.

    Never raises for an unreachable host: an unreachable source is a finding to record, not
    an error that should abort the run.
    """
    if urlparse(url).scheme not in ('http', 'https'):
        return 'UNREACHABLE', '', '', '', 'Only HTTP(S) source URLs are supported'
    request = Request(url, headers=HEADERS)
    try:
        with opener(request, timeout=TIMEOUT) as response:
            final_url = response.geturl()
            status = getattr(response, 'status', None) or response.getcode()
            content_type = response.headers.get('Content-Type', '').split(';')[0].strip()
            body = response.read(PROBE_BYTES)
        outcome = classify(url, final_url, status)
        detail = '' if body else 'Response body is empty'
        return outcome, str(status), final_url, content_type, detail
    except urllib.error.HTTPError as error:
        # An HTTP error response is still an answer: keep its status and classify it.
        content_type = (
            error.headers.get('Content-Type', '').split(';')[0].strip() if error.headers else ''
        )
        return (
            classify(url, url, error.code),
            str(error.code),
            error.geturl() or url,
            content_type,
            f'HTTP {error.code} {error.reason}',
        )
    except urllib.error.URLError as error:
        return 'UNREACHABLE', '', '', '', f'{type(error.reason).__name__}: {error.reason}'
    except Exception as error:  # socket timeouts, bad redirects, malformed responses
        return 'UNREACHABLE', '', '', '', f'{type(error).__name__}: {error}'


def read_sources():
    with io.open(DATA / 'dim_source.csv', encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def check_all(sources, opener=default_opener, sleep=time.sleep, now=None):
    """Check every source, pausing between repeat visits to the same host."""
    checked_at = (now or datetime.now(timezone.utc)).replace(microsecond=0).isoformat()
    last_seen = defaultdict(float)
    rows = []
    for number, source in enumerate(sources, start=1):
        host = urlparse(source['source_url']).netloc.lower()
        waited = time.monotonic() - last_seen[host]
        if last_seen[host] and waited < HOST_DELAY:
            sleep(HOST_DELAY - waited)
        outcome, status, final_url, content_type, detail = check_url(source['source_url'], opener)
        last_seen[host] = time.monotonic()
        rows.append(
            {
                'source_check_id': 'SCHK%04d' % number,
                'source_id': source['source_id'],
                'checked_at': checked_at,
                'outcome': outcome,
                # Did the server answer at all. Whether it answered with the cited document
                # is what `outcome` says -- see classify().
                'reachable': 'true' if outcome in MOVED | {'REACHABLE'} else 'false',
                'http_status': status,
                # Only worth recording when the address actually moved.
                'final_url': final_url if outcome in MOVED else '',
                'content_type': content_type,
                'detail': detail,
            }
        )
    return rows


def write(rows):
    with io.open(DATA / (OUTPUT + '.csv'), 'w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(FIELDS))
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--dry-run', action='store_true', help='check and report, write nothing')
    parser.add_argument('--limit', type=int, help='check only the first N sources')
    args = parser.parse_args(argv)

    sources = read_sources()
    if args.limit:
        sources = sources[: args.limit]
    print(f'checking {len(sources)} sources...', flush=True)
    rows = check_all(sources)

    by_outcome = defaultdict(int)
    for row in rows:
        by_outcome[row['outcome']] += 1
    print()
    for outcome in sorted(by_outcome):
        print(f'  {outcome:<14} {by_outcome[outcome]:3d}')
    problems = [r for r in rows if r['outcome'] != 'REACHABLE']
    if problems:
        print(f'\n  {len(problems)} source(s) need a look:')
        url = {s['source_id']: s['source_url'] for s in sources}
        for row in problems:
            print(f'    {row["source_id"]}  {row["outcome"]:<12} {url[row["source_id"]][:72]}')
            if row['final_url']:
                print(f'                -> {row["final_url"][:72]}')
            if row['detail']:
                print(f'                {row["detail"][:72]}')
    if args.dry_run or args.limit:
        print(
            '\nnothing written'
            + (
                ' (--limit is a smoke test, not a full snapshot)'
                if args.limit and not args.dry_run
                else ''
            )
        )
        return 0
    write(rows)
    print(f'\nwrote {DATA / (OUTPUT + ".csv")}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
