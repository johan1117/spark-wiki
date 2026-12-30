/* 스파크 위키 — 전기 기초 공식 계산기 5종 */
(function () {
  'use strict';

  function $(id) { return document.getElementById(id); }

  function parseNum(el) {
    if (!el) return null;
    var raw = String(el.value || '').trim().replace(/,/g, '');
    if (raw === '') return null;
    var n = parseFloat(raw);
    if (!isFinite(n)) return NaN;
    return n;
  }

  function fmt(n) {
    if (n === null || n === undefined || !isFinite(n)) return '—';
    var a = Math.abs(n);
    if (a !== 0 && (a >= 1e7 || a < 1e-4)) return n.toExponential(3);
    var r = parseFloat(n.toPrecision(6));
    try {
      return r.toLocaleString('ko-KR', { maximumFractionDigits: 6 });
    } catch (e) {
      return String(r);
    }
  }

  function showError(box, msg) {
    box.className = 'calc-result error';
    box.innerHTML = '<h3>확인해 주세요</h3><div>' + msg + '</div>';
    box.hidden = false;
  }

  function showResult(box, title, items, noteHtml, verdictHtml) {
    var html = '<h3>' + title + '</h3><div class="result-grid">';
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      html += '<div class="result-item' + (it.hit ? ' hit' : '') + '">' +
        '<div class="ri-label">' + it.label + '</div>' +
        '<div class="ri-value">' + it.value + (it.unit ? ' <small>' + it.unit + '</small>' : '') + '</div></div>';
    }
    html += '</div>';
    if (verdictHtml) html += verdictHtml;
    if (noteHtml) html += '<div class="result-note">' + noteHtml + '</div>';
    box.className = 'calc-result';
    box.innerHTML = html;
    box.hidden = false;
  }

  /* ---------------- 탭 ---------------- */
  var tabs = document.querySelectorAll('.calc-tab');
  var panels = document.querySelectorAll('.calc-panel');
  function activateTab(key, updateHash) {
    var found = false;
    for (var i = 0; i < panels.length; i++) {
      var on = panels[i].getAttribute('data-panel') === key;
      panels[i].hidden = !on;
      if (on) found = true;
    }
    if (!found) return;
    for (var j = 0; j < tabs.length; j++) {
      var active = tabs[j].getAttribute('data-tab') === key;
      tabs[j].classList.toggle('active', active);
      tabs[j].setAttribute('aria-selected', active ? 'true' : 'false');
    }
    if (updateHash) {
      try { window.history.replaceState(null, '', '#' + key); } catch (e) { /* 무시 */ }
    }
  }
  for (var t = 0; t < tabs.length; t++) {
    tabs[t].addEventListener('click', function () {
      activateTab(this.getAttribute('data-tab'), true);
    });
  }
  if (tabs.length) {
    var initial = (window.location.hash || '').replace('#', '');
    activateTab(initial || tabs[0].getAttribute('data-tab'), false);
  }

  /* ---------------- 1. 옴의 법칙 ---------------- */
  var ohmKeys = ['v', 'i', 'r', 'p'];
  var ohmUnit = { v: 'V', i: 'A', r: 'Ω', p: 'W' };
  var ohmLabel = { v: '전압 V', i: '전류 I', r: '저항 R', p: '전력 P' };

  function calcOhm() {
    var box = $('ohm-result');
    if (!box) return;
    var vals = {};
    var count = 0;
    var bad = false;
    for (var k = 0; k < ohmKeys.length; k++) {
      var key = ohmKeys[k];
      var el = $('ohm-' + key);
      var raw = String(el.value || '').trim();
      if (raw === '') { vals[key] = null; continue; }
      var n = parseFloat(raw.replace(/,/g, ''));
      if (!isFinite(n)) { bad = true; break; }
      vals[key] = n;
      count++;
    }
    if (bad) { showError(box, '숫자만 입력할 수 있습니다.'); return; }
    if (count !== 2) {
      showError(box, '전압(V) · 전류(I) · 저항(R) · 전력(P) 중 <strong>정확히 2개</strong>만 입력하세요. 나머지 2개를 자동으로 계산합니다.');
      $('ohm-formula').textContent = '';
      return;
    }

    var v = vals.v, cur = vals.i, r = vals.r, p = vals.p;
    var used = '';
    var zeroMsg = '0이 들어가면 계산할 수 없는 조합입니다. 값을 확인하세요.';

    if (v !== null && cur !== null) {
      if (cur === 0) { showError(box, zeroMsg); return; }
      r = v / cur; p = v * cur;
      used = 'V, I → R = V ÷ I, P = V × I';
    } else if (v !== null && r !== null) {
      if (r === 0) { showError(box, zeroMsg); return; }
      cur = v / r; p = v * cur;
      used = 'V, R → I = V ÷ R, P = V × I (= V² ÷ R)';
    } else if (v !== null && p !== null) {
      if (v === 0) { showError(box, zeroMsg); return; }
      cur = p / v; r = v / cur;
      used = 'V, P → I = P ÷ V, R = V ÷ I (= V² ÷ P)';
    } else if (cur !== null && r !== null) {
      v = cur * r; p = v * cur;
      used = 'I, R → V = I × R, P = V × I (= I² × R)';
    } else if (cur !== null && p !== null) {
      if (cur === 0) { showError(box, zeroMsg); return; }
      v = p / cur; r = p / (cur * cur);
      used = 'I, P → V = P ÷ I, R = P ÷ I²';
    } else if (r !== null && p !== null) {
      if (r <= 0 || p < 0) { showError(box, zeroMsg); return; }
      v = Math.sqrt(p * r); cur = Math.sqrt(p / r);
      used = 'R, P → V = √(P × R), I = √(P ÷ R)';
    } else {
      showError(box, '가능한 조합으로 2개를 입력하세요.');
      return;
    }

    var items = [];
    for (var j = 0; j < ohmKeys.length; j++) {
      var kk = ohmKeys[j];
      var computed = vals[kk] === null;
      var value = kk === 'v' ? v : kk === 'i' ? cur : kk === 'r' ? r : p;
      items.push({ label: ohmLabel[kk], value: fmt(value), unit: ohmUnit[kk], hit: computed });
    }
    // 입력값 칸에도 계산 결과를 채워 넣어 재계산을 쉽게 함
    $('ohm-v').value = fmt(v).replace(/,/g, '');
    $('ohm-i').value = fmt(cur).replace(/,/g, '');
    $('ohm-r').value = fmt(r).replace(/,/g, '');
    $('ohm-p').value = fmt(p).replace(/,/g, '');

    showResult(box, '옴의 법칙 계산 결과', items,
      '사용한 관계: <span class="eq">' + used + '</span><br>보조 공식: P = V × I = I² × R = V² ÷ R',
      null);
    $('ohm-formula').textContent = used;
  }

  function clearOhm() {
    var ids = ['ohm-v', 'ohm-i', 'ohm-r', 'ohm-p'];
    for (var i = 0; i < ids.length; i++) $(ids[i]).value = '';
    $('ohm-result').hidden = true;
  }
  function exampleOhm() {
    clearOhm();
    $('ohm-v').value = '100';
    $('ohm-r').value = '20';
    calcOhm();
  }
  if ($('ohm-calc')) {
    $('ohm-calc').addEventListener('click', calcOhm);
    $('ohm-clear').addEventListener('click', clearOhm);
    $('ohm-example').addEventListener('click', exampleOhm);
  }

  /* ---------------- 2. 단상/3상 전력·전류 ---------------- */
  function syncPowerVoltage() {
    var phase = $('pw-phase');
    var volt = $('pw-volt');
    if (!phase || !volt) return;
    var cur = String(volt.value).trim();
    if (phase.value === 'three' && (cur === '220' || cur === '')) volt.value = '380';
    if (phase.value === 'single' && (cur === '380' || cur === '')) volt.value = '220';
  }
  function calcPower() {
    var box = $('pw-result');
    if (!box) return;
    var phase = $('pw-phase').value;
    var v = parseNum($('pw-volt'));
    var pkw = parseNum($('pw-p'));
    var pf = parseNum($('pw-pf'));
    if (v === null || pkw === null || pf === null) { showError(box, '전압 · 부하 전력 · 역률을 모두 입력하세요.'); return; }
    if (v <= 0 || pkw <= 0) { showError(box, '전압과 전력은 0보다 커야 합니다.'); return; }
    if (pf <= 0 || pf > 1) { showError(box, '역률은 0보다 크고 1 이하여야 합니다. (예: 0.8 또는 80%)'); return; }

    var P = pkw * 1000;
    var S = P / pf;                        /* 피상전력 [VA] */
    var Q = Math.sqrt(Math.max(0, S * S - P * P));
    var k = phase === 'three' ? Math.sqrt(3) : 1;
    var I = S / (k * v);
    var formula = phase === 'three'
      ? 'I = P ÷ (√3 × V × cosθ) = ' + fmt(pkw) + 'kW ÷ (√3 × ' + fmt(v) + 'V × ' + fmt(pf) + ')'
      : 'I = P ÷ (V × cosθ) = ' + fmt(pkw) + 'kW ÷ (' + fmt(v) + 'V × ' + fmt(pf) + ')';

    showResult(box, (phase === 'three' ? '3상' : '단상') + ' 전력·전류 계산 결과', [
      { label: '부하 전류 I', value: fmt(I), unit: 'A', hit: true },
      { label: '피상전력 S', value: fmt(S / 1000), unit: 'kVA', hit: true },
      { label: '유효전력 P', value: fmt(pkw), unit: 'kW' },
      { label: '무효전력 Q', value: fmt(Q / 1000), unit: 'kvar', hit: true }
    ],
      '계산식: <span class="eq">' + formula + '</span><br>' +
      'S = P ÷ cosθ, Q = √(S² − P²) = S × sinθ<br>' +
      '3상 평형 부하는 피상전력 S = √3 × V(선간) × I 입니다.', null);
  }
  if ($('pw-calc')) {
    $('pw-calc').addEventListener('click', calcPower);
    $('pw-phase').addEventListener('change', function () { syncPowerVoltage(); });
    $('pw-clear').addEventListener('click', function () {
      $('pw-p').value = '';
      $('pw-result').hidden = true;
    });
  }

  /* ---------------- 3. 전압강하 ---------------- */
  function syncDropVoltage() {
    var phase = $('drop-phase');
    var volt = $('drop-volt');
    if (!phase || !volt) return;
    var cur = String(volt.value).trim();
    if (phase.value === 'three' && (cur === '220' || cur === '')) volt.value = '380';
    if (phase.value === 'single' && (cur === '380' || cur === '')) volt.value = '220';
  }
  function calcDrop() {
    var box = $('drop-result');
    if (!box) return;
    var phase = $('drop-phase').value;
    var mat = $('drop-mat').value;
    var area = parseNum($('drop-area'));
    var len = parseNum($('drop-len'));
    var cur = parseNum($('drop-curr'));
    var pfRaw = parseNum($('drop-pf'));
    var volt = parseNum($('drop-volt'));
    var limitPct = parseFloat($('drop-limit').value);

    if (area === null || len === null || cur === null || volt === null) {
      showError(box, '전선 단면적 · 길이 · 전류 · 기준 전압을 모두 입력하세요.'); return;
    }
    if (area <= 0 || len <= 0 || volt <= 0) { showError(box, '단면적·길이·전압은 0보다 커야 합니다.'); return; }
    if (cur < 0) { showError(box, '전류는 0 이상이어야 합니다.'); return; }

    var pf = (pfRaw === null) ? 1 : pfRaw;
    if (pf > 1 && pf <= 100) pf = pf / 100;
    if (pf <= 0 || pf > 1) { showError(box, '역률은 0보다 크고 1 이하여야 합니다. (예: 1 또는 0.8)'); return; }

    var rho = (mat === 'al') ? 28.6 : 17.8;   /* Ω·mm²/km (동 17.8, 알루미늄 28.6 — 교재 기준 근사값) */
    var R = rho * len / 1000 / area;          /* 도체 1가닥 저항 [Ω] */
    var k = (phase === 'three') ? Math.sqrt(3) : 2;
    var e = k * cur * R * pf;                 /* 전압강하 [V], 리액턴스 무시 */
    var pct = e / volt * 100;
    var ok = pct <= limitPct;

    var verdict = ok
      ? '<span class="result-verdict ok">허용 기준 이내 (' + fmt(pct) + '% ≤ ' + limitPct + '%)</span>'
      : '<span class="result-verdict bad">허용 기준 초과 (' + fmt(pct) + '% &gt; ' + limitPct + '%) — 전선 굵기 한 단계 상향 또는 길이 단축 검토</span>';

    var formula = (phase === 'three' ? '3상 3선식: e = √3 × I × R × cosθ' : '단상 2선식: e = 2 × I × R × cosθ') +
      ' = ' + fmt(k === 2 ? 2 : '1.732') + ' × ' + fmt(cur) + 'A × ' + fmt(R) + 'Ω × ' + fmt(pf);

    showResult(box, '전압강하 계산 결과', [
      { label: '도체 저항 R (1가닥)', value: fmt(R), unit: 'Ω' },
      { label: '전압강하 e', value: fmt(e), unit: 'V', hit: true },
      { label: '전압강하율', value: fmt(pct), unit: '%', hit: true },
      { label: '허용 기준', value: fmt(limitPct), unit: '%' }
    ], '계산식: <span class="eq">' + formula + '</span><br>' +
      'R = ρ × L ÷ A (ρ: ' + (mat === 'al' ? '알루미늄 28.6' : '동 17.8') + ' Ω·mm²/km), 전압강하율 = e ÷ V × 100<br>' +
      'KEC 232.3.9: 저압 수전은 조명 3%·기타 5%, 고압 이상 수전은 조명 6%·기타 8% 이하(인입구~기기 전체 경로, 100m 초과 시 m당 0.005%·최대 0.5% 가산). ' +
      '리액턴스는 일반 배선(단면적 50㎟ 미만)에서 무시했다.', verdict);
  }
  if ($('drop-calc')) {
    $('drop-calc').addEventListener('click', calcDrop);
    $('drop-phase').addEventListener('change', syncDropVoltage);
    $('drop-clear').addEventListener('click', function () {
      $('drop-area').value = ''; $('drop-len').value = ''; $('drop-curr').value = '';
      $('drop-pf').value = '1';
      $('drop-result').hidden = true;
    });
  }

  /* ---------------- 4. 직렬·병렬 합성 ---------------- */
  function calcComb() {
    var box = $('comb-result');
    if (!box) return;
    var kind = $('comb-kind').value;   /* resistor | capacitor */
    var mode = $('comb-mode').value;   /* series | parallel */
    var raw = String($('comb-values').value || '').trim();
    if (!raw) { showError(box, '값을 쉼표 또는 공백으로 구분해 2개 이상 입력하세요. (예: 3, 6)'); return; }
    var parts = raw.split(/[\s,;]+/).filter(function (s) { return s.length > 0; });
    var arr = [];
    for (var i = 0; i < parts.length; i++) {
      var n = parseFloat(parts[i].replace(/,/g, ''));
      if (!isFinite(n) || n <= 0) { showError(box, '모든 값은 0보다 큰 숫자여야 합니다.'); return; }
      arr.push(n);
    }
    if (arr.length < 2) { showError(box, '합성하려면 2개 이상의 값이 필요합니다.'); return; }

    var kindName = kind === 'resistor' ? '저항' : '커패시터';
    var unit = kind === 'resistor' ? 'Ω' : 'μF';
    var total = 0;
    var terms = [];
    var formulaText = '';

    if ((kind === 'resistor' && mode === 'series') || (kind === 'capacitor' && mode === 'parallel')) {
      /* 합 = 단순 합 */
      for (var a = 0; a < arr.length; a++) { total += arr[a]; terms.push(fmt(arr[a])); }
      formulaText = kind === 'resistor'
        ? 'R = R₁ + R₂ + … + Rn'
        : 'C = C₁ + C₂ + … + Cn';
    } else {
      /* 역수의 합 */
      var sumInv = 0;
      for (var b = 0; b < arr.length; b++) { sumInv += 1 / arr[b]; terms.push('1/' + fmt(arr[b])); }
      total = 1 / sumInv;
      formulaText = kind === 'resistor'
        ? '1/R = 1/R₁ + 1/R₂ + … + 1/Rn'
        : '1/C = 1/C₁ + 1/C₂ + … + 1/Cn';
    }

    var connName = mode === 'series' ? '직렬' : '병렬';
    var detail = kindName + ' ' + connName + ' 합성: <span class="eq">' + formulaText + '</span><br>' +
      '대입: ' + terms.join(mode === 'series' && kind === 'resistor' ? ' + ' : (kind === 'capacitor' && mode === 'parallel' ? ' + ' : ' ; ')) +
      (mode === 'parallel' && kind === 'resistor' || mode === 'series' && kind === 'capacitor' ? ' → 역수의 합 ' + fmt(1 / total) + ' → 합성값 ' + fmt(total) + unit : '') ;

    showResult(box, kindName + ' ' + connName + ' 합성 계산 결과', [
      { label: kindName + ' 개수', value: String(arr.length), unit: '개' },
      { label: '합성 ' + kindName, value: fmt(total), unit: unit, hit: true }
    ], detail,
      '<span class="result-verdict ok">' + kindName + ' ' + connName + ' 연결: 합성 ' + fmt(total) + ' ' + unit + '</span>');
  }
  if ($('comb-calc')) {
    $('comb-calc').addEventListener('click', calcComb);
    $('comb-clear').addEventListener('click', function () { $('comb-values').value = ''; $('comb-result').hidden = true; });
    var kindSel = $('comb-kind');
    kindSel.addEventListener('change', function () {
      var unit = kindSel.value === 'resistor' ? 'Ω (예: 3, 6)' : 'μF (예: 2, 3)';
      $('comb-unit-hint').textContent = unit;
    });
  }

  /* ---------------- 5. 역률 개선 콘덴서 ---------------- */
  function parsePf(el) {
    var v = parseNum(el);
    if (v === null || isNaN(v)) return v;
    if (v > 1 && v <= 100) v = v / 100;
    return v;
  }
  function calcPf() {
    var box = $('pf-result');
    if (!box) return;
    var pkw = parseNum($('pf-p'));
    var pf1 = parsePf($('pf-now'));
    var pf2 = parsePf($('pf-target'));
    var volt = parseNum($('pf-volt'));
    var freq = parseNum($('pf-freq'));
    var conn = $('pf-type').value; /* single | delta | star */

    if (pkw === null || pf1 === null || pf2 === null || volt === null || freq === null) {
      showError(box, '부하 전력 · 현재 역률 · 목표 역률 · 전압 · 주파수를 모두 입력하세요.'); return;
    }
    if (pkw <= 0 || volt <= 0 || freq <= 0) { showError(box, '전력·전압·주파수는 0보다 커야 합니다.'); return; }
    if (pf1 <= 0 || pf1 > 1 || pf2 <= 0 || pf2 > 1) { showError(box, '역률은 0보다 크고 1 이하여야 합니다. (예: 0.7 또는 70)'); return; }
    if (pf2 <= pf1) { showError(box, '목표 역률은 현재 역률보다 <strong>높아야</strong> 합니다. (현재 ' + fmt(pf1) + ' → 목표 ' + fmt(pf2) + ')'); return; }

    var theta1 = Math.acos(pf1);
    var theta2 = Math.acos(pf2);
    var Qc = pkw * (Math.tan(theta1) - Math.tan(theta2)); /* kvar */
    var QcVar = Qc * 1000;                                 /* var */
    var denom = (conn === 'delta') ? (3 * 2 * Math.PI * freq * volt * volt) : (2 * Math.PI * freq * volt * volt);
    var C = QcVar / denom;                                 /* F */
    var Cuf = C * 1e6;                                     /* μF */
    var connName = conn === 'single' ? '단상' : (conn === 'delta' ? '3상 Δ결선' : '3상 Y결선');

    var Q1 = pkw * Math.tan(theta1);
    var Q2 = pkw * Math.tan(theta2);

    showResult(box, '역률 개선 콘덴서 용량 계산 결과', [
      { label: '필요 콘덴서 용량 Qc', value: fmt(Qc), unit: 'kvar', hit: true },
      { label: '콘덴서 정전용량 C', value: fmt(Cuf), unit: 'μF', hit: true },
      { label: '개선 전 무효전력 Q₁', value: fmt(Q1), unit: 'kvar' },
      { label: '개선 후 무효전력 Q₂', value: fmt(Q2), unit: 'kvar' }
    ],
      '계산식: <span class="eq">Qc = P × (tan θ₁ − tan θ₂) = ' + fmt(pkw) + ' × (' + fmt(Math.tan(theta1)) + ' − ' + fmt(Math.tan(theta2)) + ') = ' + fmt(Qc) + ' kvar</span><br>' +
      (conn === 'delta'
        ? '3상 Δ결선: C = Qc × 10³ ÷ (3 × 2π f V²) — 상당(相當) 정전용량이며 3개를 각각 설치합니다.'
        : (conn === 'star' ? '3상 Y결선: C = Qc × 10³ ÷ (2π f V²) — 상당 정전용량(V는 선간전압).' : '단상: C = Qc × 10³ ÷ (2π f V²).')) +
      '<br>θ₁ = cos⁻¹(' + fmt(pf1) + ') ≈ ' + fmt(theta1 * 180 / Math.PI) + '°, θ₂ = cos⁻¹(' + fmt(pf2) + ') ≈ ' + fmt(theta2 * 180 / Math.PI) + '°', null);
  }
  if ($('pf-calc')) {
    $('pf-calc').addEventListener('click', calcPf);
    $('pf-clear').addEventListener('click', function () { $('pf-result').hidden = true; });
  }
})();
