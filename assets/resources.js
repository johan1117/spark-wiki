/* 스파크 위키 추천 자료(resources.html): 카테고리 칩 필터 + 이름·주제 검색 */
(function () {
  'use strict';

  var grid = document.getElementById('res-grid');
  if (!grid) return;

  var cards = Array.prototype.slice.call(grid.querySelectorAll('.res-card'));
  var chips = Array.prototype.slice.call(document.querySelectorAll('[data-res-chip]'));
  var input = document.getElementById('res-search');
  var clearBtn = document.getElementById('res-search-clear');
  var countEl = document.getElementById('res-count');
  var emptyEl = document.getElementById('res-empty');
  var total = cards.length;
  var state = { cat: 'all', q: '' };

  function normalize(s) {
    return String(s || '').toLowerCase().replace(/\s+/g, ' ').trim();
  }

  for (var i = 0; i < cards.length; i++) {
    var c = cards[i];
    c.setAttribute('data-res-hay', normalize(c.textContent + ' ' + (c.getAttribute('data-res-tags') || '')));
  }

  function apply() {
    var shown = 0;
    for (var j = 0; j < cards.length; j++) {
      var card = cards[j];
      var cat = card.getAttribute('data-res-cat') || '';
      var hay = card.getAttribute('data-res-hay') || '';
      var okCat = state.cat === 'all' || cat === state.cat;
      var okQ = !state.q || hay.indexOf(state.q) !== -1;
      var show = okCat && okQ;
      if (show) {
        card.removeAttribute('hidden');
        shown++;
      } else {
        card.setAttribute('hidden', '');
      }
    }
    if (countEl) {
      countEl.textContent = shown === total
        ? '전체 ' + total + '곳 표시 중'
        : '전체 ' + total + '곳 중 ' + shown + '곳 표시';
    }
    if (emptyEl) emptyEl.hidden = shown > 0;
    for (var k = 0; k < chips.length; k++) {
      var active = (chips[k].getAttribute('data-res-chip') || 'all') === state.cat;
      chips[k].classList.toggle('active', active);
      chips[k].setAttribute('aria-pressed', active ? 'true' : 'false');
    }
  }

  function setCat(cat) {
    var exists = cat === 'all';
    for (var k = 0; k < chips.length; k++) {
      if ((chips[k].getAttribute('data-res-chip') || 'all') === cat) exists = true;
    }
    state.cat = exists ? cat : 'all';
    apply();
  }

  for (var n = 0; n < chips.length; n++) {
    chips[n].addEventListener('click', function () {
      setCat(this.getAttribute('data-res-chip') || 'all');
    });
  }

  if (input) {
    input.addEventListener('input', function () {
      state.q = normalize(input.value);
      apply();
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        input.value = '';
        state.q = '';
        apply();
        input.blur();
      }
    });
  }

  if (clearBtn) {
    clearBtn.addEventListener('click', function () {
      if (input) input.value = '';
      state.q = '';
      apply();
      if (input) input.focus();
    });
  }

  /* ?cat=exam 처럼 주소로 카테고리를 바로 열 수 있게 지원 */
  try {
    var params = new URLSearchParams(window.location.search);
    var initCat = params.get('cat');
    if (initCat) setCat(initCat);
  } catch (e) { /* 구형 브라우저 무시 */ }

  apply();
})();
