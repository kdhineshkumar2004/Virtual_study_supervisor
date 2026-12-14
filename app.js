/* Study Supervisor – mobile web app. All data stays on this device (localStorage). */
(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const DEFAULTS = {
    daily_goal_hours: 4, default_duration_minutes: 60, away_threshold_seconds: 30,
    alert_cooldown_seconds: 120, enable_camera: true, sound: true, vibrate: true, notify: false
  };
  const K_SETTINGS = 'ss.settings.v1', K_SESSIONS = 'ss.sessions.v1', K_ACTIVE = 'ss.active.v1';
  const FRAME_W = 240, CHECK_MS = 1200, MIN_NEIGHBORS = 6, MIN_FACE = 28;

  /* ---------- storage ---------- */
  const mem = {};
  function load(key, fallback) {
    try { const v = localStorage.getItem(key); return v ? JSON.parse(v) : fallback; }
    catch (e) { return key in mem ? mem[key] : fallback; }
  }
  function save(key, val) {
    mem[key] = val;
    try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) { /* storage blocked: keep in memory */ }
  }
  let settings = Object.assign({}, DEFAULTS, load(K_SETTINGS, {}));
  let sessions = load(K_SESSIONS, []);
  let active = load(K_ACTIVE, null);

  /* ---------- helpers ---------- */
  const pad = (n) => String(n).padStart(2, '0');
  const dayKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  function fmtClock(sec) {
    sec = Math.max(0, Math.round(sec));
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h ? `${h}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`;
  }
  function fmtDur(sec) {
    const h = Math.floor(sec / 3600), m = Math.round((sec % 3600) / 60);
    if (h && m) return `${h}h ${m}m`;
    if (h) return `${h}h`;
    if (sec < 60) return `${Math.round(sec)}s`;
    return `${m}m`;
  }
  function fmtDay(key) {
    const [y, m, d] = key.split('-').map(Number);
    const dt = new Date(y, m - 1, d), today = new Date();
    if (key === dayKey(today)) return 'Today';
    const yest = new Date(); yest.setDate(today.getDate() - 1);
    if (key === dayKey(yest)) return 'Yesterday';
    return dt.toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' });
  }
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  function sessionItem(s) {
    const li = el('li');
    const left = el('div');
    left.append(el('div', 't', s.task || 'Study session'));
    const when = new Date(s.startedAt).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
    left.append(el('div', 's', `${when} · planned ${fmtDur(s.planned)}${s.status === 'CANCELLED' ? ' · ended early' : ''}`));
    li.append(left, el('div', 't', fmtDur(s.actual)));
    return li;
  }

  /* ---------- navigation ---------- */
  let currentView = 'home';
  function show(view) {
    currentView = view;
    for (const v of ['home', 'session', 'history', 'settings']) $('view-' + v).hidden = v !== view;
    for (const b of document.querySelectorAll('#nav button')) b.classList.toggle('active', b.dataset.view === view);
    $('nav').classList.toggle('locked', view === 'session');
    if (view === 'home') renderHome();
    if (view === 'history') renderHistory();
    if (view === 'settings') renderSettings();
    window.scrollTo(0, 0);
  }
  $('nav').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-view]');
    if (b && !active) show(b.dataset.view);
  });

  /* ---------- home ---------- */
  function todaySessions() {
    const k = dayKey(new Date());
    return sessions.filter((s) => dayKey(new Date(s.startedAt)) === k);
  }
  function renderHome() {
    const list = todaySessions();
    const total = list.reduce((a, s) => a + s.actual, 0);
    const goal = settings.daily_goal_hours * 3600;
    const pct = goal > 0 ? Math.min(100, (total / goal) * 100) : 0;
    $('goalBar').style.width = pct.toFixed(1) + '%';
    $('goalText').textContent = `${total ? fmtDur(total) : '0m'} / ${settings.daily_goal_hours}h`;
    $('todayStats').textContent = list.length
      ? `${list.length} session${list.length > 1 ? 's' : ''} today · ${Math.round(pct)}% of your goal`
      : 'No sessions yet today. Start one below.';
    if (!$('duration').value) $('duration').value = settings.default_duration_minutes;
    $('useCamera').checked = settings.enable_camera;
    syncChips();
    const ul = $('recentList'); ul.replaceChildren();
    const recent = sessions.slice(-5).reverse();
    if (!recent.length) { const li = el('li', 'muted', 'Nothing here yet.'); ul.append(li); }
    recent.forEach((s) => ul.append(sessionItem(s)));
  }
  function syncChips() {
    for (const c of document.querySelectorAll('.chip')) c.classList.toggle('on', c.dataset.min === String($('duration').value));
  }
  document.querySelector('#view-home').addEventListener('click', (e) => {
    const c = e.target.closest('.chip');
    if (c) { $('duration').value = c.dataset.min; syncChips(); }
  });
  $('duration').addEventListener('input', syncChips);

  /* ---------- history ---------- */
  function renderHistory() {
    const body = $('historyBody'); body.replaceChildren();
    if (!sessions.length) {
      const c = el('div', 'card'); c.append(el('p', 'muted', 'No study history yet.')); body.append(c); return;
    }
    const byDay = new Map();
    sessions.slice().reverse().forEach((s) => {
      const k = dayKey(new Date(s.startedAt));
      if (!byDay.has(k)) byDay.set(k, []);
      byDay.get(k).push(s);
    });
    for (const [k, list] of byDay) {
      const total = list.reduce((a, s) => a + s.actual, 0);
      const h = el('div', 'day'); h.append(el('span', null, fmtDay(k)), el('span', null, `${fmtDur(total)} · ${list.length} session${list.length > 1 ? 's' : ''}`));
      const card = el('div', 'card'); const ul = el('ul', 'list');
      list.forEach((s) => ul.append(sessionItem(s)));
      card.append(ul); body.append(h, card);
    }
  }

  /* ---------- settings ---------- */
  const fields = {
    sGoal: ['daily_goal_hours', 'num'], sDuration: ['default_duration_minutes', 'num'],
    sAway: ['away_threshold_seconds', 'num'], sCooldown: ['alert_cooldown_seconds', 'num'],
    sCamera: ['enable_camera', 'bool'], sSound: ['sound', 'bool'], sVibrate: ['vibrate', 'bool'], sNotify: ['notify', 'bool']
  };
  function renderSettings() {
    for (const [id, [key, type]] of Object.entries(fields))
      type === 'bool' ? ($(id).checked = !!settings[key]) : ($(id).value = settings[key]);
  }
  let savedTimer;
  document.querySelector('#view-settings').addEventListener('change', async (e) => {
    const f = fields[e.target.id];
    if (!f) return;
    const [key, type] = f;
    if (type === 'bool') {
      let v = e.target.checked;
      if (key === 'notify' && v) {
        v = await requestNotifyPermission();
        e.target.checked = v;
        if (!v) flash('Notifications were blocked in your browser settings.');
      }
      settings[key] = v;
    } else {
      const n = parseFloat(e.target.value);
      const min = parseFloat(e.target.min), max = parseFloat(e.target.max);
      settings[key] = isFinite(n) ? Math.min(max, Math.max(min, n)) : DEFAULTS[key];
      e.target.value = settings[key];
      if (key === 'default_duration_minutes') $('duration').value = settings[key];
    }
    save(K_SETTINGS, settings);
    if (tracker) tracker.setThreshold(settings.away_threshold_seconds);
    flash('Saved');
  });
  function flash(msg) {
    $('settingsSaved').textContent = msg;
    clearTimeout(savedTimer); savedTimer = setTimeout(() => ($('settingsSaved').textContent = ''), 1800);
  }
  $('testAlert').addEventListener('click', () => { unlockAudio(); fireAlert('GO STUDY! 📚', 'This is how an away alert will look and sound.', false); });
  $('clearData').addEventListener('click', () => {
    ask('Delete all history?', 'This removes every saved session from this phone. It cannot be undone.', () => {
      sessions = []; save(K_SESSIONS, sessions); flash('History deleted'); renderHome();
    });
  });

  /* ---------- dialogs ---------- */
  let confirmCb = null;
  function ask(title, msg, cb) {
    $('confirmTitle').textContent = title; $('confirmMsg').textContent = msg; confirmCb = cb; $('confirm').hidden = false;
  }
  $('confirmNo').addEventListener('click', () => { $('confirm').hidden = true; confirmCb = null; });
  $('confirmYes').addEventListener('click', () => { $('confirm').hidden = true; const cb = confirmCb; confirmCb = null; if (cb) cb(); });
  $('alertOk').addEventListener('click', () => { $('alertOverlay').hidden = true; });

  /* ---------- alerts ---------- */
  let audioCtx = null;
  function unlockAudio() {
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!audioCtx && AC) audioCtx = new AC();
      if (audioCtx && audioCtx.state === 'suspended') audioCtx.resume();
    } catch (e) { /* no audio */ }
  }
  function beep(times = 3) {
    if (!audioCtx) return;
    const t0 = audioCtx.currentTime;
    for (let i = 0; i < times; i++) {
      const o = audioCtx.createOscillator(), g = audioCtx.createGain();
      o.type = 'sine'; o.frequency.value = i % 2 ? 660 : 880;
      g.gain.setValueAtTime(0.0001, t0 + i * 0.35);
      g.gain.exponentialRampToValueAtTime(0.4, t0 + i * 0.35 + 0.03);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + i * 0.35 + 0.3);
      o.connect(g).connect(audioCtx.destination);
      o.start(t0 + i * 0.35); o.stop(t0 + i * 0.35 + 0.32);
    }
  }
  async function requestNotifyPermission() {
    if (!('Notification' in window)) return false;
    if (Notification.permission === 'granted') return true;
    if (Notification.permission === 'denied') return false;
    try { return (await Notification.requestPermission()) === 'granted'; } catch (e) { return false; }
  }
  const alertLog = [];
  function fireAlert(title, msg, overlay = true) {
    alertLog.push({ title, msg, at: Date.now() });
    if (settings.sound) beep(overlay ? 3 : 2);
    if (settings.vibrate && navigator.vibrate) { try { navigator.vibrate([300, 150, 300, 150, 300]); } catch (e) { /* ignore */ } }
    if (settings.notify && 'Notification' in window && Notification.permission === 'granted') {
      const opts = { body: msg, icon: 'icons/icon-192.png', tag: 'study-supervisor', renotify: true };
      if (swReg && swReg.showNotification) swReg.showNotification(title, opts).catch(() => { try { new Notification(title, opts); } catch (e) { /* ignore */ } });
      else { try { new Notification(title, opts); } catch (e) { /* ignore */ } }
    }
    if (overlay || true) {
      $('alertTitle').textContent = title; $('alertMsg').textContent = msg; $('alertOverlay').hidden = false;
    }
  }

  /* ---------- wake lock ---------- */
  let wakeLock = null;
  async function holdScreen() {
    try { if ('wakeLock' in navigator && !wakeLock) { wakeLock = await navigator.wakeLock.request('screen'); wakeLock.addEventListener('release', () => { wakeLock = null; }); } }
    catch (e) { wakeLock = null; }
  }
  function releaseScreen() { try { if (wakeLock) wakeLock.release(); } catch (e) { /* ignore */ } wakeLock = null; }

  /* ---------- camera + presence ---------- */
  let detector = null, tracker = null, stream = null, camTimer = null, canvas = null, ctx2d = null, busy = false;
  let wasAway = false, lastAlert = 0, presence = 'UNAVAILABLE';
  const nowSec = () => performance.now() / 1000;

  async function ensureDetector() {
    if (!detector) detector = await LbpFaceDetector.load('cascade.json');
    if (!tracker) tracker = new PresenceTracker(settings.away_threshold_seconds, 2, nowSec);
    return detector;
  }
  function setBadge(state, secs, msg) {
    presence = state;
    const b = $('badge');
    const map = {
      PRESENT: ['present', '✅ You are here'],
      AWAY_WARNING: ['warning', '⚠️ Where did you go?'],
      AWAY: ['away', '🚨 Away from desk'],
      UNAVAILABLE: ['unavailable', 'Camera off']
    };
    const [cls, label] = map[state];
    b.className = 'badge ' + cls; b.textContent = msg || label;
    $('badgeSub').textContent = state === 'PRESENT' || state === 'UNAVAILABLE' ? '' : `Away for ${Math.round(secs)}s`;
  }
  async function startCamera() {
    stopCamera();
    $('retryCam').hidden = true;
    if (!active || !active.camera) { setBadge('UNAVAILABLE', 0, 'Camera supervision off'); return; }
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) throw new Error('no camera api');
      await ensureDetector();
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 320 }, height: { ideal: 240 } }, audio: false });
      const v = $('video'); v.srcObject = stream;
      try { await v.play(); } catch (e) { /* autoplay muted should work */ }
      $('camwrap').hidden = false;
      tracker.reset(); tracker.setThreshold(settings.away_threshold_seconds);
      wasAway = false; lastAlert = 0;
      setBadge('PRESENT', 0);
      camTimer = setInterval(checkFrame, CHECK_MS);
    } catch (err) {
      $('camwrap').hidden = true;
      setBadge('UNAVAILABLE', 0, 'Camera unavailable');
      $('badgeSub').textContent = 'Allow camera access, then tap Retry. The timer still works.';
      $('retryCam').hidden = false;
    }
  }
  function stopCamera() {
    clearInterval(camTimer); camTimer = null;
    if (stream) { stream.getTracks().forEach((t) => t.stop()); stream = null; }
    const v = $('video'); if (v) v.srcObject = null;
    $('camwrap').hidden = true;
  }
  function grabGray() {
    const v = $('video');
    if (!v.videoWidth || !v.videoHeight) return null;
    const w = FRAME_W, h = Math.round((FRAME_W * v.videoHeight) / v.videoWidth);
    if (!canvas) { canvas = document.createElement('canvas'); }
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; ctx2d = canvas.getContext('2d', { willReadFrequently: true }); }
    ctx2d.drawImage(v, 0, 0, w, h);
    const px = ctx2d.getImageData(0, 0, w, h).data, g = new Uint8Array(w * h);
    for (let i = 0, j = 0; j < g.length; i += 4, j++) g[j] = (77 * px[i] + 150 * px[i + 1] + 29 * px[i + 2]) >> 8;
    return { g, w, h };
  }
  function checkFrame() {
    if (busy || !active || !active.running || document.hidden || !stream) return;
    busy = true;
    try {
      const f = grabGray();
      if (!f) return;
      const faces = detector.detect(f.g, f.w, f.h, { scaleFactor: 1.15, minNeighbors: MIN_NEIGHBORS, minSize: MIN_FACE });
      handlePresence(faces.length > 0);
    } catch (e) {
      setBadge('UNAVAILABLE', 0, 'Detection error');
    } finally { busy = false; }
  }
  function handlePresence(faceSeen) {
    const [state, absent] = tracker.update(faceSeen);
    const now = nowSec();
    if (state === 'AWAY') {
      const msg = `You have been away from your study session for ${Math.floor(absent)} seconds.`;
      if (!wasAway) { wasAway = true; lastAlert = now; fireAlert('GO STUDY! 📚', msg); }
      else if (now - lastAlert >= settings.alert_cooldown_seconds) { lastAlert = now; fireAlert('STILL AWAY! 📚', msg); }
    } else if (state === 'PRESENT' && wasAway) {
      wasAway = false;
      $('alertOverlay').hidden = true;
      fireAlert('Welcome back! 👍', 'Focus resumed. Keep up the good work!');
    }
    setBadge(state, absent);
  }

  /* ---------- session / timer ---------- */
  let tickTimer = null;
  const remainingSec = () => active.running ? Math.max(0, (active.endAt - Date.now()) / 1000) : active.remainingMs / 1000;

  function persistActive() { save(K_ACTIVE, active); }
  function startSession(task, seconds, useCamera) {
    unlockAudio();
    seconds = Math.max(1, Math.round(seconds));
    active = {
      task: (task || '').trim(), planned: seconds, startedAt: new Date().toISOString(),
      running: true, endAt: Date.now() + seconds * 1000, remainingMs: seconds * 1000, camera: !!useCamera
    };
    persistActive();
    openSessionView();
    if (useCamera && 'Notification' in window && settings.notify && Notification.permission === 'default') requestNotifyPermission();
  }
  function openSessionView() {
    show('session');
    $('sessTask').textContent = active.task || 'Study session';
    $('pauseBtn').textContent = active.running ? 'Pause' : 'Resume';
    holdScreen();
    clearInterval(tickTimer); tickTimer = setInterval(tick, 250); tick();
    if (active.running) startCamera(); else setBadge('UNAVAILABLE', 0, 'Paused');
  }
  function tick() {
    if (!active) return;
    const rem = remainingSec();
    $('clock').textContent = fmtClock(Math.ceil(rem));
    $('sessBar').style.width = Math.min(100, ((active.planned - rem) / active.planned) * 100).toFixed(1) + '%';
    document.title = active.running ? `${fmtClock(Math.ceil(rem))} · Study Supervisor` : 'Study Supervisor';
    if (active.running && rem <= 0) finishSession('COMPLETED');
  }
  function pauseResume() {
    if (!active) return;
    unlockAudio();
    if (active.running) {
      active.remainingMs = Math.max(0, active.endAt - Date.now()); active.running = false;
      stopCamera(); setBadge('UNAVAILABLE', 0, 'Paused'); $('pauseBtn').textContent = 'Resume';
    } else {
      active.endAt = Date.now() + active.remainingMs; active.running = true;
      $('pauseBtn').textContent = 'Pause'; startCamera();
    }
    persistActive(); tick();
  }
  function finishSession(status) {
    if (!active) return;
    const a = active;
    const elapsed = status === 'COMPLETED' ? a.planned : Math.round(a.planned - remainingSec());
    clearInterval(tickTimer); tickTimer = null;
    stopCamera(); releaseScreen();
    active = null; save(K_ACTIVE, null);
    document.title = 'Study Supervisor';
    $('alertOverlay').hidden = true;
    if (elapsed >= 5 || status === 'COMPLETED') {
      sessions.push({
        id: Date.now(), task: a.task, planned: a.planned, actual: elapsed,
        startedAt: a.startedAt, endedAt: new Date().toISOString(), status
      });
      save(K_SESSIONS, sessions);
    }
    show('home');
    if (status === 'COMPLETED') fireAlert('🎉 Session complete!', 'Great job! You completed your study session.');
  }
  $('startBtn').addEventListener('click', () => {
    const mins = parseFloat($('duration').value);
    if (!isFinite(mins) || mins < 1) { $('duration').focus(); return; }
    startSession($('taskName').value, mins * 60, $('useCamera').checked);
  });
  $('pauseBtn').addEventListener('click', pauseResume);
  $('stopBtn').addEventListener('click', () => ask('End this session?', 'The time studied so far will be saved to your history.', () => finishSession('CANCELLED')));
  $('retryCam').addEventListener('click', () => { unlockAudio(); startCamera(); });

  document.addEventListener('visibilitychange', () => {
    if (!active) return;
    if (document.hidden) return;
    holdScreen();
    if (tracker) tracker.reset();   // don't count time the screen was off as "away"
    wasAway = false;
    if (active.running && !stream && active.camera) startCamera();
    tick();
  });

  /* ---------- boot ---------- */
  let swReg = null;
  if ('serviceWorker' in navigator && location.protocol.startsWith('http')) {
    navigator.serviceWorker.register('sw.js').then((r) => { swReg = r; }).catch(() => {});
  }
  if (active) {
    // resume a session that was running when the page was closed/reloaded
    if (active.running && Date.now() >= active.endAt) finishSession('COMPLETED');
    else openSessionView();
  } else show('home');

  window.StudyApp = {
    startSession, pauseResume, finishSession, get state() { return { active, settings, sessions, presence, alertLog, wasAway }; },
    handlePresence, _injectTracker() { return ensureDetector(); }
  };
})();
