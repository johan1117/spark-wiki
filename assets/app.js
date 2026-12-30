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

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      initTheme(); initAds(); initFooterYear();
    });
  } else {
    initTheme(); initAds(); initFooterYear();
  }
})();
