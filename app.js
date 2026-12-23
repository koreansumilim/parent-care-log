/* ==========================================================================
   안심돌봄노트 — 부모님 돌봄·병원 기록 정리기 (parent-care-log) app.js
   · 서버/DB 없이 100% 브라우저 localStorage 에만 저장합니다. (외부 전송 0건)
   · 데이터 키는 이 오리진(koreansumilim.github.io)의 다른 웹툴과 겹치지 않도록
     'parentcare.v1.' 접두사를 씁니다.
   ========================================================================== */
(function () {
  'use strict';

  var CFG = window.PARENT_CARE_CONFIG || {};

  var NS = 'parentcare.v1.';
  var KEYS = {
    meds: NS + 'meds',
    medDone: NS + 'med_done',
    meal: NS + 'meal',
    water: NS + 'water',
    mood: NS + 'mood',
    nextDate: NS + 'next_date',
    nextClinic: NS + 'next_clinic',
    questions: NS + 'visit_questions',
    emName: NS + 'em_name',
    emBlood: NS + 'em_blood',
    emAllergy: NS + 'em_allergy',
    emDisease: NS + 'em_disease',
    emMeds: NS + 'em_meds',
    emContact1: NS + 'em_contact1',
    emContact2: NS + 'em_contact2',
    expenses: NS + 'expenses',
    tab: NS + 'tab'
  };

  /* 시안(2팀 미니앱)의 예시 데이터를 그대로 기본값으로 씁니다. */
  var DEFAULT_MEDS = [
    { id: 'am', name: '아침 혈압약 · 위보호제', time: '식후 30분 (08:30)' },
    { id: 'noon', name: '점심 영양제 · 비타민D', time: '식후 (12:30)' },
    { id: 'pm', name: '저녁 혈당조절제', time: '식후 30분 (18:30)' }
  ];

  var DEFAULT_EXPENSES = [
    { id: 'e1', date: '12/18', title: '내과 혈압약 처방·조제', amount: 18500, status: 'pending' },
    { id: 'e2', date: '12/12', title: '정형외과 물리치료·진료', amount: 35500, status: 'pending' },
    { id: 'e3', date: '12/03', title: '대학병원 정기 혈액검사', amount: 64000, status: 'done' }
  ];

  var TEXT_FIELDS = [
    ['moodInput', KEYS.mood],
    ['nextClinic', KEYS.nextClinic],
    ['visitQuestions', KEYS.questions],
    ['emName', KEYS.emName],
    ['emBlood', KEYS.emBlood],
    ['emAllergy', KEYS.emAllergy],
    ['emDisease', KEYS.emDisease],
    ['emMeds', KEYS.emMeds],
    ['emContact1', KEYS.emContact1],
    ['emContact2', KEYS.emContact2]
  ];

  var WATER_GOAL = 6;
  var copyToastTimer = null;
  var LOCK_ICON = '<svg class="lock-icon" viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" focusable="false"><rect x="5" y="11" width="14" height="10" rx="2.5" fill="currentColor"/><path d="M8 11V8a4 4 0 0 1 8 0v3" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>';

  /* ── helpers ─────────────────────────────────────────────── */
  function $(id) { return document.getElementById(id); }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function lsGet(k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { window.localStorage.setItem(k, v); return true; } catch (e) { return false; } }
  function lsRemove(k) { try { window.localStorage.removeItem(k); } catch (e) {} }

  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function todayISO() {
    var d = new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }
  function shortDate(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '');
    return m ? (Number(m[2]) + '/' + Number(m[3])) : '';
  }
  function won(n) { return (Number(n) || 0).toLocaleString('ko-KR'); }

  function hasSavedKeys() {
    try {
      for (var i = 0; i < window.localStorage.length; i++) {
        var k = window.localStorage.key(i);
        if (k && k.indexOf(NS) === 0) return true;
      }
    } catch (e) {}
    return false;
  }

  function renderDataState() {
    var el = $('dataState');
    if (!el) return;
    var saved = hasSavedKeys();
    el.dataset.state = saved ? 'saved' : 'example';
    if (saved) {
      el.innerHTML = LOCK_ICON + '서버 전송 없이 <strong>이 브라우저에만</strong> 자동 저장되고 있어요. (외부 전송 0건)';
    } else {
      el.innerHTML = LOCK_ICON + '서버 전송 없이 <strong>이 브라우저에만</strong> 저장되는 노트예요. 지금은 <strong>예시 데이터로 체험 중</strong> — 값을 바꾸면 자동 저장돼요. (외부 전송 0건)';
    }
  }

  function markSaved() {
    var el = $('dataState');
    if (el && el.dataset.state !== 'saved') renderDataState();
  }

  /* ── tabs ────────────────────────────────────────────────── */
  function activateTab(name) {
    var tabs = Array.prototype.slice.call(document.querySelectorAll('[role="tab"]'));
    var panels = Array.prototype.slice.call(document.querySelectorAll('[role="tabpanel"]'));
    var valid = tabs.some(function (t) { return t.dataset.tab === name; });
    if (!valid) name = 'today';
    tabs.forEach(function (t) {
      var on = t.dataset.tab === name;
      t.classList.toggle('active', on);
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
    });
    panels.forEach(function (p) {
      var on = p.id === 'panel-' + name;
      p.classList.toggle('active', on);
      if (on) p.removeAttribute('hidden'); else p.setAttribute('hidden', '');
    });
    try { window.sessionStorage.setItem(KEYS.tab, name); } catch (e) {}
  }

  function bindTabs() {
    var tablist = document.querySelector('.tabs');
    if (!tablist) return;
    var tabs = Array.prototype.slice.call(tablist.querySelectorAll('[role="tab"]'));
    tabs.forEach(function (t) {
      t.addEventListener('click', function () { activateTab(t.dataset.tab); });
    });
    tablist.addEventListener('keydown', function (e) {
      var i = tabs.indexOf(document.activeElement);
      if (i < 0) return;
      var next = -1;
      if (e.key === 'ArrowRight') next = (i + 1) % tabs.length;
      else if (e.key === 'ArrowLeft') next = (i - 1 + tabs.length) % tabs.length;
      else if (e.key === 'Home') next = 0;
      else if (e.key === 'End') next = tabs.length - 1;
      if (next >= 0) {
        e.preventDefault();
        tabs[next].focus();
        activateTab(tabs[next].dataset.tab);
      }
    });
  }

  /* ── 복약 체크 ───────────────────────────────────────────── */
  function getMeds() {
    var raw = lsGet(KEYS.meds);
    if (raw === null) return DEFAULT_MEDS.map(function (m) { return { id: m.id, name: m.name, time: m.time }; });
    try {
      var arr = JSON.parse(raw);
      return Array.isArray(arr) ? arr.filter(function (m) { return m && typeof m === 'object'; }) : [];
    } catch (e) { return DEFAULT_MEDS.map(function (m) { return { id: m.id, name: m.name, time: m.time }; }); }
  }
  function saveMeds(list) { lsSet(KEYS.meds, JSON.stringify(list)); markSaved(); }

  /* 하루(YYYY-MM-DD)마다 복약 체크를 새로 시작합니다. 최근 14일 치만 보관. */
  function getDoneMap() {
    var raw = lsGet(KEYS.medDone);
    if (!raw) return {};
    try { var obj = JSON.parse(raw); return obj && typeof obj === 'object' ? obj : {}; } catch (e) { return {}; }
  }
  function getTodayDone() {
    var day = getDoneMap()[todayISO()];
    return day && typeof day === 'object' ? day : {};
  }
  function toggleMed(id) {
    var map = getDoneMap();
    var t = todayISO();
    var day = (map[t] && typeof map[t] === 'object') ? map[t] : {};
    if (day[id]) delete day[id]; else day[id] = 1;
    map[t] = day;
    var keys = Object.keys(map).sort();
    while (keys.length > 14) { delete map[keys.shift()]; }
    lsSet(KEYS.medDone, JSON.stringify(map));
    markSaved();
    renderMeds();
    updateSummary();
  }

  function renderMeds() {
    var box = $('medList');
    if (!box) return;
    var meds = getMeds();
    var done = getTodayDone();
    var doneCount = 0;
    box.innerHTML = '';
    if (!meds.length) {
      box.innerHTML = '<p class="empty">등록된 약이 아직 없어요. 위의 <strong>목록 편집</strong>을 눌러 약을 추가해 보세요.</p>';
    }
    meds.forEach(function (m) {
      var isDone = !!done[m.id];
      if (isDone) doneCount++;
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'med-row' + (isDone ? ' done' : '');
      btn.setAttribute('aria-pressed', isDone ? 'true' : 'false');
      btn.setAttribute('data-med-id', String(m.id));
      btn.innerHTML =
        '<span class="med-check" aria-hidden="true">' + (isDone ? '✓' : '') + '</span>' +
        '<span class="med-left">' +
          '<span class="med-name">' + esc(m.name) + '</span>' +
          '<span class="med-time">' + esc(m.time) + '</span>' +
        '</span>';
      btn.addEventListener('click', function () { toggleMed(m.id); });
      box.appendChild(btn);
    });
    var stat = $('statMed');
    if (stat) stat.innerHTML = doneCount + '<span>/' + meds.length + '</span>';
  }

  function renderMedEditor() {
    var box = $('medEditRows');
    if (!box) return;
    var meds = getMeds();
    box.innerHTML = '';
    if (!meds.length) {
      var p = document.createElement('p');
      p.className = 'empty';
      p.textContent = '아직 약이 없어요. 아래 “+ 약 추가”를 눌러 보세요.';
      box.appendChild(p);
    }
    meds.forEach(function (m, idx) {
      var row = document.createElement('div');
      row.className = 'med-edit-row';
      row.innerHTML =
        '<input type="text" class="med-edit-name" aria-label="약 이름 ' + (idx + 1) + '" placeholder="예: 아침 혈압약" value="' + esc(m.name) + '">' +
        '<input type="text" class="med-edit-time" aria-label="복용 시간 ' + (idx + 1) + '" placeholder="예: 식후 30분 (08:30)" value="' + esc(m.time) + '">' +
        '<button type="button" class="med-del" aria-label="' + esc(m.name || '약') + ' 삭제">삭제</button>';
      row.querySelector('.med-edit-name').addEventListener('input', function (e) { updateMedField(m.id, 'name', e.target.value); });
      row.querySelector('.med-edit-time').addEventListener('input', function (e) { updateMedField(m.id, 'time', e.target.value); });
      row.querySelector('.med-del').addEventListener('click', function () { deleteMed(m.id); });
      box.appendChild(row);
    });
  }

  function updateMedField(id, field, value) {
    var meds = getMeds();
    var hit = null;
    for (var i = 0; i < meds.length; i++) { if (meds[i].id === id) { hit = meds[i]; break; } }
    if (!hit) return;
    hit[field] = value;
    saveMeds(meds);
    renderMeds();
    updateSummary();
  }

  function addMed() {
    var meds = getMeds();
    meds.push({ id: 'm' + Date.now(), name: '새 약', time: '복용 시간 메모' });
    saveMeds(meds);
    renderMeds();
    renderMedEditor();
    updateSummary();
    var inputs = document.querySelectorAll('#medEditRows .med-edit-name');
    if (inputs.length) {
      var last = inputs[inputs.length - 1];
      last.focus();
      if (last.select) last.select();
    }
  }

  function deleteMed(id) {
    saveMeds(getMeds().filter(function (m) { return m.id !== id; }));
    renderMeds();
    renderMedEditor();
    updateSummary();
  }

  function bindMedControls() {
    var toggle = $('medEditToggle');
    var editor = $('medEditor');
    if (toggle && editor) {
      toggle.addEventListener('click', function () {
        var willOpen = editor.hasAttribute('hidden');
        if (willOpen) {
          editor.removeAttribute('hidden');
          toggle.setAttribute('aria-expanded', 'true');
          toggle.textContent = '편집 닫기';
        } else {
          editor.setAttribute('hidden', '');
          toggle.setAttribute('aria-expanded', 'false');
          toggle.textContent = '목록 편집';
        }
      });
    }
    var add = $('medAddBtn');
    if (add) add.addEventListener('click', addMed);
  }

  /* ── 식사·수분 ───────────────────────────────────────────── */
  function getMeal() {
    var v = lsGet(KEYS.meal);
    return v === null ? '한 그릇' : v;
  }
  function renderMeal() {
    var cur = getMeal();
    var chips = document.querySelectorAll('#mealChips .chip');
    Array.prototype.forEach.call(chips, function (c) {
      var on = c.dataset.meal === cur;
      c.classList.toggle('selected', on);
      c.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }
  function bindMeal() {
    var chips = document.querySelectorAll('#mealChips .chip');
    Array.prototype.forEach.call(chips, function (c) {
      c.addEventListener('click', function () {
        lsSet(KEYS.meal, c.dataset.meal);
        markSaved();
        renderMeal();
        updateSummary();
      });
    });
  }

  function getWater() {
    var v = lsGet(KEYS.water);
    if (v === null) return 4;
    var n = Number(v);
    if (isNaN(n)) return 0;
    return Math.max(0, Math.floor(n));
  }
  function setWater(n) {
    var v = Math.max(0, Math.floor(n));
    lsSet(KEYS.water, String(v));
    markSaved();
    renderWater();
    updateSummary();
  }
  function renderWater() {
    var w = getWater();
    if ($('waterVal')) $('waterVal').textContent = w + '컵';
    if ($('statWater')) $('statWater').innerHTML = w + '<span>컵</span>';
    if ($('waterBar')) $('waterBar').style.width = Math.min(100, Math.round((w / WATER_GOAL) * 100)) + '%';
    if ($('waterGoal')) {
      $('waterGoal').textContent = w >= WATER_GOAL
        ? '오늘 목표 6컵 달성! 👍'
        : '목표 6컵까지 ' + (WATER_GOAL - w) + '컵 남았어요';
    }
  }
  function bindWater() {
    if ($('waterMinus')) $('waterMinus').addEventListener('click', function () { setWater(getWater() - 1); });
    if ($('waterPlus')) $('waterPlus').addEventListener('click', function () { setWater(getWater() + 1); });
  }

  /* ── 글자 입력 필드 (localStorage 자동 저장) ─────────────── */
  function bindTextFields() {
    TEXT_FIELDS.forEach(function (pair) {
      var el = $(pair[0]);
      if (!el) return;
      var saved = lsGet(pair[1]);
      if (saved !== null) el.value = saved;
      el.addEventListener('input', function () {
        lsSet(pair[1], el.value);
        markSaved();
        if (pair[0] === 'moodInput' || pair[0] === 'nextClinic') updateSummary();
      });
    });

    var dateEl = $('nextDate');
    if (dateEl) {
      var savedDate = lsGet(KEYS.nextDate);
      if (savedDate !== null) dateEl.value = savedDate;
      dateEl.addEventListener('input', function () {
        lsSet(KEYS.nextDate, dateEl.value);
        markSaved();
        updateDday();
        updateSummary();
      });
    }
  }

  /* ── 다음 진료 D-day ─────────────────────────────────────── */
  function ddayInfo() {
    var val = $('nextDate') ? $('nextDate').value : '';
    if (!val) return { text: '날짜 미정', diff: null };
    var now = new Date();
    now.setHours(0, 0, 0, 0);
    var target = new Date(val + 'T00:00:00');
    if (isNaN(target.getTime())) return { text: '날짜 미정', diff: null };
    var diff = Math.round((target.getTime() - now.getTime()) / 86400000);
    var text = diff === 0 ? 'D-day (오늘)' : diff > 0 ? 'D-' + diff : 'D+' + Math.abs(diff) + ' (지난 진료)';
    return { text: text, diff: diff };
  }
  function updateDday() {
    var info = ddayInfo();
    var el = $('ddayText');
    if (!el) return;
    el.textContent = info.text;
    el.dataset.dday = info.diff === null ? 'none' : info.diff === 0 ? 'today' : info.diff > 0 ? 'upcoming' : 'past';
  }

  /* ── 병원비·실손 청구 ────────────────────────────────────── */
  function getExpenses() {
    var raw = lsGet(KEYS.expenses);
    if (raw === null) return DEFAULT_EXPENSES.map(function (x) { return { id: x.id, date: x.date, title: x.title, amount: x.amount, status: x.status }; });
    try {
      var arr = JSON.parse(raw);
      return Array.isArray(arr) ? arr.filter(function (x) { return x && typeof x === 'object'; }) : [];
    } catch (e) { return []; }
  }
  function saveExpenses(list) { lsSet(KEYS.expenses, JSON.stringify(list)); markSaved(); }
  function expenseTotals(list) {
    var total = 0, pending = 0, pendingCount = 0;
    list.forEach(function (it) {
      var amt = Number(it.amount) || 0;
      total += amt;
      if (it.status !== 'done') { pending += amt; pendingCount++; }
    });
    return { total: total, pending: pending, pendingCount: pendingCount };
  }

  function renderExpenses() {
    var box = $('expenseList');
    if (!box) return;
    var list = getExpenses();
    box.innerHTML = '';
    if (!list.length) {
      var li = document.createElement('li');
      li.className = 'empty';
      li.textContent = '아직 기록한 병원비가 없어요. 아래에서 첫 내역을 추가해 보세요.';
      box.appendChild(li);
    }
    list.forEach(function (item, idx) {
      var li = document.createElement('li');
      li.className = 'expense-item';
      li.setAttribute('data-exp-id', String(item.id));
      var isDone = item.status === 'done';
      li.innerHTML =
        '<div class="expense-main">' +
          '<div class="expense-title">' + esc(item.title) + '</div>' +
          '<div class="expense-meta">' + esc(item.date || '') + '</div>' +
        '</div>' +
        '<div class="expense-right">' +
          '<div class="expense-amt">' + won(item.amount) + '원</div>' +
          '<div class="expense-actions">' +
            '<button type="button" class="status-pill ' + (isDone ? 'done' : 'pending') + '" aria-pressed="' + (isDone ? 'true' : 'false') + '" title="탭하면 상태가 바뀝니다">' + (isDone ? '청구 완료' : '실손 대기') + '</button>' +
            '<button type="button" class="expense-del" aria-label="' + esc(item.title || '내역') + ' 삭제">×</button>' +
          '</div>' +
        '</div>';
      li.querySelector('.status-pill').addEventListener('click', function () { toggleExpense(idx); });
      li.querySelector('.expense-del').addEventListener('click', function () { deleteExpense(idx); });
      box.appendChild(li);
    });
    var t = expenseTotals(list);
    if ($('expenseSummary')) $('expenseSummary').textContent = '총 ' + won(t.total) + '원 · 미청구 ' + won(t.pending) + '원';
    if ($('statUnclaimed')) $('statUnclaimed').innerHTML = won(t.pending) + '<span>원</span>';
  }

  function toggleExpense(idx) {
    var list = getExpenses();
    if (!list[idx]) return;
    list[idx].status = list[idx].status === 'done' ? 'pending' : 'done';
    saveExpenses(list);
    renderExpenses();
    updateSummary();
  }
  function deleteExpense(idx) {
    var list = getExpenses();
    if (!list[idx]) return;
    list.splice(idx, 1);
    saveExpenses(list);
    renderExpenses();
    updateSummary();
  }

  function bindExpenses() {
    var btn = $('addExpBtn');
    if (!btn) return;
    btn.addEventListener('click', function () {
      var titleEl = $('expTitle');
      var amtEl = $('expAmount');
      var dateEl = $('expDate');
      var msg = $('expFormMsg');
      var title = (titleEl.value || '').trim();
      var amount = Math.floor(Number(amtEl.value));
      if (!title || !(amount > 0)) {
        if (msg) msg.textContent = '항목 이름과 1원 이상의 금액을 입력해 주세요.';
        if (!title) titleEl.focus(); else amtEl.focus();
        return;
      }
      if (msg) msg.textContent = '';
      var list = getExpenses();
      list.unshift({
        id: 'e' + Date.now(),
        date: shortDate(dateEl && dateEl.value ? dateEl.value : '') || shortDate(todayISO()),
        title: title,
        amount: amount,
        status: 'pending'
      });
      saveExpenses(list);
      titleEl.value = '';
      amtEl.value = '';
      if (dateEl) dateEl.value = todayISO();
      renderExpenses();
      updateSummary();
      titleEl.focus();
    });
  }

  /* ── 5줄 인수인계 요약 + 원클릭 복사 ─────────────────────── */
  function shortMedName(name) {
    var t = String(name || '').trim();
    var first = t.split(/\s+/)[0];
    return (first || '약').slice(0, 10);
  }

  function buildHandoffText() {
    var d = new Date();
    var days = ['일', '월', '화', '수', '목', '금', '토'];
    var dateStr = (d.getMonth() + 1) + '/' + d.getDate() + '(' + days[d.getDay()] + ')';

    var meds = getMeds();
    var done = getTodayDone();
    var doneMeds = meds.filter(function (m) { return !!done[m.id]; });
    var medLine;
    if (!meds.length) medLine = '복약 항목 없음';
    else if (doneMeds.length) medLine = doneMeds.length + '/' + meds.length + ' 완료 (' + doneMeds.map(function (m) { return shortMedName(m.name); }).join(', ') + ')';
    else medLine = '0/' + meds.length + ' 아직 미체크';

    var meal = getMeal() || '아직 기록 전';
    var water = getWater();
    var mood = (($('moodInput') && $('moodInput').value) || '').trim().replace(/\s*\n+\s*/g, ' / ') || '특이사항 없음';

    var nextDate = ($('nextDate') && $('nextDate').value) || '';
    var clinic = (($('nextClinic') && $('nextClinic').value) || '').trim();
    var info = ddayInfo();
    var nextLine = nextDate
      ? nextDate + (clinic ? ' (' + clinic + ')' : '') + ' ' + info.text
      : '예약일 미정' + (clinic ? ' (' + clinic + ')' : '');

    var t = expenseTotals(getExpenses());
    var expLine = t.pending > 0
      ? '실손 대기 ' + won(t.pending) + '원 (' + t.pendingCount + '건)'
      : '실손 대기 없음';

    /* 카톡에 그대로 붙여넣는 정확히 5줄 */
    return [
      '[' + dateStr + ' 부모님 돌봄 인수인계]',
      '• 복약: ' + medLine,
      '• 식사·수분: ' + meal + ' / 물 ' + water + '컵',
      '• 컨디션: ' + mood,
      '• 다음 진료: ' + nextLine + ' · ' + expLine
    ].join('\n');
  }

  function updateSummary() {
    var pre = $('handoffPreview');
    var text = buildHandoffText();
    if (pre) pre.textContent = text;
    return text;
  }

  function legacyCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '-1000px';
    ta.style.left = '0';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    var ok = false;
    try {
      ta.focus();
      ta.select();
      ta.setSelectionRange(0, text.length);
      ok = document.execCommand('copy');
    } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }

  function copyHandoff() {
    var text = updateSummary();
    var toast = $('copyToast');
    function done(ok) {
      if (!toast) return;
      toast.textContent = ok
        ? '복사했어요! 가족 카톡방에 그대로 붙여넣어 주세요.'
        : '자동 복사가 안 됐어요. 위 요약을 길게 눌러 직접 복사해 주세요.';
      toast.classList.toggle('ok', ok);
      toast.classList.toggle('warn', !ok);
      if (copyToastTimer) clearTimeout(copyToastTimer);
      copyToastTimer = setTimeout(function () {
        toast.textContent = '';
        toast.classList.remove('ok', 'warn');
      }, 5000);
    }
    if (navigator.clipboard && window.isSecureContext && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(legacyCopy(text)); });
    } else {
      done(legacyCopy(text));
    }
  }

  function bindCopy() {
    var btn = $('copyHandoff');
    if (btn) btn.addEventListener('click', copyHandoff);
  }

  /* ── guide / coupang 슬롯 (config.js 로 제어) ───────────── */
  function renderGuide() {
    var box = $('guideSlot');
    if (!box) return;
    var g = CFG.guide || {};
    if (g.enabled && g.url) {
      box.dataset.slotState = 'active';
      var bullets = (Array.isArray(g.bullets) && g.bullets.length)
        ? '<ul class="guide-bullets">' + g.bullets.map(function (b) { return '<li>' + esc(b) + '</li>'; }).join('') + '</ul>'
        : '';
      var price = g.priceLabel ? '<span class="guide-price">' + esc(g.priceLabel) + '</span>' : '';
      var priceNote = g.priceNote ? '<p class="guide-note">' + esc(g.priceNote) + '</p>' : '';
      var note = g.note ? '<p class="guide-note">' + esc(g.note) + '</p>' : '';
      box.innerHTML =
        '<a class="guide-card" href="' + esc(g.url) + '" target="_blank" rel="' + esc(g.rel || 'noopener') + '">' +
          '<div class="guide-link-head"><span class="guide-badge">' + esc(g.badge || '실전 가이드') + '</span>' + price + '</div>' +
          '<h2>' + esc(g.title || '함께 보면 좋은 실전 가이드') + '</h2>' +
          '<p>' + esc(g.description || '') + '</p>' +
          bullets +
          '<span class="guide-cta">' + esc(g.ctaLabel || '자세히 보기') + ' →</span>' +
        '</a>' + priceNote + note;
    } else if (g.showPlaceholder !== false) {
      box.dataset.slotState = 'soon';
      box.innerHTML =
        '<div class="guide-card guide-soon">' +
          '<span class="guide-badge">' + esc(g.badge || '실전 가이드') + '</span>' +
          '<h2>' + esc(g.title || '함께 보면 좋은 실전 가이드') + '</h2>' +
          '<p>' + esc(g.description || '') + '</p>' +
          '<span class="soon-pill">⏳ ' + esc(g.placeholderNote || '실전 풀키트 준비 중') + '</span>' +
        '</div>';
    } else {
      box.dataset.slotState = 'hidden';
      box.innerHTML = '';
    }
  }

  function renderCoupang() {
    var box = $('coupangSlot');
    if (!box) return;
    var c = CFG.coupangBanner || {};
    if (!(c.enabled && c.url)) {
      box.dataset.slotState = 'hidden';
      box.innerHTML = '';
      box.hidden = true;
      return;
    }
    box.hidden = false;
    box.dataset.slotState = 'active';
    var img = c.imageUrl ? '<img src="' + esc(c.imageUrl) + '" alt="" loading="lazy" style="max-width:100%;border-radius:12px;margin-bottom:8px">' : '';
    box.innerHTML =
      '<a class="coupang-card" href="' + esc(c.url) + '" target="_blank" rel="noopener sponsored">' +
        img +
        '<span class="coupang-badge">' + esc(c.badge || '쿠팡 파트너스') + '</span>' +
        '<strong>' + esc(c.title || '') + '</strong>' +
        '<span class="coupang-desc">' + esc(c.description || '') + '</span>' +
        '<span class="coupang-cta">' + esc(c.ctaLabel || '쿠팡에서 보기') + ' →</span>' +
      '</a>' +
      '<p class="disclosure">' + esc(c.disclosure || '') + '</p>';
  }

  /* ── 예시 데이터 / 빈 노트 관리 ──────────────────────────── */
  function clearCareKeys() {
    try {
      var keys = [];
      for (var i = 0; i < window.localStorage.length; i++) {
        var k = window.localStorage.key(i);
        if (k && k.indexOf(NS) === 0) keys.push(k);
      }
      keys.forEach(function (k) { window.localStorage.removeItem(k); });
    } catch (e) {}
  }

  function writeBlankState() {
    var blank = [
      [KEYS.meds, '[]'],
      [KEYS.medDone, '{}'],
      [KEYS.meal, ''],
      [KEYS.water, '0'],
      [KEYS.mood, ''],
      [KEYS.nextDate, ''],
      [KEYS.nextClinic, ''],
      [KEYS.questions, ''],
      [KEYS.emName, ''],
      [KEYS.emBlood, ''],
      [KEYS.emAllergy, ''],
      [KEYS.emDisease, ''],
      [KEYS.emMeds, ''],
      [KEYS.emContact1, ''],
      [KEYS.emContact2, ''],
      [KEYS.expenses, '[]']
    ];
    blank.forEach(function (kv) { lsSet(kv[0], kv[1]); });
  }

  function bindReset() {
    var resetBtn = $('resetExamples');
    if (resetBtn) resetBtn.addEventListener('click', function () {
      if (!window.confirm('예시 데이터 상태로 되돌릴까요?\n지금 이 브라우저에 적어 둔 기록은 지워져요.')) return;
      clearCareKeys();
      try { window.sessionStorage.removeItem(KEYS.tab); } catch (e) {}
      window.location.reload();
    });
    var clearBtn = $('clearAll');
    if (clearBtn) clearBtn.addEventListener('click', function () {
      if (!window.confirm('모든 기록을 지우고 빈 노트로 시작할까요?\n이 브라우저에 저장된 돌봄 기록이 모두 지워져요.')) return;
      clearCareKeys();
      writeBlankState();
      try { window.sessionStorage.removeItem(KEYS.tab); } catch (e) {}
      window.location.reload();
    });
  }

  /* ── init ────────────────────────────────────────────────── */
  function init() {
    var d = new Date();
    var days = ['일', '월', '화', '수', '목', '금', '토'];
    if ($('todayLabel')) $('todayLabel').textContent = (d.getMonth() + 1) + '월 ' + d.getDate() + '일 (' + days[d.getDay()] + ') · 오늘 기록';

    bindTabs();
    bindMedControls();
    bindMeal();
    bindWater();
    bindTextFields();
    bindExpenses();
    bindCopy();
    bindReset();
    renderGuide();
    renderCoupang();
    renderDataState();

    if ($('expDate') && !$('expDate').value) $('expDate').value = todayISO();

    var savedTab = null;
    try { savedTab = window.sessionStorage.getItem(KEYS.tab); } catch (e) {}
    activateTab(savedTab || 'today');

    renderMeds();
    renderMedEditor();
    renderMeal();
    renderWater();
    renderExpenses();
    updateDday();
    updateSummary();
  }

  /* 테스트/콘솔에서 쓰는 최소 API (읽기 전용 도우미) */
  window.ParentCareLog = {
    buildHandoffText: buildHandoffText,
    ddayInfo: ddayInfo,
    KEYS: KEYS,
    NS: NS
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
