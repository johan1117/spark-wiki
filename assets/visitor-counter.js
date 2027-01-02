/* 스파크 위키 방문자 카운터 — Abacus API (무가입 · 무료 · 공개 읽기/쓰기)
 * - 사이트 전체(홈 · 문서 · 도구) 방문을 브라우저당 KST 하루 1회 집계한다.
 * - Keys: total · d-YYYY-MM-DD (KST 날짜별)
 * - 배지 UI는 소유자 전용: 주소에 ?stats=1 이면 표시하고 기억(localStorage sw_vc_show), ?stats=0 이면 숨긴다.
 * - 일반 방문자에게는 DOM을 전혀 만들지 않고, 실패해도 조용히 넘어간다(페이지 동작에 영향 없음).
 */
(function () {
  'use strict';

  var NS = 'spark-wiki-johan1117';
  var API = 'https://abacus.jasoncameron.dev';
  var DAY_KEY = 'sw_vc_day_v1';
  var SHOW_KEY = 'sw_vc_show';
  var TIMEOUT_MS = 4000;
  var KST_OFFSET_MS = 9 * 60 * 60 * 1000;
  var NOTE = '자체 참고 집계 · 정확한 분석은 GA4';
  var LOADING_TEXT = '오늘 … · 어제 … · 누적 …';

  function pad2(n) {
    return n < 10 ? '0' + n : String(n);
  }

  /* 방문자 브라우저 시간대와 무관하게 UTC+9(KST, 서머타임 없음) 기준 YYYY-MM-DD 를 돌려준다. */
  function kstDateStr(ts) {
    var base = (typeof ts === 'number' && isFinite(ts)) ? ts : Date.now();
    var d = new Date(base + KST_OFFSET_MS);
    return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
  }

  function lsGet(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }

  function lsSet(key, val) {
    try { window.localStorage.setItem(key, val); } catch (e) { /* 저장 불가 환경 무시 */ }
  }

  function lsDel(key) {
    try { window.localStorage.removeItem(key); } catch (e) { /* 무시 */ }
  }

  function getParam(name) {
    var q = '';
    try { q = String((window.location && window.location.search) || ''); } catch (e) { q = ''; }
    if (q.charAt(0) === '?') q = q.slice(1);
    if (!q) return null;
    var parts = q.split('&');
    for (var i = 0; i < parts.length; i++) {
      var kv = parts[i].split('=');
      var k = '';
      try { k = decodeURIComponent(kv[0] || ''); } catch (e) { k = kv[0] || ''; }
      if (k === name) {
        var v = (kv.length > 1 ? kv[1] : '').replace(/\+/g, ' ');
        try { return decodeURIComponent(v); } catch (e2) { return v; }
      }
    }
    return null;
  }

  /* 집계를 건너뛸 환경: 로컬 파일 · 로컬 서버 · ?nocount=1 (미리보기 ?stats=1 은 계속 허용) */
  function shouldSkipHit() {
    try {
      var loc = window.location || {};
      var proto = String(loc.protocol || '').toLowerCase();
      if (proto === 'file:') return true;
      var host = String(loc.hostname || '').toLowerCase();
      if (host === 'localhost' || host === '127.0.0.1' || host === '::1' || host === '[::1]') return true;
      if (getParam('nocount') === '1') return true;
    } catch (e) {
      return true;
    }
    return false;
  }

  /* Abacus 요청 — 4초 타임아웃(AbortController) · cache: 'no-store' · 모든 오류는 조용히 흡수 */
  function api(path, method, keepalive) {
    if (typeof fetch !== 'function' || typeof Promise !== 'function') {
      return Promise.resolve({ ok: false, status: 0, data: null });
    }
    var ctrl = (typeof AbortController === 'function') ? new AbortController() : null;
    var timer = null;
    var opts = { method: method || 'GET', cache: 'no-store' };
    if (ctrl) opts.signal = ctrl.signal;
    if (keepalive) opts.keepalive = true;
    var req;
    try {
      req = fetch(API + path, opts);
    } catch (e) {
      return Promise.resolve({ ok: false, status: 0, data: null });
    }
    if (ctrl) {
      timer = setTimeout(function () {
        try { ctrl.abort(); } catch (e) { /* 무시 */ }
      }, TIMEOUT_MS);
    }
    return Promise.resolve(req).then(function (res) {
      if (timer) { clearTimeout(timer); timer = null; }
      if (!res) return { ok: false, status: 0, data: null };
      if (typeof res.text !== 'function') {
        return { ok: !!res.ok, status: res.status || 0, data: res.json ? null : null };
      }
      return res.text().then(function (txt) {
        var data = null;
        try { data = JSON.parse(txt); } catch (e) { data = null; }
        return { ok: !!res.ok, status: res.status || 0, data: data };
      });
    }).catch(function () {
      if (timer) clearTimeout(timer);
      return { ok: false, status: 0, data: null };
    });
  }

  /* 하루 1회(브라우저당 · KST) 집계: total 과 d-YYYY-MM-DD 를 함께 +1 */
  function countVisit(todayKey) {
    if (shouldSkipHit()) return Promise.resolve(false);
    if (lsGet(DAY_KEY) === todayKey) return Promise.resolve(false);
    var totalHit = api('/hit/' + NS + '/total', 'GET', true);
    var dayHit = api('/hit/' + NS + '/' + encodeURIComponent(todayKey), 'GET', true);
    return Promise.all([totalHit, dayHit]).then(function (res) {
      var ok = !!(res[0] && res[0].ok) || !!(res[1] && res[1].ok);
      if (ok) lsSet(DAY_KEY, todayKey);
      return ok;
    }).catch(function () { return false; });
  }

  /* 읽기 전용 조회 — 값(숫자) · 키 없음(404)은 0 · 실패는 null(표시 '-') */
  function readValue(key) {
    return api('/get/' + NS + '/' + encodeURIComponent(key), 'GET', false).then(function (r) {
      if (r && r.ok && r.data && typeof r.data.value === 'number') return r.data.value;
      if (r && r.status === 404) return 0;
      return null;
    });
  }

  function fmt(n) {
    if (typeof n !== 'number' || !isFinite(n)) return '-';
    try { return n.toLocaleString('ko-KR'); } catch (e) { return String(n); }
  }

  function removeBadge() {
    if (!document || typeof document.getElementById !== 'function') return;
    var el = document.getElementById('vc-badge');
    if (el && el.parentNode) el.parentNode.removeChild(el);
  }

  function createBadge() {
    if (!document || typeof document.createElement !== 'function') return null;
    var existing = document.getElementById('vc-badge');
    if (existing) return { box: existing, main: document.querySelector ? document.querySelector('.vc-main') : null };
    var box = document.createElement('div');
    box.id = 'vc-badge';
    box.className = 'vc-badge';
    box.setAttribute('role', 'status');
    box.setAttribute('aria-live', 'polite');
    box.setAttribute('title', NOTE);

    var text = document.createElement('div');
    text.className = 'vc-text';
    var main = document.createElement('span');
    main.className = 'vc-main';
    main.textContent = LOADING_TEXT;
    var sub = document.createElement('span');
    sub.className = 'vc-sub';
    sub.textContent = NOTE;
    text.appendChild(main);
    text.appendChild(sub);

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'vc-close';
    btn.setAttribute('aria-label', '방문자 배지 숨기기');
    btn.setAttribute('title', '숨기기 (?stats=0)');
    btn.textContent = '×';
    btn.addEventListener('click', function () {
      lsDel(SHOW_KEY);
      if (box.parentNode) box.parentNode.removeChild(box);
    });

    box.appendChild(text);
    box.appendChild(btn);
    var mount = document.body || document.documentElement;
    if (!mount) return null;
    mount.appendChild(box);
    return { box: box, main: main };
  }

  function run() {
    var stats = getParam('stats');
    var show = false;
    if (stats === '1') {
      lsSet(SHOW_KEY, '1');
      show = true;
    } else if (stats === '0') {
      lsDel(SHOW_KEY);
      removeBadge();
      show = false;
    } else {
      show = lsGet(SHOW_KEY) === '1';
    }

    var now = Date.now();
    var todayKey = 'd-' + kstDateStr(now);
    var yesterdayKey = 'd-' + kstDateStr(now - 86400000);

    var ui = show ? createBadge() : null;
    var counted = countVisit(todayKey);
    if (!show || !ui || !ui.main) return;

    counted.then(function () {
      return Promise.all([readValue(todayKey), readValue(yesterdayKey), readValue('total')]);
    }).then(function (vals) {
      if (!ui.box || !ui.box.parentNode) return; /* 그새 사용자가 닫음 */
      ui.main.textContent = '오늘 ' + fmt(vals[0]) + ' · 어제 ' + fmt(vals[1]) + ' · 누적 ' + fmt(vals[2]);
    }).catch(function () { /* 무시 */ });
  }

  /* 테스트 · 진단용 최소 노출 */
  window.__sparkVC = { kstDateStr: kstDateStr, getParam: getParam, shouldSkipHit: shouldSkipHit };

  if (typeof window.fetch !== 'function' || typeof window.Promise !== 'function') return;
  run();
})();
