// The strict bilingual rule is only a rule if something enforces it. This asserts that the
// two locales are exact mirrors -- every key, every coded vocabulary -- so a string added to
// one language and forgotten in the other fails the build instead of shipping as a sentence
// in the wrong language on an otherwise translated page.
const assert = require('node:assert');
const path = require('node:path');

global.window = undefined;
require(path.join(__dirname, '..', 'i18n.js'));
const I18N = globalThis.VG_I18N;

const missing = (a, b) => a.filter((k) => !b.includes(k));

// 1. Same keys in both locales.
const vi = Object.keys(I18N.STRINGS.vi).sort();
const en = Object.keys(I18N.STRINGS.en).sort();
assert.deepStrictEqual(missing(vi, en), [], 'keys present in vi but missing from en');
assert.deepStrictEqual(missing(en, vi), [], 'keys present in en but missing from vi');
assert.ok(vi.length > 100, 'catalogue looks truncated');

// 2. Same coded values in both locales, for every domain.
for (const domain of Object.keys(I18N.CODES)) {
  const a = Object.keys(I18N.CODES[domain].vi).sort();
  const b = Object.keys(I18N.CODES[domain].en).sort();
  assert.deepStrictEqual(missing(a, b), [], `${domain}: codes in vi but not en`);
  assert.deepStrictEqual(missing(b, a), [], `${domain}: codes in en but not vi`);
}

// 3. No value is left empty, and no Vietnamese string is accidentally identical to its
//    English counterpart -- except where that is genuinely correct (proper nouns, units,
//    and the language switcher, which names the OTHER language in its own words).
const SAME_BY_DESIGN = new Set(['lang.vi', 'lang.en', 'lang.switchTo', 'lang.label']);
const identical = [];
for (const key of vi) {
  assert.ok(I18N.STRINGS.vi[key], `vi.${key} is empty`);
  assert.ok(I18N.STRINGS.en[key], `en.${key} is empty`);
  if (I18N.STRINGS.vi[key] === I18N.STRINGS.en[key] && !SAME_BY_DESIGN.has(key)) {
    identical.push(key);
  }
}
assert.deepStrictEqual(identical, [], 'these keys were never actually translated');

// 4. Placeholders must survive translation: {value} missing from one side means the other
//    language silently drops a number.
for (const key of vi) {
  const ph = (s) => (String(s).match(/\{(\w+)\}/g) || []).sort();
  assert.deepStrictEqual(
    ph(I18N.STRINGS.vi[key]),
    ph(I18N.STRINGS.en[key]),
    `${key}: placeholders differ between locales`,
  );
}

// 5. A missing key must be loud, never a fallback into the other language.
I18N.setLocale('vi');
assert.strictEqual(I18N.t('definitely.not.a.key'), 'definitely.not.a.key');

// 6. An unlisted coded value returns the raw value, not an invented English phrase.
assert.strictEqual(I18N.code('review_status', 'brand_new_code'), 'brand_new_code');
assert.strictEqual(I18N.code('review_status', 'needs_review'), 'Cần rà soát');
I18N.setLocale('en');
assert.strictEqual(I18N.code('review_status', 'needs_review'), 'Needs review');

console.log(
  `i18n OK — ${vi.length} keys x 2 locales, ${Object.keys(I18N.CODES).length} coded vocabularies`,
);
