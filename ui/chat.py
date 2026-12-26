CHAT_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ORDIX // Chat</title>
<style>
  :root {
    --bg: #121316;
    --panel: #181a1f;
    --card: #20232a;
    --border: #323640;
    --text: #f2f4f8;
    --muted: #8e95a2;
    --orange: #ff6b1a;
    --pink: #ff2a85;
    --green: #3ddc84;
  }
  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
  body { margin: 0; background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; overflow: hidden; }

  header {
    height: 54px; background: var(--panel); border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 20px; position: relative;
  }
  .brand-pill {
    position: absolute; left: 50%; transform: translateX(-50%);
    padding: 5px 28px; border-radius: 8px; font-weight: 800; font-size: 16px; letter-spacing: 2px;
    background: var(--card); border: 1.5px solid var(--orange);
    box-shadow: 0 0 14px rgba(255, 107, 26, 0.25);
    background-image: linear-gradient(90deg, var(--orange), var(--pink));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  .stat-pill { font-size: 12px; font-family: Consolas, monospace; color: var(--muted); background: var(--card); padding: 5px 10px; border-radius: 6px; border: 1px solid var(--border); }
  .dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--pink); box-shadow: 0 0 8px var(--pink); margin-right: 6px; }

  .shell { flex: 1; display: flex; overflow: hidden; }
  aside.nav-rail {
    width: 175px; background: var(--panel); border-right: 1px solid var(--border);
    display: flex; flex-direction: column; justify-content: space-between; padding: 14px 10px;
  }
  .nav-group { display: flex; flex-direction: column; gap: 8px; }
  .nav-btn {
    background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 10px 12px; border-radius: 8px; text-align: left; font-size: 13px; font-weight: 600;
    cursor: pointer; display: flex; align-items: center; gap: 9px; text-decoration: none; transition: 0.15s;
  }
  .nav-btn:hover { background: var(--card); color: var(--text); }
  .nav-btn.active {
    background: linear-gradient(90deg, rgba(255,107,26,0.16), rgba(255,42,133,0.12));
    border-color: var(--orange); color: var(--text);
  }
  .msg-actions {
    display: flex; gap: 6px; margin-top: 8px; padding-top: 6px;
    border-top: 1px solid rgba(255,255,255,0.06); opacity: 0.72;
  }
  .msg:hover .msg-actions { opacity: 1; }
  .msg-act-btn {
    background: #14161b; border: 1px solid var(--border); color: var(--muted);
    padding: 2px 8px; border-radius: 5px; font-size: 10.5px; font-weight: 700; cursor: pointer;
  }
  .msg-act-btn:hover { border-color: var(--orange); color: var(--text); }

  .history-pane {
    width: 210px; background: #15171c; border-right: 1px solid var(--border);
    display: flex; flex-direction: column; padding: 12px 10px; gap: 8px;
  }
  .new-chat-btn {
    background: var(--card); border: 1px solid var(--orange); color: var(--text);
    padding: 8px 10px; border-radius: 7px; font-size: 12px; font-weight: 700; cursor: pointer; text-align: left;
  }
  .new-chat-btn:hover { border-color: var(--pink); color: var(--pink); }
  .hist-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }
  .hist-item {
    padding: 7px 9px; border-radius: 6px; font-size: 12px; color: var(--muted);
    background: transparent; border: 1px solid transparent; cursor: pointer;
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
  }
  .hist-item:hover, .hist-item.active { background: var(--card); border-color: var(--border); color: var(--text); }
  .hist-title { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .hist-del {
    background: transparent; border: none; color: var(--muted); font-size: 14px; font-weight: 800;
    line-height: 1; padding: 1px 4px; border-radius: 4px; cursor: pointer; opacity: 0.6;
  }
  .hist-del:hover { color: var(--pink); background: rgba(255,42,133,0.14); opacity: 1; }
  .clear-hist-btn {
    background: transparent; border: 1px solid var(--border); color: var(--muted);
    padding: 6px 10px; border-radius: 6px; font-size: 11px; font-weight: 600; cursor: pointer; text-align: center;
  }
  .clear-hist-btn:hover { border-color: var(--pink); color: var(--pink); }

  main { flex: 1; display: flex; flex-direction: column; overflow: hidden; position: relative; }

  .chat-hud {
    height: 38px; background: #15171c; border-bottom: 1px solid var(--border);
    padding: 0 20px; display: flex; align-items: center; justify-content: space-between; font-size: 11.5px;
  }
  .hud-left { color: var(--muted); font-family: Consolas, monospace; }
  .speed-window {
    display: flex; align-items: center; gap: 12px; background: var(--card);
    border: 1px solid var(--border); border-radius: 6px; padding: 3px 10px; font-family: Consolas, monospace;
  }
  .speed-val { color: var(--green); font-weight: 800; }
  .tok-val { color: var(--orange); font-weight: 700; }
  .hud-right { display: flex; align-items: center; gap: 10px; }
  .mode-toggle-btn {
    background: var(--card); border: 1px solid var(--border); color: var(--muted);
    padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 700;
    font-family: Consolas, monospace; cursor: pointer; transition: 0.15s;
  }
  .mode-toggle-btn:hover { border-color: var(--orange); color: var(--text); }
  .mode-toggle-btn.active {
    background: rgba(255, 42, 133, 0.16); border-color: var(--pink); color: var(--pink);
    box-shadow: 0 0 10px rgba(255, 42, 133, 0.25);
  }

  .swarm-board {
    display: none; flex: 1; overflow-x: auto; overflow-y: hidden;
    padding: 16px 20px; gap: 14px; align-items: stretch; background: #101215;
  }
  .swarm-empty {
    margin: auto; color: var(--muted); font-family: Consolas, monospace; font-size: 13px;
    background: var(--panel); border: 1px dashed var(--border); padding: 18px 24px; border-radius: 10px;
  }
  .swarm-col {
    min-width: 340px; max-width: 440px; flex: 1 0 340px;
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px;
    display: flex; flex-direction: column; overflow: hidden;
  }
  .swarm-col.running {
    border-color: var(--pink); box-shadow: 0 0 14px rgba(255, 42, 133, 0.2);
  }
  .swarm-col-hdr {
    padding: 10px 12px; background: var(--card); border-bottom: 1px solid var(--border);
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
  }
  .swarm-col-title { font-size: 12px; font-weight: 800; color: var(--orange); }
  .swarm-col-sub { font-size: 10.5px; font-family: Consolas, monospace; color: var(--muted); margin-top: 2px; }
  .swarm-col-badge {
    font-size: 10.5px; font-family: Consolas, monospace; color: var(--green);
    background: #14161b; border: 1px solid var(--border); padding: 2px 7px; border-radius: 4px; white-space: nowrap;
  }
  .swarm-col-body {
    flex: 1; overflow-y: auto; padding: 10px; display: flex; flex-direction: column; gap: 10px;
  }
  .swarm-turn {
    background: #14161b; border: 1px solid var(--border); border-radius: 8px;
    padding: 9px; display: flex; flex-direction: column; gap: 8px;
  }
  .swarm-io {
    border-radius: 6px; padding: 7px 9px; font-size: 12px; line-height: 1.45;
    white-space: pre-wrap; word-break: break-word; max-height: 220px; overflow-y: auto;
  }
  .swarm-io.in-box {
    background: rgba(255, 107, 26, 0.08); border-left: 3px solid var(--orange); color: #d7dce5;
  }
  .swarm-io.out-box {
    background: rgba(61, 220, 132, 0.06); border-left: 3px solid var(--green); color: var(--text);
  }
  .swarm-io-lbl {
    font-family: Consolas, monospace; font-size: 10px; font-weight: 800;
    letter-spacing: 0.6px; margin-bottom: 4px; opacity: 0.85;
  }
  .in-box .swarm-io-lbl { color: var(--orange); }
  .out-box .swarm-io-lbl { color: var(--green); }

  .help-drawer {
    display: none; position: absolute; right: 16px; bottom: 64px; width: 390px; z-index: 20;
    background: var(--panel); border: 1.5px solid var(--orange); border-radius: 10px;
    padding: 14px 16px; box-shadow: 0 12px 30px rgba(0,0,0,0.65); font-size: 12px;
  }
  .help-hdr { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; font-weight: 800; color: var(--orange); }
  .cmd-row { display: flex; justify-content: space-between; gap: 10px; padding: 5px 0; border-bottom: 1px solid #262932; }
  .cmd-row:last-child { border-bottom: none; }
  .cmd-code { font-family: Consolas, monospace; color: var(--pink); font-weight: 700; white-space: nowrap; }
  .cmd-desc { color: var(--muted); text-align: right; }

  .chat-feed {
    flex: 1; overflow-y: auto; padding: 18px 24px; display: flex; flex-direction: column; gap: 14px;
  }
  .msg {
    max-width: 82%; padding: 12px 15px; border-radius: 10px; font-size: 13.5px; line-height: 1.5;
    border: 1px solid var(--border); background: var(--card);
  }
  .msg.user {
    align-self: flex-end; border-color: var(--orange);
    background: linear-gradient(135deg, rgba(255,107,26,0.16), rgba(255,42,133,0.10));
  }
  .msg.bot { align-self: flex-start; width: 82%; }

  .thinking-box {
    background: #14161b; border: 1px solid var(--border); border-left: 3px solid var(--pink);
    border-radius: 7px; padding: 9px 12px; margin-bottom: 10px; font-family: Consolas, monospace; font-size: 11.5px;
  }
  .thinking-hdr { color: var(--pink); font-weight: 700; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .stream-speed-badge {
    font-size: 11px; color: var(--green); background: #1c2026; border: 1px solid var(--border);
    padding: 1px 7px; border-radius: 4px;
  }
  .step-line { color: var(--muted); margin: 4px 0; white-space: pre-wrap; }
  .step-line b { color: var(--orange); }
  .vram-line { color: var(--green); margin: 3px 0; font-size: 11px; }

  .final-out { white-space: pre-wrap; color: var(--text); }
  .artifact-card {
    margin-top: 10px; background: #14161b; border: 1px solid var(--orange); border-radius: 8px; padding: 10px;
  }
  .artifact-hdr { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; font-size: 12px; font-weight: 700; color: var(--orange); gap: 8px; flex-wrap: wrap; }
  .artifact-actions { display: flex; gap: 6px; align-items: center; }
  .artifact-btn {
    background: var(--card); border: 1px solid var(--pink); color: var(--pink);
    padding: 4px 10px; border-radius: 5px; font-size: 11px; font-weight: 700; cursor: pointer; text-decoration: none;
  }
  .artifact-btn:hover { background: var(--pink); color: #fff; }
  .code-preview {
    margin: 0; padding: 10px 12px; background: #0f1115; border: 1px solid var(--border); border-radius: 6px;
    font-family: Consolas, monospace; font-size: 12px; line-height: 1.45; color: #e6edf3;
    max-height: 260px; overflow: auto; white-space: pre;
  }
  .artifact-btn.saved {
    background: rgba(61, 220, 132, 0.18) !important;
    border-color: var(--green) !important;
    color: var(--green) !important;
  }
  .toast-banner {
    position: fixed; bottom: 72px; right: 24px; z-index: 999;
    background: #16191f; border: 1.5px solid var(--green); color: var(--text);
    padding: 10px 15px; border-radius: 8px; font-family: Consolas, monospace; font-size: 12px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.65);
    opacity: 0; transform: translateY(10px); pointer-events: none; transition: 0.2s ease;
  }
  .toast-banner.show { opacity: 1; transform: translateY(0); }
  iframe.html-preview { width: 100%; height: 220px; border: 1px solid var(--border); border-radius: 6px; background: #fff; margin-top: 8px; }

  .attach-bar {
    padding: 6px 16px; background: #15171c; border-top: 1px solid var(--border);
    display: none; align-items: center; gap: 8px; font-size: 12px; color: var(--orange);
  }
  .composer {
    background: var(--panel); border-top: 1px solid var(--border);
    padding: 12px 16px; display: flex; gap: 8px; align-items: center;
  }
  .btn-attach, .btn-help {
    background: var(--card); border: 1px solid var(--border); color: var(--text);
    padding: 9px 12px; border-radius: 7px; font-size: 12px; font-weight: 700; cursor: pointer; white-space: nowrap;
  }
  .btn-attach:hover, .btn-help:hover { border-color: var(--orange); color: var(--orange); }
  .btn-ans-now {
    background: rgba(255, 42, 133, 0.16); border: 1.5px solid var(--pink); color: var(--pink);
    padding: 9px 13px; border-radius: 7px; font-size: 12px; font-weight: 800; cursor: pointer; white-space: nowrap;
    display: none;
  }
  .btn-ans-now:hover { background: var(--pink); color: #fff; }
  .composer input[type="text"] {
    flex: 1; background: var(--card); border: 1px solid var(--border); color: var(--text);
    padding: 9px 13px; border-radius: 7px; font-size: 13px; outline: none;
  }
  .composer input[type="text"]:focus { border-color: var(--orange); }
  .btn-send {
    background: linear-gradient(90deg, var(--orange), var(--pink)); color: #fff; border: none;
    padding: 9px 18px; border-radius: 7px; font-size: 13px; font-weight: 700; cursor: pointer; white-space: nowrap;
  }
  .btn-send:disabled { opacity: 0.55; cursor: not-allowed; }
</style>
</head>
<body>

<header>
  <div class="stat-pill"><span class="dot"></span><span id="gpu-stat">Scanning GPU...</span></div>
  <div class="brand-pill">ORDIX</div>
  <div class="stat-pill" id="pipe-info">Wire Pipeline Ready</div>
</header>

<div class="shell">
  <aside class="nav-rail">
    <div class="nav-group">
      <a class="nav-btn" href="/">⌂ Home</a>
      <a class="nav-btn" href="/config">⚙ Config</a>
      <a class="nav-btn active" href="/chat">💬 Chat</a>
      <a class="nav-btn" href="/brains">🧠 Brains</a>
    </div>
    <div class="nav-group">
      <a class="nav-btn" href="/settings">☰ Settings</a>
    </div>
  </aside>

  <div class="history-pane">
    <button class="new-chat-btn" onclick="newSession()">+ New Chat</button>
    <div class="hist-list" id="hist-list"></div>
    <button class="clear-hist-btn" onclick="clearAllSessions()">Clear All Chats</button>
  </div>

  <main>
    <div class="chat-hud">
      <span class="hud-left" id="hud-mode">Mode: Fast • Ready</span>
      <div class="hud-right">
        <button class="mode-toggle-btn" id="swarm-toggle-btn" onclick="toggleSwarmMode()">🕸 Swarm Mode: OFF</button>
        <button class="mode-toggle-btn active" id="hotload-toggle-btn" title="Auto-load active pipeline model & unload previous model" onclick="toggleHotLoad()">🔥 Hot Load: ON</button>
        <div class="speed-window" title="Generation speed and chat session token counter">
          <span>⚡ Speed: <span class="speed-val" id="hud-speed">0.0 tok/s</span></span>
          <span>|</span>
          <span>Chat Tokens: <span class="tok-val" id="hud-tokens">0</span></span>
        </div>
      </div>
    </div>

    <div class="chat-feed" id="chat-feed">
      <div class="msg bot">
        <div class="final-out">Ready. Your prompt will travel wire-by-wire (1 → 2 → 3 → …) through your wired models. Code blocks automatically appear as downloadable files, and chats persist in <b>chats/*.md</b>.</div>
      </div>
    </div>
    
    <div class="swarm-board" id="swarm-board">
      <div class="swarm-empty">🕸 Swarm Mode ready — send a prompt to inspect each route's IN &amp; OUT live.</div>
    </div>

    <div class="help-drawer" id="help-drawer">
      <div class="help-hdr">
        <span>⌨ ORDIX Chat Commands</span>
        <button style="background:none;border:none;color:var(--pink);cursor:pointer;font-weight:800;" onclick="toggleHelp(false)">×</button>
      </div>
      <div class="cmd-row"><span class="cmd-code">[LRN] &lt;topic&gt;</span><span class="cmd-desc">Synthesize & append rules into connected .md brain</span></div>
      <div class="cmd-row"><span class="cmd-code">/fast on | off</span><span class="cmd-desc">Toggle Fast Mode (skip &lt;think&gt; reasoning)</span></div>
      <div class="cmd-row"><span class="cmd-code">/unload</span><span class="cmd-desc">Force unload all models from GPU VRAM</span></div>
      <div class="cmd-row"><span class="cmd-code">/info</span><span class="cmd-desc">Jump to Settings → Info telemetry & context limits</span></div>
      <div class="cmd-row"><span class="cmd-code">/clear</span><span class="cmd-desc">Clear current chat messages & reset chat tokens</span></div>
      <div class="cmd-row"><span class="cmd-code">⚡ Ans Now</span><span class="cmd-desc">Stop remaining pipeline hops & output current answer</span></div>
    </div>

    <div class="attach-bar" id="attach-bar">
      <span id="attach-name"></span>
      <button style="background:none;border:none;color:var(--pink);cursor:pointer;font-weight:800;" onclick="clearAttachment()">×</button>
    </div>

    <div class="composer">
      <input type="file" id="file-picker" style="display:none" onchange="handleFileSelect(this)">
      <button class="btn-attach" onclick="document.getElementById('file-picker').click()">+ File / Image</button>
      <input type="text" id="chat-input" placeholder="Send prompt, '[LRN] topic', or '/help'..." onkeydown="if(event.key==='Enter') sendPrompt()">
      <button class="btn-help" title="Show available commands" onclick="toggleHelp()">? Help</button>
      <button class="btn-ans-now" id="ans-now-btn" title="Stop remaining steps and answer immediately" onclick="triggerAnsNow()">⚡ Ans Now</button>
      <button class="btn-send" id="send-btn" onclick="sendPrompt()">SEND ▶</button>
    </div>
  </main>
</div>

<div class="toast-banner" id="toast-banner"></div>
<script>
let sessions = [];
let currentChat = null;
let attachedFile = null;
let activeAbortCtrl = null;
let forceAnsNow = false;
let liveTimer = null;
let isGenerating = false;
let activeTurnId = 0;
let swarmMode = false;
let hotLoadEnabled = true;

function renderHotLoadBtn() {
  const btn = document.getElementById('hotload-toggle-btn');
  if (!btn) return;
  btn.classList.toggle('active', hotLoadEnabled);
  btn.textContent = hotLoadEnabled ? '🔥 Hot Load: ON' : '🔥 Hot Load: OFF';
}

async function toggleHotLoad() {
  hotLoadEnabled = !hotLoadEnabled;
  renderHotLoadBtn();
  try {
    const sRes = await fetch('/api/settings');
    const sData = sRes.ok ? await sRes.json() : {};
    const cfg = sData.settings || {};
    cfg.hot_load = hotLoadEnabled;
    await fetch('/api/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(cfg)
    });
    showToast(hotLoadEnabled
      ? '🔥 Hot Load ON — loads active model & unloads previous'
      : '❄ Hot Load OFF — manual VRAM control (no auto-unload)');
  } catch (e) {}
}


function toggleSwarmMode(forceState) {
  swarmMode = typeof forceState === 'boolean' ? forceState : !swarmMode;
  const btn = document.getElementById('swarm-toggle-btn');
  const feed = document.getElementById('chat-feed');
  const board = document.getElementById('swarm-board');
  if (btn) {
    btn.classList.toggle('active', swarmMode);
    btn.textContent = swarmMode ? '🕸 Swarm Mode: ON' : '🕸 Swarm Mode: OFF';
  }
  if (feed) feed.style.display = swarmMode ? 'none' : 'flex';
  if (board) board.style.display = swarmMode ? 'flex' : 'none';
  if (swarmMode && !isGenerating) renderSwarmBoard();
}

function getOrCreateSwarmColumn(routeKey, label, model, brain) {
  const board = document.getElementById('swarm-board');
  const empty = board.querySelector('.swarm-empty');
  if (empty) empty.remove();

  let col = board.querySelector(`.swarm-col[data-route="${CSS.escape(routeKey)}"]`);
  if (!col) {
    col = document.createElement('div');
    col.className = 'swarm-col';
    col.dataset.route = routeKey;
    col.innerHTML = `
      <div class="swarm-col-hdr">
        <div>
          <div class="swarm-col-title">${escapeHtml(label)}</div>
          <div class="swarm-col-sub">${escapeHtml(model)}${brain ? ' • 🧠 ' + escapeHtml(brain) : ''}</div>
        </div>
        <span class="swarm-col-badge">Idle</span>
      </div>
      <div class="swarm-col-body"></div>
    `;
    board.appendChild(col);
  }
  return col;
}

function appendSwarmTurn(routeKey, label, model, brain, inputText, outputText = '', badgeText = 'Streaming...') {
  const col = getOrCreateSwarmColumn(routeKey, label, model, brain);
  const body = col.querySelector('.swarm-col-body');
  const badge = col.querySelector('.swarm-col-badge');
  badge.textContent = badgeText;

  const turnEl = document.createElement('div');
  turnEl.className = 'swarm-turn';
  turnEl.innerHTML = `
    <div class="swarm-io in-box">
      <div class="swarm-io-lbl">📥 RECEIVED (IN)</div>
      <div class="swarm-in-txt"></div>
    </div>
    <div class="swarm-io out-box">
      <div class="swarm-io-lbl">📤 GENERATED (OUT)</div>
      <div class="swarm-out-txt"></div>
    </div>
  `;
  turnEl.querySelector('.swarm-in-txt').textContent = inputText || '';
  const outEl = turnEl.querySelector('.swarm-out-txt');
  outEl.textContent = outputText || '';
  body.appendChild(turnEl);
  body.scrollTop = body.scrollHeight;
  return { col, badge, outEl, body };
}

function renderSwarmBoard() {
  const board = document.getElementById('swarm-board');
  if (!board) return;
  board.innerHTML = '';
  const msgs = (currentChat && currentChat.messages) || [];
  let count = 0;

  msgs.forEach(m => {
    if (!Array.isArray(m.swarm)) return;
    m.swarm.forEach(step => {
      count++;
      const spd = step.stats && step.stats.tok_per_sec ? `${step.stats.tok_per_sec} tok/s` : 'Done';
      appendSwarmTurn(
        step.routeKey || step.label || 'route',
        step.label || 'Route',
        step.model || 'Model',
        step.brain || 'ORDIX',
        step.input || '',
        step.output || '',
        spd
      );
    });
  });

  if (!count) {
    board.innerHTML = `<div class="swarm-empty">🕸 Swarm Mode ready — send a prompt to inspect each route's IN &amp; OUT live.</div>`;
  }
}


const WELCOME_HTML = `
  <div class="msg bot">
    <div class="final-out">Ready. Your prompt will travel wire-by-wire (1 → 2 → 3 → …) through your wired models. Code blocks automatically appear as downloadable files, and chats persist in <b>chats/*.md</b>.</div>
  </div>`;

const LANG_EXT_MAP = {
  python: 'py', py: 'py',
  c: 'c', cpp: 'cpp', 'c++': 'cpp', h: 'h', hpp: 'hpp',
  javascript: 'js', js: 'js', typescript: 'ts', ts: 'ts', jsx: 'jsx', tsx: 'tsx',
  html: 'html', css: 'css', scss: 'scss',
  java: 'java', rust: 'rs', rs: 'rs', go: 'go', golang: 'go',
  sql: 'sql', bash: 'sh', sh: 'sh', shell: 'sh', powershell: 'ps1', ps1: 'ps1', batch: 'bat', bat: 'bat',
  json: 'json', yaml: 'yaml', yml: 'yml', xml: 'xml', toml: 'toml', ini: 'ini',
  markdown: 'md', md: 'md', txt: 'txt', csv: 'csv', svg: 'svg'
};

function escapeHtml(str) {
  return String(str).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function getNodeBrain(node) {
  if (!node) return '';
  if (typeof node.brain === 'string') return node.brain;
  const entries = Object.entries(node.paths || {}).sort((a, b) => Number(a[0]) - Number(b[0]));
  const first = entries.find(([, v]) => Boolean(v));
  return first ? first[1] : '';
}

function getNodeDisplayName(node) {
  if (!node) return 'Model';
  const nick = (node.nickname || '').trim();
  if (nick) return `${nick} • ${node.title}`;
  if (node.is_clone) return `${node.clone_label || 'Clone'} • ${node.title}`;
  return node.title;
}


function updateChatTokenHud(tokens, speed) {
  document.getElementById('hud-tokens').textContent = String(tokens || 0);
  if (typeof speed === 'number') {
    document.getElementById('hud-speed').textContent = `${speed} tok/s`;
  }
}

function setGeneratingState(active) {
  isGenerating = active;
  const sendBtn = document.getElementById('send-btn');
  const ansBtn = document.getElementById('ans-now-btn');
  if (sendBtn) {
    sendBtn.disabled = active;
    sendBtn.textContent = active ? 'WAIT...' : 'SEND ▶';
  }
  if (ansBtn) ansBtn.style.display = active ? 'inline-block' : 'none';
}

function cancelActiveTurn() {
  activeTurnId++;
  forceAnsNow = true;
  if (activeAbortCtrl) {
    activeAbortCtrl.abort();
    activeAbortCtrl = null;
  }
  clearInterval(liveTimer);
  setGeneratingState(false);
}

function toggleHelp(forceState) {
  const box = document.getElementById('help-drawer');
  const show = typeof forceState === 'boolean' ? forceState : (box.style.display !== 'block');
  box.style.display = show ? 'block' : 'none';
}

function triggerAnsNow() {
  forceAnsNow = true;
  if (activeAbortCtrl) {
    activeAbortCtrl.abort();
  }
}

async function fetchChatList() {
  try {
    const r = await fetch('/api/chats');
    if (!r.ok) return;
    const d = await r.json();
    sessions = d.chats || [];
    renderHistory();
  } catch (e) {}
}

async function persistChatObj(chatObj) {
  if (!chatObj) return;
  try {
    const r = await fetch('/api/chats', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'save', chat: chatObj })
    });
    if (!r.ok) return;
    const d = await r.json();
    if (d.chats) {
      sessions = d.chats;
      renderHistory();
    }
  } catch (e) {}
}

function renderHistory() {
  const list = document.getElementById('hist-list');
  const activeId = currentChat ? currentChat.id : null;
  list.innerHTML = sessions.map(s => `
    <div class="hist-item ${s.id === activeId ? 'active' : ''}" data-id="${escapeHtml(s.id)}" onclick="loadSession(this.dataset.id)">
      <span class="hist-title">📄 ${escapeHtml(s.title)}</span>
      <button class="hist-del" title="Delete chat .md" data-id="${escapeHtml(s.id)}" onclick="event.stopPropagation(); deleteSession(this.dataset.id)">×</button>
    </div>
  `).join('');
}

async function deleteSession(id) {
  if (currentChat && currentChat.id === id && isGenerating) cancelActiveTurn();
  try {
    const r = await fetch('/api/chats', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'delete', id })
    });
    if (!r.ok) return;
    const d = await r.json();
    sessions = d.chats || [];
    if (currentChat && currentChat.id === id) {
      if (sessions.length) {
        await loadSession(sessions[0].id);
      } else {
        currentChat = null;
        document.getElementById('chat-feed').innerHTML = WELCOME_HTML;
        updateChatTokenHud(0, 0);
      }
    }
    renderHistory();
  } catch (e) {}
}

async function clearAllSessions() {
  if (isGenerating) cancelActiveTurn();
  try {
    const r = await fetch('/api/chats', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'clear' })
    });
    if (!r.ok) return;
    sessions = [];
    currentChat = null;
    document.getElementById('chat-feed').innerHTML = WELCOME_HTML;
    updateChatTokenHud(0, 0);
    renderHistory();
    renderSwarmBoard();
  } catch (e) {}
}

async function newSession() {
  if (isGenerating) cancelActiveTurn();
  currentChat = {
    id: 'chat_' + Date.now(),
    title: 'New Pipeline Chat',
    tokens: 0,
    messages: []
  };
  document.getElementById('chat-feed').innerHTML = '';
  updateChatTokenHud(0, 0);
  await persistChatObj(currentChat);
  renderSwarmBoard();
}

async function loadSession(id) {
  if (isGenerating) cancelActiveTurn();
  try {
    const r = await fetch('/api/chats/' + encodeURIComponent(id));
    if (!r.ok) return;
    const d = await r.json();
    currentChat = d.chat || { id, title: id, tokens: 0, messages: [] };
    const feed = document.getElementById('chat-feed');
    feed.innerHTML = '';
    (currentChat.messages || []).forEach(m => {
      if (m.html) {
        feed.insertAdjacentHTML('beforeend', m.html);
      } else {
        const cls = m.role === 'user' ? 'msg user' : 'msg bot';
        feed.insertAdjacentHTML('beforeend', `<div class="${cls}"><div class="final-out">${escapeHtml(m.text || '')}</div></div>`);
      }
    });
    feed.querySelectorAll('a.artifact-btn[download]').forEach(a => {
      const fname = a.getAttribute('download') || 'ordix_code.txt';
      const btn = document.createElement('button');
      btn.className = 'artifact-btn';
      btn.textContent = a.textContent;
      btn.dataset.filename = fname;
      btn.dataset.target = 'downloads';
      btn.onclick = () => downloadArtifactBtn(btn);
      a.replaceWith(btn);
    });
    updateChatTokenHud(currentChat.tokens || 0, 0);
    attachMessageActions()
    feed.scrollTop = feed.scrollHeight
    renderHistory();
    renderSwarmBoard();
  } catch (e) {}
}

function attachMessageActions() {
  const feed = document.getElementById('chat-feed');
  if (!currentChat || !currentChat.messages) return;
  const msgEls = feed.querySelectorAll(':scope > .msg');
  msgEls.forEach((el, idx) => {
    if (el.querySelector('.msg-actions')) el.querySelector('.msg-actions').remove();
    const m = currentChat.messages[idx];
    if (!m) return;
    const bar = document.createElement('div');
    bar.className = 'msg-actions';
    bar.innerHTML = `
      <button class="msg-act-btn" onclick="copyMsg(${idx}, this)">📋 Copy</button>
      <button class="msg-act-btn" onclick="undoFromMsg(${idx})">↩ Reverse</button>
      <button class="msg-act-btn" onclick="forkFromMsg(${idx})">⑂ Continue in New Chat</button>
    `;
    el.appendChild(bar);
  });
}

function copyMsg(idx, btn) {
  const m = currentChat && currentChat.messages[idx];
  if (!m) return;
  navigator.clipboard.writeText(m.text || '');
  btn.textContent = '✓ Copied';
  setTimeout(() => { btn.textContent = '📋 Copy'; }, 1200);
}

async function undoFromMsg(idx) {
  if (!currentChat || isGenerating) return;
  const target = currentChat.messages[idx];
  // Put the reversed prompt back into the input box if it's a user turn
  if (target && target.role === 'user') {
    document.getElementById('chat-input').value = target.text || '';
  }
  currentChat.messages = currentChat.messages.slice(0, idx);
  await persistChatObj(currentChat);
  await loadSession(currentChat.id);
  showToast('↩ Reversed chat to this point');
}

async function forkFromMsg(idx) {
  if (!currentChat || isGenerating) return;
  const forked = {
    id: 'chat_' + Date.now(),
    title: (currentChat.title || 'Forked Chat') + ' (Fork)',
    tokens: currentChat.tokens || 0,
    messages: currentChat.messages.slice(0, idx + 1)
  };
  await persistChatObj(forked);
  await loadSession(forked.id);
  showToast('⑂ Continued in new chat');
}


function handleFileSelect(inp) {
  const file = inp.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    attachedFile = {
      name: file.name,
      type: file.type,
      isImage: file.type.startsWith('image/'),
      content: reader.result
    };
    document.getElementById('attach-name').textContent = `Attached: ${file.name}`;
    document.getElementById('attach-bar').style.display = 'flex';
  };
  if (file.type.startsWith('image/')) reader.readAsDataURL(file);
  else reader.readAsText(file);
}

function clearAttachment() {
  attachedFile = null;
  document.getElementById('file-picker').value = '';
  document.getElementById('attach-bar').style.display = 'none';
}

function toBase64Utf8(str) {
  const bytes = new TextEncoder().encode(str);
  let bin = '';
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
}

function copyCodeFromBtn(btn) {
  const card = btn.closest('.artifact-card');
  const pre = card ? card.querySelector('pre.code-preview') : null;
  const text = pre ? (pre.textContent || '') : (card ? (card.dataset.rawCode || '') : '');
  if (!text) return;
  navigator.clipboard.writeText(text);
  const old = btn.textContent;
  btn.textContent = 'Copied ✓';
  setTimeout(() => { btn.textContent = old; }, 1200);
}

function showToast(msg, isErr = false) {
  const el = document.getElementById('toast-banner');
  if (!el) return;
  el.textContent = msg;
  el.style.borderColor = isErr ? 'var(--pink)' : 'var(--green)';
  el.classList.add('show');
  clearTimeout(el._t);
  el._t = setTimeout(() => el.classList.remove('show'), 3200);
}

async function downloadArtifactBtn(btn, fileNameArg, targetArg) {
  const card = btn.closest('.artifact-card');
  const pre = card ? card.querySelector('pre.code-preview') : null;
  const content = pre ? (pre.textContent || '') : (card ? (card.dataset.rawCode || '') : '');
  const fileName = fileNameArg || btn.dataset.filename || 'ordix_code.txt';
  const target = targetArg || btn.dataset.target || 'downloads';
  const oldText = btn.textContent;
  btn.textContent = 'Saving...';
  try {
    const r = await fetch('/api/download', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename: fileName, content, target })
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const d = await r.json();
    if (d.ok) {
      btn.textContent = '✓ Saved';
      btn.classList.add('saved');
      showToast(`✓ Saved to ${d.path}`);
    } else {
      btn.textContent = 'Error';
      showToast(d.error || 'Failed to save file', true);
    }
  } catch (e) {
    btn.textContent = 'Error';
    showToast(`Save failed: ${e}`, true);
  }
  setTimeout(() => {
    btn.textContent = oldText;
    btn.classList.remove('saved');
  }, 2000);
}

function buildArtifactCard(fileName, langLabel, ext, code, extraPreview = '') {
  return `
    <div class="artifact-card">
      <div class="artifact-hdr">
        <span>💾 ${escapeHtml(fileName)} (${escapeHtml(langLabel)} • ${code.split('\n').length} lines)</span>
        <div class="artifact-actions">
          <button class="artifact-btn" onclick="copyCodeFromBtn(this)">Copy</button>
          <button class="artifact-btn" data-filename="${escapeHtml(fileName)}" data-target="usb" onclick="downloadArtifactBtn(this)">💾 USB</button>
          <button class="artifact-btn" data-filename="${escapeHtml(fileName)}" data-target="downloads" onclick="downloadArtifactBtn(this)">⬇ Download .${escapeHtml(ext)}</button>
        </div>
      </div>
      <pre class="code-preview">${escapeHtml(code)}</pre>
      ${extraPreview}
    </div>`;
}

function detectArtifacts(text, userPrompt) {
  let extraHtml = '';
  const fenceRegex = /```([A-Za-z0-9_+\-#.]*)\r?\n([\s\S]*?)```/g;
  let match;
  let blockIdx = 0;

  while ((match = fenceRegex.exec(text)) !== null) {
    blockIdx++;
    const rawLang = (match[1] || '').trim().toLowerCase();
    const code = match[2].replace(/\n$/, '');
    if (!code.trim()) continue;

    const ext = LANG_EXT_MAP[rawLang] || (rawLang ? rawLang.replace(/[^a-z0-9]/g, '') : 'txt') || 'txt';
    const fileName = blockIdx === 1 ? `ordix_code.${ext}` : `ordix_code_${blockIdx}.${ext}`;
    const langLabel = rawLang ? rawLang.toUpperCase() : 'CODE';
    let previewFrame = '';

    if (ext === 'html') {
      const dataUri = `data:text/html;charset=utf-8;base64,${toBase64Utf8(code)}`;
      previewFrame = `<iframe class="html-preview" sandbox="allow-scripts" src="${dataUri}"></iframe>`;
    } else if (ext === 'svg') {
      const svgUri = `data:image/svg+xml;charset=utf-8;base64,${toBase64Utf8(code)}`;
      previewFrame = `<div style="background:#fff;padding:10px;border-radius:6px;margin-top:8px;text-align:center;"><img src="${svgUri}" alt="SVG Preview" style="max-width:100%;max-height:220px;"></div>`;
    }

    extraHtml += buildArtifactCard(fileName, langLabel, ext, code, previewFrame);
  }

  // Handle unclosed code fence (e.g. truncated output) cleanly without saving literal ```html
  if (blockIdx === 0) {
    const unclosed = text.match(/```([A-Za-z0-9_+\-#.]*)\r?\n([\s\S]+)$/);
    if (unclosed && unclosed[2].trim()) {
      blockIdx++;
      const rawLang = (unclosed[1] || '').trim().toLowerCase();
      const code = unclosed[2].replace(/```\s*$/, '').trimEnd();
      const ext = LANG_EXT_MAP[rawLang] || (rawLang ? rawLang.replace(/[^a-z0-9]/g, '') : 'txt') || 'txt';
      const fileName = `ordix_code.${ext}`;
      const langLabel = `${rawLang ? rawLang.toUpperCase() : 'CODE'} • PARTIAL`;
      const previewFrame = ext === 'html'
        ? `<iframe class="html-preview" sandbox="allow-scripts" src="data:text/html;charset=utf-8;base64,${toBase64Utf8(code)}"></iframe>`
        : '';
      extraHtml += buildArtifactCard(fileName, langLabel, ext, code, previewFrame);
    }
  }

  if (blockIdx === 0 && (text.includes('<!DOCTYPE html>') || /html\s*file/i.test(userPrompt))) {
    const stripped = text.replace(/^```[A-Za-z0-9_+\-#.]*\r?\n?/, '').replace(/```\s*$/, '').trim();
    const code = stripped.includes('<!DOCTYPE html>')
      ? stripped
      : `<!DOCTYPE html><html><body style="font-family:sans-serif;padding:20px;">${escapeHtml(stripped)}</body></html>`;
    const dataUri = `data:text/html;charset=utf-8;base64,${toBase64Utf8(code)}`;
    extraHtml += buildArtifactCard(
      'ordix_output.html',
      'HTML',
      'html',
      code,
      `<iframe class="html-preview" sandbox="allow-scripts" src="${dataUri}"></iframe>`
    );
  }

  const svgMatch = text.match(/<svg[\s\S]*?<\/svg>/i);
  if (svgMatch && !extraHtml.includes('ordix_code.svg')) {
    const svgUri = `data:image/svg+xml;charset=utf-8;base64,${toBase64Utf8(svgMatch[0])}`;
    extraHtml += buildArtifactCard(
      'ordix_image.svg',
      'SVG',
      'svg',
      svgMatch[0],
      `<div style="background:#fff;padding:10px;border-radius:6px;margin-top:8px;text-align:center;"><img src="${svgUri}" alt="SVG Preview" style="max-width:100%;max-height:220px;"></div>`
    );
  }
  return extraHtml;
}

async function handleSlashCommand(cmdText) {
  const lower = cmdText.toLowerCase();
  const feed = document.getElementById('chat-feed');
  if (lower === '/help') {
    toggleHelp(true);
    return true;
  }
  if (lower === '/clear') {
    if (isGenerating) cancelActiveTurn();
    feed.innerHTML = '';
    if (currentChat) {
      currentChat.messages = [];
      currentChat.tokens = 0;
      updateChatTokenHud(0, 0);
      await persistChatObj(currentChat);
      renderSwarmBoard();
    }
    return true;
  }
  if (lower === '/info') {
    window.location.href = '/settings?tab=info';
    return true;
  }
  if (lower === '/unload') {
    await fetch('/api/model/force_unload', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ all: true })
    });
    feed.insertAdjacentHTML('beforeend', `<div class="msg bot"><div class="final-out">■ Force-unloaded all models from VRAM.</div></div>`);
    pollStatus();
    return true;
  }
  if (lower.startsWith('/fast')) {
    const turnOn = !lower.includes('off');
    const sRes = await fetch('/api/settings');
    const sData = sRes.ok ? await sRes.json() : {};
    const cfg = sData.settings || {};
    cfg.fast_mode = turnOn;
    await fetch('/api/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(cfg)
    });
    feed.insertAdjacentHTML('beforeend', `<div class="msg bot"><div class="final-out">⚡ Fast Mode set to <b>${turnOn ? 'ON (Skip Thinking)' : 'OFF (Full Reasoning)'}</b>.</div></div>`);
    pollStatus();
    return true;
  }
  return false;
}

async function runNodeStep(payloadObj, statEl, liveOutEl = null, swarmOutEl = null) {
  activeAbortCtrl = new AbortController();
  const tStart = performance.now();
  let statusLabel = 'Streaming...';
  clearInterval(liveTimer);
  liveTimer = setInterval(() => {
    const sec = ((performance.now() - tStart) / 1000).toFixed(1);
    statEl.textContent = `${statusLabel} ${sec}s`;
  }, 200);  

  if (liveOutEl) liveOutEl.textContent = '';
  if (swarmOutEl) swarmOutEl.textContent = '';

  try {
    const resp = await fetch('/api/exec_stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payloadObj),
      signal: activeAbortCtrl.signal
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);

    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let finalPayload = { output: '', vram_note: '', stats: { tok_per_sec: 0, tokens: 0 } };
    const feed = document.getElementById('chat-feed');

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (!line.startsWith('data:')) continue;
        try {
          const evt = JSON.parse(line.slice(5).trim());
          if (evt.status) {
            statusLabel = evt.status;
            statEl.textContent = evt.status;
          } else if (evt.token) {
            statusLabel = 'Streaming...';
            finalPayload.output += evt.token;
            if (liveOutEl) {
              liveOutEl.textContent += evt.token;
              feed.scrollTop = feed.scrollHeight;
            }
            if (swarmOutEl) {
              swarmOutEl.textContent += evt.token;
              swarmOutEl.parentElement.scrollTop = swarmOutEl.parentElement.scrollHeight;
            }
          } else if (evt.done) {
            finalPayload = evt;
          }
        } catch (e) {}
      }
    }
    return finalPayload;
  } finally {
    clearInterval(liveTimer);
    activeAbortCtrl = null;
  }
}



async function sendPrompt() {
  if (isGenerating) return;
  const inp = document.getElementById('chat-input');
  const rawPrompt = inp.value.trim();
  if (!rawPrompt && !attachedFile) return;

  if (rawPrompt.startsWith('/')) {
    inp.value = '';
    if (await handleSlashCommand(rawPrompt)) return;
  }

  const isLearnMode = /^\[LRN\]/i.test(rawPrompt);
  const cleanPrompt = rawPrompt.replace(/^\[LRN\]\s*/i, '').trim();
  if (isLearnMode && !cleanPrompt && !attachedFile) {
    showToast('Add a topic after [LRN], e.g. "[LRN] FastAPI best practices"', true);
    return;
  }

  toggleHelp(false);
  forceAnsNow = false;
  const turnId = ++activeTurnId;
  setGeneratingState(true);

  if (!currentChat) {
    currentChat = { id: 'chat_' + Date.now(), title: 'New Pipeline Chat', tokens: 0, messages: [] };
    document.getElementById('chat-feed').innerHTML = '';
  }
  const targetChat = currentChat;
  if (targetChat.title === 'New Pipeline Chat') {
    targetChat.title = (cleanPrompt || rawPrompt || attachedFile.name).slice(0, 32);
  }

  const feed = document.getElementById('chat-feed');
  const attNote = attachedFile ? `<div style="font-size:11px;color:var(--orange);margin-bottom:4px;">📎 ${escapeHtml(attachedFile.name)}</div>` : '';
  const lrnBadge = isLearnMode ? `<span style="background:var(--pink);color:#fff;font-size:10px;font-weight:800;padding:1px 6px;border-radius:4px;margin-right:6px;">[LRN] BRAIN TRAINING</span>` : '';
  const userBubble = `<div class="msg user">${attNote}${lrnBadge}${escapeHtml(cleanPrompt || rawPrompt)}</div>`;
  feed.insertAdjacentHTML('beforeend', userBubble);

  let fullPrompt = cleanPrompt || rawPrompt;
  if (attachedFile && !attachedFile.isImage) {
    fullPrompt += `\n\n[Attached File: ${attachedFile.name}]\n${attachedFile.content.slice(0, 6000)}`;
  }
  const imageData = (attachedFile && attachedFile.isImage) ? attachedFile.content : null;

  inp.value = '';
  clearAttachment();

  const botId = 'bot_' + Date.now();
  feed.insertAdjacentHTML('beforeend', `
    <div class="msg bot" id="${botId}">
      <div class="thinking-box">
        <div class="thinking-hdr">
          <span>⚡ ${isLearnMode ? 'Brain Training Stream' : 'Pipeline Thinking Stream'}</span>
          <span class="stream-speed-badge" id="${botId}-stat">Running...</span>
        </div>
        <div id="${botId}-steps"></div>
      </div>
      <div class="final-out" id="${botId}-final"></div>
    </div>
  `);
  feed.scrollTop = feed.scrollHeight;

  const stepsEl = document.getElementById(`${botId}-steps`);
  const finalEl = document.getElementById(`${botId}-final`);
  const statEl = document.getElementById(`${botId}-stat`);

  let currentPayload = fullPrompt;
  let hasIntermediateAns = false;
  let turnTokens = 0;
  let lastSpeed = 0;
  const turnSwarmSteps = [];    

  function applyStats(stats) {
    if (!stats) return;
    if (stats.tok_per_sec) lastSpeed = stats.tok_per_sec;
    if (stats.tokens) {
      turnTokens += stats.tokens;
      targetChat.tokens = (targetChat.tokens || 0) + stats.tokens;
    }
    if (turnId === activeTurnId) {
      updateChatTokenHud(targetChat.tokens || 0, lastSpeed);
      statEl.textContent = `${lastSpeed} tok/s • +${turnTokens} tok`;
    }
  }

  try {
    const scanRes = await fetch('/api/scan');
    if (!scanRes.ok) throw new Error(`Scan failed (HTTP ${scanRes.status})`);
    const scanData = await scanRes.json();
    const st = scanData.state || { nodes: [], edges: [] };

    const sortedEdges = [...(st.edges || [])].sort((a, b) => (Number(a.id) || 0) - (Number(b.id) || 0));

     if (!sortedEdges.length && st.nodes.length) {
       const node = st.nodes.find(n => n.live !== false) || st.nodes[0];
       const role = getNodeBrain(node);
       const displayModel = getNodeDisplayName(node);
       const stepIn = currentPayload;
       const sw = appendSwarmTurn('node_1', 'Route 1 (Direct)', displayModel, role || 'ORDIX', stepIn);
       sw.col.classList.add('running');

       stepsEl.innerHTML += `<div class="step-line"><b>[Node: ${escapeHtml(displayModel)}${role ? ' • Brain: ' + escapeHtml(role) : ''}]</b> ${node.live === false ? 'loading into VRAM & ' : ''}thinking...</div>`;
       const d = await runNodeStep({ node, prompt: stepIn, role, image: imageData, next_node: null, learn_mode: isLearnMode, hot_load: hotLoadEnabled }, statEl, finalEl, sw.outEl);
       sw.col.classList.remove('running');
       if (turnId !== activeTurnId) return;

       currentPayload = d.output || '';
       sw.outEl.textContent = currentPayload;
       sw.badge.textContent = d.stats && d.stats.tok_per_sec ? `${d.stats.tok_per_sec} tok/s` : 'Done';
       turnSwarmSteps.push({ routeKey: 'node_1', label: 'Route 1 (Direct)', model: displayModel, brain: role || 'ORDIX', input: stepIn, output: currentPayload, stats: d.stats || {} });

       hasIntermediateAns = true;
       applyStats(d.stats);
       if (d.vram_note) stepsEl.innerHTML += `<div class="vram-line">⚡ ${escapeHtml(d.vram_note)}</div>`;
       stepsEl.innerHTML += `<div class="step-line"><b>→ Output:</b> ${escapeHtml(currentPayload)}</div>`;
     } else if (sortedEdges.length) {
       const firstEdge = sortedEdges[0];
       const startNode = st.nodes.find(n => n.id === firstEdge.from);
       const firstTarget = st.nodes.find(n => n.id === firstEdge.to) || null;
       if (startNode) {
         const startRole = getNodeBrain(startNode);
         const displayModel = getNodeDisplayName(startNode);
         const stepIn = currentPayload;
         const sw0 = appendSwarmTurn('start', 'Start (Pass 1)', displayModel, startRole || 'ORDIX', stepIn);
         sw0.col.classList.add('running');

         stepsEl.innerHTML += `<div class="step-line"><b>[Start • ${escapeHtml(displayModel)}${startRole ? ' • Brain: ' + escapeHtml(startRole) : ''}]</b> ${startNode.live === false ? 'loading into VRAM & ' : ''}processing prompt...</div>`;
         feed.scrollTop = feed.scrollHeight;
         const d0 = await runNodeStep({ node: startNode, prompt: stepIn, role: startRole, image: imageData, next_node: firstTarget, learn_mode: isLearnMode, hot_load: hotLoadEnabled }, statEl, finalEl, sw0.outEl);
         sw0.col.classList.remove('running');
         if (turnId !== activeTurnId) return;

         currentPayload = d0.output || '';
         sw0.outEl.textContent = currentPayload;
         sw0.badge.textContent = d0.stats && d0.stats.tok_per_sec ? `${d0.stats.tok_per_sec} tok/s` : 'Done';
         turnSwarmSteps.push({ routeKey: 'start', label: 'Start (Pass 1)', model: displayModel, brain: startRole || 'ORDIX', input: stepIn, output: currentPayload, stats: d0.stats || {} });

         hasIntermediateAns = true;
         applyStats(d0.stats);
         if (d0.vram_note) stepsEl.innerHTML += `<div class="vram-line">⚡ ${escapeHtml(d0.vram_note)}</div>`;
         stepsEl.innerHTML += `<div class="step-line"><b>→ Ans:</b> ${escapeHtml(currentPayload)}</div>`;
       }


       for (let i = 0; i < sortedEdges.length; i++) {
         if (turnId !== activeTurnId) return;
         if (forceAnsNow) {
           stepsEl.innerHTML += `<div class="vram-line">⚡ Ans Now triggered — skipped remaining ${sortedEdges.length - i} wire(s).</div>`;
           break;
         }
         const edge = sortedEdges[i];
         const targetNode = st.nodes.find(n => n.id === edge.to);
         if (!targetNode) continue;
         const nextEdge = sortedEdges[i + 1];
         const nextNode = nextEdge ? (st.nodes.find(n => n.id === nextEdge.to) || null) : null;

         const wireId = String(edge.id);
         const role = getNodeBrain(targetNode);
         const displayModel = getNodeDisplayName(targetNode);
         const loopTag = edge.from === edge.to ? ' ↻ SELF-LOOP' : '';
         const routeKey = `wire_${wireId}`;
         const routeLabel = `Path (${wireId})${loopTag}`;
         const stepIn = currentPayload;
         const sw = appendSwarmTurn(routeKey, routeLabel, displayModel, role || 'ORDIX', stepIn);
         sw.col.classList.add('running');

         stepsEl.innerHTML += `<div class="step-line"><b>[${escapeHtml(routeLabel)} → ${escapeHtml(displayModel)}${role ? ' • Brain: ' + escapeHtml(role) : ''}]</b> ${targetNode.live === false ? 'loading into VRAM & ' : ''}thinking...</div>`;
         feed.scrollTop = feed.scrollHeight;

         const data = await runNodeStep({ node: targetNode, prompt: stepIn, role, path_id: wireId, next_node: nextNode, learn_mode: isLearnMode, hot_load: hotLoadEnabled }, statEl, finalEl, sw.outEl);
         sw.col.classList.remove('running');
         if (turnId !== activeTurnId) return;

         currentPayload = data.output || '';
         sw.outEl.textContent = currentPayload;
         sw.badge.textContent = data.stats && data.stats.tok_per_sec ? `${data.stats.tok_per_sec} tok/s` : 'Done';
         turnSwarmSteps.push({ routeKey, label: routeLabel, model: displayModel, brain: role || 'ORDIX', input: stepIn, output: currentPayload, stats: data.stats || {} });

         hasIntermediateAns = true;
         applyStats(data.stats);
         if (data.vram_note) stepsEl.innerHTML += `<div class="vram-line">⚡ ${escapeHtml(data.vram_note)}</div>`;
         stepsEl.innerHTML += `<div class="step-line"><b>→ Ans (${escapeHtml(wireId)}):</b> ${escapeHtml(currentPayload)}</div>`;
         feed.scrollTop = feed.scrollHeight;
       }
    } else {
      currentPayload = 'No active models or wired pipeline found. Start a local model or add nodes on Home.';
    }
  } catch (err) {
    if (turnId !== activeTurnId) return;
    if (err && err.name === 'AbortError') {
      stepsEl.innerHTML += `<div class="vram-line">⚡ Ans Now — generation stopped immediately.</div>`;
      if (!hasIntermediateAns) currentPayload = '[Stopped via Ans Now before first step completed]';
    } else {
      currentPayload = `[Error: ${err && err.message ? err.message : err}]`;
    }
  } finally {
    if (turnId === activeTurnId) {
      setGeneratingState(false);
    }
  }

  if (turnId !== activeTurnId) return;

  statEl.textContent = lastSpeed ? `${lastSpeed} tok/s • +${turnTokens} tok` : 'Completed';
  finalEl.innerHTML = escapeHtml(currentPayload) + detectArtifacts(currentPayload, rawPrompt);
  feed.scrollTop = feed.scrollHeight;
  pollStatus();

  const botNodeEl = document.getElementById(botId);
  if (targetChat && botNodeEl) {
    targetChat.messages.push(
      { role: 'user', text: rawPrompt, html: userBubble },
      { role: 'assistant', text: currentPayload, html: botNodeEl.outerHTML, swarm: turnSwarmSteps }
    );
    await persistChatObj(targetChat);
    attachMessageActions();
  }
}

async function pollStatus() {
  try {
    const [r, sRes] = await Promise.all([fetch('/api/scan'), fetch('/api/settings')]);
    if (!r.ok || !sRes.ok) return;
    const d = await r.json();
    const sData = await sRes.json();
    document.getElementById('gpu-stat').textContent = d.gpu;
    const liveCount = d.state.nodes.filter(n => n.live !== false).length;
    document.getElementById('pipe-info').textContent = `${liveCount} Live / ${d.state.nodes.length} Total • ${d.state.edges.length} Wire(s)`;
    const fastOn = !sData.settings || sData.settings.fast_mode !== false;
    document.getElementById('hud-mode').textContent = `Mode: ${fastOn ? 'Fast (No-Think)' : 'Deep Reasoning'} • Ready`;
    hotLoadEnabled = !sData.settings || sData.settings.hot_load !== false;
    renderHotLoadBtn();
  } catch (e) {}
}

(async () => {
  await fetchChatList();
  if (sessions.length) {
    await loadSession(sessions[0].id);
  }
  pollStatus();
  setInterval(pollStatus, 4000);
})();
</script>
</body>
</html>
"""
