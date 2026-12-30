/* 스파크 위키 — 암기 카드 & 핵심 공식 치트시트 */
(function () {
  'use strict';

  var dataEl = document.getElementById('flashcard-data');
  if (!dataEl) return;
  var DATA;
  try { DATA = JSON.parse(dataEl.textContent); } catch (e) { return; }

  var ALL = DATA.cards || [];
  var TAGS = DATA.tags || [];
  var KNOWN_KEY = 'sparkWikiKnownCards';

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function readKnown() {
    try {
      var raw = localStorage.getItem(KNOWN_KEY);
      if (!raw) return [];
      var arr = JSON.parse(raw);
      return Array.isArray(arr) ? arr : [];
    } catch (e) { return []; }
  }
  function writeKnown(arr) {
    try { localStorage.setItem(KNOWN_KEY, JSON.stringify(arr)); } catch (e) { /* 무시 */ }
  }

  var knownMap = {};
  (function () {
    var arr = readKnown();
    for (var i = 0; i < arr.length; i++) knownMap[arr[i]] = true;
  })();

  var state = {
    tag: '전체',
    onlyUnknown: false,
    order: ALL.slice(),
    idx: 0,
    flipped: false
  };

  function isKnown(card) { return !!knownMap[card.id]; }

  function filtered() {
    var out = [];
    for (var i = 0; i < state.order.length; i++) {
      var c = state.order[i];
      if (state.tag !== '전체' && c.tag !== state.tag) continue;
      if (state.onlyUnknown && isKnown(c)) continue;
      out.push(c);
    }
    return out;
  }

  function updateCounters() {
    var knownCount = 0;
    for (var i = 0; i < ALL.length; i++) if (isKnown(ALL[i])) knownCount += 1;
    var kc = $('fc-known-count');
    if (kc) kc.textContent = String(knownCount);
    var tc = $('fc-total-count');
    if (tc) tc.textContent = String(ALL.length);
  }

  function setFlipped(v) {
    state.flipped = !!v;
    var card = $('flashcard');
    if (card) card.classList.toggle('flipped', state.flipped);
    card.setAttribute('aria-pressed', state.flipped ? 'true' : 'false');
  }

  function render() {
    var list = filtered();
    var stage = $('fc-stage');
    var done = $('fc-done');
    var empty = $('fc-empty');

    if (!list.length) {
      stage.hidden = true;
      $('fc-controls').hidden = true;
      done.hidden = true;
      if (state.onlyUnknown && ALL.length && state.tag === '전체') {
        empty.hidden = false;
        empty.textContent = '모든 카드를 외웠습니다! 🎉 “안 외운 카드만”을 끄거나 다른 분야를 골라 복습해 보세요.';
      } else {
        empty.hidden = false;
        empty.textContent = '이 분야에는 표시할 카드가 없습니다. 다른 분야를 선택해 보세요.';
      }
      return;
    }
    stage.hidden = false;
    $('fc-controls').hidden = false;
    empty.hidden = true;
    done.hidden = true;

    if (state.idx >= list.length) state.idx = 0;
    if (state.idx < 0) state.idx = list.length - 1;
    var card = list[state.idx];

    $('fc-front-text').textContent = card.front;
    $('fc-back-text').textContent = card.back;
    $('fc-front-tag').textContent = card.tag;
    $('fc-back-tag').textContent = card.tag + (card.article ? ' · 관련 문서 있음' : '');
    $('fc-counter').textContent = (state.idx + 1) + ' / ' + list.length;

    var badge = $('fc-known-badge');
    badge.hidden = !isKnown(card);

    var toggleBtn = $('fc-toggle-known');
    if (isKnown(card)) {
      toggleBtn.textContent = '↩ 다시 볼 카드로 되돌리기';
      toggleBtn.className = 'btn btn-ghost';
    } else {
      toggleBtn.textContent = '✓ 외움으로 표시';
      toggleBtn.className = 'btn btn-primary';
    }

    var prevBtn = $('fc-prev');
    var nextBtn = $('fc-next');
    if (list.length <= 1) {
      prevBtn.disabled = true; nextBtn.disabled = true;
    } else {
      prevBtn.disabled = false; nextBtn.disabled = false;
    }

    setFlipped(false);
    updateCounters();
  }

  function go(delta) {
    var list = filtered();
    if (!list.length) return;
    state.idx = (state.idx + delta + list.length) % list.length;
    render();
  }

  function toggleKnown() {
    var list = filtered();
    if (!list.length) return;
    var card = list[state.idx];
    if (knownMap[card.id]) delete knownMap[card.id];
    else knownMap[card.id] = true;
    var arr = Object.keys(knownMap);
    writeKnown(arr);
    render();
  }

  function shuffleOrder() {
    var a = state.order.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var tmp = a[i]; a[i] = a[j]; a[j] = tmp;
    }
    state.order = a;
    state.idx = 0;
    render();
  }

  function buildTagChips() {
    var box = $('fc-tags');
    if (!box) return;
    box.innerHTML = '';
    var tags = ['전체'].concat(TAGS);
    for (var i = 0; i < tags.length; i++) {
      var tg = tags[i];
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'fc-chip' + (tg === state.tag ? ' active' : '');
      btn.textContent = tg;
      btn.setAttribute('data-tag', tg);
      btn.addEventListener('click', function () {
        state.tag = this.getAttribute('data-tag');
        state.idx = 0;
        var chips = box.querySelectorAll('.fc-chip');
        for (var k = 0; k < chips.length; k++) chips[k].classList.toggle('active', chips[k] === this);
        render();
      });
      box.appendChild(btn);
    }
  }

  function buildCheatSheet() {
    var cs = $('cs-content');
    if (!cs || cs.getAttribute('data-built') === '1') return;
    var groups = {};
    var order = [];
    for (var i = 0; i < ALL.length; i++) {
      var c = ALL[i];
      if (!groups[c.tag]) { groups[c.tag] = []; order.push(c.tag); }
      groups[c.tag].push(c);
    }
    var html = '';
    for (var g = 0; g < order.length; g++) {
      var tag = order[g];
      html += '<div class="cs-group"><h3>' + esc(tag) + ' (' + groups[tag].length + ')</h3><table class="cs-table"><thead><tr><th>앞면 (질문 · 용어)</th><td>뒷면 (정답 · 공식)</td></tr></thead><tbody>';
      for (var j = 0; j < groups[tag].length; j++) {
        var card = groups[tag][j];
        html += '<tr><th>' + esc(card.front) + '</th><td>' + esc(card.back) + '</td></tr>';
      }
      html += '</tbody></table></div>';
    }
    cs.innerHTML = html;
    cs.setAttribute('data-built', '1');
  }

  function toggleCheatSheet() {
    var sheet = $('cheat-sheet');
    if (!sheet) return;
    buildCheatSheet();
    var show = sheet.hidden;
    sheet.hidden = !show;
    $('fc-cheatsheet-toggle').textContent = show ? '✕ 치트시트 닫기' : '🖨 인쇄용 치트시트 보기';
    if (show && typeof sheet.scrollIntoView === 'function') sheet.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function bind() {
    var card = $('flashcard');
    if (card) {
      card.addEventListener('click', function () { setFlipped(!state.flipped); });
    }
    $('fc-prev').addEventListener('click', function () { go(-1); });
    $('fc-next').addEventListener('click', function () { go(1); });
    $('fc-toggle-known').addEventListener('click', toggleKnown);
    $('fc-shuffle').addEventListener('click', shuffleOrder);
    $('fc-cheatsheet-toggle').addEventListener('click', toggleCheatSheet);
    var printBtn = $('cs-print');
    if (printBtn) printBtn.addEventListener('click', function () { window.print(); });
    var only = $('fc-only-unknown');
    if (only) {
      only.addEventListener('change', function () {
        state.onlyUnknown = !!only.checked;
        state.idx = 0;
        render();
      });
    }
    document.addEventListener('keydown', function (e) {
      var tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : '';
      if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
      if (e.key === 'ArrowLeft') { go(-1); }
      else if (e.key === 'ArrowRight') { go(1); }
    });
  }

  buildTagChips();
  bind();
  render();
})();
