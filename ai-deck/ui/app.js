// AI Deck browser client.
//
// Talks ttyd's websocket protocol directly (the same one ttyd's own page
// uses): first frame is a JSON handshake, then '0'+bytes for input,
// '1'+JSON for resize; server sends '0'+bytes output, '1'+title, '2'+prefs.
// Touch scrolling, sticky-Ctrl and the iOS keyboard dance are adapted from
// pawprint0706/ttyd-wrapper (MIT — see vendor/LICENSE.ttyd-wrapper).
(function () {
  'use strict';

  const encoder = new TextEncoder();
  const decoder = new TextDecoder();

  const CMD_INPUT = 0x30;   // '0'
  const CMD_RESIZE = '1';
  const SVR_OUTPUT = 0x30;
  const SVR_TITLE = 0x31;
  const SVR_PREFS = 0x32;

  // ?demo=1 renders a canned session with no server (design preview);
  // ?mobile=1 forces the phone layout so a desktop screenshot shows it.
  const PARAMS = new URLSearchParams(location.search);
  const DEMO = PARAMS.has('demo');
  const workspace = window.DeskWorkspace || {id: '', coding: false, url: p => p};
  // The coding worker carries no mimo key, so MiMoCode is documents-only.
  const PROVIDERS = { claude: 'Claude', codex: 'Codex' };
  if (!workspace.coding) PROVIDERS.mimo = 'MiMo';
  PROVIDERS.agy = 'Antigravity';
  let provider = PARAMS.get('provider');
  if (!(provider in PROVIDERS)) {
    try { provider = localStorage.getItem('ai-desk.provider'); } catch (_) {}
  }
  if (!(provider in PROVIDERS)) provider = 'claude';
  const providerName = PROVIDERS[provider];
  function deskURL(path) {
    path = workspace.url(path);
    return path + (path.includes('?') ? '&' : '?') + 'provider=' + provider;
  }


  const IS_MOBILE = PARAMS.has('mobile')
    || /Android|iPhone|iPod|iPad/i.test(navigator.userAgent)
    || (/Mac/i.test(navigator.userAgent) && navigator.maxTouchPoints > 1);

  // ── Theme ─────────────────────────────────────────────
  // Two palettes, one per CSS [data-theme]. With no stored choice the page
  // follows the system and keeps following it (matchMedia listener below);
  // the first tap on the header button pins a theme for good.
  // Light's ANSI colours are the darker shade of each hue — a light terminal
  // painted with the dark set is unreadable on white.
  const THEME_KEY = 'claude-desk.theme';
  const THEMES = {
    dark: {
      meta: '#111715',
      xterm: {
        background: '#0b0f19', foreground: '#e5e7eb',
        cursor: '#f59e0b', cursorAccent: '#0b0f19',
        selectionBackground: 'rgba(245, 158, 11, 0.28)',
        black: '#111827', red: '#f87171', green: '#34d399', yellow: '#fbbf24',
        blue: '#60a5fa', magenta: '#c084fc', cyan: '#22d3ee', white: '#d1d5db',
        brightBlack: '#4b5563', brightRed: '#fca5a5', brightGreen: '#6ee7b7',
        brightYellow: '#fde68a', brightBlue: '#93c5fd', brightMagenta: '#d8b4fe',
        brightCyan: '#67e8f9', brightWhite: '#f9fafb',
      },
    },
    light: {
      meta: '#f7f8f4',
      xterm: {
        background: '#f6f7f9', foreground: '#0f172a',
        cursor: '#b45309', cursorAccent: '#f6f7f9',
        selectionBackground: 'rgba(180, 83, 9, 0.22)',
        black: '#1e293b', red: '#b91c1c', green: '#047857', yellow: '#a16207',
        blue: '#1d4ed8', magenta: '#7e22ce', cyan: '#0e7490', white: '#475569',
        // On white the "bright" end has to go darker, not lighter: programs
        // use it for emphasis, and brightWhite as #fff would be invisible.
        brightBlack: '#64748b', brightRed: '#dc2626', brightGreen: '#059669',
        brightYellow: '#b45309', brightBlue: '#2563eb', brightMagenta: '#9333ea',
        brightCyan: '#0891b2', brightWhite: '#0f172a',
      },
    },
  };

  const prefersLight = window.matchMedia ? matchMedia('(prefers-color-scheme: light)') : null;
  const forcedTheme = ['dark', 'light'].includes(PARAMS.get('theme')) ? PARAMS.get('theme') : null;

  function storedTheme() {
    try {
      const v = localStorage.getItem(THEME_KEY);
      return v === 'dark' || v === 'light' ? v : null;
    } catch (_) { return null; }
  }
  function resolveTheme() {
    return forcedTheme || storedTheme() || (prefersLight && prefersLight.matches ? 'light' : 'dark');
  }

  let theme = resolveTheme();

  // ── Font size ─────────────────────────────────────────
  const FONT_SIZES = [11, 12, 13, 14, 15, 16, 18, 20, 22];
  const FONT_KEY = 'claude-desk.fontSize';
  let fontSize = IS_MOBILE ? 13 : 14;
  try {
    const saved = parseInt(localStorage.getItem(FONT_KEY), 10);
    if (FONT_SIZES.includes(saved)) fontSize = saved;
  } catch (_) { /* no storage */ }

  // ── Terminal ──────────────────────────────────────────
  const term = new Terminal({
    fontSize: fontSize,
    fontFamily: '"JetBrains Mono", ui-monospace, Menlo, monospace',
    fontWeight: '400',
    fontWeightBold: '700',
    lineHeight: 1.2,
    cursorBlink: true,
    cursorStyle: 'bar',
    scrollback: 8000,
    allowProposedApi: true,
    theme: THEMES[theme].xterm,
  });
  const fit = new FitAddon.FitAddon();
  term.loadAddon(fit);
  // xterm links one row at a time. agy hard-wraps its Google sign-in link
  // over several rows, so a click on the first row used to open a cut-off
  // URL (Google: "Required parameter is missing: response_type"). A click on
  // a sign-in row opens the whole rejoined link instead.
  term.loadAddon(new WebLinksAddon.WebLinksAddon((event, uri) => {
    let target = uri;
    if (provider === 'agy' && uri.startsWith('https://accounts.google.com/')) {
      const full = findAgyLoginURL(terminalRows());
      if (full.startsWith(uri)) target = full;
    }
    const opened = window.open();
    if (opened) {
      try { opened.opener = null; } catch (_) { /* cross-origin already */ }
      opened.location.href = target;
    }
  }));

  const container = document.getElementById('terminal');
  term.open(container);
  if (!IS_MOBILE) term.focus();
  // Demo only: lets a console poke escape sequences at the terminal (the
  // OSC 52 handler below was checked this way). Never exposed on the live page.
  if (DEMO) window.term = term;

  // xterm's links depend on mouse events; terminal touch gestures suppress
  // those on phones. Offer the OAuth URL as native browser controls instead.
  const claudeLoginHelp = document.getElementById('claude-login-help');
  const claudeLoginOpen = document.getElementById('claude-login-open');
  const claudeLoginURL = document.getElementById('claude-login-url');
  const claudeLoginStatus = document.getElementById('claude-login-status');
  let previousClaudeLoginURL = '';
  if (provider === 'agy') {
    // Same panel, Google's page: agy signs in with a Google account and then
    // shows a code to paste back into the terminal.
    claudeLoginHelp.setAttribute('aria-label', 'Antigravity sign-in');
    claudeLoginHelp.querySelector('strong').textContent = 'Continue signing in to Antigravity';
    claudeLoginOpen.textContent = 'Open Google sign-in ↗';
    claudeLoginURL.setAttribute('aria-label', 'Antigravity sign-in link');
  }

  function clearClaudeLogin() {
    const wasVisible = !claudeLoginHelp.hidden;
    previousClaudeLoginURL = claudeLoginURL.value || previousClaudeLoginURL;
    claudeLoginHelp.hidden = true;
    claudeLoginOpen.removeAttribute('href');
    claudeLoginURL.value = '';
    claudeLoginStatus.textContent = '';
    if (wasVisible) requestAnimationFrame(refit);
  }

  // The last screenful plus 160 rows of scrollback, as text.
  function terminalRows() {
    const buffer = term.buffer.active;
    const rows = [];
    const last = buffer.baseY + term.rows - 1;
    for (let row = Math.max(0, buffer.baseY + buffer.cursorY - 160); row <= last; row++) {
      const part = buffer.getLine(row);
      if (part) rows.push(part.translateToString(true));
    }
    return rows;
  }

  // agy draws its Google sign-in link itself, hard-wrapped to the pane with
  // a one-space indent, so the rows are not xterm soft wraps. Rejoin rows
  // from the https:// row onward while they are one unbroken token.
  function findAgyLoginURL(rows) {
    let found = '';
    for (let i = 0; i < rows.length; i++) {
      const start = rows[i].indexOf('https://accounts.google.com/');
      if (start < 0) continue;
      let text = rows[i].slice(start).trim();
      if (/\s/.test(text)) continue;
      for (let j = i + 1; j < rows.length; j++) {
        const next = rows[j].trim();
        if (!next || /\s/.test(next) || !/^[A-Za-z0-9._~%&=+\/:?#@!$'()*,;-]+$/.test(next)) break;
        text += next;
      }
      try {
        const url = new URL(text);
        if (url.hostname !== 'accounts.google.com' || url.username || url.password || url.port) continue;
        if (!/^\/o\/oauth2(\/v2)?\/auth$/.test(url.pathname)) continue;
        if (url.searchParams.get('redirect_uri') !== 'https://antigravity.google/oauth-callback') continue;
        if (url.searchParams.has('client_id') && url.searchParams.has('state') && url.searchParams.has('code_challenge')) found = text;
      } catch (_) { /* not a URL */ }
    }
    return found;
  }

  function findClaudeLoginURL(text) {
    let found = '';
    for (const match of text.matchAll(/https:\/\/[^\s]+/g)) {
      try {
        const url = new URL(match[0]);
        if (url.username || url.password || url.port) continue;
        // Trust the host, not the exact path: Claude Code moved the page from
        // claude.com/ai/... to claude.com/cai/... and the panel went silent.
        if (!['claude.com', 'claude.ai', 'console.anthropic.com', 'platform.claude.com'].includes(url.hostname)) continue;
        if (!/^(\/[a-z]+)?\/oauth\/authorize$/.test(url.pathname)) continue;
        // Claude Code 2.1.330+ prints a short opaque form: /oauth/authorize?z-<token>.
        if (/^\?z-[A-Za-z0-9_-]{16,}$/.test(url.search)
            || (url.searchParams.has('client_id') && url.searchParams.has('state') && url.searchParams.has('code_challenge'))) {
          found = match[0];
        }
      } catch (_) { /* not a URL */ }
    }
    return found;
  }

  // `claude auth login` sits at this prompt until the code is pasted. While
  // it does, the link is wanted whatever `/api/auth` says: a login revoked on
  // the server still reads "signed in" (12-09), and the panel stayed hidden
  // with the only link wrapped over two rows xterm cannot open whole.
  function claudeLoginWaiting() {
    if (provider !== 'claude') return false;
    const buffer = term.buffer.active;
    const line = buffer.getLine(buffer.baseY + buffer.cursorY);
    return !!line && /Paste code here/i.test(line.translateToString(true));
  }

  term.onWriteParsed(() => {
    if (!(provider === 'claude' || provider === 'agy') || (signedIn() && !claudeLoginWaiting())) return;
    const buffer = term.buffer.active;
    const cursorRow = buffer.baseY + buffer.cursorY;
    let line = '', found = '';
    if (provider === 'agy') {
      found = findAgyLoginURL(terminalRows());
      line = null;
    }
    // Reassemble soft-wrapped lines AFTER ANSI parsing. Only completed
    // logical lines count, so a websocket chunk cannot offer half a URL.
    for (let row = Math.max(0, cursorRow - 160); line !== null && row <= cursorRow; row++) {
      const part = buffer.getLine(row);
      if (!part) continue;
      if (!part.isWrapped) {
        found = findClaudeLoginURL(line) || found;
        line = '';
      }
      line += part.translateToString(false);
    }
    if (!found || found === previousClaudeLoginURL || found === claudeLoginURL.value) return;
    claudeLoginOpen.href = found;
    claudeLoginURL.value = found;
    claudeLoginStatus.textContent = '';
    claudeLoginHelp.hidden = false;
    requestAnimationFrame(refit);
  });

  document.getElementById('claude-login-copy').addEventListener('click', async () => {
    const text = claudeLoginURL.value;
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      claudeLoginStatus.textContent = 'Link copied.';
    } catch (_) {
      claudeLoginURL.focus();
      claudeLoginURL.select();
      claudeLoginURL.setSelectionRange(0, text.length);
      let copied = false;
      try { copied = document.execCommand('copy'); } catch (_) {}
      claudeLoginStatus.textContent = copied ? 'Link copied.' : 'Link selected. Touch and hold to copy.';
    }
  });

  function refit() {
    fit.fit();
    sendResize();
  }
  requestAnimationFrame(refit);
  setTimeout(refit, 60);
  window.addEventListener('load', refit);
  if (document.fonts && document.fonts.load) {
    document.fonts.load(fontSize + 'px "JetBrains Mono"').then(() => requestAnimationFrame(refit)).catch(() => {});
  }
  new ResizeObserver(() => requestAnimationFrame(refit)).observe(container);
  window.addEventListener('resize', refit);

  // ── Connection ────────────────────────────────────────
  const statusText = document.getElementById('status-text');
  let socket = null;
  let token = '';
  let reconnectTimer = null;
  let reconnectDelay = 1000;
  let connecting = false;
  let terminalReady = false;
  const terminalWaiters = new Set();

  function waitForTerminal() {
    if (terminalReady) return Promise.resolve();
    return new Promise((resolve, reject) => {
      const ready = () => { clearTimeout(timer); terminalWaiters.delete(ready); resolve(); };
      const timer = setTimeout(() => {
        terminalWaiters.delete(ready);
        reject(new Error('Terminal is not ready'));
      }, 10000);
      terminalWaiters.add(ready);
    });
  }

  const connectionStates = {
    terminal: ['reconnecting', 'connecting'],
    chat: DEMO ? ['connected', 'live'] : ['reconnecting', 'connecting'],
  };

  function setState(state, label, source = 'terminal') {
    connectionStates[source] = [state, label];
    if (source !== (chatOn ? 'chat' : 'terminal')) return;
    document.body.classList.remove('connected', 'reconnecting');
    if (state) document.body.classList.add(state);
    statusText.textContent = label;
    // Attaching is what spawns tmux, so a sessions sheet that came up before
    // the socket did has a pane to ask about only now.
    if (state === 'connected' && document.body.classList.contains('sessions-open')) {
      loadSessions();
    }
  }

  async function refreshToken() {
    try {
      const r = await fetch(workspace.coding ? 'code/token' : 'token', { cache: 'no-store' });
      if (r.ok) token = (await r.json()).token || '';
    } catch (_) { /* ttyd without -c: no token */ }
  }

  async function connect() {

    if (connecting || (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING))) return;
    connecting = true;
    setState('reconnecting', 'connecting');
    await refreshToken();
    connecting = false;
    const url = (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host
      + location.pathname.replace(/[^/]*$/, '') + (workspace.coding ? 'code/ws' + (workspace.id ? '?arg=' + encodeURIComponent(workspace.id) : '') : 'ws');
    try {
      socket = new WebSocket(url, ['tty']);
      socket.binaryType = 'arraybuffer';
      socket.onopen = () => {
        setState('connected', 'live');
        reconnectDelay = 1000;
        socket.send(encoder.encode(JSON.stringify({ AuthToken: token, columns: term.cols, rows: term.rows })));
        clearClaudeLogin();
        previousClaudeLoginURL = '';
        term.reset();
        if (!IS_MOBILE && !chatOn) term.focus();
      };
      socket.onmessage = (ev) => {
        if (!(ev.data instanceof ArrayBuffer)) return;
        const bytes = new Uint8Array(ev.data);
        if (!bytes.length) return;
        const payload = bytes.subarray(1);
        switch (bytes[0]) {
          case SVR_OUTPUT:
            terminalReady = true;
            for (const ready of terminalWaiters) ready();
            term.write(payload);
            break;
          case SVR_TITLE: document.title = 'AI Deck · ' + (decoder.decode(payload) || providerName); break;
          case SVR_PREFS: break; // our own page decides fonts
          default: break;
        }
      };
      socket.onclose = () => { terminalReady = false; clearClaudeLogin(); setState('reconnecting', 'reconnecting'); scheduleReconnect(); };
      socket.onerror = () => {};
    } catch (_) {
      scheduleReconnect();
    }
  }

  function scheduleReconnect() {
    if (reconnectTimer) return;
    reconnectTimer = setTimeout(() => {
      reconnectTimer = null;
      reconnectDelay = Math.min(reconnectDelay * 1.5, 10000);
      connect();
    }, reconnectDelay);
  }

  function sendInput(data) {
    if (DEMO) { term.write(data === '\r' ? '\r\n' : data); return; }
    if (!socket || socket.readyState !== WebSocket.OPEN) return;
    const bytes = typeof data === 'string' ? encoder.encode(data) : data;
    const msg = new Uint8Array(1 + bytes.length);
    msg[0] = CMD_INPUT;
    msg.set(bytes, 1);
    socket.send(msg);
  }

  function sendResize() {
    if (!socket || socket.readyState !== WebSocket.OPEN) return;
    socket.send(encoder.encode(CMD_RESIZE + JSON.stringify({ columns: term.cols, rows: term.rows })));
  }

  // ── Sticky Ctrl ───────────────────────────────────────
  // One-shot: tap Ctrl, then the next typed character becomes a control
  // byte. Multi-char input (IME composition, paste) passes through untouched
  // and keeps Ctrl armed, so a Thai keyboard never eats it by accident.
  let ctrlArmed = false;
  const ctrlBtn = document.querySelector('button[data-mod="ctrl"]');
  function setCtrl(on) {
    ctrlArmed = on;
    ctrlBtn.classList.toggle('armed', on);
  }
  function ctrlify(ch) {
    const u = ch.toUpperCase().charCodeAt(0);
    if (ch === ' ') return '\x00';
    if (u >= 0x3f && u <= 0x7e) return String.fromCharCode(u & 0x1f);
    return ch;
  }

  term.onData((data) => {
    if (ctrlArmed && data.length === 1 && data.charCodeAt(0) < 0x80) {
      setCtrl(false);
      sendInput(ctrlify(data));
      return;
    }
    sendInput(data);
  });

  // ── Toolbar keys ──────────────────────────────────────
  const KEYS = {
    esc: '\x1b',
    tab: '\x09',
    shifttab: '\x1b[Z',
    up: '\x1b[A',
    down: '\x1b[B',
    right: '\x1b[C',
    left: '\x1b[D',
    // Alt+Enter: Claude Code inserts a newline without submitting.
    newline: '\x1b\r',
    slash: '/',
    ctrlc: '\x03',
  };

  const toolbar = document.getElementById('toolbar');
  // pointerdown preventDefault keeps focus in xterm's textarea so the soft
  // keyboard stays open while tapping the bar.
  toolbar.addEventListener('pointerdown', (e) => {
    const btn = e.target.closest('button');
    if (!btn) return;
    e.preventDefault();
    btn.classList.add('pressed');
  });
  ['pointerup', 'pointercancel', 'pointerleave'].forEach((ev) => {
    toolbar.addEventListener(ev, (e) => {
      const btn = e.target.closest('button');
      if (btn) btn.classList.remove('pressed');
    }, true);
  });
  toolbar.addEventListener('click', (e) => {
    const btn = e.target.closest('button');
    if (!btn) return;
    e.preventDefault();
    if (btn.dataset.key) {
      let seq = KEYS[btn.dataset.key];
      if (ctrlArmed && seq.length === 1) { seq = ctrlify(seq); setCtrl(false); }
      sendInput(seq);
    } else if (btn.dataset.mod === 'ctrl') {
      setCtrl(!ctrlArmed);
    }
  });

  // ── Font buttons ──────────────────────────────────────
  function setFont(size) {
    fontSize = size;
    term.options.fontSize = size;
    try { localStorage.setItem(FONT_KEY, size); } catch (_) {}
    requestAnimationFrame(refit);
  }
  document.getElementById('font-minus').addEventListener('click', () => {
    const i = FONT_SIZES.indexOf(fontSize);
    if (i > 0) setFont(FONT_SIZES[i - 1]);
  });
  document.getElementById('font-plus').addEventListener('click', () => {
    const i = FONT_SIZES.indexOf(fontSize);
    if (i < FONT_SIZES.length - 1) setFont(FONT_SIZES[i + 1]);
  });

  // ── Theme button ──────────────────────────────────────
  const themeBtn = document.getElementById('theme-btn');

  function applyTheme(next) {
    theme = next;
    document.documentElement.setAttribute('data-theme', theme);
    // xterm paints from its own palette, not CSS: hand it the new one and
    // repaint the rows already on screen (a plain assignment only affects
    // what is written afterwards).
    term.options.theme = THEMES[theme].xterm;
    term.refresh(0, term.rows - 1);
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', THEMES[theme].meta);
    const other = theme === 'dark' ? 'light' : 'dark';
    themeBtn.title = 'Switch to ' + other + ' mode';
    themeBtn.setAttribute('aria-label', themeBtn.title);
  }

  themeBtn.addEventListener('click', () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem(THEME_KEY, next); } catch (_) { /* not persisted */ }
    applyTheme(next);
  });

  // Until the button is tapped once, track the system (iOS flips it on a
  // schedule, and the desk is used both in daylight and in bed).
  if (prefersLight && prefersLight.addEventListener) {
    prefersLight.addEventListener('change', (e) => {
      if (!forcedTheme && !storedTheme()) applyTheme(e.matches ? 'light' : 'dark');
    });
  }

  applyTheme(theme);

  // ── Copy ──────────────────────────────────────────────
  // Two sources, because there are two kinds of selection on this screen.
  //
  // Claude Code turns mouse tracking on, so a drag inside it never becomes an
  // xterm selection: the app takes the mouse events, keeps the selection
  // itself, and copies via `tmux load-buffer -w`. With set-clipboard on
  // (tmux.conf) tmux then emits OSC 52 to us — xterm.js does not handle that
  // sequence on its own, so it is caught here and written to the clipboard.
  // Safari refuses writeText() outside a tap, which is why the text is also
  // kept for the button: Claude Code copies, the user taps ⧉ Copy, done.
  //
  // A shell prompt has no mouse tracking, so there a drag is a real xterm
  // selection and the button reads that instead.
  const copyBtn = document.getElementById('copy-btn');
  const say = (label) => {
    copyBtn.textContent = label;
    setTimeout(() => { copyBtn.textContent = '⧉ Copy'; }, 1200);
  };
  let oscClip = '';
  term.parser.registerOscHandler(52, (data) => {
    // "c;<base64>" — selection kind, then payload. "?" is a read request;
    // the browser never answers those.
    const sep = data.indexOf(';');
    const b64 = sep < 0 ? data : data.slice(sep + 1);
    if (!b64 || b64 === '?') return true;
    try {
      const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
      oscClip = new TextDecoder().decode(bytes);
    } catch (_) {
      // A truncated payload looks exactly like the bug this fixes — say so
      // rather than failing silently, and drop the stale text so the button
      // cannot paste an older selection instead.
      oscClip = '';
      say('copy failed');
      return true;
    }
    navigator.clipboard.writeText(oscClip).then(
      () => say('✓ copied'),
      () => say('tap to copy'),
    );
    return true;
  });
  copyBtn.addEventListener('click', async () => {
    const text = term.getSelection() || oscClip;
    if (!text) { say('select first'); return; }
    try {
      await navigator.clipboard.writeText(text);
      say('✓ copied');
    } catch (_) {
      say('blocked');
    }
  });

  // ── Paste ─────────────────────────────────────────────
  document.getElementById('paste-btn').addEventListener('click', async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) sendInput(text);
    } catch (_) { /* denied or unsupported */ }
  });

  // ── Keyboard toggle + iOS viewport ────────────────────
  const kbBtn = document.getElementById('kb-btn');
  kbBtn.addEventListener('click', () => {
    const ta = term.textarea;
    if (!ta) return;
    if (document.activeElement === ta) ta.blur(); else term.focus();
  });
  if (window.visualViewport) {
    const vv = window.visualViewport;
    const onVV = () => {
      const open = vv.height < window.innerHeight - 1;
      document.body.classList.toggle('kb-open', open);
      kbBtn.classList.toggle('on', open);
      document.body.style.height = open ? vv.height + 'px' : '';
      window.scrollTo(0, 0);
      requestAnimationFrame(refit);
    };
    vv.addEventListener('resize', onVV);
    vv.addEventListener('scroll', onVV);
  }

  // ── Toolbar visibility ────────────────────────────────
  const toolbarBtn = document.getElementById('toolbar-btn');
  let toolbarOn = IS_MOBILE;
  function applyToolbar() {
    document.body.classList.toggle('toolbar-hidden', !toolbarOn);
    toolbarBtn.classList.toggle('on', toolbarOn);
    requestAnimationFrame(refit);
  }
  toolbarBtn.addEventListener('click', () => { toolbarOn = !toolbarOn; applyToolbar(); });
  applyToolbar();

  // ── Touch: drag to scroll, tap to focus ───────────────
  // xterm's own touch scrolling fights the browser on the DOM renderer, and
  // full-screen TUIs (Claude Code) live in the alt buffer where scrollLines
  // is a no-op — feed a synthetic wheel event there instead.
  let gesture = null;
  function screenRect() {
    const s = container.querySelector('.xterm-screen');
    return (s || container).getBoundingClientRect();
  }
  container.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'mouse') return;
    if (gesture) return;
    e.preventDefault();
    gesture = { id: e.pointerId, lastY: e.clientY, acc: 0, cellH: screenRect().height / term.rows,
      x0: e.clientX, y0: e.clientY, t0: Date.now() };
    try { container.setPointerCapture(e.pointerId); } catch (_) {}
  }, true);
  container.addEventListener('pointermove', (e) => {
    if (!gesture || e.pointerId !== gesture.id) return;
    gesture.acc += gesture.lastY - e.clientY;
    const lines = Math.trunc(gesture.acc / gesture.cellH);
    if (lines !== 0) {
      gesture.acc -= lines * gesture.cellH;
      if (term.modes.mouseTrackingMode !== 'none' || term.buffer.active.type === 'alternate') {
        const s = container.querySelector('.xterm-screen');
        (s || container).dispatchEvent(new WheelEvent('wheel', {
          bubbles: true, cancelable: true, deltaMode: WheelEvent.DOM_DELTA_LINE,
          deltaY: lines, clientX: e.clientX, clientY: e.clientY,
        }));
      } else {
        term.scrollLines(lines);
      }
    }
    gesture.lastY = e.clientY;
  }, true);
  function endGesture(e) {
    if (!gesture || e.pointerId !== gesture.id) return;
    const tap = Math.abs(e.clientX - gesture.x0) < 10 && Math.abs(e.clientY - gesture.y0) < 10 && Date.now() - gesture.t0 < 350;
    gesture = null;
    if (tap) term.focus();
  }
  container.addEventListener('pointerup', endGesture, true);
  container.addEventListener('pointercancel', endGesture, true);
  ['touchstart', 'touchmove'].forEach((ev) => {
    container.addEventListener(ev, (e) => { e.stopPropagation(); if (e.cancelable) e.preventDefault(); },
      { capture: true, passive: false });
  });

  // ── Files drawer ──────────────────────────────────────
  // Two folders on the share: in/ (yours → Claude, with upload + delete)
  // and out/ (Claude → you, tap to open, ⬇ to save). Listing comes from
  // nginx's JSON autoindex; uploads go to upload.py in the desk container.
  const drawer = document.getElementById('drawer');
  const list = document.getElementById('file-list');
  const empty = document.getElementById('file-empty');
  const sub = document.getElementById('drawer-sub');
  const inActions = document.getElementById('in-actions');
  const fileInput = document.getElementById('file-input');
  const upStatus = document.getElementById('upload-status');
  const clearBtn = document.getElementById('clear-btn');
  const clearLabel = document.getElementById('clear-label');
  let dir = 'out';
  let shown = 0;          // files listed in the current tab, for the arm label

  const ICON_DL = '<svg viewBox="0 0 24 24"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>';
  const ICON_DEL = '<svg viewBox="0 0 24 24"><path d="M5 7h14M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg>';

  function fmtSize(n) {
    if (n < 1024) return n + ' B';
    if (n < 1048576) return (n / 1024).toFixed(0) + ' KB';
    return (n / 1048576).toFixed(1) + ' MB';
  }
  function fmtTime(s) {
    const d = new Date(s);
    if (isNaN(d)) return '';
    const same = d.toDateString() === new Date().toDateString();
    return same ? d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      : d.toLocaleDateString([], { day: 'numeric', month: 'short' });
  }
  function render(files) {
    list.innerHTML = '';
    files = files.filter((f) => f.type === 'file' && !f.name.startsWith('.') && !f.name.endsWith('.part'))
      .sort((a, b) => new Date(b.mtime) - new Date(a.mtime));
    empty.hidden = files.length > 0;
    shown = files.length;
    disarmClear();
    empty.innerHTML = dir === 'out' ? 'Nothing in <code>out/</code> yet.' : 'Nothing in <code>in/</code>. Add a file for Claude to work on.';
    for (const f of files) {
      const ext = (f.name.split('.').pop() || '').toLowerCase();
      const href = 'files/' + dir + '/' + encodeURIComponent(f.name);
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.href = href; a.target = '_blank'; a.rel = 'noopener';
      a.innerHTML = '<span class="file-ico"></span><span class="file-name"></span><span class="file-meta"></span>';
      a.querySelector('.file-ico').textContent = ext.slice(0, 4).toUpperCase();
      a.querySelector('.file-ico').classList.add(ext);
      a.querySelector('.file-name').textContent = f.name;
      a.querySelector('.file-meta').textContent = fmtSize(f.size) + ' · ' + fmtTime(f.mtime);
      li.appendChild(a);
      const act = document.createElement('button');
      act.className = 'file-act' + (dir === 'in' ? ' del' : '');
      act.innerHTML = dir === 'in' ? ICON_DEL : ICON_DL;
      act.title = dir === 'in' ? 'Delete' : 'Download';
      act.addEventListener('click', () => (dir === 'in' ? removeFile(f.name) : saveFile(href, f.name)));
      li.appendChild(act);
      list.appendChild(li);
    }
  }
  function saveFile(href, name) {
    const a = document.createElement('a');
    a.href = href; a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
  }
  const demoCleared = { in: false, out: false };
  async function loadFiles() {
    if (DEMO) {
      if (demoCleared[dir]) { render([]); return; }
      render(dir === 'out' ? [
        { name: '2026-09-15-q3-review.pptx', type: 'file', size: 2411520, mtime: new Date().toISOString() },
        { name: '2026-09-15-budget.xlsx', type: 'file', size: 88123, mtime: new Date(Date.now() - 3.6e6).toISOString() },
        { name: '2026-09-14-proposal.docx', type: 'file', size: 421000, mtime: new Date(Date.now() - 9e7).toISOString() },
        { name: 'slide-03.png', type: 'file', size: 310000, mtime: new Date(Date.now() - 9.1e7).toISOString() },
      ] : [
        { name: 'sales-q3.xlsx', type: 'file', size: 150000, mtime: new Date().toISOString() },
        { name: 'brand-template.pptx', type: 'file', size: 3900000, mtime: new Date(Date.now() - 2e8).toISOString() },
      ]);
      return;
    }
    try {
      const r = await fetch('files/' + dir + '/', { cache: 'no-store', headers: { Accept: 'application/json' } });
      render(r.ok ? await r.json() : []);
    } catch (_) {
      render([]);
    }
  }
  function setDir(next) {
    dir = next;
    drawer.querySelectorAll('.tab').forEach((t) => t.classList.toggle('on', t.dataset.dir === dir));
    inActions.hidden = dir !== 'in';
    sub.textContent = dir === 'out' ? 'finished files · tap to open, ⬇ to save' : 'source files for Claude · tap to open, 🗑 to remove';
    loadFiles();
  }
  drawer.querySelectorAll('.tab').forEach((t) => t.addEventListener('click', () => setDir(t.dataset.dir)));

  // Upload: one PUT per file, sequential, with a progress bar. XHR rather
  // than fetch because fetch has no upload progress.
  function putFile(file) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      const target = window.DeskUploadTarget(file.name);
      xhr.open('PUT', 'upload/in/' + target.path);
      for (const [k, v] of Object.entries(target.headers)) xhr.setRequestHeader(k, v);
      // Otherwise the browser labels the body from file.type (image/png …).
      xhr.setRequestHeader('Content-Type', 'application/octet-stream');
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable) setProgress(file.name, e.loaded / e.total);
      };
      xhr.onload = () => (xhr.status === 201 ? resolve() : reject(new Error(xhr.status + ' ' + xhr.responseText)));
      xhr.onerror = () => reject(new Error('network'));
      xhr.send(file);
    });
  }
  function setProgress(name, frac, err) {
    upStatus.hidden = false;
    upStatus.innerHTML = '<span></span><div class="bar"><i></i></div>';
    upStatus.querySelector('span').textContent = err ? ('✕ ' + name + ' — ' + err) : ((frac >= 1 ? '✓ ' : '↑ ') + name + ' ' + Math.round(frac * 100) + '%');
    upStatus.querySelector('i').style.width = Math.round(frac * 100) + '%';
  }
  document.getElementById('add-btn').addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', async () => {
    const files = Array.from(fileInput.files || []);
    fileInput.value = '';
    for (const f of files) {
      try {
        setProgress(f.name, 0);
        if (DEMO) { await new Promise((r) => setTimeout(r, 400)); setProgress(f.name, 1); }
        else await putFile(f);
        setProgress(f.name, 1);
      } catch (e) {
        setProgress(f.name, 0, e.message);
        break;
      }
    }
    loadFiles();
    setTimeout(() => { upStatus.hidden = true; }, 2500);
  });
  async function removeFile(name) {
    if (DEMO) return;
    try {
      const target = window.DeskUploadTarget(name);
      await fetch('upload/' + dir + '/' + target.path, { method: 'DELETE', headers: target.headers });
    } catch (_) { /* listing refresh shows the truth */ }
    loadFiles();
  }

  // Clearing a folder is permanent — the share's recycle bin is a file-service
  // feature and os.unlink in the container walks straight past it. So the
  // button arms on the first tap and only deletes on the second.
  let armTimer = null;

  function disarmClear() {
    clearTimeout(armTimer);
    armTimer = null;
    clearBtn.classList.remove('armed');
    clearBtn.disabled = false;
    clearBtn.hidden = shown === 0;
    clearLabel.textContent = 'Clear ' + dir + '/';
  }

  clearBtn.addEventListener('click', async () => {
    if (!armTimer) {
      clearBtn.classList.add('armed');
      clearLabel.textContent = 'Delete ' + shown + (shown === 1 ? ' file' : ' files') + ' for good?';
      armTimer = setTimeout(disarmClear, 4000);
      return;
    }
    clearTimeout(armTimer);
    armTimer = null;
    clearBtn.disabled = true;
    clearLabel.textContent = 'Clearing…';
    let gone = shown;
    if (DEMO) { demoCleared[dir] = true; } else {
      try {
        const r = await fetch('upload/' + dir + '/', { method: 'DELETE' });
        gone = r.ok ? parseInt(await r.text(), 10) || 0 : 0;
      } catch (_) {
        gone = 0;
      }
    }
    await loadFiles();        // resets the button through disarmClear
    if (gone) {
      clearBtn.hidden = false;
      clearBtn.disabled = true;
      clearLabel.textContent = 'Cleared ' + gone + (gone === 1 ? ' file' : ' files');
      setTimeout(disarmClear, 2000);
    }
  });

  function openDrawer() {
    closeSessions();
    document.body.classList.add('drawer-open');
    drawer.setAttribute('aria-hidden', 'false');
    setDir(dir);
  }
  function closeDrawer() {
    document.body.classList.remove('drawer-open');
    drawer.setAttribute('aria-hidden', 'true');
  }
  document.getElementById('files-btn').addEventListener('click', openDrawer);
  document.getElementById('drawer-close').addEventListener('click', closeDrawer);
  document.getElementById('scrim').addEventListener('click', () => { closeDrawer(); closeSessions(); });

  // ── Rate-limit chip ───────────────────────────────────
  // Chat events and native account metadata update each provider separately.
  // Keep each window's age; expired observations must not look current.
  const quota = document.getElementById('quota');
  const STALE_AFTER = 20 * 60;   // seconds; longer than a pause for coffee
  let lastQuota = null;          // last answer, redrawn by the ticker below

  function pctClass(pct) {
    return pct >= 95 ? 'full' : pct >= 80 ? 'hot' : '';
  }
  // Same shape as the status line's fmt_reset, so the chip and the rows below
  // it never disagree about how long is left.
  function fmtReset(seconds) {
    if (!(seconds > 0)) return 'now';
    const d = Math.floor(seconds / 86400);
    const h = Math.floor((seconds % 86400) / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    if (d > 0) return d + 'd';
    if (h > 0) return h + 'h' + m + 'm';
    return m + 'm';
  }
  function fmtTokens(n) {
    return n >= 1e9 ? (n / 1e9).toFixed(1) + 'B' : n >= 1e6 ? (n / 1e6).toFixed(1) + 'M'
      : n >= 1e3 ? Math.round(n / 1e3) + 'k' : String(n);
  }
  function quotaAge(win, data) {
    if (typeof win.observed_at === 'number') return Math.max(0, Date.now() / 1000 - win.observed_at);
    return (win.age ?? data.age ?? 0) + Math.max(0, Date.now() / 1000 - (data.received_at || Date.now() / 1000));
  }

  function fillWindow(row, win, label, data) {
    if (!win || typeof win.pct !== 'number') { row.hidden = true; return ''; }
    const minutes = win.window_minutes;
    if (typeof minutes === 'number') label = minutes === 10080 ? 'wk'
      : minutes >= 60 && minutes % 60 === 0 ? (minutes / 60) + 'h' : minutes + 'm';
    if (win.label) label = win.label;
    row.querySelector('b').textContent = label;
    const pct = Math.round(win.pct);
    const stale = quotaAge(win, data) > STALE_AFTER || (win.resets_at && win.resets_at <= Date.now() / 1000);
    row.hidden = false;
    row.classList.remove('hot', 'full');
    row.classList.toggle('stale', !!stale);
    if (!stale && pctClass(pct)) row.classList.add(pctClass(pct));
    row.querySelector('.q-pct').textContent = stale ? '—' : typeof win.used === 'number' ? fmtTokens(win.used) : pct + '%';
    const left = win.resets_at ? fmtReset(win.resets_at - Date.now() / 1000) : '';
    row.querySelector('.q-in').textContent = stale ? 'stale' : left ? '↻' + left : '';
    const counted = typeof win.used === 'number'
      ? ' (' + fmtTokens(win.used) + ' of ' + fmtTokens(win.limit) + ' tokens counted here, estimate)' : '';
    return label + ': ' + (stale ? 'stale; last reading ' : '') + pct + '% used' + counted
      + (left && !stale ? ' · resets in ' + left : '');
  }

  function renderQuota(data) {
    if (data && data.provider && data.provider !== provider) return;
    data = data || {};
    if (!data.received_at) data.received_at = Date.now() / 1000;
    lastQuota = data;
    const tips = [
      fillWindow(quota.querySelector('.q-5h'), data.five_hour, '5h', data),
      fillWindow(quota.querySelector('.q-wk'), data.seven_day, 'wk', data),
    ].filter(Boolean);
    // Antigravity: the rows are one model group's plan quota; AI credits are
    // a separate top-up balance, spent only once a group's quota runs out.
    const credits = quota.querySelector('.q-cr');
    const hasCredits = typeof data.credits === 'number';
    credits.hidden = !hasCredits;
    quota.classList.toggle('has-cr', hasCredits);
    if (hasCredits) {
      credits.querySelector('.q-pct').textContent = data.credits >= 1e4 ? fmtTokens(data.credits) : String(data.credits);
      tips.push('AI credits: ' + data.credits + ' left (used only after plan quota runs out)');
    }
    if (data.group && tips.length) tips[0] = data.group + ' — ' + tips[0];
    for (const group of data.groups || []) {
      if (group.name === data.group) continue;
      const parts = [['5h', group.five_hour], ['wk', group.seven_day]]
        .filter(([, w]) => w && typeof w.pct === 'number').map(([l, w]) => l + ' ' + Math.round(w.pct) + '%');
      if (parts.length) tips.push(group.name + ' — ' + parts.join(', '));
    }
    const state = quota.querySelector('.q-state');
    state.hidden = tips.length > 0 && data.status !== 'unavailable';
    const needsLogin = data.reason === 'quota_access_unavailable' || data.reason === 'signin_required';
    state.textContent = needsLogin ? providerName + ' sign-in required'
      : data.reason === 'no_account_quota' ? 'API key · no plan quota'
      : data.status === 'unavailable' ? 'Quota unavailable' : 'Quota pending';
    quota.title = providerName + ' · ' + (tips.length ? tips.join(' · ') : state.textContent)
      + (needsLogin ? (provider === 'agy' ? ' · Run agy in the terminal and pick Google OAuth'
        : ' · Run claude auth login in this workspace terminal')
        : data.status === 'unavailable' ? ' · Could not refresh' : '') + ' · Click to refresh';
    quota.setAttribute('aria-label', quota.title);
    quota.hidden = false;
  }

  let quotaPending = false;
  let quotaVersion = 0;
  async function loadQuota(force = false) {
    if (quotaPending) return;
    if (DEMO) {
      if (provider === 'agy') return renderQuota({ provider, group: 'Gemini Models',
        five_hour: { pct: 1, resets_at: Date.now() / 1000 + 17400 }, seven_day: { pct: 1, resets_at: Date.now() / 1000 + 604000 },
        credits: Number(PARAMS.get('credits') || 0), age: 5,
        groups: [{ name: 'Claude and GPT models', five_hour: { pct: 0 }, seven_day: { pct: 0 } }] });
      if (provider === 'mimo') return renderQuota({ provider, estimate: true, five_hour: { pct: 0.3,
        used: 12300000, limit: 4100000000, label: 'mo', resets_at: Date.now() / 1000 + 400000 } });
      renderQuota({ provider, five_hour: { pct: 72, resets_at: Date.now() / 1000 + 7560 },
        seven_day: { pct: 58, resets_at: Date.now() / 1000 + 22560 }, age: 5 });
      return;
    }
    quotaPending = true;
    const version = quotaVersion;
    try {
      const r = await fetch(deskURL('api/status' + (force ? '?refresh=1' : '')), { cache: 'no-store' });
      if (!r.ok) throw new Error('quota unavailable');
      const data = await r.json();
      if (version === quotaVersion) renderQuota(data);
      if (provider === 'claude') noteFinished(data.done);
    } catch (_) {
      if (version === quotaVersion) renderQuota({ ...(lastQuota || {}), status: 'unavailable' });
    } finally { quotaPending = false; }
  }
  quota.addEventListener('click', () => loadQuota(true));
  loadQuota();
  setInterval(() => { if (lastQuota) renderQuota(lastQuota); }, 15000);
  setInterval(() => { if (!document.hidden) loadQuota(); }, 20000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) loadQuota(); });

  // ── "Claude finished" ─────────────────────────────────
  // A Stop hook in the desk writes a timestamp (done-hook.sh); the poll above
  // carries it. There is no way to read this off the websocket — it delivers
  // terminal bytes, and the end of a turn is a shape in Claude Code's drawing,
  // not an event.
  //
  // Only useful while this page is still running. A backgrounded PWA on iOS is
  // suspended, so with the phone locked nothing arrives — that is the deal
  // this accepts, and the alternative (real Web Push) is a push service and
  // VAPID keys, not a toggle.
  const NOTIFY_KEY = 'claude-desk.notify';
  const notifyBtn = document.getElementById('notify-btn');
  const notifyLabel = document.getElementById('notify-label');
  const canNotify = 'Notification' in window;
  let lastDone = 0;
  let notifyOn = false;
  try { notifyOn = localStorage.getItem(NOTIFY_KEY) === '1'; } catch (_) { /* no storage */ }

  function paintNotify() {
    const granted = canNotify && Notification.permission === 'granted';
    const on = notifyOn && granted;
    notifyBtn.classList.toggle('armed', on);
    notifyLabel.textContent = !canNotify ? 'Notifications not supported here'
      : Notification.permission === 'denied' ? 'Notifications blocked in settings'
      : on ? 'Notifying when Claude finishes'
      : 'Notify when Claude finishes';
    notifyBtn.disabled = !canNotify || Notification.permission === 'denied';
  }

  notifyBtn.addEventListener('click', async () => {
    if (!canNotify) return;
    if (notifyOn) {
      notifyOn = false;
    } else {
      // Safari grants this only from inside a tap, which is why the toggle is
      // a button in the sheet rather than something applied on load.
      const permission = Notification.permission === 'granted'
        ? 'granted' : await Notification.requestPermission();
      notifyOn = permission === 'granted';
    }
    try { localStorage.setItem(NOTIFY_KEY, notifyOn ? '1' : '0'); } catch (_) { /* not persisted */ }
    paintNotify();
  });
  paintNotify();

  function noteFinished(done) {
    const at = done && done.at;
    if (!at) return;
    // First answer after a reload only establishes where we are: the turn it
    // reports finished before this page existed.
    if (!lastDone) { lastDone = at; return; }
    if (at <= lastDone) return;
    lastDone = at;
    // Looking at the terminal already shows it.
    if (!document.hidden) return;
    if (!notifyOn || !canNotify || Notification.permission !== 'granted') return;
    try {
      // One tag, so a desk left alone all afternoon leaves one notification
      // rather than a column of them.
      new Notification('AI Deck', { body: 'Claude finished.', tag: 'claude-desk-done' });
    } catch (_) { /* some browsers only allow this from a service worker */ }
  }

  // ── Sessions sheet ────────────────────────────────────
  // Resume is typed into the tmux pane by upload.py rather than sent down
  // this websocket: keys on the socket land wherever the pane's focus is, and
  // that is usually Claude Code's prompt box, where `claude --resume <uuid>`
  // would be read as a message instead of run.
  const sessionsSheet = document.getElementById('sessions');
  const sessionList = document.getElementById('session-list');
  const sessionEmpty = document.getElementById('session-empty');
  const sessionsSub = document.getElementById('sessions-sub');
  const quitBtn = document.getElementById('sessions-quit');
  const quitLabel = document.getElementById('quit-label');

  function fmtWhen(epoch) {
    const d = new Date(epoch * 1000);
    if (isNaN(d)) return '';
    const mins = (Date.now() - d) / 60000;
    if (mins < 60) return Math.max(1, Math.round(mins)) + ' min ago';
    if (d.toDateString() === new Date().toDateString()) {
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }
    return d.toLocaleDateString([], { day: 'numeric', month: 'short' })
      + ' ' + d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }

  function renderSessions(data) {
    const list = (data && data.sessions) || [];
    const pane = data && data.pane;
    // No pane at all means tmux has not been spawned yet: ttyd starts it when
    // a browser attaches, so a sheet opened the moment a home-screen PWA wakes
    // can get here before the handshake. Resuming would answer 503 and read as
    // broken, so the rows wait for the socket instead (see connect()).
    const ready = !!pane;
    // A shell means the prompt is free. Anything else (`claude`, `mimo`, an
    // editor, a pager) has the keyboard and must be quit first.
    //
    // None of which applies in chat: resuming there restarts the chat's own
    // agent and never touches the pane, so gating on the terminal would have
    // left every row greyed out for the usual case of Claude Code sitting
    // open in the other view.
    const free = chatOn || (ready && ['bash', 'sh', 'zsh', '-bash', 'dash'].includes(pane));
    sessionsSheet.classList.toggle('blocked', !free);
    sessionsSub.classList.toggle('blocked', !free);
    sessionsSub.innerHTML = chatOn
      ? 'past work in <code>/work</code> · tap to open it here'
      : !ready
        ? 'waiting for the terminal…'
        : free
          ? 'past work in <code>/work</code> · tap to resume'
          : 'the terminal is busy — quit it to use this list';
    // Without a way out from here the sheet is a trap in the terminal view:
    // "New session" leaves Claude Code sitting in the pane, and every later
    // visit is refused until someone quits it by typing in the terminal — the
    // thing this avoids.
    quitBtn.hidden = chatOn || free || !ready;
    quitBtn.disabled = false;
    quitLabel.textContent = pane ? 'Quit “' + pane + '”' : 'Quit it';

    if (workspace.coding) sessionsSub.textContent = 'Sessions in this coding workspace';
    sessionList.innerHTML = '';
    sessionEmpty.hidden = list.length > 0;
    sessionEmpty.textContent = workspace.coding ? 'No past sessions in this workspace yet.' : 'No past sessions in /work yet.';
    for (const s of list) {
      const li = document.createElement('li');
      const row = document.createElement('button');
      row.className = 'session-row';
      row.type = 'button';
      row.innerHTML = '<div class="s-title"></div><div class="s-meta"></div>';
      const title = row.querySelector('.s-title');
      title.textContent = s.title || 'untitled';
      if (!s.title) title.classList.add('untitled');
      row.querySelector('.s-meta').innerHTML = fmtWhen(s.mtime)
        + ' · <span class="s-id">' + s.id.slice(0, 8) + '</span>';
      row.addEventListener('click', () => resume(s.id, row));
      li.appendChild(row);
      sessionList.appendChild(li);
    }
  }

  async function post(path, body) {
    const r = await fetch(deskURL(path), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    });
    return { ok: r.ok, text: (await r.text()).trim() };
  }

  function sheetError(text) {
    sessionsSub.classList.add('blocked');
    sessionsSub.textContent = text.startsWith('busy:')
      ? '“' + text.slice(5) + '” is running in the terminal — quit it first'
      : 'could not reach the terminal (' + (text || 'no answer') + ')';
  }

  async function resume(id, row) {
    if (DEMO) { closeSessions(); return; }
    row.disabled = true;
    // The sheet opens over whichever view is showing, so it resumes into that
    // one. Tapping a past conversation while looking at chat used to bring it
    // back in the *terminal*, which reads as the list not working.
    const into = chatOn ? resumeInChat : resumeInTerminal;
    try {
      const r = await into(id);
      if (r.ok) { closeSessions(); return; }
      sheetError(r.text);
    } catch (_) {
      sheetError('');
    }
    row.disabled = false;
  }
  function resumeInTerminal(id) { return post('api/resume', { id: id }); }
  function resumeInChat(id) { return post('chat/new', { id: id }); }

  // The agent replays nothing on --resume — it just knows the context — so
  // the earlier messages come from the transcript Claude Code wrote. Same
  // path repaints the view after a plain reload.
  // Bumped by clearLog. A history read that comes back after the log was
  // cleared belongs to a log that no longer exists, and painting it anyway is
  // how a conversation came to be drawn twice (resync and the /chat/state
  // read both paint after a reload).
  let paintGeneration = 0;
  let demoHistory = null;
  async function paintHistory(id) {
    // Demo has no desk to read from; the harness hands it a transcript.
    if (!id || (DEMO && !demoHistory)) return;
    let items = [];
    try {
      const generation = paintGeneration;
      if (DEMO) {
        items = await demoHistory(id);
      } else {
        const r = await fetch(deskURL('chat/history?id=' + encodeURIComponent(id)), { cache: 'no-store' });
        if (r.ok) items = (await r.json()).items || [];
      }
      if (generation !== paintGeneration) return;
    } catch (_) { return; }
    if (!items.length) return;
    chatLog.querySelector('.chat-empty')?.remove();
    for (const item of items) {
      if (item.k === 'you') {
        add(el('div', 'bubble me', item.text));
      } else if (item.k === 'claude') {
        markdown(add(el('div', 'bubble them')), item.text);
      } else if (item.k === 'tool') {
        // Applied, not fed: these are not stream events. Through
        // onChatEvent they were held while a resync repainted, then drawn
        // after every bubble — the log ended on a tool, not the answer.
        applyChatEvent({ t: 'tool', name: item.name, detail: item.detail });
      } else if (item.k === 'tool_done') {
        applyChatEvent({ t: 'tool_done', ok: item.ok });
      }
    }
    stream.abandon();
    if (!chatBusy) settlePills();
    follower.toBottom();
  }

  quitBtn.addEventListener('click', async () => {
    quitBtn.disabled = true;
    quitLabel.textContent = 'Quitting…';
    try {
      const r = await post('api/quit');
      if (!r.ok) sheetError(r.text);
    } catch (_) {
      sheetError('');
    }
    // Either way the list is redrawn from what the pane actually reports —
    // guessing at the outcome is how a sheet ends up lying about its state.
    loadSessions();
  });

  document.getElementById('new-session').addEventListener('click', async () => {
    if (DEMO) { closeSessions(); return; }
    try {
      // Same rule as the rows: the sheet acts on the view it opened over.
      const r = chatOn ? await post('chat/new', {}) : await post('api/new');
      if (r.ok) { closeSessions(); return; }
      sheetError(r.text);
    } catch (_) { sheetError(''); }
  });

  async function loadSessions() {
    if (DEMO) {
      renderSessions({ pane: 'bash', sessions: [
        { id: '3bb7d4ca-216a-4893-a150-b2b9aea26b72', title: 'ทำ slide สรุปยอดขาย Q3 จาก in/sales-q3.xlsx 8 หน้า', mtime: Date.now() / 1000 - 900 },
        { id: '7508d99d-ae2d-45c6-9139-269008b26b5e', title: 'แปลง proposal.docx เป็น pdf แล้วใส่หน้าปก', mtime: Date.now() / 1000 - 7200 },
        { id: 'f2cae4c0-0119-4fde-901b-52ff2f7a163a', title: '', mtime: Date.now() / 1000 - 180000 },
      ] });
      return;
    }
    try {
      const r = await fetch(deskURL(workspace.id && chatOn ? 'chat/sessions' : 'api/sessions'), { cache: 'no-store' });
      renderSessions(r.ok ? await r.json() : {});
    } catch (_) {
      renderSessions({});
    }
  }

  function openSessions() {
    closeDrawer();
    document.body.classList.add('sessions-open');
    sessionsSheet.setAttribute('aria-hidden', 'false');
    loadSessions();
  }
  function closeSessions() {
    document.body.classList.remove('sessions-open');
    sessionsSheet.setAttribute('aria-hidden', 'true');
  }
  document.getElementById('sessions-btn').addEventListener('click', openSessions);
  document.getElementById('sessions-close').addEventListener('click', closeSessions);

  // ── Chat view ─────────────────────────────────────────
  // A second view over the same desk, not a wrapper around the terminal: it
  // drives its own Claude Code through chat.py over a documented protocol.
  // Scraping ANSI out of xterm to build bubbles would break every time Claude
  // Code changed how it draws — and would have put the terminal, the thing
  // that works, at risk of a UI change.
  //
  // It exists because a terminal wraps hard at COLUMNS: on a phone that is
  // about 40 columns of Thai, and a long answer is painful to read. Bubbles
  // reflow, and the text is selectable without going near OSC 52.
  const chat = document.getElementById('chat');
  const chatLog = document.getElementById('chat-log');
  const chatForm = document.getElementById('chat-form');
  const chatInput = document.getElementById('chat-input');
  const chatNote = document.getElementById('chat-note');
  const attachments = window.DeskAttachments({enabled: workspace.coding && !!workspace.id, url: deskURL, note});
  let sendingChat = false;
  let lastAttachments = [];
  const chatState = document.getElementById('chat-state');
  const viewTermBtn = document.getElementById('view-term');
  const viewChatBtn = document.getElementById('view-chat');

  let chatOn = false;
  let chatStream = null;
  let chatBusy = false;
  let typing = null;

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  }
  // Where the text goes and whether to chase it live in stream.js, so the
  // rules that keep a long answer cheap to draw can be tested in a browser
  // without an agent behind them.
  // stream.js is a separate file, and a page that got index.html but not it
  // would throw here — taking the terminal down with it, which is the half of
  // the desk that always works and has nothing to do with chat. The stand-in
  // draws the same thing the slow way: correct, just without the coalescing
  // and the paragraph tail.
  const Stream = window.DeskStream || {
    createFollower: function (log) {
      return {
        pinned: true, sentinel: null,
        place: function (node, before) { log.insertBefore(node, before || null); return node; },
        toBottom: function () { log.scrollTop = log.scrollHeight; },
        followIfPinned: function () { log.scrollTop = log.scrollHeight; },
      };
    },
    createStream: function () {
      let node = null;
      let raw = '';
      return {
        open: function (el) { node = el; node.textContent = ''; raw = ''; },
        push: function (text) { if (node) { raw += text; node.textContent = raw; } },
        close: function (render) { if (node && render) render(node, raw); node = null; raw = ''; },
        abandon: function () { node = null; raw = ''; },
        active: function () { return node; },
        commits: function () { return 0; },
      };
    },
  };

  const jumpBtn = document.getElementById('chat-jump');
  const follower = Stream.createFollower(chatLog, {
    // Nothing to jump to on the welcome screen, which is taller than a phone.
    onChange: function (pinned) { jumpBtn.hidden = pinned || !chatLog.querySelector('.bubble, .pill'); },
  });
  jumpBtn.addEventListener('click', function () { follower.toBottom(); });
  const stream = Stream.createStream({
    follower: follower,
    // Demo mode runs in headless Chrome for tests, which produces one frame
    // and then stops: a chained requestAnimationFrame never gets past the
    // first step there, and the log would sit half-drawn. The live page always
    // uses real frames.
    raf: DEMO ? function (fn) { setTimeout(fn, 0); } : undefined,
  });
  function add(node) {
    follower.place(node, typing || null);
    follower.followIfPinned();
    return node;
  }

  // Just enough markdown for what an agent writes: fenced blocks, inline code
  // and bold, headings, bullet and numbered lists, tables and rules. Built
  // from DOM nodes, never innerHTML, so the agent's text cannot become markup.
  // Anything else stays literal: a full parser is a dependency and an escaping
  // bug, and a phone mostly needs lists that hang and blank lines that do not
  // cost a whole line.
  // A deliverable the agent names — `out/x.html`, /work/out/x.pptx, or a
  // markdown link to either (archify replies with one) — becomes a tap into
  // the drawer's own URL, so an HTML page opens straight from the answer.
  // Only a flat file name under out/: the drawer lists nothing deeper, and
  // the href is built here, never taken from the agent's text. The document
  // desk only; a coding workspace has no out/.
  const OUT_FILE = /^<?(?:\/work\/)?out\/([^/\\<>\s?#]+\.[A-Za-z0-9]{1,8})>?$/;
  function outHref(path) {
    if (workspace.coding) return null;
    const m = OUT_FILE.exec(path);
    if (!m || m[1].startsWith('.')) return null;
    return 'files/out/' + encodeURIComponent(m[1]);
  }
  function outLink(href, child) {
    const a = el('a', 'md-file');
    a.href = href; a.target = '_blank'; a.rel = 'noopener';
    a.appendChild(child);
    return a;
  }
  function plain(target, text) {
    // [label](out/name) first, then bare out/name tokens in what is left.
    text.split(/(\[[^\]\n]+\]\([^)\n]+\))/).forEach((chunk) => {
      const md = chunk.match(/^\[([^\]\n]+)\]\(([^)\n]+)\)$/);
      const mdHref = md && outHref(md[2].trim());
      if (mdHref) {
        target.appendChild(outLink(mdHref, document.createTextNode(md[1])));
        return;
      }
      // The leading group stands in for a lookbehind (a parse error on
      // Safari before 16.4 would take the whole page down): about/x.html
      // and a/out/x.html stay text.
      const bare = /(^|[^\w./-])((?:\/work\/)?out\/[^/\\<>\s?#]+\.[A-Za-z0-9]{1,8})(?![A-Za-z0-9])/g;
      let last = 0;
      let m;
      while ((m = bare.exec(chunk))) {
        const start = m.index + m[1].length;
        const href = outHref(m[2]);
        if (!href) continue;
        if (start > last) target.appendChild(document.createTextNode(chunk.slice(last, start)));
        target.appendChild(outLink(href, document.createTextNode(m[2])));
        last = start + m[2].length;
      }
      if (last < chunk.length) target.appendChild(document.createTextNode(chunk.slice(last)));
    });
  }
  function inline(target, text) {
    text.split(/(`[^`\n]+`)/).forEach((piece) => {
      if (piece.startsWith('`') && piece.endsWith('`') && piece.length > 2) {
        const code = el('code', null, piece.slice(1, -1));
        const href = outHref(piece.slice(1, -1).trim());
        target.appendChild(href ? outLink(href, code) : code);
        return;
      }
      piece.split(/(\*\*[^*\n]+\*\*)/).forEach((bit) => {
        if (bit.length > 4 && bit.startsWith('**') && bit.endsWith('**')) {
          plain(target.appendChild(el('strong')), bit.slice(2, -2));
        } else if (bit) {
          plain(target, bit);
        }
      });
    });
  }
  function prose(target, text) {
    let para = null;
    let table = null;
    const gap = () => {
      if (target.lastChild && !target.lastChild.classList.contains('md-gap')) {
        target.appendChild(el('div', 'md-gap'));
      }
    };
    text.split('\n').forEach((line) => {
      if (!/^\s*\|/.test(line)) table = null;
      if (!line.trim()) { para = null; gap(); return; }
      let m;
      if (/^\s*\|/.test(line)) {
        para = null;
        if (/^\s*\|[\s:|-]+\|\s*$/.test(line)) return;   // the |---| divider row
        if (!table) table = target.appendChild(el('div', 'md-table'));
        table.appendChild(el('div', null, line.trim()));
        return;
      }
      if ((m = line.match(/^(#{1,4})\s+(.*)$/))) {
        para = null;
        inline(target.appendChild(el('div', 'md-h md-h' + m[1].length)), m[2]);
        return;
      }
      if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) {
        para = null;
        target.appendChild(el('hr', 'md-hr'));
        return;
      }
      if ((m = line.match(/^(\s*)([-*+]|\d+[.)])\s+(.*)$/))) {
        para = null;
        const item = target.appendChild(el('div', 'md-li'));
        item.style.setProperty('--depth', Math.min(4, Math.floor(m[1].replace(/\t/g, '  ').length / 2)));
        item.appendChild(el('span', 'md-mark', /^\d/.test(m[2]) ? m[2] : '•'));
        inline(item.appendChild(el('span', 'md-body')), m[3]);
        return;
      }
      if (para) para.appendChild(document.createTextNode('\n'));
      else para = target.appendChild(el('div', 'md-p'));
      inline(para, line);
    });
    while (target.lastChild && target.lastChild.classList && target.lastChild.classList.contains('md-gap')) {
      target.removeChild(target.lastChild);
    }
  }
  function markdown(target, text) {
    target.textContent = '';
    target.classList.add('md');
    const parts = text.split(/```/);
    parts.forEach((part, i) => {
      if (i % 2) {
        const pre = el('pre');
        // First line of a fence is the language, not content.
        pre.appendChild(el('code', null, part.replace(/^[^\n]*\n/, '')));
        target.appendChild(pre);
        return;
      }
      prose(target, part.replace(/^\n+|\n+$/g, ''));
    });
  }

  // What the turn cost, under the answer. `total` is the session running
  // total the agent reports — measured as never decreasing across turns — so
  // what *this* turn cost is the difference, which the backend works out.
  let spent = 0;
  function money(n) {
    if (typeof n !== 'number') return '';
    return n < 0.01 ? '<$0.01' : '$' + n.toFixed(2);
  }
  function tokens(n) {
    if (!n) return '';
    return n >= 1000 ? (n / 1000).toFixed(n >= 10000 ? 0 : 1) + 'k' : String(n);
  }
  function addMeter(ev) {
    const bits = [];
    if (ev.context) bits.push(tokens(ev.context) + ' ctx');
    if (ev.out) bits.push(tokens(ev.out) + ' out');
    if (money(ev.cost)) bits.push(money(ev.cost));
    if (ev.ms) bits.push(ev.ms >= 60000 ? Math.round(ev.ms / 60000) + 'm' : Math.round(ev.ms / 1000) + 's');
    if (!bits.length) return;
    add(el('div', 'meter', bits.join(' · ')));
  }
  // How full the conversation is, on the bar so it stays in view while the log
  // scrolls. Measured from the latest call the agent made, not summed over the
  // turn (see chat.py). Past 60% it warns and past 80% it is time to /compact.
  // Without a window (MiMo, or a resumed session before its first turn) it
  // shows the tokens alone rather than guess one.
  let ctxTokens = 0;
  let ctxWindow = 0;
  function setContext(ev) {
    if (!ev) return;
    if (typeof ev.context === 'number') ctxTokens = ev.context;
    if (typeof ev.window === 'number' && ev.window) ctxWindow = ev.window;
    paintContext();
  }
  function clearContext() {
    ctxTokens = 0;
    ctxWindow = 0;
    paintContext();
  }
  function paintContext() {
    const label = document.getElementById('chat-ctx');
    if (!label) return;
    label.hidden = !ctxTokens;
    label.classList.remove('warn', 'hot');
    if (!ctxTokens) { label.textContent = ''; return; }
    if (!ctxWindow) {
      label.textContent = 'ctx ' + tokens(ctxTokens);
      label.title = 'Context in use';
      return;
    }
    const pct = Math.min(100, Math.round((ctxTokens / ctxWindow) * 100));
    label.textContent = 'ctx ' + tokens(ctxTokens) + '/' + tokens(ctxWindow) + ' · ' + pct + '%';
    if (pct >= 80) label.classList.add('hot');
    else if (pct >= 60) label.classList.add('warn');
    label.title = pct >= 80 ? 'Context almost full — /compact or start a new chat'
      : 'Context in use';
  }
  function paintSpent() {
    const label = document.getElementById('chat-spent');
    if (!label) return;
    label.textContent = spent ? money(spent) + ' this session' : '';
  }

  // While a turn runs, something on screen always moves. The dots carry a
  // clock: a long think or a slow tool can be silent for minutes, and a
  // number that keeps counting is what tells "still working" from "the page
  // froze" — the dots alone animate even on a page whose stream is dead.
  // The clock starts when this page saw the turn start, so after a reload it
  // counts from the reload.
  let busySince = 0;
  let typingClock = null;
  function elapsed() {
    const s = Math.max(0, Math.floor((Date.now() - busySince) / 1000));
    return s < 60 ? s + 's' : Math.floor(s / 60) + 'm ' + String(s % 60).padStart(2, '0') + 's';
  }
  function showTyping(on) {
    if (on && !typing) {
      typing = el('div', 'typing');
      typing.innerHTML = '<i></i><i></i><i></i><span class="t-clock"></span>';
      typing.setAttribute('role', 'status');
      typing.setAttribute('aria-label', 'Working');
      const clock = typing.querySelector('.t-clock');
      clock.textContent = elapsed();
      typingClock = setInterval(() => { clock.textContent = elapsed(); }, 1000);
      follower.place(typing);
      follower.followIfPinned();
    } else if (!on && typing) {
      clearInterval(typingClock);
      typingClock = null;
      typing.remove();
      typing = null;
    }
  }

  // A turn that ended leaves nothing running. A tool stopped mid-way never
  // reports a result, and a pill that kept pulsing would say otherwise.
  function settlePills() {
    chatLog.querySelectorAll('.pill[data-open]').forEach((pill) => {
      delete pill.dataset.open;
      pill.classList.add('ended');
      pill.querySelector('.p-dot').textContent = '–';
    });
  }
  function setChatBusy(on) {
    if (on && !chatBusy) busySince = Date.now();
    chatBusy = on;
    document.body.classList.toggle('chat-busy', on);
    showTyping(on && !stream.active());
  }

  function note(text) {
    chatNote.textContent = text || '';
    chatNote.hidden = !text;
  }

  function emptyState() {
    // The log always holds the follower's sentinel, so "is it empty" is a
    // question about content, not about child count.
    if (chatLog.querySelector('.bubble, .pill, .chat-empty')) return;
    const box = el('div', 'chat-empty');
    if (workspace.coding) {
      box.innerHTML = '<span class="welcome-kicker">YOUR CODING WORKSPACE</span><h1>What shall we work on?</h1>' +
        '<p>Read the repository, make changes and test them.<br>Your work stays on this task branch.</p>' +
        '<div class="starter-grid"><button type="button" data-prompt="Read the repository instructions and explain the architecture, how to run tests, and where to start making changes."><strong>Understand this project</strong><small>Code, instructions and tests</small></button>' +
        '<button type="button" data-prompt="Inspect the current changes, identify correctness issues and run the appropriate tests. Report the evidence before changing anything."><strong>Review changes</strong><small>Find issues and verify behavior</small></button>' +
        '<button type="button" data-prompt="Review the intended diff, run the relevant tests, then commit and push this task branch. Exclude credentials and unrelated changes. Report the commit SHA."><strong>Prepare a commit</strong><small>Test, commit and push</small></button></div>';
      box.querySelectorAll('[data-prompt]').forEach(button => button.addEventListener('click', () => {
        if (chatInput.value.trim()) { note('Your draft is still in the composer. Send or clear it first.'); return; }
        chatInput.value = button.dataset.prompt; sizeInput(); saveDraft(); chatInput.focus();
      }));
      follower.place(box);
      return;
    }

    box.innerHTML = '<span class="welcome-kicker">A LITTLE SPACE TO MAKE THINGS</span>' +
      '<h1>What shall we create?</h1><p>Turn your files and ideas into something useful.<br>Choose an agent, add your files, and start a conversation.</p>' +
      '<div class="starter-grid"><button type="button" data-prompt="ช่วยทำสไลด์จากไฟล์ใน in/ โดยเริ่มจากเสนอ outline ให้ดูก่อน">' +
      '<span aria-hidden="true">▧</span><strong>Build a presentation</strong><small>From source files to a clear story</small></button>' +
      '<button type="button" data-prompt="ช่วยอ่านไฟล์ใน in/ แล้วสรุปประเด็นสำคัญและสิ่งที่ควรทำต่อ">' +
      '<span aria-hidden="true">≡</span><strong>Make sense of a document</strong><small>Find the details that matter</small></button>' +
      '<button type="button" data-prompt="ช่วยวิเคราะห์ spreadsheet ใน in/ และเสนอ insight โดยไม่แก้ไฟล์ต้นฉบับ">' +
      '<span aria-hidden="true">▥</span><strong>Explore your data</strong><small>Turn a spreadsheet into insights</small></button></div>' +
      '<button type="button" class="welcome-upload">＋ Add source files</button><span class="welcome-foot">Your finished work appears in Files → out/</span>';
    const usePrompt = (prompt) => {
      chatInput.value = prompt;
      sizeInput();
      saveDraft();
      chatInput.focus();
    };
    if (window.DeskStarters) window.DeskStarters.mount(box, usePrompt);
    else box.querySelectorAll('[data-prompt]').forEach(button => {
      button.classList.add('starter-use');
      button.addEventListener('click', () => usePrompt(button.dataset.prompt));
    });
    box.querySelector('.welcome-upload').addEventListener('click', () => {
      document.getElementById('files-btn').click();
      document.querySelector('[data-dir="in"]').click();
    });
    follower.place(box);
  }

  function clearLog() {
    // Everything but the sentinel: losing it would leave the view unable to
    // tell whether the reader is at the bottom.
    for (const node of Array.from(chatLog.children)) {
      if (node !== follower.sentinel) node.remove();   // null sentinel: removes all
    }
    stream.abandon();
    clearInterval(typingClock);
    typingClock = null;
    typing = null;
    paintGeneration += 1;
    emptyState();
  }

  // A failed turn used to be the words "ทำงานไม่สำเร็จ" and nothing else: no
  // cause to report and nothing to do but retype the message. The agent's own
  // reason goes underneath, and the message is still here — so offer it back.
  let lastSent = '';
  function failed(text, reason) {
    const box = add(el('div', 'bubble them err'));
    box.appendChild(el('div', null, text || 'ทำงานไม่สำเร็จ'));
    if (reason) box.appendChild(el('div', 'err-why', reason));
    if (loginRevoked(text)) {
      const signIn = el('button', 'retry', 'Sign in again');
      signIn.type = 'button';
      signIn.addEventListener('click', () => openAgent('api/login', loginButton));
      box.appendChild(signIn);
    }
    if (!lastSent && !lastAttachments.length) return;
    const retryText = lastSent, retryFiles = lastAttachments;
    const again = el('button', 'retry', 'ลองใหม่');
    again.type = 'button';
    again.addEventListener('click', function () {
      if (!attachments.restore(retryFiles)) return;
      again.disabled = true;
      chatInput.value = retryText;
      sizeInput();
      sendChat();
    });
    box.appendChild(again);
  }

  function addPill(name, detail) {
    const pill = add(el('div', 'pill'));
    pill.appendChild(el('span', 'p-dot'));
    pill.appendChild(el('span', 'p-name', name));
    pill.appendChild(el('span', 'p-detail', detail || ''));
    pill.dataset.open = '1';
    return pill;
  }

  // Everything that was missed is gone: draw the turn again from the two
  // places that still know it. The transcript has every message that
  // finished — Claude Code writes one as it completes — and the snapshot has
  // exactly what has not been written yet, the half-said answer and the tools
  // still running. Sending both means nothing is drawn twice.
  async function resync(ev) {
    repainting = true;
    held = [];
    try {
      setChatBusy(!!ev.busy);
      clearContext();
      setContext(ev);
      loadDraft(ev.session_id);
      clearLog();
      note('');
      if (ev.session_id) await paintHistory(ev.session_id);
      for (const tool of ev.tools || []) addPill(tool.name, tool.detail);
      if (ev.partial) {
        stream.open(add(el('div', 'bubble them')));
        stream.push(ev.partial);
      }
      showTyping(chatBusy && !stream.active());
    } finally {
      repainting = false;
    }
    // Deltas that arrived during the transcript read, in order.
    const queued = held;
    held = [];
    for (const item of queued) applyChatEvent(item);
    follower.followIfPinned();
  }

  // Every event the agent sends is numbered. A phone drops this connection
  // constantly — iOS suspends a backgrounded PWA — so reconnecting mid-answer
  // is the ordinary case, and EventSource hands the last id back as
  // `Last-Event-ID` when it does. What the page owes in return is to ignore
  // anything it has already applied, since a replay and the live stream
  // overlap by design (chat.py subscribes before it replays).
  let lastSeq = 0;
  let repainting = false;
  let held = [];

  function onChatEvent(ev) {
    if (typeof ev.seq === 'number') {
      if (ev.seq <= lastSeq) return;
      lastSeq = ev.seq;
    }
    // A repaint reads the transcript over the network; events that land while
    // it is in flight wait rather than draw into a log about to be cleared.
    // They are held past this point, so they keep their place in the order and
    // are not weighed against `lastSeq` a second time.
    if (repainting && ev.t !== 'resync') { held.push(ev); return; }
    applyChatEvent(ev);
  }

  function applyChatEvent(ev) {
    if (ev.t === 'quota') { quotaVersion += 1; renderQuota(ev.data); return; }
    if (ev.t === 'resync') { resync(ev); loadQuota(); return; }
    if (ev.t === 'busy') { setChatBusy(ev.on); return; }
    if (ev.t === 'reset') {
      attachments.clear();
      lastAttachments = [];
      lastSent = '';
      // The stream is the single place a reset is acted on, so a resume
      // repaints once — whichever page asked for it, and any other that has
      // the view open. Painting in the caller too would double the history.
      clearLog();
      note('');
      spent = 0;
      paintSpent();
      clearContext();
      setContext(ev);
      loadDraft(ev.session_id);
      if (ev.session_id) paintHistory(ev.session_id);
      return;
    }
    if (ev.t === 'gone') {
      setChatBusy(false);
      settlePills();
      // Whatever is on screen stays on screen; it is just no longer being
      // written to, and never gets its markdown pass.
      stream.abandon();
      return;
    }
    if (ev.t === 'say_start') {
      showTyping(false);
      const first = chatLog.querySelector('.chat-empty');
      if (first) first.remove();
      stream.open(add(el('div', 'bubble them')));
      return;
    }
    if (ev.t === 'say') {
      if (!stream.active()) { applyChatEvent({ t: 'say_start' }); }
      stream.push(ev.text);
      return;
    }
    if (ev.t === 'say_end') {
      stream.close(markdown);
      // Text ending is not the turn ending: the agent usually goes on to
      // think or call a tool, and that stretch used to show nothing at all.
      showTyping(chatBusy);
      return;
    }
    if (ev.t === 'tool') {
      const first = chatLog.querySelector('.chat-empty');
      if (first) first.remove();
      // The pill lands above the dots (add() places before them), so the
      // clock stays at the bottom while a slow tool runs.
      addPill(ev.name, ev.detail);
      showTyping(chatBusy && !stream.active());
      return;
    }
    if (ev.t === 'tool_done') {
      // Pills finish in order, so the oldest unfinished one is this result's.
      const open = chatLog.querySelector('.pill[data-open]');
      if (open) {
        delete open.dataset.open;
        open.classList.add(ev.ok ? 'ok' : 'bad');
        // A mark, not just a colour: the dot becomes the answer.
        open.querySelector('.p-dot').textContent = ev.ok ? '✓' : '✕';
      }
      showTyping(chatBusy && !stream.active());
      return;
    }
    if (ev.t === 'turn') {
      // A turn can end while text is still open — stopped mid-sentence, or an
      // error. The partial answer earns its markdown pass all the same.
      stream.close(markdown);
      setChatBusy(false);
      settlePills();
      if (ev.status === 'done') loginWorks();
      if (ev.status === 'stopped') note('หยุดแล้ว');
      else if (ev.status === 'error') failed(ev.text, ev.reason);
      addMeter(ev);
      setContext(ev);
      if (typeof ev.total === 'number') spent = ev.total;
      paintSpent();
      loadQuota(true);
    }
  }

  function openChatStream() {
    if (chatStream || DEMO || (workspace.coding && !workspace.id)) return;
    // `after` covers the page opening the stream itself (a view switch, a
    // reload); EventSource's own reconnect sends the same number back as a
    // Last-Event-ID header without being asked.
    //
    // Sent even when it is zero, which is the case that matters: a page
    // reloaded in the middle of an answer has applied nothing, and without
    // asking it would be handed the tail of the reply with the first half in
    // neither the transcript nor the bubble. Zero is behind everything, so the
    // server answers with a snapshot.
    chatStream = new EventSource(deskURL('chat/events?after=' + lastSeq));
    chatStream.onopen = () => {
      setState('connected', 'live', 'chat');
      showTyping(chatBusy && !stream.active());
    };
    chatStream.onmessage = (e) => {
      try { onChatEvent(JSON.parse(e.data)); } catch (_) { /* ignore a bad frame */ }
    };
    // EventSource reconnects on its own; nothing to do but stop pretending
    // the desk is reachable while it is down.
    chatStream.onerror = () => {
      setState('reconnecting', 'reconnecting', 'chat');
      showTyping(false);
    };
  }

  async function chatPost(path, body) {
    const r = await fetch(deskURL(path), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    });
    return { ok: r.ok, text: (await r.text()).trim() };
  }

  async function sendChat() {
    if (sendingChat) return;
    if (workspace.coding && !workspace.id) { note('Choose or create a coding project first.'); return; }
    sendingChat = true;
    try {
      await optionsReady;
      if (!attachments.ready()) return;
      const text = chatInput.value.trim();
      const files = attachments.snapshot();
      if (!text && !files.length) return;
      const first = chatLog.querySelector('.chat-empty');
      if (first) first.remove();
      const bubble = add(el('div', 'bubble me', text + (files.length ? '\n\n📎 ' + files.map(f => f.name).join(', ') : '')));
      lastSent = text;
      lastAttachments = files;
      note('');
      attachments.lock(true);
      setChatBusy(true);
      try {
        const body = {text, model: modelSelect.value, effort: effortSelect.value};
        if (files.length) body.attachments = files.map(f => f.id);
        const r = await chatPost('chat/send', body);
        if (!r.ok) {
          bubble.remove(); setChatBusy(false); note(r.text || 'ส่งไม่สำเร็จ');
          return;
        }
        attachments.clear();
        // Preserve anything the user began typing while the request was pending.
        if (chatInput.value.trim() === text) { chatInput.value = ''; dropDraft(); }
        sizeInput();
      } catch (_) {
        bubble.remove(); setChatBusy(false); note('ต่อเดสก์ไม่ได้ — ข้อความและไฟล์ยังอยู่ ลองส่งอีกครั้ง');
      }
    } finally {
      attachments.lock(false);
      sendingChat = false;
    }
  }

  chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (sendingChat) return;
    if (chatBusy) {
      try { await chatPost('chat/stop'); } catch (_) { /* the stream will say */ }
      return;
    }
    sendChat();
  });

  document.getElementById('chat-new').addEventListener('click', async () => {
    if (sendingChat) return;
    // Chat is one agent shared by both desks, so this can land mid-answer —
    // the desk refuses then, and clearing the log anyway would hide a turn
    // that is still running (possibly someone else's).
    try {
      const r = await chatPost('chat/new', {});
      if (!r.ok) { note(r.text || 'ยังตอบอยู่'); return; }
    } catch (_) { note('ต่อเดสก์ไม่ได้ — ลองเปิดแชทใหม่อีกครั้ง'); return; }
    attachments.clear();
    lastAttachments = [];
    lastSent = '';
    clearLog();
    spent = 0;
    paintSpent();
    clearContext();
  });

  // Enter sends, Shift+Enter is a newline — on a phone the key says "send"
  // (enterkeyhint) and there is no Shift to hold anyway.
  chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      if (!chatBusy) sendChat();
    }
  });
  function sizeInput() {
    chatInput.style.height = 'auto';
    chatInput.style.height = Math.min(chatInput.scrollHeight, 140) + 'px';
  }

  // A half-typed message survives a reload. On a phone this is not a nicety:
  // iOS evicts a backgrounded tab whenever it feels like it, and losing a
  // paragraph someone typed one-thumbed is the kind of thing that stops them
  // using the desk from a phone at all. Kept per conversation, so switching to
  // a past session does not hand its draft to the wrong one.
  const DRAFT_KEY = 'claude-desk.draft' + (workspace.coding ? '.workspace.' + (workspace.id || 'terminal') : '');
  let draftSession = '';
  let draftTimer = null;

  function draftKey() { return DRAFT_KEY + (provider === 'claude' ? '' : '.' + provider) + (draftSession ? '.' + draftSession : ''); }
  function saveDraft() {
    draftTimer = null;
    try {
      const text = chatInput.value;
      if (text) localStorage.setItem(draftKey(), text);
      else localStorage.removeItem(draftKey());
    } catch (_) { /* private mode: the draft is just not kept */ }
  }
  window.addEventListener('desk:save-draft', saveDraft);
  function loadDraft(session) {
    draftSession = session || '';
    if (chatInput.value) return;      // never overwrite what is being typed
    try {
      chatInput.value = localStorage.getItem(draftKey()) || '';
    } catch (_) { /* no storage */ }
    sizeInput();
  }
  function dropDraft() {
    if (draftTimer) { clearTimeout(draftTimer); draftTimer = null; }
    try { localStorage.removeItem(draftKey()); } catch (_) { /* no storage */ }
  }

  chatInput.addEventListener('input', function () {
    sizeInput();
    if (draftTimer) clearTimeout(draftTimer);
    draftTimer = setTimeout(saveDraft, 400);
  });
  // A phone that is put away goes straight to hidden; the debounce may never
  // fire, so this is the one that usually saves it.
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'hidden') saveDraft();
  });

  async function refreshChatState() {
    if (DEMO) return;
    try {
      const r = await fetch(deskURL(workspace.id && chatOn ? 'chat/sessions' : 'api/sessions'), { cache: 'no-store' });
      if (!r.ok) return;
      const pane = (await r.json()).pane;
      const busyTerminal = pane && !['bash', 'sh', 'zsh', '-bash', 'dash'].includes(pane);
      // Two agents in /work at once is allowed now — it is not prevented,
      // because the pane reports `claude` whenever a session is merely open
      // and refusing on that would block the normal case. Saying so is the
      // honest surface.
      chatState.textContent = busyTerminal
        ? '“' + pane + '” is open in the terminal too — two agents in /work'
        : providerName + (workspace.coding ? ' · Coding workspace' : ' · Your files and conversation, in one place');
      chatState.classList.toggle('warn', !!busyTerminal);
    } catch (_) { /* leave the last line up */ }
  }

  function setView(which) {
    chatOn = which === 'chat';
    const source = chatOn ? 'chat' : 'terminal';
    setState(...connectionStates[source], source);
    document.body.classList.toggle('chat-view', chatOn);
    chat.hidden = !chatOn;
    viewChatBtn.classList.toggle('on', chatOn);
    viewChatBtn.setAttribute('aria-selected', String(chatOn));
    viewTermBtn.setAttribute('aria-selected', String(!chatOn));
    viewTermBtn.classList.toggle('on', !chatOn);
    try { localStorage.setItem(VIEW_KEY, which); } catch (_) { /* not persisted */ }
    if (chatOn) {
      emptyState();
      openChatStream();
      refreshChatState();
      // A page that comes back to a turn already in progress should show the
      // stop button, not an idle send button that would be refused anyway.
      if (!DEMO) {
        fetch(deskURL('chat/state'), { cache: 'no-store' })
          .then((r) => (r.ok ? r.json() : null))
          .then((s) => {
            if (!s) return;
            setChatBusy(!!s.busy);
            loadDraft(s.session_id);
            spent = s.spent || 0;
            paintSpent();
            clearContext();
            setContext(s);
            // Nothing is kept in memory on the server; the conversation is
            // repainted from the transcript Claude Code writes. Only when the
            // log is empty — switching views mid-answer must not duplicate it.
            // Not while a snapshot is being drawn: that path clears the log
            // and repaints it from the same transcript, and both running at
            // once would show the conversation twice.
            if (!repainting && s.session_id && !chatLog.querySelector('.bubble')) {
              paintHistory(s.session_id);
            }
          })
          .catch(() => {});
      }
      if (!IS_MOBILE) chatInput.focus();
    } else {
      if (!DEMO) connect();
      requestAnimationFrame(refit);
      if (!IS_MOBILE) term.focus();
    }
  }
  const VIEW_KEY = 'claude-desk.view';
  viewTermBtn.addEventListener('click', () => setView('terminal'));
  viewChatBtn.addEventListener('click', () => setView('chat'));

  const providerSelect = document.getElementById('provider-select');
  providerSelect.replaceChildren(...Object.entries(PROVIDERS).map(([id, name]) => new Option(name, id)));
  providerSelect.value = provider;
  providerSelect.addEventListener('change', () => {
    saveDraft();
    try { localStorage.setItem('ai-desk.provider', providerSelect.value); } catch (_) {}
    const url = new URL(location.href);
    url.searchParams.set('provider', providerSelect.value);
    location.assign(url);
  });
  const loginButton = document.getElementById('agent-login');
  const supportsLogin = provider === 'codex' || provider === 'claude' || provider === 'agy';
  loginButton.hidden = !supportsLogin;
  loginButton.textContent = 'Checking ' + providerName + ' sign-in…';
  let authStatus = 'unknown', authPending = false;
  // `claude auth status` only reads the stored login; it never asks the
  // server. A login revoked on the server still reads "signed in" (12-09:
  // every chat turn failed "OAuth token revoked" while this button sat
  // disabled at "✓ Signed in" — no way back but typing in the terminal).
  // The failed turn is the server's word, so it flips the desk back to
  // sign-in mode until a turn goes through; a second tap on "✓ Signed in"
  // does the same for any failure the pattern does not know.
  let authRevoked = false, reauthTimer = null;
  const LOGIN_REVOKED = /OAuth token (?:revoked|has expired)|Please (?:run \/login|log in again)|authentication_failed|Invalid (?:API key|bearer token)/i;
  function signedIn() { return authStatus === 'signed_in' && !authRevoked; }
  function loginRevoked(text) {
    if (!supportsLogin || !LOGIN_REVOKED.test(text || '')) return false;
    authRevoked = true;
    paintAuth();
    return true;
  }
  function loginWorks() {
    if (!authRevoked) return;
    authRevoked = false;
    paintAuth();
  }
  function disarmReauth() {
    clearTimeout(reauthTimer);
    reauthTimer = null;
  }
  function paintAuth() {
    const revoked = authStatus === 'signed_in' && authRevoked;
    loginButton.textContent = reauthTimer ? 'Tap again to sign in again'
      : revoked ? 'Sign in again to ' + providerName
      : authStatus === 'signed_in' ? '✓ Signed in to ' + providerName
      : authStatus === 'signed_out' ? 'Sign in to ' + providerName : 'Check ' + providerName + ' sign-in';
    loginButton.title = authStatus === 'unknown' ? 'Could not check sign-in. Click to retry.'
      : revoked ? providerName + ' refused the saved login. Click to sign in again.'
      : signedIn() ? 'Click twice to sign in again' : '';
    loginButton.classList.toggle('signed-in', signedIn() && !reauthTimer);
    loginButton.classList.toggle('revoked', revoked || !!reauthTimer);
  }
  async function refreshAuth() {
    if (!supportsLogin || authPending || document.hidden) return;
    authPending = true;
    loginButton.disabled = true;
    try {
      const response = DEMO ? null : await fetch(deskURL('api/auth'), { cache: 'no-store' });
      const data = DEMO ? { status: PARAMS.get('auth') || 'signed_out' }
        : response.ok ? await response.json() : { status: 'unknown' };
      authStatus = data.status;
      if (signedIn() && !claudeLoginWaiting()) clearClaudeLogin();
    } catch (_) { authStatus = 'unknown'; }
    finally {
      authPending = false;
      loginButton.disabled = false;
      paintAuth();
    }
  }

  const modelSelect = document.getElementById('chat-model');
  const effortSelect = document.getElementById('chat-effort');
  const optionsNote = document.getElementById('chat-options-note');
  const PREFS_KEY = 'ai-deck.chat-options.' + provider;
  let modelOptions = [], optionsPending = false, optionsLoaded = false;
  function saveOptions() {
    try { localStorage.setItem(PREFS_KEY, JSON.stringify({ model: modelSelect.value, effort: effortSelect.value })); } catch (_) {}
  }
  function paintEfforts(wanted = '') {
    const model = modelOptions.find((item) => item.id === modelSelect.value);
    const levels = model ? model.efforts : [];
    effortSelect.replaceChildren(new Option('Default', ''));
    levels.forEach((level) => effortSelect.add(new Option(level, level)));
    effortSelect.value = levels.includes(wanted) ? wanted : '';
    effortSelect.disabled = levels.length === 0;
  }
  async function refreshOptions() {
    if (optionsPending) return;
    optionsPending = true;
    let wanted = { model: modelSelect.value, effort: effortSelect.value };
    if (!optionsLoaded) {
      try { wanted = JSON.parse(localStorage.getItem(PREFS_KEY)) || wanted; } catch (_) {}
    }
    try {
      const response = DEMO ? null : await fetch(deskURL('chat/options'), { cache: 'no-store' });
      if (response && !response.ok) throw new Error('models unavailable');
      const data = DEMO ? { models: [
        { id: '', label: 'Default', efforts: [] },
        { id: provider === 'codex' ? 'demo-model' : 'sonnet', label: provider === 'codex' ? 'Demo model' : 'Sonnet', efforts: ['low', 'medium', 'high'] },
      ] } : await response.json();
      if (optionsLoaded) wanted = { model: modelSelect.value, effort: effortSelect.value };
      modelOptions = data.models;
      // Show which CLI build each agent runs, e.g. "Claude 2.1.287".
      for (const option of providerSelect.options) {
        const version = (data.versions || {})[option.value];
        option.textContent = PROVIDERS[option.value] + (version ? ' ' + version : '');
      }
      modelSelect.replaceChildren(...modelOptions.map((item) => new Option(item.label, item.id)));
      modelSelect.value = modelOptions.some((item) => item.id === wanted.model) ? wanted.model : '';
      paintEfforts(wanted.effort);
      modelSelect.disabled = modelOptions.length < 2;
      optionsNote.textContent = modelOptions.length < 2 ? 'Model list unavailable. Default remains available.' : 'Applies to your next message';
      optionsLoaded = true;
      paintSettings();
    } catch (_) {
      optionsNote.textContent = 'Could not refresh models. Try returning to this tab.';
    } finally { optionsPending = false; }
  }
  // The phone folds Model/Effort behind a button; it lights up whenever
  // something other than Default is chosen, so a folded choice is not a
  // forgotten one.
  const settingsBtn = document.getElementById('chat-settings');
  function paintSettings() {
    settingsBtn.classList.toggle('on', !!(modelSelect.value || effortSelect.value));
  }
  settingsBtn.addEventListener('click', () => {
    const open = !document.body.classList.contains('chat-options-open');
    document.body.classList.toggle('chat-options-open', open);
    settingsBtn.setAttribute('aria-expanded', String(open));
  });
  modelSelect.addEventListener('change', () => { paintEfforts(effortSelect.value); saveOptions(); paintSettings(); });
  effortSelect.addEventListener('change', () => { saveOptions(); paintSettings(); });
  const optionsReady = refreshOptions();
  refreshAuth();
  window.addEventListener('focus', () => { refreshAuth(); refreshOptions(); });
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) { refreshAuth(); refreshOptions(); }
  });
  setInterval(refreshAuth, 30000);
  function tell(text) {
    setView('chat');
    note(text);
  }
  async function openAgent(path, button) {
    button.disabled = true;
    const loginURLBefore = claudeLoginURL.value;
    try {
      if (!DEMO) {
        setView('terminal');
        await waitForTerminal();
      }
      const result = DEMO ? { ok: true } : await post(path);
      if (result.ok) {
        // A refused login leaves the current flow usable. A fast new URL
        // may arrive before the POST response; keep that replacement too.
        if (path === 'api/login' && claudeLoginURL.value === loginURLBefore) clearClaudeLogin();
        setView('terminal');
      }
      else tell(result.text.startsWith('busy:') ? 'Terminal is busy. Quit the current program first.' : result.text);
    } catch (_) { tell('Could not connect to your desk. Please try again.'); }
    finally {
      button.disabled = false;
      if (button === loginButton) refreshAuth();
    }
  }
  loginButton.addEventListener('click', () => {
    if (authStatus === 'signed_out' || (authStatus === 'signed_in' && authRevoked)) {
      openAgent('api/login', loginButton);
    } else if (authStatus === 'signed_in') {
      // Two taps: a stray tap on a working login must not start a new one.
      if (reauthTimer) {
        disarmReauth();
        authRevoked = true;
        paintAuth();
        openAgent('api/login', loginButton);
      } else {
        reauthTimer = setTimeout(() => { reauthTimer = null; paintAuth(); }, 4000);
        paintAuth();
      }
    } else refreshAuth();
  });
  const startButton = document.getElementById('agent-start');
  startButton.addEventListener('click', () => openAgent('api/new', startButton));

  // ── Go ────────────────────────────────────────────────
  if (DEMO) {
    setState('connected', 'live');
    term.writeln('\x1b[38;5;214m▌\x1b[0m AI Deck — 2.1.272 (Claude Code)');
    term.writeln('\x1b[38;5;245m  in/  ← drop source files here (DS File)');
    term.writeln('  out/ → finished pptx/docx/xlsx land here');
    term.writeln('  claude | r = resume | m = mimo agent');
    term.writeln('  ask <question> = one answer\x1b[0m');
    term.writeln('');
    term.writeln('\x1b[38;5;214mdesk\x1b[0m \x1b[38;5;245m/work\x1b[0m › claude');
    term.writeln('');
    term.writeln('\x1b[1m ✻ Welcome to Claude Code\x1b[0m');
    term.writeln('');
    term.writeln('\x1b[38;5;245m > \x1b[0mทำ slide สรุปยอดขาย Q3 จาก in/sales-q3.xlsx 8 หน้า');
    term.writeln('');
    term.writeln('\x1b[38;5;214m●\x1b[0m Reading in/sales-q3.xlsx…');
    term.writeln('\x1b[38;5;214m●\x1b[0m Building deck with pptxgenjs');
    term.writeln('\x1b[38;5;214m●\x1b[0m Rendering slides to check layout');
    term.writeln('');
    term.writeln('  out/2026-09-15-q3-review.pptx — 8 slides, Thai fonts OK');
    term.writeln('');
    term.write('\x1b[38;5;245m > \x1b[0m');
    if (PARAMS.has('drawer')) { openDrawer(); if (PARAMS.get('drawer') === 'in') setDir('in'); }
    if (PARAMS.has('sessions')) openSessions();
    if (PARAMS.has('chat')) { setView('chat'); if (!PARAMS.has('welcome')) demoChat(); }
  }

  // Whichever view was last used comes back on the next open: the desk is a
  // tool you return to mid-job, and landing on the wrong half of it costs a
  // tap every single time. With no stored choice it opens on chat — that is
  // what the desk is for from a phone, and the terminal is one tap away.
  if (!DEMO) {
    let saved = null;
    try { saved = localStorage.getItem(VIEW_KEY); } catch (_) { /* no storage */ }
    setView(saved !== 'terminal' && !(workspace.coding && !workspace.id) ? 'chat' : 'terminal');
  }

  function demoChat() {
    clearLog();
    chatLog.querySelector('.chat-empty')?.remove();
    chatState.textContent = providerName + ' · Your files and conversation, in one place';
    add(el('div', 'bubble me', 'ทำ slide สรุปยอดขาย Q3 จาก in/sales-q3.xlsx 8 หน้า'));
    onChatEvent({ t: 'tool', name: 'Read', detail: '/work/in/sales-q3.xlsx' });
    onChatEvent({ t: 'tool_done', ok: true });
    onChatEvent({ t: 'tool', name: 'Bash', detail: 'node build-deck.js' });
    onChatEvent({ t: 'tool_done', ok: true });
    onChatEvent({ t: 'say_start' });
    onChatEvent({ t: 'say', text: 'เสร็จแล้วครับ — 8 สไลด์ อยู่ที่ `out/2026-09-15-q3-review.pptx`\n\nสรุปที่ใส่ไว้:\n- ยอดรวม Q3 โตจาก Q2 12%\n- ภาคเหนือเป็นตัวฉุด ติดลบ 4%\n- ฟอนต์ไทยเรนเดอร์ถูกต้องทุกหน้า ตรวจจากภาพแล้ว' });
    onChatEvent({ t: 'say_end' });
    onChatEvent({ t: 'turn', status: 'done', text: '', cost: 0.037, total: 0.11, context: 124100, window: 200000, out: 1180, ms: 48000 });
  }

  window._term = term;

  // Demo only, like `window.term` above: lets tests/chat_resync_harness.html
  // feed the page the events a reconnect delivers and read back what the log
  // did. Never exposed on the live page — there is no stream open in demo
  // mode, so this is the only way in.
  if (DEMO) {
    window._chat = {
      feed: onChatEvent,
      clear: clearLog,
      log: chatLog,
      seq: function () { return lastSeq; },
      renderQuota,
      loadQuota,
      history: function (fn) { demoHistory = fn; },
    };
  }
})();
