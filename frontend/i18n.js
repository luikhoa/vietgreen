// Bilingual support for the dashboard. Classic script, no build step, no dependencies --
// loaded before app.js so `t` and `code` exist by the time any render runs.
//
// The strict rule this file exists to enforce: when the interface is Vietnamese, every word
// of chrome is Vietnamese, and when it is English, every word of chrome is English. There is
// no silent fallback to the other language -- a missing key renders the key itself, loudly,
// so it shows up the moment a page is opened rather than hiding as plausible prose.
//
// What is NOT translated, deliberately:
//   * Proper names -- companies, brands, member entities, facilities, report titles.
//     "Vinamilk", "Thuc_Pham_Sua_TH_JSC" and "Báo cáo Phát triển Bền vững TH 2025" are what
//     they are in both languages.
//   * metric_name_vi, and the as-published source_metric_name_vi on an evidence row. The
//     English interface shows dim_metric.metric_name_en, which is an editorial translation
//     recorded as such; the evidence dialog always shows the original alongside it.
//   * Units (kWh, GJ, m3, tonneCO2e) and QCVN standard codes.

(function (global) {
  'use strict';

  const LOCALES = ['vi', 'en'];
  const DEFAULT_LOCALE = 'vi'; // Vietnamese is canonical

  // --- coded vocabularies -------------------------------------------------------------
  // These replace displayCode()'s runtime humanisation of snake_case. That trick could only
  // ever produce English, and it produced it by accident of the identifier's spelling, so a
  // value nobody had listed still rendered as English words in a Vietnamese page. Every
  // enumerated value the data actually contains is listed here, measured from backend/data.
  const CODES = {
    review_status: {
      vi: {
        extracted: 'Đã trích xuất',
        needs_review: 'Cần rà soát',
        not_reported: 'Không công bố',
      },
      en: {
        extracted: 'Extracted',
        needs_review: 'Needs review',
        not_reported: 'Not reported',
      },
    },
    measurement_type: {
      vi: {
        actual: 'Số thực tế',
        target: 'Mục tiêu',
        capacity: 'Công suất thiết kế',
        saving: 'Lượng tiết kiệm',
        annualized_saving: 'Lượng tiết kiệm quy năm',
        design_requirement: 'Yêu cầu thiết kế',
        narrative: 'Mô tả bằng lời',
        neutralization: 'Lượng trung hoà',
        reported_increase: 'Mức tăng được công bố',
        reported_reduction: 'Mức giảm được công bố',
      },
      en: {
        actual: 'Actual',
        target: 'Target',
        capacity: 'Design capacity',
        saving: 'Saving',
        annualized_saving: 'Annualised saving',
        design_requirement: 'Design requirement',
        narrative: 'Narrative',
        neutralization: 'Neutralisation',
        reported_increase: 'Reported increase',
        reported_reduction: 'Reported reduction',
      },
    },
    value_qualifier: {
      vi: {
        eq: 'Bằng đúng',
        approx: 'Xấp xỉ',
        gt: 'Lớn hơn',
        gte: 'Lớn hơn hoặc bằng',
        not_reported: 'Không công bố',
      },
      en: {
        eq: 'Exactly',
        approx: 'Approximately',
        gt: 'Greater than',
        gte: 'Greater than or equal to',
        not_reported: 'Not reported',
      },
    },
    extraction_method: {
      vi: {
        numeric_table: 'Bảng số',
        table_text: 'Lớp văn bản của bảng',
        table_geometry: 'Toạ độ cột của bảng',
        table_render: 'Bảng dựng lại từ ảnh',
        image_table_verified: 'Bảng ảnh, đã đối chiếu',
        chart_label: 'Nhãn trên biểu đồ',
        narrative: 'Văn bản mô tả',
      },
      en: {
        numeric_table: 'Numeric table',
        table_text: "Table's text layer",
        table_geometry: "Table's column geometry",
        table_render: 'Table rendered from image',
        image_table_verified: 'Image table, verified',
        chart_label: 'Chart label',
        narrative: 'Narrative text',
      },
    },
    report_type: {
      vi: { AR: 'Báo cáo thường niên', SR: 'Báo cáo phát triển bền vững' },
      en: { AR: 'Annual report', SR: 'Sustainability report' },
    },
    category: {
      vi: {
        energy: 'Năng lượng',
        water: 'Nước',
        waste: 'Chất thải',
        ghg: 'Khí nhà kính',
        air_emissions: 'Phát thải khí',
        circularity: 'Kinh tế tuần hoàn',
        certification: 'Chứng nhận',
        monitoring: 'Quan trắc',
        production: 'Sản xuất',
        mining_waste: 'Chất thải khai khoáng',
      },
      en: {
        energy: 'Energy',
        water: 'Water',
        waste: 'Waste',
        ghg: 'Greenhouse gas',
        air_emissions: 'Air emissions',
        circularity: 'Circularity',
        certification: 'Certification',
        monitoring: 'Monitoring',
        production: 'Production',
        mining_waste: 'Mining waste',
      },
    },
    link_outcome: {
      vi: {
        REACHABLE: 'Liên kết còn truy cập được',
        MOVED_HOST: 'Đổi tên miền, vẫn đúng trang',
        MOVED_PATH: 'Trang được trích dẫn không còn ở địa chỉ này',
        NOT_FOUND: 'Liên kết đã hỏng',
        SERVER_ERROR: 'Máy chủ nguồn báo lỗi',
        UNREACHABLE: 'Không kết nối được tới nguồn',
      },
      en: {
        REACHABLE: 'Link resolves',
        MOVED_HOST: 'Site moved, same page',
        MOVED_PATH: 'Cited page no longer at this address',
        NOT_FOUND: 'Link is dead',
        SERVER_ERROR: 'Source server erroring',
        UNREACHABLE: 'Could not reach source',
      },
    },
    support_level: {
      vi: {
        SELF_DECLARED: 'Doanh nghiệp tự công bố',
        THIRD_PARTY: 'Bên thứ ba công bố',
      },
      en: {
        SELF_DECLARED: "Company's own publication",
        THIRD_PARTY: 'Independent publication',
      },
    },
    evidence_level: {
      vi: {
        NO_PRODUCT_GREEN_EVIDENCE: 'Không có bằng chứng môi trường ở cấp sản phẩm',
        TECHNICAL_PRODUCT_ONLY: 'Chỉ có thông tin kỹ thuật của sản phẩm',
      },
      en: {
        NO_PRODUCT_GREEN_EVIDENCE: 'No product-level environmental evidence',
        TECHNICAL_PRODUCT_ONLY: 'Technical product information only',
      },
    },
    source_role: {
      vi: { PRIMARY: 'Nguồn chính', SECONDARY: 'Nguồn phụ' },
      en: { PRIMARY: 'Primary source', SECONDARY: 'Secondary source' },
    },
    quality_flag: {
      vi: {
        assured_indicator: 'Chỉ tiêu được đảm bảo',
        conflicting_publications: 'Các công bố mâu thuẫn nhau',
        different_reported_values: 'Giá trị công bố khác nhau',
        source_value_implausible: 'Giá trị nguồn không hợp lý',
        source_document_typo: 'Lỗi đánh máy trong tài liệu nguồn',
        truncated_number: 'Số bị cắt cụt',
        blank_in_source: 'Để trống trong nguồn',
        blank_or_not_reported: 'Để trống hoặc không công bố',
        dash_in_source: 'Dấu gạch ngang trong nguồn',
        missing_or_ambiguous_value: 'Thiếu hoặc không rõ giá trị',
        ambiguous_number_in_source: 'Số không rõ nghĩa trong nguồn',
        ambiguous_scope_headline_match: 'Phạm vi không rõ so với số nổi bật',
        ambiguous_wastewater_activity_unit: 'Đơn vị hoạt động nước thải không rõ',
        inconsistent_breakdown_in_source: 'Phân rã không nhất quán trong nguồn',
        site_sum_mismatch: 'Tổng theo cơ sở không khớp',
        source_arithmetic_mismatch: 'Phép tính trong nguồn không khớp',
        source_component_sum_mismatch: 'Tổng các thành phần không khớp',
        source_cng_unit_inconsistent: 'Đơn vị CNG không nhất quán',
        source_energy_unit_kw: 'Đơn vị năng lượng ghi bằng kW',
        nonstandard_ghg_unit: 'Đơn vị khí nhà kính phi chuẩn',
      },
      en: {
        assured_indicator: 'Externally assured indicator',
        conflicting_publications: 'Publications conflict',
        different_reported_values: 'Different reported values',
        source_value_implausible: 'Source value implausible',
        source_document_typo: 'Typo in the source document',
        truncated_number: 'Truncated number',
        blank_in_source: 'Blank in the source',
        blank_or_not_reported: 'Blank or not reported',
        dash_in_source: 'Dash in the source',
        missing_or_ambiguous_value: 'Missing or ambiguous value',
        ambiguous_number_in_source: 'Ambiguous number in the source',
        ambiguous_scope_headline_match: 'Scope ambiguous against the headline figure',
        ambiguous_wastewater_activity_unit: 'Wastewater activity unit ambiguous',
        inconsistent_breakdown_in_source: 'Inconsistent breakdown in the source',
        site_sum_mismatch: 'Site totals do not sum',
        source_arithmetic_mismatch: 'Arithmetic in the source does not agree',
        source_component_sum_mismatch: 'Components do not sum to the total',
        source_cng_unit_inconsistent: 'CNG unit inconsistent',
        source_energy_unit_kw: 'Energy reported in kW',
        nonstandard_ghg_unit: 'Non-standard greenhouse-gas unit',
      },
    },
  };

  let current = DEFAULT_LOCALE;

  // ?lang= wins (it makes a link shareable), then the viewer's stored choice, then the
  // document's own lang attribute, then Vietnamese. Storage can throw outright in a
  // private window or a thumbnailer, so every access is guarded.
  function detect() {
    let fromQuery = null;
    try {
      fromQuery = new URLSearchParams(global.location.search).get('lang');
    } catch (e) {
      fromQuery = null;
    }
    if (LOCALES.indexOf(fromQuery) >= 0) return fromQuery;
    try {
      const saved = global.localStorage.getItem('vietgreen:lang');
      if (LOCALES.indexOf(saved) >= 0) return saved;
    } catch (e) {
      /* storage unavailable */
    }
    const attr = global.document && global.document.documentElement.lang;
    if (LOCALES.indexOf(attr) >= 0) return attr;
    return DEFAULT_LOCALE;
  }

  function setLocale(next) {
    if (LOCALES.indexOf(next) < 0) return current;
    current = next;
    try {
      global.localStorage.setItem('vietgreen:lang', next);
    } catch (e) {
      /* storage unavailable */
    }
    if (global.document) global.document.documentElement.lang = next;
    return current;
  }

  // Interpolates {name} placeholders. Values are substituted raw: callers escape, exactly as
  // they already do for every other value they put into markup.
  function t(key, vars) {
    const table = STRINGS[current] || {};
    let out = Object.prototype.hasOwnProperty.call(table, key) ? table[key] : null;
    if (out === null) {
      if (global.console && global.console.warn) {
        global.console.warn('i18n: missing key "' + key + '" for locale ' + current);
      }
      return key; // loud, not a silent fallback to the other language
    }
    if (vars) {
      out = out.replace(/\{(\w+)\}/g, function (whole, name) {
        return Object.prototype.hasOwnProperty.call(vars, name) ? String(vars[name]) : whole;
      });
    }
    return out;
  }

  // A coded data value -> its label in the current locale. `domain` is a key of CODES.
  // An unlisted value returns `fallback` (default: the raw value), never an invented
  // English phrase built from the identifier's spelling.
  function code(domain, value, fallback) {
    const table = (CODES[domain] || {})[current] || {};
    if (value && Object.prototype.hasOwnProperty.call(table, value)) return table[value];
    if (fallback !== undefined) return fallback;
    return value || t('code.unknown');
  }

  // quality_flags is a ';'-separated list in the data; render each part.
  function codeList(domain, value, separator) {
    if (!value) return '';
    return String(value)
      .split(';')
      .filter(Boolean)
      .map(function (part) {
        return code(domain, part.trim());
      })
      .join(separator || ' · ');
  }

  // Static chrome in index.html carries data-i18n attributes rather than literal text, so
  // the shell is translated by the same catalogue as everything app.js renders. Without this
  // the sidebar, header and footer would stay English on a Vietnamese page -- exactly the
  // "one word left in the other language" failure the strict rule forbids.
  //   data-i18n           -> textContent
  //   data-i18n-aria      -> aria-label
  //   data-i18n-title     -> title attribute and <title>
  //   data-i18n-content   -> content attribute (meta description)
  //   data-i18n-placeholder -> placeholder
  function apply(root) {
    const scope = root || global.document;
    if (!scope || !scope.querySelectorAll) return;
    const set = (sel, fn) => {
      scope.querySelectorAll(sel).forEach((el) => fn(el, t(el.getAttribute(sel.slice(1, -1)))));
    };
    set('[data-i18n]', (el, v) => {
      el.textContent = v;
    });
    set('[data-i18n-aria]', (el, v) => el.setAttribute('aria-label', v));
    set('[data-i18n-title]', (el, v) => {
      if (el.tagName === 'TITLE') el.textContent = v;
      else el.setAttribute('title', v);
    });
    set('[data-i18n-content]', (el, v) => el.setAttribute('content', v));
    set('[data-i18n-placeholder]', (el, v) => el.setAttribute('placeholder', v));
  }

  const STRINGS = { vi: {}, en: {} };

  global.VG_I18N = {
    LOCALES: LOCALES,
    DEFAULT_LOCALE: DEFAULT_LOCALE,
    CODES: CODES,
    STRINGS: STRINGS,
    detect: detect,
    setLocale: setLocale,
    get locale() {
      return current;
    },
    t: t,
    code: code,
    codeList: codeList,
    apply: apply,
    define: function (locale, entries) {
      Object.assign(STRINGS[locale] || (STRINGS[locale] = {}), entries);
    },
  };
})(typeof window !== 'undefined' ? window : globalThis);

// --- string catalogue ----------------------------------------------------------------
// Keys are namespaced by role, not by page, so the same label cannot drift between two
// screens. Vietnamese first: it is the canonical locale and the English is written against
// it, not the other way round.
VG_I18N.define('vi', {
  'code.unknown': 'Không rõ',
  'code.unclassified': 'Chưa phân loại',
  'code.not_reported': 'Không công bố',
  'code.not_checked': 'Chưa kiểm tra',
  'code.not_recorded': 'Không ghi nhận',

  'nav.overview': 'Tổng quan',
  'nav.companies': 'Doanh nghiệp',
  'nav.products': 'Sản phẩm',
  'nav.claims': 'Tuyên bố xanh',
  'nav.sources': 'Nguồn trích dẫn',
  'nav.provinces': 'Chỉ số xanh cấp tỉnh',
  'nav.ecolabel': 'Nhãn sinh thái',
  'nav.downloads': 'Tải dữ liệu',
  'nav.notInRelease': 'Không có trong bản phát hành này',
  'nav.openMenu': 'Mở menu',
  'nav.closeMenu': 'Đóng menu',
  'nav.skip': 'Bỏ qua, tới nội dung chính',

  'lang.switchTo': 'English',
  'lang.label': 'Ngôn ngữ',
  'lang.vi': 'Tiếng Việt',
  'lang.en': 'English',

  'action.viewProfile': 'Xem hồ sơ',
  'action.exploreMetric': 'Khám phá chỉ số này',
  'action.downloadCsv': 'Tải CSV',
  'action.details': 'Chi tiết',
  'action.previous': 'Trước',
  'action.next': 'Sau',
  'action.openIndex': 'Mở chỉ mục',
  'action.browse': 'Duyệt bản ghi',
  'action.takeData': 'Lấy dữ liệu',
  'action.investigate': 'Tìm hiểu phát hiện này',
  'action.exploreCompanies': 'Khám phá doanh nghiệp',
  'action.exploreSources': 'Khám phá bản ghi nguồn',

  'filter.allCompanies': 'Tất cả doanh nghiệp',
  'filter.allIndustries': 'Tất cả ngành',
  'filter.allYears': 'Tất cả năm',
  'filter.allRegions': 'Tất cả vùng',
  'filter.allRecords': 'Tất cả bản ghi',
  'filter.allChanges': 'Tất cả thay đổi',
  'filter.allProducts': 'Tất cả sản phẩm',
  'filter.anySource': 'Mọi nguồn hậu thuẫn',
  'filter.hasClaims': 'Có tuyên bố',
  'filter.noClaims': 'Không có tuyên bố',
  'filter.byCompany': 'Lọc theo doanh nghiệp',
  'filter.byIndustry': 'Lọc theo ngành',
  'filter.byYear': 'Lọc theo năm',
  'filter.byRegion': 'Lọc theo vùng',
  'filter.byEvidence': 'Lọc theo bằng chứng',
  'filter.byPublisher': 'Lọc theo bên công bố nguồn hậu thuẫn',
  'filter.searchClaims': 'Tìm tuyên bố',
  'filter.searchCompanies': 'Tìm doanh nghiệp',
  'filter.searchMetrics': 'Tìm chỉ số',
  'filter.searchProducts': 'Tìm sản phẩm',
  'filter.searchSources': 'Tìm nguồn',
  'filter.fromYear': 'Từ năm',
  'filter.toYear': 'Đến năm',
  'filter.yearOrder': 'Hãy chọn năm bắt đầu trước năm kết thúc.',

  'col.company': 'Doanh nghiệp',
  'col.brand': 'Thương hiệu',
  'col.variant': 'Phiên bản',
  'col.packaging': 'Bao bì',
  'col.sizePack': 'Quy cách',
  'col.abv': 'Độ cồn (%)',
  'col.ingredients': 'Thành phần / nguyên liệu',
  'col.specifications': 'Thông số',
  'col.recordGrain': 'Cấp độ bản ghi',
  'col.observationId': 'Mã quan sát',
  'col.measurementType': 'Loại số liệu',
  'col.originalValue': 'Giá trị gốc',
  'col.sourceUnit': 'Đơn vị gốc',
  'col.pdfPage': 'Trang PDF',
  'col.printedPage': 'Trang in',
  'col.sourceDate': 'Ngày nguồn',
  'col.qualityFlags': 'Cờ chất lượng',
  'col.selectionRule': 'Quy tắc chọn',
  'col.reviewStatus': 'Trạng thái rà soát',
  'col.verifiedOn': 'Kiểm tra ngày',
  'col.verificationStatus': 'Trạng thái kiểm tra',
  'col.category': 'Nhóm chỉ số',
  'col.observations': 'Số quan sát',
  'col.metrics': 'Chỉ số',
  'col.products': 'Sản phẩm',
  'col.companies': 'Doanh nghiệp',
  'col.citedSources': 'Nguồn được trích dẫn',
  'col.greenClaims': 'Tuyên bố xanh',
  'col.indexComponent': 'Chỉ số hoặc hợp phần',
  'col.pgiEdition': 'Kỳ công bố PGI',

  'empty.noData': 'Không có dữ liệu',
  'empty.noResults': 'Không tìm thấy kết quả.',
  'empty.recordNotFound': 'Không tìm thấy bản ghi.',
  'empty.noObservations': 'Chưa ghi nhận quan sát nào.',
  'empty.noObservationsMatch': 'Không có quan sát nào khớp với bộ lọc này.',
  'empty.noClaims': 'Chưa ghi nhận tuyên bố nào.',
  'empty.noProductClaims': 'Sản phẩm này chưa có tuyên bố nào.',
  'empty.noClaimsMatch':
    'Không có tuyên bố nào khớp với bộ lọc này. Xoá bộ lọc để xem toàn bộ tuyên bố trong tập dữ liệu.',
  'empty.noClaimSource':
    'Chưa có nguồn nào trong tập dữ liệu được nối với tuyên bố này. Tuyên bố được ghi nhận; phần hậu thuẫn thì chưa.',
  'empty.noSourceLinked': 'Chưa nối nguồn',
  'empty.noSourceUrl': 'Không có URL nguồn',
  'empty.noSources': 'Không có nguồn nào.',
  'empty.noSourceChecked': 'Chưa có nguồn nào được kiểm tra liên kết.',
  'empty.noCertifications': 'Không có chứng nhận nào trong tập dữ liệu.',
  'empty.noAwards': 'Chưa ghi nhận giải thưởng nào.',
  'empty.noReports': 'Chưa ghi nhận báo cáo nào.',
  'empty.noReportingYears': 'Chưa ghi nhận năm báo cáo',
  'empty.noPhotograph': 'Không có ảnh',
  'empty.noProvincialData': 'Không có dữ liệu cấp tỉnh.',
  'empty.noEcolabel': 'Chưa nạp sổ đăng ký nhãn sinh thái quốc gia.',
  'empty.noCompanyEvidence': 'Chưa thu thập được bằng chứng tự động cho doanh nghiệp này.',
  'empty.noProductEvidence':
    'Tập dữ liệu không có chỉ số môi trường ở cấp sản phẩm. Số liệu cấp doanh nghiệp không được dùng để suy ra số liệu sản phẩm.',
  'empty.noMetricsForCompany': 'Doanh nghiệp này chưa có chỉ số nào được ghi nhận.',
  'empty.noObservationsForMetric': 'Chỉ số này chưa có quan sát nào.',
  'empty.noProductSources': 'Chưa ghi nhận nguồn sản phẩm nào.',
  'empty.noFindingsMatch': 'Không có phát hiện nào khớp với bộ lọc này. Hãy thử lựa chọn khác.',
  'empty.scopeNotRecorded': 'Không ghi nhận phạm vi',
  'empty.boundaryNotRecorded': 'Không ghi nhận ranh giới',
  'empty.unitNotRecorded': 'Không ghi nhận đơn vị',
  'empty.reportNotRecorded': 'Không ghi nhận báo cáo',

  'error.couldNotLoad': 'Không tải được dữ liệu',
  'error.couldNotConnect': 'Không kết nối được tới dữ liệu',
  'error.findingsUnavailable': 'Không có phát hiện nào',
  'error.findingsFailed': 'Không tải được phát hiện. Vui lòng thử lại.',
  'error.seriesFailed': 'Không tải được chuỗi số liệu này. Hãy thử lựa chọn khác.',
  'error.insightsFailed': 'Không tải được phần phân tích. Hãy xem trực tiếp các quan sát bên dưới.',

  'chart.title': 'Diễn biến chỉ số',
  'chart.lead': 'Chọn một chuỗi cùng đơn vị và cùng phạm vi. Các giá trị không được cộng gộp.',
  'chart.selectMetric': 'Chọn chỉ số cho biểu đồ',
  'chart.selectScope': 'Chọn phạm vi cho biểu đồ',
  'chart.noSeries': 'Không có chuỗi số liệu nào.',
  'chart.noQualifying': 'Không có giá trị duy nhất nào đủ điều kiện vẽ. Xem bảng quan sát.',
  'chart.noTrend': 'Không có chuỗi liên tiếp, so sánh được để vẽ xu hướng.',
  'chart.axisFrom':
    'Trục giá trị bắt đầu từ {value} {unit}, không phải từ 0, để thấy rõ biến động giữa các năm.',
  'chart.points': '{points} điểm chính xác trong chuỗi này',
  'chart.omitted':
    '{excluded} quan sát bị loại (thiếu, ước lượng, có dấu bất đẳng thức, hoặc một năm có nhiều hơn một giá trị)',
  'chart.unitKept': 'Giữ nguyên đơn vị: {unit}.',
  'chart.gapMeaning':
    'Chỗ đứt của đường biểu diễn là năm doanh nghiệp không công bố số liệu; khoảng trống được giữ nguyên, không nội suy.',
  'chart.targetsKept': 'Mục tiêu tương lai, nếu có, nằm trong loại số liệu đã chọn.',
  'chart.yoy': '{pct} so với {year}',

  'label.increase': 'Tăng',
  'label.decrease': 'Giảm',
  'label.noChange': 'Không đổi',
  'label.selfPublished': 'Tự công bố',
  'label.independent': 'Bên thứ ba công bố',
  'label.citedPageStillThere': 'Trang trích dẫn vẫn còn',
  'label.citedPageMoved': 'Trang trích dẫn đã chuyển',
  'label.nothingAtAddress': 'Không còn gì ở địa chỉ đó',
  'label.urlsChecked': 'URL đã kiểm tra',
  'label.citationHealth': 'Tình trạng trích dẫn',
  'label.validTo': 'Có hiệu lực đến',
  'label.reporting': 'Kỳ báo cáo',
  'label.descoped': 'Đã loại khỏi phạm vi',
  'label.partial': 'Một phần',
});

VG_I18N.define('en', {
  'code.unknown': 'Unknown',
  'code.unclassified': 'Unclassified',
  'code.not_reported': 'Not reported',
  'code.not_checked': 'Not checked',
  'code.not_recorded': 'Not recorded',

  'nav.overview': 'Overview',
  'nav.companies': 'Companies',
  'nav.products': 'Products',
  'nav.claims': 'Green claims',
  'nav.sources': 'Cited sources',
  'nav.provinces': 'Provincial Green Index',
  'nav.ecolabel': 'Ecolabel register',
  'nav.downloads': 'Take the data',
  'nav.notInRelease': 'Not in this release',
  'nav.openMenu': 'Open menu',
  'nav.closeMenu': 'Close menu',
  'nav.skip': 'Skip to content',

  'lang.switchTo': 'Tiếng Việt',
  'lang.label': 'Language',
  'lang.vi': 'Tiếng Việt',
  'lang.en': 'English',

  'action.viewProfile': 'View profile',
  'action.exploreMetric': 'Explore this metric',
  'action.downloadCsv': 'Download CSV',
  'action.details': 'Details',
  'action.previous': 'Previous',
  'action.next': 'Next',
  'action.openIndex': 'Open the index',
  'action.browse': 'Browse the record',
  'action.takeData': 'Take the data',
  'action.investigate': 'Investigate this finding',
  'action.exploreCompanies': 'Explore companies',
  'action.exploreSources': 'Explore source records',

  'filter.allCompanies': 'All companies',
  'filter.allIndustries': 'All industries',
  'filter.allYears': 'All years',
  'filter.allRegions': 'All regions',
  'filter.allRecords': 'All records',
  'filter.allChanges': 'All changes',
  'filter.allProducts': 'All products',
  'filter.anySource': 'Any backing source',
  'filter.hasClaims': 'Has claims',
  'filter.noClaims': 'No claims',
  'filter.byCompany': 'Filter by company',
  'filter.byIndustry': 'Filter by industry',
  'filter.byYear': 'Filter by year',
  'filter.byRegion': 'Filter by region',
  'filter.byEvidence': 'Filter by evidence',
  'filter.byPublisher': 'Filter by who published the backing source',
  'filter.searchClaims': 'Search claims',
  'filter.searchCompanies': 'Search companies',
  'filter.searchMetrics': 'Search metrics',
  'filter.searchProducts': 'Search products',
  'filter.searchSources': 'Search sources',
  'filter.fromYear': 'From year',
  'filter.toYear': 'To year',
  'filter.yearOrder': 'Choose a start year before the end year.',

  'col.company': 'Company',
  'col.brand': 'Brand',
  'col.variant': 'Variant',
  'col.packaging': 'Packaging',
  'col.sizePack': 'Size / pack',
  'col.abv': 'Alcohol by volume (%)',
  'col.ingredients': 'Ingredients / materials',
  'col.specifications': 'Specifications',
  'col.recordGrain': 'Record grain',
  'col.observationId': 'Observation ID',
  'col.measurementType': 'Measurement type',
  'col.originalValue': 'Original value',
  'col.sourceUnit': 'Source unit',
  'col.pdfPage': 'PDF page',
  'col.printedPage': 'Printed page',
  'col.sourceDate': 'Source date',
  'col.qualityFlags': 'Quality flags',
  'col.selectionRule': 'Selection rule',
  'col.reviewStatus': 'Review status',
  'col.verifiedOn': 'Verified on',
  'col.verificationStatus': 'Verification status',
  'col.category': 'Category',
  'col.observations': 'Observations',
  'col.metrics': 'Metrics',
  'col.products': 'Products',
  'col.companies': 'Companies',
  'col.citedSources': 'Cited sources',
  'col.greenClaims': 'Green claims',
  'col.indexComponent': 'Index or component',
  'col.pgiEdition': 'PGI edition',

  'empty.noData': 'No data available',
  'empty.noResults': 'No results found.',
  'empty.recordNotFound': 'Record not found.',
  'empty.noObservations': 'No observations recorded.',
  'empty.noObservationsMatch': 'No observation matches these filters.',
  'empty.noClaims': 'No claims in the dataset.',
  'empty.noProductClaims': 'No product claims.',
  'empty.noClaimsMatch':
    'No claim matches these filters. Every claim in the dataset is listed when the filters are cleared.',
  'empty.noClaimSource':
    'No source in the dataset is linked to this claim. The claim is recorded; its backing is not.',
  'empty.noSourceLinked': 'No source linked',
  'empty.noSourceUrl': 'No source URL available',
  'empty.noSources': 'No sources available.',
  'empty.noSourceChecked': 'No source has been link-checked yet.',
  'empty.noCertifications': 'No certifications in the dataset.',
  'empty.noAwards': 'No awards recorded.',
  'empty.noReports': 'No reports recorded.',
  'empty.noReportingYears': 'No reporting years recorded',
  'empty.noPhotograph': 'No photograph held',
  'empty.noProvincialData': 'No provincial data.',
  'empty.noEcolabel': 'The national ecolabel register is not loaded.',
  'empty.noCompanyEvidence': 'No automated evidence captured for this company yet.',
  'empty.noProductEvidence':
    'Product-level environmental indicators are not available in this dataset. Company metrics are not used to infer product figures.',
  'empty.noMetricsForCompany': 'No metrics are recorded for this company.',
  'empty.noObservationsForMetric': 'No observations are available for this metric.',
  'empty.noProductSources': 'No product sources are recorded.',
  'empty.noFindingsMatch': 'No findings match these filters. Try another selection.',
  'empty.scopeNotRecorded': 'Scope not recorded',
  'empty.boundaryNotRecorded': 'Boundary not recorded',
  'empty.unitNotRecorded': 'Unit not recorded',
  'empty.reportNotRecorded': 'Report not recorded',

  'error.couldNotLoad': 'Could not load data',
  'error.couldNotConnect': 'Could not connect to the data',
  'error.findingsUnavailable': 'Findings are unavailable',
  'error.findingsFailed': 'Findings could not be loaded. Please try again.',
  'error.seriesFailed': 'Could not load this series. Try another selection.',
  'error.insightsFailed':
    'Insights could not be loaded. Explore the underlying observations instead.',

  'chart.title': 'Metric trends',
  'chart.lead': 'Select a series with the same unit and scope. Values are not aggregated.',
  'chart.selectMetric': 'Select chart metric',
  'chart.selectScope': 'Select chart scope',
  'chart.noSeries': 'No data series available.',
  'chart.noQualifying': 'No unique values qualify for this chart. See the observations table.',
  'chart.noTrend': 'No consecutive, comparable exact observations are available for a trend.',
  'chart.axisFrom':
    'The value axis starts at {value} {unit}, not zero, so the year-to-year movement is visible.',
  'chart.points': '{points} exact points in this series',
  'chart.omitted':
    '{excluded} observations omitted (missing, estimated, inequality-qualified, or more than one value in a year)',
  'chart.unitKept': 'Unit retained: {unit}.',
  'chart.gapMeaning':
    'A break in the line is a year this company published no figure for; the gap is left open rather than interpolated.',
  'chart.targetsKept': 'Future targets, if any, remain in the selected measurement type.',
  'chart.yoy': '{pct} vs {year}',

  'label.increase': 'Increase',
  'label.decrease': 'Decrease',
  'label.noChange': 'No change',
  'label.selfPublished': 'Self-published',
  'label.independent': 'Independently published',
  'label.citedPageStillThere': 'Cited page still there',
  'label.citedPageMoved': 'Cited page moved',
  'label.nothingAtAddress': 'Nothing at the address',
  'label.urlsChecked': 'URLs checked',
  'label.citationHealth': 'Citation health',
  'label.validTo': 'Valid to',
  'label.reporting': 'Reporting',
  'label.descoped': 'Descoped',
  'label.partial': 'Partial',
});

// Shell chrome in index.html.
VG_I18N.define('vi', {
  'shell.title': 'VietGreen · Dữ liệu môi trường truy xuất được tới nguồn',
  'shell.description':
    'Khám phá các quan sát môi trường và bằng chứng hậu thuẫn của doanh nghiệp Việt Nam.',
  'shell.brandSub': 'Dữ liệu môi trường truy xuất được',
  'shell.workspace': 'Không gian làm việc',
  'shell.navLabel': 'Điều hướng chính',
  'shell.panelTitle': 'Không gian nghiên cứu',
  'shell.panelBody': 'Dữ liệu nối tới nguồn, bằng chứng minh bạch',
  'shell.panelFoot': 'Dữ liệu môi trường doanh nghiệp Việt Nam',
  'shell.headerRight': 'Không gian nghiên cứu cục bộ',
  'shell.loading': 'Đang tải dữ liệu VietGreen…',
  'shell.footer': 'Nền tảng nghiên cứu VietGreen',
  'shell.footerNote': 'Thông tin đã công bố ≠ đánh giá vòng đời sản phẩm',
  'shell.closeEvidence': 'Đóng bằng chứng',
});
VG_I18N.define('en', {
  'shell.title': 'VietGreen · Environmental data traced to source',
  'shell.description':
    'Explore environmental observations and supporting evidence for Vietnamese companies.',
  'shell.brandSub': 'Environmental data traced to source',
  'shell.workspace': 'Workspace',
  'shell.navLabel': 'Main navigation',
  'shell.panelTitle': 'Research workspace',
  'shell.panelBody': 'Source-linked data and transparent evidence',
  'shell.panelFoot': 'Vietnam company environmental data',
  'shell.headerRight': 'Local research workspace',
  'shell.loading': 'Loading VietGreen data…',
  'shell.footer': 'VietGreen Research Platform',
  'shell.footerNote': 'Published information ≠ product life-cycle assessment',
  'shell.closeEvidence': 'Close evidence',
});

VG_I18N.define('vi', { 'action.retry': 'Thử lại' });
VG_I18N.define('en', { 'action.retry': 'Retry' });

VG_I18N.define('vi', {
  'nav.reports': 'Báo cáo & nguồn',
  'nav.quality': 'Chất lượng dữ liệu',
  'module.consumption': 'Tiêu dùng xanh',
  'module.knowledgeGraph': 'Đồ thị tri thức',
  'module.aiAssistant': 'Trợ lý AI',
});
VG_I18N.define('en', {
  'nav.reports': 'Reports & sources',
  'nav.quality': 'Data quality',
  'module.consumption': 'Consumption',
  'module.knowledgeGraph': 'Knowledge graph',
  'module.aiAssistant': 'AI assistant',
});
