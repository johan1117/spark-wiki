/* 스파크 위키 공용 스크립트: 테마 전환 · 광고 슬롯 제어 */
(function () {
  'use strict';

  var cfg = window.SPARK_WIKI_CONFIG || {};
  var root = document.documentElement;
  var THEME_KEY = 'sparkWikiTheme';

  /* 페이지 스크립트 로딩 중 발생한 런타임 오류를 수집(검증·디버깅용) */
  window.__sparkErrors = window.__sparkErrors || [];
  window.addEventListener('error', function (ev) {
    try { window.__sparkErrors.push(String(ev.message || ev.error || 'unknown error')); } catch (e) { /* 무시 */ }
  });
  window.addEventListener('unhandledrejection', function (ev) {
    try { window.__sparkErrors.push('unhandledrejection: ' + String(ev.reason)); } catch (e) { /* 무시 */ }
  });

  function currentTheme() {
    return root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  }

  function updateThemeButton() {
    var btn = document.getElementById('theme-toggle');
    if (!btn) return;
    var dark = currentTheme() === 'dark';
    btn.textContent = dark ? '☀️' : '🌙';
    btn.setAttribute('aria-label', dark ? '라이트 모드로 전환' : '다크 모드로 전환');
    btn.setAttribute('title', dark ? '라이트 모드로 전환' : '다크 모드로 전환');
  }

  function setTheme(theme) {
    root.setAttribute('data-theme', theme);
    try { localStorage.setItem(THEME_KEY, theme); } catch (e) { /* 저장 불가 환경 무시 */ }
    updateThemeButton();
  }

  function initTheme() {
    var btn = document.getElementById('theme-toggle');
    if (btn) {
      btn.addEventListener('click', function () {
        setTheme(currentTheme() === 'dark' ? 'light' : 'dark');
      });
    }
    updateThemeButton();
  }

  /* 광고 슬롯: 퍼블리셔 ID가 비어 있으면 기본 숨김, ?ads=preview 로 위치만 미리보기 */
  function initAds() {
    var slots = document.querySelectorAll('.ad-slot');
    if (!slots.length) return;
    var clientId = (cfg.adsenseClientId || '').trim();
    var hasRealAds = clientId.length > 0;
    var preview = /[?&]ads=preview\b/.test(window.location.search);
    for (var i = 0; i < slots.length; i++) {
      var el = slots[i];
      var card = el.parentNode && el.parentNode.classList && el.parentNode.classList.contains('side-card') ? el.parentNode : null;
      if (hasRealAds) {
        el.removeAttribute('hidden');
        el.classList.remove('ad-slot-preview');
        if (card) card.removeAttribute('hidden');
      } else if (preview) {
        el.removeAttribute('hidden');
        el.classList.add('ad-slot-preview');
        if (card) card.removeAttribute('hidden');
      } else {
        el.setAttribute('hidden', '');
        el.classList.remove('ad-slot-preview');
        /* 광고가 꺼져 있으면 빈 사이드바 카드도 통째로 숨긴다 */
        if (card) card.setAttribute('hidden', '');
      }
    }
  }

  function initFooterYear() {
    var els = document.querySelectorAll('[data-current-year]');
    var y = String(new Date().getFullYear());
    for (var i = 0; i < els.length; i++) els[i].textContent = y;
  }

  /* 위키 문서 공유: 링크 복사 · Web Share API(미지원 시 링크 복사) + 토스트 피드백 */
  var toastTimer = null;
  function showToast(msg) {
    var el = document.getElementById('spark-toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'spark-toast';
      el.className = 'toast';
      el.setAttribute('role', 'status');
      el.setAttribute('aria-live', 'polite');
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.add('show');
    if (toastTimer) window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () { el.classList.remove('show'); }, 2400);
  }

  function pageShareUrl() {
    try { return window.location.href.replace(/#.*$/, ''); } catch (e) { return ''; }
  }

  function copyToClipboard(text) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      try {
        var ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.top = '-9999px';
        ta.style.left = '-9999px';
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try { ok = !!(document.execCommand && document.execCommand('copy')); } catch (e) { ok = false; }
        document.body.removeChild(ta);
        if (ok) resolve(); else reject(new Error('copy failed'));
      } catch (e) { reject(e); }
    });
  }

  function initShare() {
    var buttons = document.querySelectorAll('[data-share]');
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener('click', function () {
        var kind = this.getAttribute('data-share');
        var url = pageShareUrl();
        var title = document.title;
        if (kind === 'native' && navigator.share) {
          try {
            var p = navigator.share({ title: title, text: title, url: url });
            if (p && typeof p.catch === 'function') {
              p.catch(function (err) {
                if (err && err.name === 'AbortError') return;
                copyToClipboard(url).then(function () {
                  showToast('링크를 복사했습니다. 붙여넣기로 공유해 보세요.');
                }).catch(function () {
                  showToast('공유에 실패했습니다. 주소창의 주소를 복사해 주세요.');
                });
              });
            }
            return;
          } catch (e) { /* 아래 복사 동작으로 대체 */ }
        }
        copyToClipboard(url).then(function () {
          showToast(kind === 'native' ? '링크를 복사했습니다. 붙여넣기로 공유해 보세요.' : '링크가 복사되었습니다.');
        }).catch(function () {
          showToast('복사에 실패했습니다. 주소창의 주소를 복사해 주세요.');
        });
      });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      initTheme(); initAds(); initFooterYear(); initShare();
    });
  } else {
    initTheme(); initAds(); initFooterYear(); initShare();
  }
})();
