/* 스파크 위키 — 전기기능사 기출문제 유형 퀴즈 · CBT 타이머 모의고사 */
(function () {
  'use strict';

  var dataEl = document.getElementById('quiz-data');
  if (!dataEl) return;

  var DATA;
  try { DATA = JSON.parse(dataEl.textContent); } catch (e) { return; }

  var QUESTIONS = DATA.questions || [];
  var FIELDS = DATA.fields || {};
  var ARTICLES = DATA.articles || {};
  var WRONG_KEY = 'sparkWikiWrongNotes';
  var BEST_KEY = 'sparkWikiQuizBest';
  var CIRCLED = ['①', '②', '③', '④'];

  var SUBJECTS = {
    theory: { name: '전기이론', icon: '⚡', fields: ['theory'] },
    machine: { name: '전기기기', icon: '⚙️', fields: ['machine'] },
    code: { name: '전기설비', icon: '📘', fields: ['code', 'practical'] }
  };

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function byId(list, id) {
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function fieldName(f) {
    return (FIELDS[f] && FIELDS[f].name) ? FIELDS[f].name : f;
  }
  function fieldIcon(f) {
    return (FIELDS[f] && FIELDS[f].icon) ? FIELDS[f].icon : '📘';
  }
  function isPast(q) { return q && q.pastStyle === true; }
  function subjectName(s) {
    return (SUBJECTS[s] && SUBJECTS[s].name) ? SUBJECTS[s].name : s;
  }
  function pastQuestions() {
    return QUESTIONS.filter(function (q) { return isPast(q); });
  }
  function subjectQuestions(subject) {
    var sub = SUBJECTS[subject];
    if (!sub) return [];
    return QUESTIONS.filter(function (q) {
      return isPast(q) && sub.fields.indexOf(q.field) !== -1;
    });
  }

  /* ---------- localStorage ---------- */
  function readWrong() {
    try {
      var raw = localStorage.getItem(WRONG_KEY);
      if (!raw) return [];
      var arr = JSON.parse(raw);
      return Array.isArray(arr) ? arr : [];
    } catch (e) { return []; }
  }
  function writeWrong(arr) {
    try { localStorage.setItem(WRONG_KEY, JSON.stringify(arr)); } catch (e) { /* 무시 */ }
  }
  function addWrong(id) {
    var arr = readWrong();
    if (arr.indexOf(id) === -1) { arr.push(id); writeWrong(arr); }
  }
  function removeWrong(id) {
    var arr = readWrong();
    var idx = arr.indexOf(id);
    if (idx !== -1) { arr.splice(idx, 1); writeWrong(arr); }
  }
  function readBest() {
    try {
      var raw = localStorage.getItem(BEST_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (e) { return null; }
  }
  function writeBest(b) {
    try { localStorage.setItem(BEST_KEY, JSON.stringify(b)); } catch (e) { /* 무시 */ }
  }

  /* ---------- 토스트 · 클립보드 (점수 공유) ---------- */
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
    if (showToast._timer) window.clearTimeout(showToast._timer);
    showToast._timer = window.setTimeout(function () { el.classList.remove('show'); }, 2600);
  }

  function copyText(text) {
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

  function quizShareUrl() {
    var base = (window.SPARK_WIKI_CONFIG && window.SPARK_WIKI_CONFIG.baseUrl) ? window.SPARK_WIKI_CONFIG.baseUrl : 'https://johan1117.github.io/spark-wiki';
    return String(base).replace(/\/$/, '') + '/quiz.html#past';
  }

  function buildShareText() {
    var s = state.lastSummary;
    if (!s) return '';
    var mode = s.mode || '';
    if (mode === 'full-cbt') {
      var fullOk = s.correct >= FULL_CBT_PASS;
      return '전기기능사 실전 60문항 CBT 모의고사 ' + s.correct + '/60 (' + s.pct + '점) — ' +
        (fullOk ? '60점(36/60) 이상 합격! 🎉' : '아쉬워요, 복습 추천 (' + s.correct + '/60)') +
        ' ⚡ 도전해 보기 → ' + quizShareUrl();
    }
    var isPastMode = mode.indexOf('past') === 0;
    var title = isPastMode ? '전기기능사 미니 퀴즈(기출 유형)' : '전기기능사 미니 퀴즈';
    return title + ' ' + s.correct + '/' + s.total + ' 맞았어요 ⚡ 틀린 문제 해설도 바로 보이네요. 도전해 보기 → ' + quizShareUrl();
  }

  function shareScore() {
    var text = buildShareText();
    if (!text) return;
    copyText(text).then(function () {
      showToast('점수 문구를 복사했습니다. 스레드·카페에 붙여넣어 보세요.');
    }).catch(function () {
      showToast('복사에 실패했습니다. 결과 화면의 점수를 직접 복사해 주세요.');
    });
  }

  function scrollToTop() {
    try { window.scrollTo({ top: 0, behavior: 'smooth' }); } catch (e) { /* 무시 */ }
  }
  function scrollToEl(el) {
    try { if (el && typeof el.scrollIntoView === 'function') el.scrollIntoView({ behavior: 'smooth', block: 'start' }); } catch (e) { /* 무시 */ }
  }

  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var tmp = a[i]; a[i] = a[j]; a[j] = tmp;
    }
    return a;
  }

  /* 실전 60문항 CBT: 4개 분야에서 각 15문항씩 고르고 분야별 순서대로 출제 */
  var FULL_CBT_TOTAL = 60;
  var FULL_CBT_PASS = 36; /* 60점 = 36/60 */
  var FULL_SUBJECTS = [
    { field: 'theory', name: '전기이론', icon: '⚡' },
    { field: 'machine', name: '전기기기', icon: '⚙️' },
    { field: 'code', name: '전기설비기준', icon: '📘' },
    { field: 'practical', name: '실기·시퀀스·안전', icon: '🔧' }
  ];
  function buildFullCbtList() {
    var list = [];
    var per = Math.floor(FULL_CBT_TOTAL / FULL_SUBJECTS.length); /* 15 */
    for (var s = 0; s < FULL_SUBJECTS.length; s++) {
      var pool = QUESTIONS.filter(function (q) { return q.field === FULL_SUBJECTS[s].field; });
      var picked = shuffle(pool).slice(0, Math.min(per, pool.length));
      for (var i = 0; i < picked.length; i++) list.push(picked[i]);
    }
    return list;
  }

  /* ---------- 상태 ---------- */
  var state = {
    mode: 'past-cbt',
    field: null,
    subject: null,
    immediate: false,
    list: [],
    idx: 0,
    selected: null,
    revealed: false,
    answers: [],
    lastSummary: null,
    timed: false,
    timerMin: 15,
    timerId: null,
    timeLeft: 0,
    timeUp: false,
    startedAt: 0
  };
  var setupTab = 'past';

  /* ---------- 타이머 ---------- */
  function formatClock(sec) {
    if (sec < 0) sec = 0;
    var m = Math.floor(sec / 60), s = sec % 60;
    return (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
  }
  function stopTimer() {
    if (state.timerId) {
      try { window.clearInterval(state.timerId); } catch (e) { /* 무시 */ }
      state.timerId = null;
    }
    var el = $('q-timer');
    if (el) { el.hidden = true; el.classList.remove('warn'); }
  }
  function getTimerMin() {
    var sel = $('quiz-timer-min');
    var v = sel ? parseFloat(sel.value) : 15;
    if (!isFinite(v) || v <= 0) v = 15;
    if (v > 30) v = 30;
    return v;
  }
  function startTimer(min) {
    stopTimer();
    state.timerMin = min;
    state.timeLeft = Math.round(min * 60);
    state.startedAt = Date.now();
    state.timeUp = false;
    var el = $('q-timer');
    if (el) { el.hidden = false; el.textContent = '⏱ ' + formatClock(state.timeLeft); el.classList.remove('warn'); }
    state.timerId = window.setInterval(function () {
      state.timeLeft -= 1;
      var t = $('q-timer');
      if (t) {
        t.textContent = '⏱ ' + formatClock(state.timeLeft);
        t.classList.toggle('warn', state.timeLeft <= 60);
      }
      if (state.timeLeft <= 0) {
        stopTimer();
        submitTimed(true);
      }
    }, 1000);
  }

  /* ---------- 화면 전환 ---------- */
  function showPanel(name) {
    var panels = ['setup', 'play', 'result'];
    for (var i = 0; i < panels.length; i++) {
      var el = $('quiz-' + panels[i]);
      if (el) el.hidden = (panels[i] !== name);
    }
  }

  function activateSetupTab(tab, updateHash) {
    setupTab = (tab === 'general') ? 'general' : 'past';
    var pastPanel = $('setup-past');
    var genPanel = $('setup-general');
    if (pastPanel) pastPanel.hidden = (setupTab !== 'past');
    if (genPanel) genPanel.hidden = (setupTab !== 'general');
    var tabs = document.querySelectorAll('[data-quiz-tab]');
    for (var i = 0; i < tabs.length; i++) {
      var on = tabs[i].getAttribute('data-quiz-tab') === setupTab;
      tabs[i].classList.toggle('active', on);
      tabs[i].setAttribute('aria-selected', on ? 'true' : 'false');
    }
    if (updateHash) {
      try { window.history.replaceState(null, '', '#' + setupTab); } catch (e) { /* 무시 */ }
    }
  }

  function refreshSetup() {
    var wrongIds = readWrong().filter(function (id) { return !!byId(QUESTIONS, id); });
    var wc = $('wrong-count');
    if (wc) wc.textContent = String(wrongIds.length);
    var btnWrong = $('btn-wrong');
    if (btnWrong) {
      btnWrong.disabled = wrongIds.length === 0;
      var sub = $('btn-wrong-sub');
      if (sub) sub.textContent = wrongIds.length === 0 ? '아직 저장된 오답이 없습니다' : wrongIds.length + '문항이 저장되어 있습니다';
    }
    var best = readBest();
    var bestEl = $('best-score');
    if (bestEl) {
      if (best && typeof best.pct === 'number') {
        bestEl.textContent = '최고 기록: ' + best.pct + '점 (' + best.correct + '/' + best.total + ', ' + (best.date || '') + ')';
      } else {
        bestEl.textContent = '최고 기록이 없습니다. 첫 모의고사에 도전해 보세요!';
      }
    }
    var totalEl = $('quiz-total-count');
    if (totalEl) totalEl.textContent = String(QUESTIONS.length);
    var pastEl = $('past-total-count');
    if (pastEl) pastEl.textContent = String(pastQuestions().length);
  }

  /* ---------- 시작 ---------- */
  function modeLabel() {
    switch (state.mode) {
      case 'exam': return '랜덤 20문항 모의고사';
      case 'timed': return '타이머 모의고사 (20문항 · ' + state.timerMin + '분)';
      case 'past-cbt': return '기출 유형 CBT 모의고사 (20문항 · ' + state.timerMin + '분)';
      case 'full-cbt': return '실전 60문항 CBT 풀 모의고사 (60문항 · ' + state.timerMin + '분)';
      case 'past-subject': return '기출 유형 · ' + subjectName(state.subject) + ' 세트';
      case 'past-rand': return '기출 빈출 랜덤 10문항';
      case 'field': return fieldName(state.field) + ' 집중 연습';
      case 'wrong': return '오답 노트 복습';
      default: return '퀴즈';
    }
  }

  function startMode(mode, field, subject, useImmediate, timerMin) {
    var list;
    var timed = (mode === 'timed' || mode === 'past-cbt' || mode === 'full-cbt');
    var min = (typeof timerMin === 'number' && isFinite(timerMin) && timerMin > 0) ? timerMin : getTimerMin();
    if (mode === 'exam') {
      list = shuffle(QUESTIONS).slice(0, Math.min(20, QUESTIONS.length));
    } else if (mode === 'timed') {
      list = shuffle(QUESTIONS).slice(0, Math.min(20, QUESTIONS.length));
    } else if (mode === 'full-cbt') {
      list = buildFullCbtList();
      min = 60;
    } else if (mode === 'past-cbt') {
      var pastPool = pastQuestions();
      list = shuffle(pastPool).slice(0, Math.min(20, pastPool.length));
    } else if (mode === 'past-rand') {
      var pastPool2 = pastQuestions();
      list = shuffle(pastPool2).slice(0, Math.min(10, pastPool2.length));
    } else if (mode === 'past-subject') {
      var subPool = subjectQuestions(subject);
      list = shuffle(subPool).slice(0, Math.min(10, subPool.length));
    } else if (mode === 'field') {
      list = shuffle(QUESTIONS.filter(function (q) { return q.field === field; })).slice(0, 10);
    } else if (mode === 'wrong') {
      var ids = readWrong();
      var pool = [];
      for (var i = 0; i < ids.length; i++) {
        var q = byId(QUESTIONS, ids[i]);
        if (q) pool.push(q);
      }
      list = shuffle(pool);
    } else {
      return;
    }
    if (!list.length) {
      var msg = $('setup-msg');
      if (msg) {
        msg.hidden = false;
        msg.textContent = mode === 'wrong' ? '복습할 오답이 없습니다. 먼저 모의고사나 분야별 연습을 풀어 보세요.' : '해당 분야의 문제가 없습니다.';
      }
      return;
    }
    var msgEl = $('setup-msg');
    if (msgEl) msgEl.hidden = true;

    stopTimer();
    state.mode = mode;
    state.field = field || null;
    state.subject = subject || null;
    state.immediate = timed ? false : !!useImmediate;
    state.timed = timed;
    state.timerMin = min;
    state.timeUp = false;
    state.list = list;
    state.idx = 0;
    state.selected = null;
    state.revealed = false;
    state.answers = [];
    for (var a = 0; a < list.length; a++) state.answers.push(null);
    state.lastSummary = null;
    showPanel('play');
    renderQuestion();
    if (timed) startTimer(min);
    scrollToTop();
  }

  /* ---------- 문제 렌더링 ---------- */
  function badgeHtml(q) {
    var html = '<span class="badge cat-badge">' + esc(fieldIcon(q.field) + ' ' + fieldName(q.field)) + '</span>';
    if (state.mode === 'past-subject' && state.subject) {
      var sub = SUBJECTS[state.subject];
      html += '<span class="badge subject-badge">' + esc((sub.icon || '') + ' ' + sub.name + ' 세트') + '</span>';
    }
    html += '<span class="badge ' + (isPast(q) ? 'past-badge' : 'practice-badge') + '">' + (isPast(q) ? '기출 빈출' : '실전 응용') + '</span>';
    if (q.tag) html += '<span class="badge tag-badge">출제 포인트 · ' + esc(q.tag) + '</span>';
    return html;
  }

  function renderQuestion() {
    var q = state.list[state.idx];
    state.selected = null;
    state.revealed = false;

    var pct = Math.round((state.idx / state.list.length) * 100);
    $('q-progress-fill').style.width = pct + '%';
    $('q-progress-text').textContent = (state.idx + 1) + ' / ' + state.list.length;
    $('q-mode-label').textContent = modeLabel();
    $('q-immediate-label').textContent = state.timed ? '제한시간 ' + state.timerMin + '분 · 제출 후 해설' : (state.immediate ? '즉시 해설 모드' : '제출 후 해설 모드');
    $('q-field').innerHTML = badgeHtml(q);
    $('q-text').textContent = q.q;

    var choicesEl = $('q-choices');
    choicesEl.innerHTML = '';
    for (var i = 0; i < q.choices.length; i++) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'choice';
      btn.setAttribute('data-index', String(i));
      btn.innerHTML = '<span class="num">' + CIRCLED[i] + '</span><span>' + esc(q.choices[i]) + '</span>';
      btn.addEventListener('click', onChoiceClick);
      choicesEl.appendChild(btn);
    }

    $('q-feedback').hidden = true;
    $('q-feedback').className = 'feedback';
    $('q-feedback').innerHTML = '';
    var btnCheck = $('btn-check');
    var btnNext = $('btn-next');
    var btnNextTimed = $('btn-next-timed');
    var btnSubmitTimed = $('btn-submit-timed');
    var timedHint = $('timed-hint');
    if (state.timed) {
      btnCheck.hidden = true;
      btnCheck.disabled = true;
      btnNext.hidden = true;
      btnNextTimed.hidden = false;
      btnNextTimed.disabled = false;
      btnNextTimed.textContent = (state.idx === state.list.length - 1) ? '제출하기 →' : '다음 문제 →';
      btnSubmitTimed.hidden = false;
      if (timedHint) timedHint.hidden = false;
    } else {
      btnCheck.hidden = false;
      btnCheck.disabled = true;
      btnCheck.textContent = '정답 확인';
      btnNext.hidden = true;
      btnNextTimed.hidden = true;
      btnSubmitTimed.hidden = true;
      if (timedHint) timedHint.hidden = true;
    }
  }

  function onChoiceClick() {
    if (state.revealed) return;
    var idx = parseInt(this.getAttribute('data-index'), 10);
    state.selected = idx;
    var btns = $('q-choices').querySelectorAll('.choice');
    for (var i = 0; i < btns.length; i++) btns[i].classList.toggle('selected', i === idx);
    if (state.timed) {
      state.answers[state.idx] = idx;
      var nextTimed = $('btn-next-timed');
      if (nextTimed) nextTimed.disabled = false;
      return;
    }
    $('btn-check').disabled = false;
    if (state.immediate) reveal();
  }

  function reveal() {
    if (state.revealed || state.timed) return;
    if (state.selected === null) return;
    state.revealed = true;
    var q = state.list[state.idx];
    var sel = state.selected;
    var isCorrect = sel === q.answer;
    state.answers[state.idx] = sel;

    var btns = $('q-choices').querySelectorAll('.choice');
    for (var i = 0; i < btns.length; i++) {
      btns[i].disabled = true;
      btns[i].classList.remove('selected');
      if (i === q.answer) btns[i].classList.add('correct');
      if (i === sel && !isCorrect) btns[i].classList.add('wrong');
    }

    if (isCorrect) removeWrong(q.id); else addWrong(q.id);

    var fb = $('q-feedback');
    fb.className = 'feedback ' + (isCorrect ? 'ok' : 'bad');
    var html = '<div class="fb-head">' + (isCorrect ? '정답입니다! ' + CIRCLED[q.answer] : '오답입니다. 정답은 ' + CIRCLED[q.answer] + ' — ' + esc(q.choices[q.answer])) + '</div>';
    html += '<div class="fb-body">' + esc(q.explain) + '</div>';
    if (q.article && ARTICLES[q.article]) {
      html += '<a class="fb-link" href="articles/' + encodeURIComponent(q.article) + '.html">📖 ' + esc(ARTICLES[q.article].title) + ' 문서에서 더 보기 →</a>';
    }
    fb.innerHTML = html;
    fb.hidden = false;

    $('btn-check').hidden = true;
    var nextBtn = $('btn-next');
    nextBtn.hidden = false;
    nextBtn.textContent = (state.idx === state.list.length - 1) ? '결과 보기 →' : '다음 문제 →';
  }

  function nextQuestion() {
    if (!state.revealed) return;
    if (state.idx >= state.list.length - 1) { showResult(); return; }
    state.idx += 1;
    renderQuestion();
    scrollToEl($('quiz-play'));
  }

  function nextTimed() {
    if (!state.timed) return;
    if (state.selected !== null) state.answers[state.idx] = state.selected;
    if (state.idx >= state.list.length - 1) { submitTimed(false); return; }
    state.idx += 1;
    renderQuestion();
    scrollToEl($('quiz-play'));
  }

  function submitTimed(auto) {
    if (!state.timed) return;
    stopTimer();
    state.timeUp = !!auto;
    for (var i = 0; i < state.list.length; i++) {
      var q = state.list[i];
      var ans = state.answers[i];
      if (ans === q.answer) removeWrong(q.id);
      else addWrong(q.id);
    }
    showResult();
  }

  /* ---------- 결과 ---------- */
  function showResult() {
    stopTimer();
    var total = state.list.length;
    var correct = 0;
    var fieldStats = {};
    for (var i = 0; i < total; i++) {
      var q = state.list[i];
      var ok = state.answers[i] === q.answer;
      if (!fieldStats[q.field]) fieldStats[q.field] = { correct: 0, total: 0 };
      fieldStats[q.field].total += 1;
      if (ok) { correct += 1; fieldStats[q.field].correct += 1; }
    }
    var pct = total ? Math.round((correct / total) * 100) : 0;
    state.lastSummary = { correct: correct, total: total, pct: pct, mode: state.mode, field: state.field, subject: state.subject, timed: state.timed, timeUp: state.timeUp, timerMin: state.timerMin };

    $('result-ring').style.setProperty('--pct', pct + '%');
    $('result-score').textContent = pct + '점';
    $('result-sub').textContent = '정답 ' + correct + ' / ' + total;
    var title;
    if (state.mode === 'exam') title = total + '문항 중 ' + correct + '문항 정답 (' + pct + '점)';
    else if (state.mode === 'timed') title = '타이머 모의고사 결과 (' + pct + '점)';
    else if (state.mode === 'past-cbt') title = '기출 유형 CBT 모의고사 결과 (' + pct + '점)';
    else if (state.mode === 'full-cbt') title = '실전 60문항 CBT 풀 모의고사 — ' + (correct >= FULL_CBT_PASS ? '합격' : '불합격') + ' (' + pct + '점)';
    else if (state.mode === 'past-subject') title = subjectName(state.subject) + ' 기출 유형 세트 결과 (' + pct + '점)';
    else if (state.mode === 'past-rand') title = '기출 빈출 랜덤 10문항 결과 (' + pct + '점)';
    else if (state.mode === 'field') title = fieldName(state.field) + ' 집중 연습 결과 (' + pct + '점)';
    else title = '오답 노트 복습 결과 (' + pct + '점)';
    $('result-title').textContent = title;

    var examLike = (state.mode === 'exam' || state.mode === 'timed' || state.mode === 'past-cbt' || state.mode === 'full-cbt');
    var verdict = $('result-verdict');
    if (state.mode === 'full-cbt') {
      if (correct >= FULL_CBT_PASS) {
        verdict.className = 'verdict-pill ok';
        verdict.textContent = '60점(36/60) 이상 합격! 🎉';
      } else {
        verdict.className = 'verdict-pill bad';
        verdict.textContent = '아쉬워요, 복습 추천 (' + correct + '/60)';
      }
      var prevBestFull = readBest();
      if (!prevBestFull || pct > prevBestFull.pct) {
        var df = new Date();
        var dateStrF = df.getFullYear() + '-' + ('0' + (df.getMonth() + 1)).slice(-2) + '-' + ('0' + df.getDate()).slice(-2);
        writeBest({ pct: pct, correct: correct, total: total, date: dateStrF });
      }
    } else if (examLike) {
      if (pct >= 60) { verdict.className = 'verdict-pill ok'; verdict.textContent = '합격 기준(60점) 충족 — 좋은 페이스입니다'; }
      else { verdict.className = 'verdict-pill bad'; verdict.textContent = '합격 기준(60점)까지 ' + (60 - pct) + '점 부족 — 오답 노트로 복습하세요'; }
      var prevBest = readBest();
      if (!prevBest || pct > prevBest.pct) {
        var d = new Date();
        var dateStr = d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
        writeBest({ pct: pct, correct: correct, total: total, date: dateStr });
      }
    } else if (pct >= 80) {
      verdict.className = 'verdict-pill ok'; verdict.textContent = '우수합니다 (80% 이상)';
    } else if (pct >= 60) {
      verdict.className = 'verdict-pill ok'; verdict.textContent = '합격 기준(60%) 충족';
    } else {
      verdict.className = 'verdict-pill bad'; verdict.textContent = '기초 문서를 다시 읽고 한 번 더 풀어 보세요';
    }

    /* 타이머 메모 */
    var timedNote = $('result-timed-note');
    if (timedNote) {
      if (state.timed) {
        timedNote.hidden = false;
        if (state.timeUp) {
          timedNote.textContent = '⏱ 제한시간(' + state.timerMin + '분)이 종료되어 자동 제출되었습니다. 미응답 문항은 오답(미응답)으로 처리되었습니다.';
        } else {
          var elapsed = Math.min(Math.round(state.timerMin * 60), Math.max(0, Math.round((Date.now() - state.startedAt) / 1000)));
          timedNote.textContent = '⏱ 제한시간 ' + state.timerMin + '분 중 약 ' + Math.floor(elapsed / 60) + '분 ' + (elapsed % 60) + '초 사용 후 제출했습니다.';
        }
      } else {
        timedNote.hidden = true;
        timedNote.textContent = '';
      }
    }

    /* 과목별 정답률 요약 바 (실전 60문항 CBT) */
    var fullSummary = $('result-full-summary');
    if (fullSummary) {
      if (state.mode === 'full-cbt') {
        var fsHtml = '<h3>과목별 정답률 요약</h3><div class="full-summary-bars" id="full-summary-bars">';
        var passed = correct >= FULL_CBT_PASS;
        fsHtml += '<p class="full-summary-line"><strong>합격 기준 60점(36/60)</strong> · 내 점수 ' + pct + '점(' + correct + '/60) — ' +
          (passed ? '<span class="verdict-pill ok">합격! 🎉</span>' : '<span class="verdict-pill bad">아쉬워요, 복습 추천 (' + correct + '/60)</span>') + '</p>';
        for (var fs = 0; fs < FULL_SUBJECTS.length; fs++) {
          var fsub = FULL_SUBJECTS[fs];
          var fst = fieldStats[fsub.field] || { correct: 0, total: 0 };
          var fp = fst.total ? Math.round((fst.correct / fst.total) * 100) : 0;
          fsHtml += '<div class="field-bar"><div class="fb-label"><span>' + esc(fsub.icon + ' ' + fsub.name) + '</span><span>' + fst.correct + '/' + fst.total + ' · ' + fp + '%</span></div>' +
            '<div class="fb-track"><div class="fb-fill" style="width:' + fp + '%"></div></div></div>';
        }
        fsHtml += '</div>';
        fullSummary.innerHTML = fsHtml;
        fullSummary.hidden = false;
      } else {
        fullSummary.hidden = true;
        fullSummary.innerHTML = '';
      }
    }

    /* 분야별 분석 */
    var barsHtml = '';
    var weakField = null, weakPct = 101;
    var order = Object.keys(fieldStats);
    for (var f = 0; f < order.length; f++) {
      var fk = order[f];
      var st = fieldStats[fk];
      var fpct = st.total ? Math.round((st.correct / st.total) * 100) : 0;
      if (fpct < weakPct) { weakPct = fpct; weakField = fk; }
      barsHtml += '<div class="field-bar"><div class="fb-label"><span>' + esc(fieldIcon(fk) + ' ' + fieldName(fk)) + '</span><span>' + st.correct + '/' + st.total + ' · ' + fpct + '%</span></div>' +
        '<div class="fb-track"><div class="fb-fill" style="width:' + fpct + '%"></div></div></div>';
    }
    $('result-field-bars').innerHTML = barsHtml;

    var weakEl = $('result-weak');
    if (weakField && weakPct < 100) {
      var rec = STATE_RECOMMEND[weakField] || [];
      var recLinks = '';
      for (var r = 0; r < rec.length; r++) {
        if (ARTICLES[rec[r]]) {
          recLinks += '<a class="chip" href="articles/' + encodeURIComponent(rec[r]) + '.html">' + esc(ARTICLES[rec[r]].title) + '</a>';
        }
      }
      weakEl.innerHTML = '<div class="callout warn"><div class="c-title">약점 분야 추천 학습</div>' +
        '<p><strong>' + esc(fieldName(weakField)) + '</strong> 정답률이 ' + weakPct + '%로 가장 낮습니다. 아래 문서를 먼저 복습해 보세요.</p>' +
        '<div class="chip-list">' + recLinks + '</div></div>';
      weakEl.hidden = false;
    } else {
      weakEl.hidden = true;
    }

    /* 오답 목록 */
    var wrongHtml = '';
    var wrongCount = 0;
    for (var w = 0; w < total; w++) {
      var qq = state.list[w];
      if (state.answers[w] === qq.answer) continue;
      wrongCount += 1;
      var my = state.answers[w];
      wrongHtml += '<div class="wrong-item"><div class="wi-q">' + (w + 1) + '. ' + esc(qq.q) + '</div>' +
        '<div class="wi-ans">내 답: <b class="wrong">' + (my === null || my === undefined ? '미응답' : CIRCLED[my] + ' ' + esc(qq.choices[my])) + '</b> / 정답: <b class="right">' + CIRCLED[qq.answer] + ' ' + esc(qq.choices[qq.answer]) + '</b></div>' +
        '<div class="wi-exp">' + esc(qq.explain) + '</div>' +
        (qq.article && ARTICLES[qq.article] ? '<a href="articles/' + encodeURIComponent(qq.article) + '.html">📖 ' + esc(ARTICLES[qq.article].title) + ' →</a>' : '') +
        '</div>';
    }
    var wrongHead = $('result-wrong-heading');
    if (wrongCount === 0) {
      wrongHead.textContent = '오답 없음 — 모든 문항을 맞혔습니다!';
      $('result-wrong-list').innerHTML = '';
    } else {
      wrongHead.textContent = '오답 다시 보기 (' + wrongCount + '문항)';
      $('result-wrong-list').innerHTML = wrongHtml;
    }

    var retryWrong = $('btn-retry-wrong');
    var wrongStored = readWrong().filter(function (id) { return !!byId(QUESTIONS, id); });
    retryWrong.disabled = wrongStored.length === 0;
    retryWrong.textContent = wrongStored.length ? '오답만 다시 풀기 (' + wrongStored.length + '문항)' : '오답 없음';

    showPanel('result');
    refreshSetup();
    scrollToTop();
  }

  var STATE_RECOMMEND = {
    theory: ['formula-cheat-30', 'ohm-law', 'ac-circuit', 'three-phase-power', 'voltage-drop-calc', 'short-circuit-current', 'circuit-connection'],
    machine: ['transformer', 'induction-motor', 'motor-starting-methods', 'inverter-vfd-basics', 'ups-battery-system', 'wire-ampacity-breaker', 'resistor-color-code'],
    code: ['kc-grounding', 'wire-color-code', 'wire-ampacity-breaker', 'conduit-fill-bending', 'surge-arrester-lightning', 'insulation-ground-testing', 'electric-safety-legal-terms'],
    practical: ['practical-mistakes-top10', 'practical-overview', 'sequence-control', 'panel-wiring-ferrule', 'safety-loto', 'tools-guide', 'multimeter-clamp-guide', 'plc-basics']
  };

  /* ---------- 바인딩 ---------- */
  function bind() {
    var startBtns = document.querySelectorAll('[data-quiz-start]');
    for (var i = 0; i < startBtns.length; i++) {
      startBtns[i].addEventListener('click', function () {
        var mode = this.getAttribute('data-quiz-start');
        var field = this.getAttribute('data-quiz-field') || null;
        var subject = this.getAttribute('data-quiz-subject') || null;
        var timerAttr = this.getAttribute('data-quiz-timer');
        var min = timerAttr ? parseFloat(timerAttr) : getTimerMin();
        var imm = $('quiz-immediate') ? $('quiz-immediate').checked : false;
        startMode(mode, field, subject, imm, min);
      });
    }
    var tabBtns = document.querySelectorAll('[data-quiz-tab]');
    for (var t = 0; t < tabBtns.length; t++) {
      tabBtns[t].addEventListener('click', function () {
        activateSetupTab(this.getAttribute('data-quiz-tab'), true);
      });
    }
    var jumpBtns = document.querySelectorAll('[data-quiz-jump]');
    for (var j = 0; j < jumpBtns.length; j++) {
      jumpBtns[j].addEventListener('click', function () {
        var target = this.getAttribute('data-quiz-jump');
        if (target === 'general') activateSetupTab('general', true);
        else activateSetupTab('past', true);
        showPanel('setup');
        refreshSetup();
        scrollToEl($('quiz-setup'));
      });
    }
    $('btn-check').addEventListener('click', reveal);
    $('btn-next').addEventListener('click', nextQuestion);
    if ($('btn-next-timed')) $('btn-next-timed').addEventListener('click', nextTimed);
    if ($('btn-submit-timed')) $('btn-submit-timed').addEventListener('click', function () { submitTimed(false); });
    $('btn-quit').addEventListener('click', function () { stopTimer(); showPanel('setup'); refreshSetup(); });
    $('btn-retry').addEventListener('click', function () {
      var imm = $('quiz-immediate') ? $('quiz-immediate').checked : false;
      startMode(state.mode, state.field, state.subject, imm, state.timed ? state.timerMin : getTimerMin());
    });
    $('btn-retry-wrong').addEventListener('click', function () {
      var imm = $('quiz-immediate') ? $('quiz-immediate').checked : false;
      startMode('wrong', null, null, imm, getTimerMin());
    });
    $('btn-to-setup').addEventListener('click', function () { stopTimer(); showPanel('setup'); refreshSetup(); });
    var shareBtn = $('btn-share-score');
    if (shareBtn) shareBtn.addEventListener('click', shareScore);
    $('btn-setup-wrong').addEventListener('click', function () {
      var imm = $('quiz-immediate') ? $('quiz-immediate').checked : false;
      startMode('wrong', null, null, imm, getTimerMin());
    });
    $('btn-clear-wrong').addEventListener('click', function () {
      writeWrong([]);
      refreshSetup();
      var msg = $('setup-msg');
      if (msg) { msg.hidden = false; msg.textContent = '오답 노트를 비웠습니다.'; }
    });
    window.addEventListener('hashchange', function () {
      var setupEl = $('quiz-setup');
      if (!setupEl || setupEl.hidden) return;
      var h = String(window.location.hash || '').replace('#', '').toLowerCase();
      if (h === 'past' || h === 'cbt' || h === 'general' || h === 'full') activateSetupTab(h === 'general' ? 'general' : 'past', false);
    });
  }

  function tabFromHash() {
    var h = '';
    try { h = String(window.location.hash || '').replace('#', '').toLowerCase(); } catch (e) { h = ''; }
    if (h === 'general') return 'general';
    if (h === 'past' || h === 'cbt' || h === 'past-cbt' || h === 'full') return 'past';
    return 'past';
  }

  function initFromQuery() {
    try {
      var params = new URLSearchParams(window.location.search);
      var f = params.get('field');
      if (f && FIELDS[f]) {
        startMode('field', f, null, false, getTimerMin());
        return;
      }
      var mode = params.get('mode');
      if (mode === 'exam') { startMode('exam', null, null, false, getTimerMin()); return; }
      if (mode === 'wrong') { startMode('wrong', null, null, false, getTimerMin()); return; }
      if (mode === 'full' || mode === 'full-cbt') { startMode('full-cbt', null, null, false, 60); return; }
      if (mode === 'past' || mode === 'cbt') { startMode('past-cbt', null, null, false, getTimerMin()); return; }
      var hq = String(window.location.hash || '').replace('#', '').toLowerCase();
      if (hq === 'past' || hq === 'cbt' || hq === 'past-cbt' || hq === 'full') {
        activateSetupTab('past', false);
        var targetEl = (hq === 'full' && $('full-cbt-start')) ? $('full-cbt-start') : $('quiz-setup');
        if (targetEl && typeof targetEl.scrollIntoView === 'function') {
          try { targetEl.scrollIntoView({ block: 'start' }); } catch (e) { /* 무시 */ }
        }
      }
    } catch (e) { /* 무시 */ }
  }

  refreshSetup();
  bind();
  activateSetupTab(tabFromHash(), false);
  showPanel('setup');
  initFromQuery();
})();
