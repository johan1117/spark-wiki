/* 스파크 위키 통합 검색: 위키 문서·퀴즈·기호·도구를 한 번에 필터 */
(function () {
  'use strict';

  var INDEX = window.SPARK_SEARCH_INDEX || [];
  var TYPE_LABEL = {
    article: '위키 문서',
    quiz: '퀴즈',
    symbol: '기호',
    tool: '학습 도구',
    resource: '추천 자료',
    page: '페이지'
  };
  var input = document.getElementById('site-search');
  var resultsEl = document.getElementById('search-results');
  var clearBtn = document.getElementById('search-clear');
  if (!input || !resultsEl) return;

  function normalize(s) {
    return String(s || '').toLowerCase().replace(/\s+/g, ' ').trim();
  }

  function escapeHtml(s) {
    return String(s || '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function scoreItem(item, tokens, q) {
    var title = normalize(item.t);
    var keys = normalize(item.k);
    var desc = normalize(item.d);
    var score = 0;
    if (title === q) score += 100;
    if (title.indexOf(q) !== -1) score += 40;
    if (keys.indexOf(q) !== -1) score += 18;
    if (desc.indexOf(q) !== -1) score += 6;
    for (var i = 0; i < tokens.length; i++) {
      var tk = tokens[i];
      if (!tk) continue;
      var hit = false;
      if (title.indexOf(tk) !== -1) { score += 12; hit = true; }
      if (keys.indexOf(tk) !== -1) { score += 5; hit = true; }
      if (desc.indexOf(tk) !== -1) { score += 2; hit = true; }
      if (!hit) return -1; /* 모든 토큰이 어딘가에는 있어야 함 */
    }
    if (item.type === 'article') score += 10;
    if (item.type === 'tool' || item.type === 'resource') score += 4;
    return score;
  }

  function search(query) {
    var q = normalize(query);
    resultsEl.innerHTML = '';
    if (!q) {
      resultsEl.hidden = true;
      return;
    }
    var tokens = q.split(' ').filter(function (t) { return t.length > 0; });
    var scored = [];
    for (var i = 0; i < INDEX.length; i++) {
      var sc = scoreItem(INDEX[i], tokens, q);
      if (sc >= 0) scored.push({ item: INDEX[i], score: sc, order: i });
    }
    scored.sort(function (a, b) { return b.score - a.score || a.order - b.order; });

    if (!scored.length) {
      resultsEl.innerHTML = '<div class="search-empty">“' + escapeHtml(query.trim()) + '”에 대한 결과가 없습니다. 다른 키워드(예: 옴의 법칙, 슬립, 접지, LOTO)로 검색해 보세요.</div>';
      resultsEl.hidden = false;
      return;
    }

    var limit = Math.min(scored.length, 14);
    var html = '';
    for (var j = 0; j < limit; j++) {
      var it = scored[j].item;
      var label = TYPE_LABEL[it.type] || '문서';
      html += '<a class="search-result" href="' + escapeHtml(it.u) + '">' +
        '<span class="sr-top"><span class="search-badge t-' + escapeHtml(it.type) + '">' + escapeHtml(label) + '</span>' +
        '<span class="sr-title">' + escapeHtml(it.t) + '</span></span>' +
        '<span class="sr-desc">' + escapeHtml(it.d || '') + '</span></a>';
    }
    if (scored.length > limit) {
      html += '<div class="search-empty">+' + (scored.length - limit) + '건 더 있습니다. 검색어를 좁혀 보세요.</div>';
    }
    resultsEl.innerHTML = html;
    resultsEl.hidden = false;
  }

  var timer = null;
  input.addEventListener('input', function () {
    if (timer) window.clearTimeout(timer);
    timer = window.setTimeout(function () { search(input.value); }, 90);
  });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      input.value = '';
      search('');
      input.blur();
    } else if (e.key === 'ArrowDown') {
      var first = resultsEl.querySelector('a.search-result');
      if (first) { e.preventDefault(); first.focus(); }
    }
  });
  resultsEl.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { input.focus(); resultsEl.hidden = true; }
  });
  if (clearBtn) {
    clearBtn.addEventListener('click', function () {
      input.value = '';
      search('');
      input.focus();
    });
  }
  document.addEventListener('click', function (e) {
    if (!resultsEl.hidden && !e.target.closest('.search-wrap')) resultsEl.hidden = true;
  });
  input.addEventListener('focus', function () {
    if (input.value.trim()) search(input.value);
  });

  var chips = document.querySelectorAll('[data-search-chip]');
  for (var k = 0; k < chips.length; k++) {
    chips[k].addEventListener('click', function () {
      var q = this.getAttribute('data-search-chip') || '';
      input.value = q;
      search(q);
      input.focus();
    });
  }

  /* ?q= 검색어 자동 실행 */
  try {
    var params = new URLSearchParams(window.location.search);
    var initQ = params.get('q');
    if (initQ) {
      input.value = initQ;
      search(initQ);
    }
  } catch (e) { /* 구형 브라우저 무시 */ }
})();
