/* 스파크 위키 — 전기 기초 공식 계산기 12종 */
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

  /* ---------------- 6. 전동기 정격·기동전류 ---------------- */
  function calcMotor() {
    var box = $('motor-result');
    if (!box) return;
    var phase = $('motor-phase').value;
    var kw = parseNum($('motor-kw'));
    var volt = parseNum($('motor-volt'));
    var effRaw = parseNum($('motor-eff'));
    var pfRaw = parseNum($('motor-pf'));
    var dolMult = parseNum($('motor-dol'));
    var method = $('motor-method').value;
    var tapRaw = parseNum($('motor-tap'));

    if (kw === null || isNaN(kw) || volt === null || isNaN(volt) || effRaw === null || isNaN(effRaw) || pfRaw === null || isNaN(pfRaw)) {
      showError(box, '정격 출력 · 전압 · 효율 · 역률을 모두 숫자로 입력하세요.'); return;
    }
    if (kw <= 0 || volt <= 0) { showError(box, '정격 출력과 전압은 0보다 커야 합니다.'); return; }
    var eff = (effRaw > 1) ? effRaw / 100 : effRaw;
    var pf = (pfRaw > 1) ? pfRaw / 100 : pfRaw;
    if (eff <= 0 || eff > 1) { showError(box, '효율은 0보다 크고 100% 이하여야 합니다. (예: 90 또는 0.9)'); return; }
    if (pf <= 0 || pf > 1) { showError(box, '역률은 0보다 크고 1 이하여야 합니다. (예: 0.85 또는 85)'); return; }
    if (dolMult === null || isNaN(dolMult)) dolMult = 6;
    if (dolMult <= 0 || dolMult > 15) { showError(box, '직입기동 전류 배율은 1~15 사이의 값이어야 합니다. (보통 5~7배)'); return; }
    if (tapRaw === null || isNaN(tapRaw)) tapRaw = 65;
    var k = (tapRaw > 1) ? tapRaw / 100 : tapRaw;
    if (k <= 0 || k > 1) { showError(box, '리액터 탭 전압비는 0보다 크고 100% 이하여야 합니다. (예: 65)'); return; }

    var P = kw * 1000;
    var I = (phase === 'three') ? P / (Math.sqrt(3) * volt * eff * pf) : P / (volt * eff * pf);
    var iDol = I * dolMult;
    var iYd = iDol / 3;
    var iRe = iDol * k;
    var iVfd = I * 1.5;
    var iStart = iDol, ratio = dolMult, torqueText = '약 100%(기준)', methodName = '직입기동(DOL)';
    if (method === 'ydelta') {
      iStart = iYd; ratio = dolMult / 3; torqueText = '약 33%(직입의 1/3)'; methodName = 'Y-Δ 기동';
    } else if (method === 'reactor') {
      iStart = iRe; ratio = dolMult * k; torqueText = '약 ' + fmt(k * k * 100) + '%(직입의 k²배)'; methodName = '직렬 리액터 기동(' + fmt(k * 100) + '% 탭)';
    } else if (method === 'vfd') {
      iStart = iVfd; ratio = 1.5; torqueText = '정격토크까지 가능'; methodName = '인버터(VFD) 기동';
    }

    var P1 = kw / eff;
    var S = (phase === 'three') ? Math.sqrt(3) * volt * I / 1000 : volt * I / 1000;
    var formula = (phase === 'three')
      ? 'I = P ÷ (√3 × V × η × cosθ) = ' + fmt(kw) + 'kW ÷ (√3 × ' + fmt(volt) + 'V × ' + fmt(eff) + ' × ' + fmt(pf) + ') = ' + fmt(I) + 'A'
      : 'I = P ÷ (V × η × cosθ) = ' + fmt(kw) + 'kW ÷ (' + fmt(volt) + 'V × ' + fmt(eff) + ' × ' + fmt(pf) + ') = ' + fmt(I) + 'A';

    function row(name, val, mult, tq, active) {
      var c = active ? ' style="font-weight:800"' : '';
      return '<tr' + c + '><td>' + name + '</td><td>' + fmt(val) + ' A</td><td>×' + fmt(mult) + '</td><td>' + tq + '</td></tr>';
    }
    var table = '<div class="table-wrap"><table><thead><tr><th>기동 방식</th><th>기동전류</th><th>배율</th><th>기동토크(예상)</th></tr></thead><tbody>' +
      row('직입기동(DOL)', iDol, dolMult, '약 100%(기준)', method === 'dol') +
      row('Y-Δ 기동', iYd, dolMult / 3, '약 33%', method === 'ydelta') +
      row('직렬 리액터(' + fmt(k * 100) + '% 탭)', iRe, dolMult * k, '약 ' + fmt(k * k * 100) + '%', method === 'reactor') +
      row('인버터(VFD, 150%)', iVfd, 1.5, '정격토크까지 가능', method === 'vfd') +
      '</tbody></table></div>';

    showResult(box, '전동기 정격·기동전류 계산 결과 — ' + methodName, [
      { label: '정격전류 I', value: fmt(I), unit: 'A', hit: true },
      { label: '기동전류 I_s', value: fmt(iStart), unit: 'A', hit: true },
      { label: '기동전류 배율', value: '×' + fmt(ratio), unit: '' },
      { label: '입력 전력 P₁ (P ÷ η)', value: fmt(P1), unit: 'kW' },
      { label: '피상전력 S', value: fmt(S), unit: 'kVA' }
    ],
      '계산식: <span class="eq">' + formula + '</span><br>' +
      'Y-Δ 기동: 기동전류·기동토크 모두 직입기동의 1/3 &nbsp;·&nbsp; 직렬 리액터: 전류 k배, 토크 k²배 &nbsp;·&nbsp; 인버터: 정격의 약 100~150%<br>' +
      '기동토크(예상): ' + torqueText + table,
      '<span class="result-verdict ok">' + methodName + ' 적용 시 기동전류 약 ' + fmt(iStart) + ' A (정격의 ×' + fmt(ratio) + ')</span>');
  }
  function clearMotor() {
    $('motor-kw').value = '';
    $('motor-result').hidden = true;
  }
  function exampleMotor() {
    $('motor-phase').value = 'three';
    $('motor-kw').value = '11';
    $('motor-volt').value = '380';
    $('motor-eff').value = '90';
    $('motor-pf').value = '0.85';
    $('motor-dol').value = '6';
    $('motor-tap').value = '65';
    $('motor-method').value = 'dol';
    calcMotor();
  }
  if ($('motor-calc')) {
    $('motor-calc').addEventListener('click', calcMotor);
    $('motor-clear').addEventListener('click', clearMotor);
    $('motor-example').addEventListener('click', exampleMotor);
  }

  /* ---------------- 7. 조도·등기구 수 ---------------- */
  function calcLight() {
    var box = $('light-result');
    if (!box) return;
    var E = parseNum($('light-e'));
    var A = parseNum($('light-area'));
    var F = parseNum($('light-flux'));
    var U = parseNum($('light-u'));
    var M = parseNum($('light-m'));
    if (E === null || A === null || F === null || U === null || M === null) {
      showError(box, '목표 조도 · 면적 · 등기구당 광속 · 조명률 · 보수율을 모두 입력하세요.'); return;
    }
    if (isNaN(E) || isNaN(A) || isNaN(F) || isNaN(U) || isNaN(M) || E <= 0 || A <= 0 || F <= 0) {
      showError(box, '조도·면적·광속은 0보다 큰 숫자여야 합니다.'); return;
    }
    if (U <= 0 || U > 1) { showError(box, '조명률 U는 0보다 크고 1 이하여야 합니다. (보통 0.4~0.7)'); return; }
    if (M <= 0 || M > 1) { showError(box, '보수율 M은 0보다 크고 1 이하여야 합니다. (보통 0.7~0.8)'); return; }

    var Nraw = E * A / (F * U * M);
    var N = Math.ceil(Nraw - 1e-9);
    var totalFlux = E * A / (U * M);
    var Eact = N * F * U * M / A;
    var areaPer = A / N;

    showResult(box, '조도·등기구 수 계산 결과', [
      { label: '필요 등기구 수 N (올림)', value: fmt(N), unit: '개', hit: true },
      { label: '설치 후 평균 조도 E′', value: fmt(Eact), unit: 'lx', hit: true },
      { label: '총 필요 광속 Φ', value: fmt(totalFlux), unit: 'lm' },
      { label: '등기구 1개당 담당 면적', value: fmt(areaPer), unit: '㎡' }
    ],
      '계산식: <span class="eq">N = E × A ÷ (F × U × M) = ' + fmt(E) + ' × ' + fmt(A) + ' ÷ (' + fmt(F) + ' × ' + fmt(U) + ' × ' + fmt(M) + ') = ' + fmt(Nraw) + ' → 올림 ' + fmt(N) + '개</span><br>' +
      '총 필요 광속 Φ = E × A ÷ (U × M) = ' + fmt(E) + ' × ' + fmt(A) + ' ÷ (' + fmt(U) + ' × ' + fmt(M) + ') = ' + fmt(totalFlux) + ' lm<br>' +
      '설치 후 평균 조도 E′ = N × F × U × M ÷ A = ' + fmt(N) + ' × ' + fmt(F) + ' × ' + fmt(U) + ' × ' + fmt(M) + ' ÷ ' + fmt(A) + ' = ' + fmt(Eact) + ' lx',
      '<span class="result-verdict ok">목표 조도 ' + fmt(E) + ' lx 충족 — 등기구 ' + fmt(N) + '개 설치 시 약 ' + fmt(Eact) + ' lx</span>');
  }
  function clearLight() {
    $('light-e').value = '';
    $('light-area').value = '';
    $('light-flux').value = '';
    $('light-result').hidden = true;
  }
  function exampleLight() {
    $('light-e').value = '300';
    $('light-area').value = '100';
    $('light-flux').value = '3600';
    $('light-u').value = '0.6';
    $('light-m').value = '0.8';
    calcLight();
  }
  if ($('light-calc')) {
    $('light-calc').addEventListener('click', calcLight);
    $('light-clear').addEventListener('click', clearLight);
    $('light-example').addEventListener('click', exampleLight);
  }

  /* ---------------- 8. 차단기 정격·전선 굵기 참고 ---------------- */
  function rnd(n, d) { var p = Math.pow(10, d); return String(Math.round(n * p) / p); }
  var BREAKER_RATINGS = [15, 20, 30, 40, 50, 60, 75, 100, 125, 150, 175, 200, 225, 250, 300, 400, 500, 600, 800, 1000];
  var WIRE_SIZES = [2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95];
  var WIRE_AMP = {
    pvc: {
      single: [24, 32, 41, 57, 76, 101, 125, 151, 192, 232],
      three: [21, 28, 36, 50, 68, 89, 110, 134, 171, 207]
    },
    xlpe: {
      single: [31, 42, 54, 75, 100, 133, 164, 198, 253, 306],
      three: [28, 37, 48, 66, 88, 117, 144, 175, 222, 269]
    }
  };

  function syncBreakerVoltage() {
    var phase = $('breaker-phase');
    var volt = $('breaker-volt');
    if (!phase || !volt) return;
    var cur = String(volt.value).trim();
    if (phase.value === 'three' && (cur === '220' || cur === '')) volt.value = '380';
    if (phase.value === 'single' && (cur === '380' || cur === '')) volt.value = '220';
  }

  function calcBreaker() {
    var box = $('breaker-result');
    if (!box) return;
    var phase = $('breaker-phase').value;
    var volt = parseNum($('breaker-volt'));
    var kw = parseNum($('breaker-p'));
    var pfRaw = parseNum($('breaker-pf'));
    var marginRaw = parseNum($('breaker-margin'));
    var ins = $('breaker-ins').value;
    if (volt === null || kw === null || pfRaw === null) {
      showError(box, '전압 · 부하 용량(kW) · 역률을 모두 입력하세요.'); return;
    }
    if (volt <= 0 || kw <= 0) { showError(box, '전압과 부하 용량은 0보다 커야 합니다.'); return; }
    var pf = (pfRaw > 1 && pfRaw <= 100) ? pfRaw / 100 : pfRaw;
    if (pf <= 0 || pf > 1) { showError(box, '역률은 0보다 크고 1 이하여야 합니다. (예: 0.85 또는 85)'); return; }
    var margin = (marginRaw === null) ? 125 : marginRaw;
    if (margin < 100 || margin > 200) { showError(box, '연속부하 여유율은 100~200% 사이로 입력하세요. (연속부하 기준 보통 125%)'); return; }

    var k = (phase === 'three') ? Math.sqrt(3) : 1;
    var I = kw * 1000 / (k * volt * pf);
    var Idesign = I * margin / 100;
    var rating = null;
    for (var i = 0; i < BREAKER_RATINGS.length; i++) {
      if (BREAKER_RATINGS[i] >= Idesign) { rating = BREAKER_RATINGS[i]; break; }
    }
    if (rating === null) {
      showError(box, '설계전류 ' + rnd(Idesign, 1) + 'A가 표준 정격 1000A를 넘습니다. 부하 분할 또는 대용량 차단기·수배전 설계를 검토하세요.'); return;
    }
    var ampList = WIRE_AMP[ins][phase === 'three' ? 'three' : 'single'];
    var wireSize = null, wireAmp = null;
    for (var j = 0; j < WIRE_SIZES.length; j++) {
      if (ampList[j] >= rating && ampList[j] >= Idesign) { wireSize = WIRE_SIZES[j]; wireAmp = ampList[j]; break; }
    }
    var insName = (ins === 'pvc') ? 'IV(PVC 70℃)' : 'HFIX·CV(XLPE 90℃)';
    var phaseName = (phase === 'three') ? '3상' : '단상';
    var poles = (phase === 'three') ? '3P 또는 4P(중성선 포함)' : '2P';
    var items = [
      { label: '부하전류 I_B', value: rnd(I, 2), unit: 'A', hit: true },
      { label: '설계전류 (×' + rnd(margin, 1) + '%)', value: rnd(Idesign, 2), unit: 'A', hit: true },
      { label: '권장 차단기 정격', value: String(rating), unit: 'A', hit: true },
      { label: '참고 전선 굵기', value: wireSize === null ? '95㎟ 초과' : String(wireSize), unit: wireSize === null ? '' : '㎟', hit: true }
    ];
    var verdict = '';
    if (wireSize === null) {
      verdict = '<span class="result-verdict bad">차단기 ' + rating + 'A를 보호할 전선이 참고표(95㎟)를 초과합니다 — 별도 설계 검토 필요</span>';
    } else {
      verdict = '<span class="result-verdict ' + ((I <= rating && rating <= wireAmp) ? 'ok' : 'bad') + '">협조 확인: I_B(' + fmt(I) + 'A) ≤ 차단기(' + rating + 'A) ≤ 전선 허용전류(' + rnd(wireAmp, 1) + 'A)</span>';
    }
    var formula = (phase === 'three')
      ? 'I_B = P ÷ (√3 × V × cosθ) = ' + rnd(kw, 2) + 'kW ÷ (√3 × ' + rnd(volt, 1) + 'V × ' + rnd(pf, 3) + ') = ' + rnd(I, 1) + 'A'
      : 'I_B = P ÷ (V × cosθ) = ' + rnd(kw, 2) + 'kW ÷ (' + rnd(volt, 1) + 'V × ' + rnd(pf, 3) + ') = ' + rnd(I, 1) + 'A';
    showResult(box, phaseName + ' 차단기 정격·전선 굵기 참고 결과', items,
      '계산식: <span class="eq">' + formula + '</span><br>' +
      '설계전류 = 부하전류 × 여유율(' + rnd(margin, 1) + '%) = ' + rnd(I, 1) + ' × ' + rnd(margin / 100, 2) + ' = ' + rnd(Idesign, 1) + 'A → 표준 정격 ' + rating + 'A<br>' +
      '참고 전선: ' + insName + ' · 공사방법 B1(전선관 매입) · 주위 30℃ · 1회로 단독 기준, 보정 전 허용전류 ' + (wireSize === null ? '—' : rnd(wireAmp, 1) + 'A') + ' 이상인 최소 굵기<br>' +
      '차단기 극수 참고: ' + poles + ' · 전선 허용전류표는 KS C IEC 60364-5-52 부속서 B 참고값이며 온도·집합 보정계수(k)를 곱하면 허용전류가 줄어듭니다.',
      verdict);
  }
  function clearBreaker() {
    $('breaker-p').value = '';
    $('breaker-result').hidden = true;
  }
  function exampleBreaker() {
    $('breaker-phase').value = 'three';
    $('breaker-volt').value = '380';
    $('breaker-p').value = '15';
    $('breaker-pf').value = '0.85';
    $('breaker-margin').value = '125';
    $('breaker-ins').value = 'xlpe';
    calcBreaker();
  }
  if ($('breaker-calc')) {
    $('breaker-calc').addEventListener('click', calcBreaker);
    $('breaker-phase').addEventListener('change', syncBreakerVoltage);
    $('breaker-clear').addEventListener('click', clearBreaker);
    $('breaker-example').addEventListener('click', exampleBreaker);
  }

  /* ---------------- 9. 전선관 점유율·추천 관경 ---------------- */
  var CONDUIT_WIRE_OD = { '1.5': 3.4, '2.5': 4.1, '4': 4.7, '6': 5.4, '10': 7.0, '16': 8.0, '25': 10.1, '35': 11.3, '50': 13.2, '70': 15.1, '95': 17.6, '120': 19.4 };
  var CONDUIT_TABLE = {
    cd: { name: 'CD/PF 가요전선관', list: [[14, 14], [16, 16], [18, 18], [22, 22], [28, 28], [36, 36], [42, 42]] },
    hive: { name: 'HI·HI-VE 경질 비닐관', list: [[14, 14], [16, 18], [22, 22], [28, 28], [36, 35], [42, 40], [54, 51], [70, 67], [82, 77], [100, 101]] },
    steel: { name: '후강 금속관', list: [[16, 16.4], [22, 21.9], [28, 28.3], [36, 36.9], [42, 42.8], [54, 54], [70, 69.6], [82, 82.3], [92, 93.7], [104, 106.4]] }
  };

  function calcConduit() {
    var box = $('conduit-result');
    if (!box) return;
    var kind = $('conduit-kind').value;
    var size = $('conduit-size').value;
    var count = parseNum($('conduit-count'));
    var limit = parseFloat($('conduit-limit').value);
    var odRaw = parseNum($('conduit-od'));
    if (count === null || isNaN(count)) { showError(box, '전선 가닥수를 입력하세요.'); return; }
    if (count <= 0 || Math.floor(count) !== count) { showError(box, '가닥수는 1 이상의 정수여야 합니다.'); return; }
    if (count > 30) { showError(box, '가닥수는 30가닥 이하로 입력하세요. (많으면 분할 배관을 검토하세요)'); return; }
    var odRef = CONDUIT_WIRE_OD[size];
    var od = (odRaw !== null && !isNaN(odRaw) && odRaw > 0) ? odRaw : odRef;
    if (odRaw !== null && (isNaN(odRaw) || odRaw <= 0)) { showError(box, '외경은 0보다 큰 숫자로 입력하세요. 비우면 HFIX 참고값을 사용합니다.'); return; }
    if (!od) { showError(box, '전선 규격을 확인하세요.'); return; }

    var oneArea = Math.PI / 4 * od * od;
    var totalArea = oneArea * count;
    var limitRatio = limit / 100;
    var needD = Math.sqrt(count * od * od / limitRatio);
    var table = CONDUIT_TABLE[kind];
    var chosen = null, chosenId = null, chosenFill = null;
    for (var i = 0; i < table.list.length; i++) {
      var nom = table.list[i][0], idm = table.list[i][1];
      var areaC = Math.PI / 4 * idm * idm;
      var fill = totalArea / areaC * 100;
      if (fill <= limit + 1e-9) { chosen = nom; chosenId = idm; chosenFill = fill; break; }
    }
    var items = [
      { label: '전선 외경', value: rnd(od, 2), unit: 'mm' },
      { label: '전선 총 단면적 (피복 포함)', value: rnd(totalArea, 1), unit: '㎟', hit: true },
      { label: '필요 관 내경 (이론)', value: rnd(needD, 1), unit: 'mm', hit: true },
      { label: '추천 관경 (' + table.name + ')', value: chosen === null ? '초과' : '호칭 ' + chosen + 'mm', unit: '', hit: true }
    ];
    var verdict = '';
    if (chosen === null) {
      verdict = '<span class="result-verdict bad">' + table.name + ' 표준 호칭으로는 점유율 ' + rnd(limit, 1) + '%를 맞출 수 없습니다 — 관경 상향·분할 배관·케이블 트레이 검토</span>';
    } else {
      verdict = '<span class="result-verdict ok">호칭 ' + chosen + 'mm (내경 ' + chosenId + 'mm) · 점유율 ' + rnd(chosenFill, 1) + '% ≤ 한도 ' + rnd(limit, 1) + '%</span>';
    }
    showResult(box, '전선관 점유율·추천 관경 계산 결과', items,
      '계산식: <span class="eq">점유율 = Σ(전선 외경²) ÷ 관 내경² × 100 = (' + count + ' × ' + rnd(od, 2) + '²) ÷ ' + (chosenId === null ? 'D²' : chosenId + '²') + ' × 100' + (chosen === null ? '' : ' = ' + rnd(chosenFill, 1) + '%') + '</span><br>' +
      '필요 내경: D ≥ √(Σd² ÷ 한도) = √(' + rnd(count * od * od, 2) + ' ÷ ' + rnd(limitRatio, 3) + ') ≈ ' + rnd(needD, 1) + 'mm<br>' +
      '전선 외경: ' + (odRaw !== null ? '직접 입력값' : 'HFIX 연선 완성 외경 상한 참고값(' + size + '㎟)') + '. 피복 포함 단면적이며 접지선도 같은 관에 들어가면 가닥수에 포함하세요.<br>' +
      '한도: ' + (limit === 33.3 ? 'KEC 권고 1/3(33.3%) — KS C IEC/TR 61200-52 521.6 준용' : '옛 내선규정 참고값 ' + limit + '% (현행 KEC는 1/3 권고)') + '. 한도 이하 최소 호칭 기준이며, 시공성·굴곡·증설을 고려해 한 단계 위 호칭을 쓰기도 합니다. 굴곡·곡률반지름(안지름 6~8배)과 실제 제품 외경을 함께 확인하세요.',
      verdict);
  }
  function clearConduit() {
    $('conduit-count').value = '3';
    $('conduit-od').value = '';
    $('conduit-result').hidden = true;
  }
  function exampleConduit() {
    $('conduit-kind').value = 'cd';
    $('conduit-size').value = '2.5';
    $('conduit-count').value = '3';
    $('conduit-limit').value = '33.3';
    $('conduit-od').value = '';
    calcConduit();
  }
  if ($('conduit-calc')) {
    $('conduit-calc').addEventListener('click', calcConduit);
    $('conduit-clear').addEventListener('click', clearConduit);
    $('conduit-example').addEventListener('click', exampleConduit);
  }

  /* ---------------- 10. 전력량·예상 전기요금 ---------------- */
  function nfmt(x, d) { return fmt(parseFloat(rnd(x, d))); }

  function calcPowerCost() {
    var box = $('pc-result');
    var w = parseNum($('pc-watt')), h = parseNum($('pc-hours'));
    var qty = parseNum($('pc-qty')), days = parseNum($('pc-days')), rate = parseNum($('pc-rate'));
    if (w === null || isNaN(w) || w <= 0) { showError(box, '소비전력[W]을 0보다 크게 입력하세요.'); return; }
    if (h === null || isNaN(h) || h < 0 || h > 24) { showError(box, '하루 사용시간을 0~24시간 사이로 입력하세요.'); return; }
    if (qty === null) qty = 1;
    if (isNaN(qty) || qty <= 0) { showError(box, '대수는 1 이상의 숫자로 입력하세요.'); return; }
    if (days === null) days = 30;
    if (isNaN(days) || days <= 0 || days > 31) { showError(box, '월 사용일수는 1~31일 사이로 입력하세요.'); return; }
    if (rate === null) rate = 180;
    if (isNaN(rate) || rate < 0) { showError(box, '전기요금 단가는 0 이상의 숫자로 입력하세요.'); return; }
    var dayKwh = w * h * qty / 1000;
    var monKwh = dayKwh * days;
    var monCost = monKwh * rate;
    var yearCost = monCost * 12;
    var items = [
      { label: '하루 전력량', value: nfmt(dayKwh, 3), unit: 'kWh/일' },
      { label: '월 전력량 (' + days + '일)', value: nfmt(monKwh, 2), unit: 'kWh/월', hit: true },
      { label: '월 예상 전기요금', value: fmt(Math.round(monCost)), unit: '원', hit: true },
      { label: '연간 예상 전기요금', value: fmt(Math.round(yearCost)), unit: '원' }
    ];
    showResult(box, '전력량·예상 전기요금 계산 결과', items,
      '계산식: 일 전력량 = W × h × 대수 ÷ 1,000 = ' + nfmt(w, 2) + ' × ' + nfmt(h, 2) + ' × ' + nfmt(qty, 0) + ' ÷ 1,000 = ' + nfmt(dayKwh, 3) + 'kWh<br>' +
      '월 전력량 = ' + nfmt(dayKwh, 3) + ' × ' + days + ' = ' + nfmt(monKwh, 2) + 'kWh · 예상 요금 = ' + nfmt(monKwh, 2) + ' × ' + fmt(rate) + '원 = ' + fmt(Math.round(monCost)) + '원<br>' +
      '단가 ' + fmt(rate) + '원/kWh는 참고 예시값입니다. 실제 청구액은 누진제·계약종별·기본요금·계절 요금·부가세에 따라 달라집니다.',
      '<span class="result-verdict ok">월 약 ' + fmt(Math.round(monCost)) + '원 (' + nfmt(monKwh, 1) + 'kWh · 단가 ' + fmt(rate) + '원/kWh 기준)</span>');
  }
  function clearPowerCost() {
    $('pc-watt').value = ''; $('pc-hours').value = ''; $('pc-qty').value = '1'; $('pc-days').value = '30'; $('pc-rate').value = '180';
    $('pc-result').hidden = true;
  }
  function examplePowerCost() {
    $('pc-watt').value = '1500'; $('pc-hours').value = '8'; $('pc-qty').value = '1'; $('pc-days').value = '30'; $('pc-rate').value = '180';
    calcPowerCost();
  }
  if ($('pc-calc')) {
    $('pc-calc').addEventListener('click', calcPowerCost);
    $('pc-clear').addEventListener('click', clearPowerCost);
    $('pc-example').addEventListener('click', examplePowerCost);
  }

  /* ---------------- 11. 전선 규격 SQ ↔ AWG · 저항 ---------------- */
  var AWG_TABLE = [
    ['18', 0.82], ['16', 1.31], ['14', 2.08], ['12', 3.31], ['10', 5.26], ['8', 8.37], ['6', 13.3], ['4', 21.2], ['2', 33.6], ['1', 42.4],
    ['1/0', 53.5], ['2/0', 67.4], ['3/0', 85.0], ['4/0', 107.2]
  ];
  var SQ_TABLE = [0.5, 0.75, 1, 1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300, 400];
  var RHO = { cu: 0.0172, al: 0.0282 };

  function calcAwg() {
    var box = $('awg-result');
    var dir = $('awg-dir').value;
    var val = parseNum($('awg-value'));
    var mat = $('awg-mat').value === 'al' ? 'al' : 'cu';
    var rho = RHO[mat];
    var len = parseNum($('awg-len'));
    if (len !== null && (isNaN(len) || len < 0)) { showError(box, '도체 길이는 0 이상의 숫자로 입력하세요.'); return; }
    var area = null, dia = null, awgExact = null;
    if (dir === 'awg2sq') {
      if (val === null || isNaN(val) || val < 0 || val > 40) { showError(box, 'AWG 번호를 0~40 사이로 입력하세요.'); return; }
      dia = 0.127 * Math.pow(92, (36 - val) / 39);
      area = Math.PI * dia * dia / 4;
      awgExact = val;
    } else {
      if (val === null || isNaN(val) || val <= 0) { showError(box, '단면적[㎟]을 0보다 크게 입력하세요.'); return; }
      area = val;
      dia = Math.sqrt(4 * area / Math.PI);
      awgExact = 36 - 39 * Math.log(dia / 0.127) / Math.log(92);
    }
    var nearAwg = AWG_TABLE[0];
    var best = Infinity;
    for (var i = 0; i < AWG_TABLE.length; i++) {
      var diff = Math.abs(AWG_TABLE[i][1] - area);
      if (diff < best) { best = diff; nearAwg = AWG_TABLE[i]; }
    }
    var sqUp = null;
    for (var s = 0; s < SQ_TABLE.length; s++) { if (SQ_TABLE[s] >= area - 1e-9) { sqUp = SQ_TABLE[s]; break; } }
    var rPerM = rho / area;
    var items = [
      { label: '단면적', value: nfmt(area, 2), unit: '㎟', hit: true },
      { label: '도체 지름', value: nfmt(dia, 3), unit: 'mm' },
      { label: '환산 AWG', value: (dir === 'awg2sq' ? (Math.round(awgExact * 100) / 100) : '약 ' + (Math.round(awgExact * 10) / 10)), unit: 'AWG', hit: true },
      { label: '가까운 표준 AWG', value: nearAwg[0] + ' (' + nearAwg[1] + '㎟)', unit: '' },
      { label: '대체 SQ 규격(같은 용량 이상)', value: (sqUp === null ? '400㎟ 초과' : sqUp + '㎟'), unit: '' },
      { label: '1m당 도체 저항', value: nfmt(rPerM, 6), unit: 'Ω/m' },
      { label: '1km당 도체 저항', value: nfmt(rPerM * 1000, 3), unit: 'Ω/km' }
    ];
    if (len !== null && len > 0) {
      items.push({ label: '길이 ' + len + 'm 도체 1가닥 저항', value: nfmt(rPerM * len, 5), unit: 'Ω', hit: true });
    }
    var matName = mat === 'al' ? '알루미늄' : '동';
    showResult(box, '전선 규격 SQ ↔ AWG · 저항 환산 결과', items,
      '계산식: ' + (dir === 'awg2sq'
        ? 'AWG ' + val + ' → d = 0.127 × 92^((' + 36 + ' − ' + val + ') ÷ 39) = ' + nfmt(dia, 3) + 'mm → A = πd² ÷ 4 = ' + nfmt(area, 2) + '㎟'
        : nfmt(area, 2) + '㎟ → d = √(4A ÷ π) = ' + nfmt(dia, 3) + 'mm → AWG = 36 − 39 × log₉₂(d ÷ 0.127) ≈ ' + (Math.round(awgExact * 100) / 100)) + '<br>' +
      '도체 저항 R = ρ × L ÷ A = ' + rho + ' × ' + (len !== null && len > 0 ? len : 1) + ' ÷ ' + nfmt(area, 2) + ' = ' + nfmt(rPerM * (len !== null && len > 0 ? len : 1), 5) + 'Ω (' + matName + ' ρ=' + rho + ' Ω·㎟/m, 20℃ 기준)<br>' +
      'AWG는 번호가 작을수록 굵습니다. 환산값은 ㎟ 규격과 정확히 같지 않으므로 대체할 때는 같거나 한 단계 큰 ㎟ 규격(위 표의 “대체 SQ 규격”)을 고르세요. 온도·주파수(표피효과)에 따라 실제 저항은 달라집니다.',
      '<span class="result-verdict ok">' + nfmt(area, 2) + '㎟ · 지름 ' + nfmt(dia, 2) + 'mm · ' + nfmt(rPerM * 1000, 2) + 'Ω/km (' + matName + ')</span>');
  }
  function clearAwg() {
    $('awg-dir').value = 'sq2awg'; $('awg-value').value = ''; $('awg-mat').value = 'cu'; $('awg-len').value = '';
    $('awg-result').hidden = true;
  }
  function exampleAwg() {
    $('awg-dir').value = 'sq2awg'; $('awg-value').value = '2.5'; $('awg-mat').value = 'cu'; $('awg-len').value = '20';
    calcAwg();
  }
  if ($('awg-calc')) {
    $('awg-calc').addEventListener('click', calcAwg);
    $('awg-clear').addEventListener('click', clearAwg);
    $('awg-example').addEventListener('click', exampleAwg);
  }

  /* ---------------- 12. 저항 색띠 4·5밴드 판독기 ---------------- */
  var RES_DIGIT = ['검정', '갈색', '빨강', '주황', '노랑', '초록', '파랑', '보라', '회색', '흰색'];
  var RES_MULT = { '0.01': '은색', '0.1': '금색', '1': '검정', '10': '갈색', '100': '빨강', '1000': '주황', '10000': '노랑', '100000': '초록', '1000000': '파랑', '10000000': '보라', '100000000': '회색', '1000000000': '흰색' };
  var RES_TOL = { '1': '갈색', '2': '빨강', '0.5': '초록', '0.25': '파랑', '0.1': '보라', '0.05': '회색', '5': '금색', '10': '은색' };

  function fmtOhm(v) {
    if (v >= 1e9) return nfmt(v / 1e9, 4) + 'GΩ';
    if (v >= 1e6) return nfmt(v / 1e6, 4) + 'MΩ';
    if (v >= 1e3) return nfmt(v / 1e3, 4) + 'kΩ';
    return nfmt(v, 4) + 'Ω';
  }
  function calcResistor() {
    var box = $('res-result');
    if (!box) return;
    var five = $('res-bands').value === '5';
    var b1 = parseInt($('res-b1').value, 10), b2 = parseInt($('res-b2').value, 10), b3 = five ? parseInt($('res-b3').value, 10) : 0;
    var multKey = $('res-mult').value;
    var mult = parseFloat(multKey);
    var tol = parseFloat($('res-tol').value);
    if (isNaN(b1) || isNaN(b2) || isNaN(b3) || isNaN(mult) || isNaN(tol)) { showError(box, '색띠 값을 다시 선택하세요.'); return; }
    var digits = five ? (b1 * 100 + b2 * 10 + b3) : (b1 * 10 + b2);
    var value = digits * mult;
    var minV = value * (1 - tol / 100), maxV = value * (1 + tol / 100);
    var bandsTxt = [RES_DIGIT[b1], RES_DIGIT[b2]];
    if (five) bandsTxt.push(RES_DIGIT[b3]);
    bandsTxt.push(RES_MULT[multKey] || multKey);
    bandsTxt.push(RES_TOL[String(tol)] || (tol + '%'));
    var items = [
      { label: '저항값', value: fmtOhm(value), unit: '', hit: true },
      { label: '오차(허용차)', value: '±' + tol, unit: '%' },
      { label: '최소 저항값', value: fmtOhm(minV), unit: '' },
      { label: '최대 저항값', value: fmtOhm(maxV), unit: '' }
    ];
    showResult(box, '저항 색띠 ' + (five ? '5밴드' : '4밴드') + ' 판독 결과', items,
      '색띠 순서: ' + bandsTxt.join(' – ') + ' (' + (five ? '3자리 + 배수 + 오차' : '2자리 + 배수 + 오차') + ')<br>' +
      '계산식: ' + digits + ' × ' + nfmt(mult, 4) + ' = ' + nfmt(value, 4) + 'Ω = ' + fmtOhm(value) + ' ±' + tol + '%<br>' +
      '허용 범위: ' + fmtOhm(value) + ' × (1 ± ' + (tol / 100) + ') = ' + fmtOhm(minV) + ' ~ ' + fmtOhm(maxV) + '. 색띠는 조명·각도에 따라 금색·갈색·주황이 헷갈리기 쉬우므로 멀티미터로 한 번 더 확인하세요.',
      '<span class="result-verdict ok">' + fmtOhm(value) + ' ±' + tol + '% (' + fmtOhm(minV) + ' ~ ' + fmtOhm(maxV) + ')</span>');
  }
  function syncResistorBands() {
    var five = $('res-bands') && $('res-bands').value === '5';
    if ($('res-b3-field')) $('res-b3-field').hidden = !five;
  }
  function clearResistor() {
    $('res-bands').value = '4'; $('res-b1').value = '1'; $('res-b2').value = '0'; $('res-b3').value = '0'; $('res-mult').value = '100'; $('res-tol').value = '5';
    syncResistorBands(); $('res-result').hidden = true;
  }
  function exampleResistor() {
    $('res-bands').value = '4'; $('res-b1').value = '1'; $('res-b2').value = '0'; $('res-b3').value = '0'; $('res-mult').value = '100'; $('res-tol').value = '5';
    syncResistorBands(); calcResistor();
  }
  if ($('res-calc')) {
    syncResistorBands();
    $('res-calc').addEventListener('click', calcResistor);
    $('res-clear').addEventListener('click', clearResistor);
    $('res-example').addEventListener('click', exampleResistor);
    $('res-bands').addEventListener('change', function () { syncResistorBands(); calcResistor(); });
    var resSelects = ['res-b1', 'res-b2', 'res-b3', 'res-mult', 'res-tol'];
    for (var r = 0; r < resSelects.length; r++) {
      if ($(resSelects[r])) $(resSelects[r]).addEventListener('change', calcResistor);
    }
  }

})();
