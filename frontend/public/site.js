'use strict';
// Search for /explore. The only JavaScript on the public site: every page renders complete
// without it, and this adds one convenience rather than carrying the content.
//
// It is deliberately NOT an /api/metrics client. static-api.js reimplements SQL and is held
// to it row-for-row by test_static_parity.py; nothing here goes near that contract. This
// searches a small pre-rendered index of pages that exist, so a result can never lead nowhere.

(function () {
  const input = document.getElementById('q');
  const results = document.getElementById('results');
  if (!input || !results) return;

  // Vietnamese is typed both ways. Someone searching "nuoc thai" means "nước thải", and
  // someone searching "Dong Thap" means "Đồng Tháp", so both sides are folded to bare
  // letters before comparison: NFD splits the diacritic off as a combining mark, which the
  // range below removes. Đ/đ has no decomposition and is replaced by hand.
  const fold = (text) =>
    String(text)
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/đ/g, 'd')
      .replace(/Đ/g, 'D')
      .toLowerCase();

  let index = null;
  let pending = null;

  async function load() {
    if (!index) {
      const response = await fetch('/data/search-index.json');
      if (!response.ok) throw Error('index unavailable');
      index = (await response.json()).map((entry) => ({
        ...entry,
        f: fold(entry.n + ' ' + entry.s),
      }));
    }
    return index;
  }

  function render(entries, query) {
    if (!query) {
      results.innerHTML = '';
      return;
    }
    if (!entries.length) {
      results.innerHTML =
        '<p class="r-none">Nothing in the dataset matches that. The dataset covers 7 companies ' +
        'and their published reports — an absent name is not a finding about the company.</p>';
      return;
    }
    results.innerHTML = entries
      .map(
        (entry) =>
          '<a href="' +
          entry.u +
          '"><span class="r-type">' +
          entry.t +
          '</span><span class="r-name" lang="vi">' +
          entry.n.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]) +
          '</span><span class="r-sub">' +
          entry.s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]) +
          '</span></a>',
      )
      .join('');
  }

  async function search() {
    const query = fold(input.value.trim());
    if (!query) {
      render([], '');
      return;
    }
    let entries;
    try {
      entries = await load();
    } catch (e) {
      results.innerHTML = '<p class="r-none">Search index could not be loaded.</p>';
      return;
    }
    // Starts-with before contains, so typing a company name puts the company first.
    const starts = entries.filter((entry) => entry.f.startsWith(query));
    const contains = entries.filter(
      (entry) => !entry.f.startsWith(query) && entry.f.includes(query),
    );
    render(starts.concat(contains).slice(0, 12), query);
  }

  input.addEventListener('input', () => {
    clearTimeout(pending);
    pending = setTimeout(search, 120);
  });
  input.form.addEventListener('submit', (event) => {
    event.preventDefault();
    search();
  });
})();
