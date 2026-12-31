// ==UserScript==
// @name         Evidence Unseen: resume where I left off
// @namespace    evidence-unseen-resume
// @version      1.1
// @description  Remembers your spot in every lesson, shows a red progress bar, and ticks "Remember me" at login.
// @match        https://evidenceunseen.com/*
// @match        https://www.evidenceunseen.com/*
// @grant        GM.getValue
// @grant        GM.setValue
// @inject-into  content
// @run-at       document-end
// @noframes
// ==/UserScript==
// Your spots are stored only in this browser. Nothing is sent anywhere.
(async () => {
  'use strict';
  const STORE = 'eu-progress';
  const VIMEO = 'https://player.vimeo.com';
  const hasGM = typeof GM !== 'undefined' && GM.getValue && GM.setValue;
  const path = location.pathname.replace(/\/+$/, '') || '/';

  const load = async () => {
    try {
      const raw = hasGM ? await GM.getValue(STORE, '{}') : localStorage.getItem(STORE);
      return JSON.parse(raw || '{}') || {};
    } catch { return {}; }
  };
  let all = await load();
  let queue = Promise.resolve();
  // Re-read before writing so two open tabs don't erase each other's spots.
  const save = (key, entry) => {
    all[key] = entry;
    queue = queue.then(async () => {
      all = { ...(await load()), [key]: entry };
      const raw = JSON.stringify(all);
      if (hasGM) await GM.setValue(STORE, raw); else localStorage.setItem(STORE, raw);
    }).catch(() => {});
  };

  const el = (tag, css, text) => {
    const n = document.createElement(tag);
    n.style.cssText = css;
    if (text) n.textContent = text;
    return n;
  };
  const clock = s => {
    s = Math.floor(s);
    const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = String(s % 60).padStart(2, '0');
    return h ? `${h}:${String(m).padStart(2, '0')}:${x}` : `${m}:${x}`;
  };
  const percent = e => (e.done ? 100 : e.d ? Math.min(100, (e.s / e.d) * 100) : 0);
  const title = () => {
    const link = [...document.querySelectorAll('a[href*="/lectures/"]')]
      .find(a => new URL(a.href).pathname === path);
    const t = link?.querySelector('.font-medium') || document.querySelector('h1');
    return (t?.firstChild?.textContent || t?.textContent || document.title).replace(/\s+/g, ' ').trim();
  };

  // Tracks one video or audio file. `seek` moves the player to a given second.
  const track = (key, name, seek, anchor) => {
    const old = all[key];
    let target = old && !old.done && old.s > 10 ? old.s : null;
    let lastSeek = 0, tries = 0, lastSave = 0, latest = null;
    const bar = el('div', 'height:5px;background:#4b5563;width:100%');
    const fill = el('div', 'height:100%;background:#f00;width:0');
    bar.className = 'eu-bar';
    bar.append(fill);
    if (old) fill.style.width = percent(old) + '%';
    anchor.after(bar);

    const go = () => { lastSeek = Date.now(); tries++; seek(target); };
    if (target !== null) {
      const note = el('div', 'padding:8px 12px;background:#1f2937;color:#fff;font:14px sans-serif');
      note.append(`Picking up at ${clock(target)}. `);
      const again = el('button', 'text-decoration:underline;color:#fb923c;cursor:pointer', 'Start over');
      again.onclick = () => { target = null; seek(0); note.remove(); };
      note.append(again);
      bar.after(note);
      go();
    }
    const flush = () => { if (latest) { lastSave = Date.now(); save(key, latest); } };
    return {
      flush,
      time(s, d) {
        if (target !== null) {
          // Some players ignore a jump until playback starts, so try again before saving.
          if (Math.abs(s - target) < 8 || tries >= 4) target = null;
          else { if (Date.now() - lastSeek > 1500) go(); return; }
        }
        if (!(d > 0)) return;
        latest = { s, d, t: Date.now(), url: path, title: name, done: s / d > 0.97 };
        fill.style.width = percent(latest) + '%';
        if (Date.now() - lastSave > 5000) flush();
      },
    };
  };
  const trackers = new Set();
  const flushAll = () => trackers.forEach(t => t.flush());
  addEventListener('pagehide', flushAll);
  document.addEventListener('visibilitychange', () => document.hidden && flushAll());

  // Course videos (Vimeo).
  for (const frame of document.querySelectorAll(`iframe[src^="${VIMEO}/video/"]`)) {
    const send = (method, value) => frame.contentWindow?.postMessage({ method, value }, VIMEO);
    const id = new URL(frame.src).pathname;
    let t = null;
    addEventListener('message', ev => {
      if (ev.origin !== VIMEO || ev.source !== frame.contentWindow) return;
      let m = ev.data;
      if (typeof m === 'string') { try { m = JSON.parse(m); } catch { return; } }
      if (!m) return;
      if (!t) {
        // Listen first, so the jump to the saved spot is seen when it lands.
        for (const e of ['timeupdate', 'pause', 'seeked', 'ended']) send('addEventListener', e);
        t = track(path + '#' + id, title(), s => send('setCurrentTime', s), frame.parentElement); // the video's own box clips anything inside it
        trackers.add(t);
      }
      if (m.data && typeof m.data.seconds === 'number') t.time(m.data.seconds, m.data.duration);
      if (m.event === 'pause' || m.event === 'ended') t.flush();
    });
    // The player may have been ready before this script ran, so keep knocking.
    let n = 0;
    const knock = setInterval(() => { if (t || ++n > 60) clearInterval(knock); else send('ping'); }, 500);
  }

  // Audio teachings (ordinary audio/video players on the page).
  const media = new WeakMap();
  const onMedia = ev => {
    const m = ev.target;
    if (!(m instanceof HTMLMediaElement) || !m.currentSrc) return;
    const file = m.currentSrc.split(/[?#]/)[0];
    let r = media.get(m);
    if (!r || r.file !== file) {
      if (r) { r.t.flush(); trackers.delete(r.t); }
      if (m.nextElementSibling?.className === 'eu-bar') {
        if (m.nextElementSibling.nextElementSibling?.textContent.startsWith('Picking up')) m.nextElementSibling.nextElementSibling.remove();
        m.nextElementSibling.remove();
      }
      r = { file, t: track(path + '#' + file, title(), s => { m.currentTime = s; }, m) };
      media.set(m, r);
      trackers.add(r.t);
    }
    if (ev.type === 'timeupdate' && !m.seeking) r.t.time(m.currentTime, m.duration);
    if (ev.type === 'pause' || ev.type === 'ended') r.t.flush();
  };
  for (const e of ['loadedmetadata', 'timeupdate', 'pause', 'ended']) document.addEventListener(e, onMedia, true);
  document.querySelectorAll('audio,video').forEach(m => m.readyState && onMedia({ target: m, type: 'loadedmetadata' }));

  // Red bars on the lesson lists.
  const entries = Object.values(all).sort((a, b) => b.t - a.t);
  for (const a of document.querySelectorAll('a[href*="/lectures/"]')) {
    const e = entries.find(x => x.url === new URL(a.href).pathname.replace(/\/+$/, ''));
    if (!e) continue;
    a.style.position = 'relative';
    a.style.overflow = 'hidden';
    const line = el('div', `position:absolute;left:0;bottom:0;height:5px;background:#f00;width:${percent(e)}%`);
    line.className = 'eu-line';
    a.append(line);
  }

  // "Continue" button on the home, course and audio pages.
  const next = entries.find(e => !e.done);
  if (next && next.url !== path && (path === '/' || /^\/(courses|audio)(\/[^/]+)?$/.test(path))) {
    const a = el('a', 'position:fixed;left:16px;right:16px;bottom:16px;max-width:420px;z-index:9999;padding:12px 16px;border-radius:10px;overflow:hidden;background:#111827;color:#fff;font:15px sans-serif;box-shadow:0 4px 16px #0008',
      `▶ Continue: ${next.title} (${clock(next.s)})`);
    a.id = 'eu-continue';
    a.href = next.url;
    a.append(el('div', `position:absolute;left:0;bottom:0;height:4px;background:#f00;width:${percent(next)}%`));
    document.body.append(a);
  }

  // Stay signed in: a login without this box ticked expires after 2 hours.
  const remember = path === '/login' && document.querySelector('input[name="remember"]');
  if (remember) remember.checked = true;
})();
