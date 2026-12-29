const escapeHtml = ORDIX.escapeHtml;

let sessions = [];
let currentChat = null;
let attachedFile = null;
let isGenerating = false;
let swarmMode = false;
let hotLoadEnabled = true;
let swarmDrawerFile = { name: 'ordix_output.txt', content: '' };
let lastChatRunStatus = 'idle';
let lastFinishedRunId = null;
let activeLiveSwarmRunId = null;
let lastLiveRun = null;
let lastRenderedApprovalId = null;

const WELCOME_HTML = `
  <div class="msg bot">
    <div class="final-out">Ready. Your prompt will travel wire-by-wire (1 → 2 → 3 → …) through your wired models. Code blocks automatically appear as downloadable files, MCP tool calls trace in yellow, and chats persist in <b>chats/*.md</b>.</div>
  </div>`;

const LANG_EXT_MAP = {
  python: 'py', py: 'py', c: 'c', cpp: 'cpp', 'c++': 'cpp', h: 'h', hpp: 'hpp',
  javascript: 'js', js: 'js', typescript: 'ts', ts: 'ts', jsx: 'jsx', tsx: 'tsx',
  html: 'html', css: 'css', scss: 'scss', java: 'java', rust: 'rs', rs: 'rs',
  go: 'go', golang: 'go', sql: 'sql', bash: 'sh', sh: 'sh', shell: 'sh',
  powershell: 'ps1', ps1: 'ps1', batch: 'bat', bat: 'bat', json: 'json',
  yaml: 'yaml', yml: 'yml', xml: 'xml', toml: 'toml', ini: 'ini',
  markdown: 'md', md: 'md', txt: 'txt', csv: 'csv', svg: 'svg'
};

function renderStepLine(ln) {
  const isTool = String(ln || '').trimStart().startsWith('🔧');
  return `<div class="step-line ${isTool ? 'tool-trace' : ''}">${escapeHtml(ln)}</div>`;
}

function renderApprovalBanner(pa) {
  const el = document.getElementById('approval-banner');
  if (!el) return;
  if (!pa || !pa.approval_id) {
    if (lastRenderedApprovalId !== null) {
      lastRenderedApprovalId = null;
      el.classList.remove('open');
      el.innerHTML = '';
    }
    return;
  }
  if (lastRenderedApprovalId === pa.approval_id) return;
  lastRenderedApprovalId = pa.approval_id;
  const aid = escapeHtml(pa.approval_id);
  const argsStr = JSON.stringify(pa.arguments || {}, null, 2);
  el.innerHTML = `
    <div class="approval-top">
      <div class="approval-title">⏸ MCP APPROVAL • ${escapeHtml(pa.node_name)} wants to run 🔧 ${escapeHtml(pa.tool_nickname)} <span style="color:var(--muted);font-weight:600;">(${escapeHtml(pa.server_nickname)} / ${escapeHtml(pa.tool_name)})</span></div>
      <div style="display:flex;gap:6px;align-items:center;">
        <button class="btn-approve" onclick="respondApproval('${aid}', 'allow', this)">✓ Approve</button>
        <button class="btn-allow-run" onclick="respondApproval('${aid}', 'allow_run', this)">⚡ Allow This Run</button>
        <button class="btn-deny" onclick="respondApproval('${aid}', 'deny', this)">✕ Deny</button>
      </div>
    </div>
    <pre class="approval-args">${escapeHtml(argsStr)}</pre>
  `;
  el.classList.add('open');
}

async function respondApproval(approvalId, action, btn) {
  const banner = document.getElementById('approval-banner');
  if (banner) banner.querySelectorAll('button').forEach(b => { b.disabled = true; });
  if (btn) btn.textContent = '...';
  try {
    await fetch('/api/runs/approve', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ approval_id: approvalId, action })
    });
  } catch (e) {}
}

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
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cfg)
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
  if (swarmMode) {
    if (isGenerating && lastLiveRun) syncLiveSwarmBoard(lastLiveRun);
    else renderSwarmBoard();
  }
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
        <div style="display:flex;align-items:center;gap:5px;">
          <button class="msg-act-btn" title="Inspect node .md file" data-brain="${escapeHtml(brain || 'ORDIX')}" onclick="openSwarmBrainMd(this.dataset.brain)">📄 .md</button>
          <span class="swarm-col-badge">Idle</span>
        </div>
      </div>
      <div class="swarm-col-body"></div>
    `;
    board.appendChild(col);
  }
  return col;
}

function appendSwarmTurn(routeKey, label, model, brain, inputText, outputText = '', badgeText = 'Streaming...', liveIdx = null) {
  const col = getOrCreateSwarmColumn(routeKey, label, model, brain);
  const body = col.querySelector('.swarm-col-body');
  const badge = col.querySelector('.swarm-col-badge');
  badge.textContent = badgeText;

  let turnEl = liveIdx !== null ? body.querySelector(`.swarm-turn[data-live-idx="${liveIdx}"]`) : null;
  if (!turnEl) {
    turnEl = document.createElement('div');
    turnEl.className = 'swarm-turn';
    if (liveIdx !== null) turnEl.dataset.liveIdx = String(liveIdx);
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
    body.appendChild(turnEl);
  }
  turnEl.querySelector('.swarm-in-txt').textContent = inputText || '';
  const outEl = turnEl.querySelector('.swarm-out-txt');
  outEl.textContent = outputText || '';
  outEl.parentElement.scrollTop = outEl.parentElement.scrollHeight;
  body.scrollTop = body.scrollHeight;
}

function syncLiveSwarmBoard(run) {
  const board = document.getElementById('swarm-board');
  if (!board || !run) return;
  if (activeLiveSwarmRunId !== run.run_id) {
    activeLiveSwarmRunId = run.run_id;
    board.innerHTML = '';
  }
  const steps = run.swarm || [];
  if (!steps.length) {
    if (!board.querySelector('.swarm-empty')) {
      board.innerHTML = `<div class="swarm-empty">🕸 Pipeline running — waiting for first node output...</div>`;
    }
    return;
  }
  steps.forEach((s, idx) => {
    const spd = s.stats && s.stats.tok_per_sec ? `${s.stats.tok_per_sec} tok/s` : 'Working...';
    appendSwarmTurn(s.routeKey || `step_${idx}`, s.label || 'Route', s.model || 'Model', s.brain || 'ORDIX', s.input, s.output, spd, idx);
  });
}

function renderSwarmBoard() {
  const board = document.getElementById('swarm-board');
  if (!board) return;
  activeLiveSwarmRunId = null;
  board.innerHTML = '';
  const msgs = (currentChat && currentChat.messages) || [];
  let count = 0;

  msgs.forEach(m => {
    if (!Array.isArray(m.swarm)) return;
    m.swarm.forEach(step => {
      count++;
      const spd = step.stats && step.stats.tok_per_sec ? `${step.stats.tok_per_sec} tok/s` : 'Done';
      appendSwarmTurn(step.routeKey || step.label || 'route', step.label || 'Route', step.model || 'Model', step.brain || 'ORDIX', step.input || '', step.output || '', spd);
    });
  });

  if (!count) {
    board.innerHTML = `<div class="swarm-empty">🕸 Swarm Mode ready — send a prompt to inspect each route's IN &amp; OUT live.</div>`;
  }
}

function updateChatTokenHud(tokens, speed) {
  document.getElementById('hud-tokens').textContent = String(tokens || 0);
  if (typeof speed === 'number') document.getElementById('hud-speed').textContent = `${speed} tok/s`;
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

function toggleHelp(forceState) {
  const box = document.getElementById('help-drawer');
  const show = typeof forceState === 'boolean' ? forceState : (box.style.display !== 'block');
  box.style.display = show ? 'block' : 'none';
}

function resetSwarmOutputDrawer() {
  swarmDrawerFile = { name: 'ordix_output.txt', content: '' };
  const tab = document.getElementById('swarm-out-tab');
  const drawer = document.getElementById('swarm-out-drawer');
  if (tab) tab.style.display = 'none';
  if (drawer) drawer.style.display = 'none';
}

function toggleSwarmOutputDrawer(force) {
  const el = document.getElementById('swarm-out-drawer');
  const tab = document.getElementById('swarm-out-tab');
  const open = typeof force === 'boolean' ? force : (el.style.display !== 'flex');
  el.style.display = open ? 'flex' : 'none';
  if (tab) tab.style.display = (!open && swarmDrawerFile.content) ? 'block' : 'none';
}

function populateSwarmOutputDrawer(title, text) {
  const tab = document.getElementById('swarm-out-tab');
  const drawer = document.getElementById('swarm-out-drawer');
  const blocks = [...(text || '').matchAll(/```([A-Za-z0-9_+\-#.]*)\r?\n([\s\S]*?)```/g)].map(m => ({
    lang: (m[1] || '').trim().toLowerCase(),
    code: m[2].trimEnd()
  }));

  const looksHtml = b => b.lang === 'html' || /<!doctype html/i.test(b.code);
  const looksSvg = b => b.lang === 'svg' || /<svg[\s\S]*?<\/svg>/i.test(b.code);

  const picked = blocks.find(b => looksHtml(b) || looksSvg(b))
    || blocks.find(b => b.lang && !['text', 'txt', 'plaintext'].includes(b.lang))
    || blocks[0];

  const hasRawMarkup = !picked && (/<!doctype html/i.test(text || '') || /<svg[\s\S]*?<\/svg>/i.test(text || ''));
  if (!picked && !hasRawMarkup) {
    resetSwarmOutputDrawer();
    return;
  }

  const rawLang = picked
    ? (picked.lang || (looksHtml(picked) ? 'html' : (looksSvg(picked) ? 'svg' : 'txt')))
    : (/<!doctype html/i.test(text || '') ? 'html' : 'svg');
  const code = picked ? picked.code : text;
  const ext = LANG_EXT_MAP[rawLang] || (rawLang ? rawLang.replace(/[^a-z0-9]/g, '') : 'txt') || 'txt';
  swarmDrawerFile = { name: `ordix_swarm.${ext}`, content: code };

  if (tab) tab.style.display = (drawer && drawer.style.display === 'flex') ? 'none' : 'block';
  document.getElementById('sod-title').textContent = `${title} • ${swarmDrawerFile.name}`;
  document.getElementById('sod-code').textContent = code;
  const prev = document.getElementById('sod-preview');
  if (ext === 'html' || /<!doctype html/i.test(code)) {
    prev.innerHTML = `<iframe class="html-preview" style="height:100%;margin:0;" sandbox="allow-scripts" src="data:text/html;charset=utf-8;base64,${toBase64Utf8(code)}"></iframe>`;
  } else if (ext === 'svg') {
    prev.innerHTML = `<div style="background:#fff;padding:10px;border-radius:6px;text-align:center;"><img src="data:image/svg+xml;charset=utf-8;base64,${toBase64Utf8(code)}" alt="SVG Preview" style="max-width:100%;max-height:100%;"></div>`;
  } else {
    prev.innerHTML = `<div style="white-space:pre-wrap;font-size:12.5px;">${escapeHtml(text)}</div>`;
  }
}

async function openSwarmBrainMd(brainName) {
  const r = await fetch('/api/brains');
  if (!r.ok) return;
  const d = await r.json();
  const b = (d.brains || []).find(x => x.name === brainName);
  swarmDrawerFile = { name: `${brainName}.md`, content: (b && b.content) || '' };
  document.getElementById('sod-title').textContent = `🧠 ${brainName}.md`;
  document.getElementById('sod-preview').innerHTML = `<div style="font-size:12px;color:var(--muted);">Markdown Brain File • ${escapeHtml((b && b.path) || '')}</div>`;
  document.getElementById('sod-code').textContent = swarmDrawerFile.content || '(Empty .md file)';
  toggleSwarmOutputDrawer(true);
}

async function downloadSwarmDrawerCode(target) {
  const r = await fetch('/api/download', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ filename: swarmDrawerFile.name, content: swarmDrawerFile.content, target })
  });
  const d = await r.json();
  showToast(d.ok ? `✓ Saved to ${d.path}` : (d.error || 'Save failed'), !d.ok);
}

async function triggerAnsNow() {
  await fetch('/api/runs/stop', { method: 'POST' });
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
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'save', chat: chatObj })
    });
    if (!r.ok) return;
    const d = await r.json();
    if (d.chats) { sessions = d.chats; renderHistory(); }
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
  try {
    const r = await fetch('/api/chats', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'delete', id })
    });
    if (!r.ok) return;
    const d = await r.json();
    sessions = d.chats || [];
    if (currentChat && currentChat.id === id) {
      if (sessions.length) await loadSession(sessions[0].id);
      else {
        currentChat = null;
        document.getElementById('chat-feed').innerHTML = WELCOME_HTML;
        updateChatTokenHud(0, 0);
        resetSwarmOutputDrawer();
      }
    }
    renderHistory();
  } catch (e) {}
}

async function clearAllSessions() {
  try {
    const r = await fetch('/api/chats', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'clear' })
    });
    if (!r.ok) return;
    sessions = []; currentChat = null;
    document.getElementById('chat-feed').innerHTML = WELCOME_HTML;
    updateChatTokenHud(0, 0);
    resetSwarmOutputDrawer();
    renderHistory();
    renderSwarmBoard();
  } catch (e) {}
}

async function newSession() {
  currentChat = { id: 'chat_' + Date.now(), title: 'New Pipeline Chat', tokens: 0, messages: [] };
  localStorage.setItem('ordix_active_chat_id', currentChat.id);
  document.getElementById('chat-feed').innerHTML = '';
  updateChatTokenHud(0, 0);
  resetSwarmOutputDrawer();
  await persistChatObj(currentChat);
  renderSwarmBoard();
}

async function loadSession(id) {
  try {
    const r = await fetch('/api/chats/' + encodeURIComponent(id));
    if (!r.ok) return;
    const d = await r.json();
    currentChat = d.chat || { id, title: id, tokens: 0, messages: [] };
    localStorage.setItem('ordix_active_chat_id', currentChat.id);

    const feed = document.getElementById('chat-feed');
    feed.innerHTML = '';
    let lastBotText = '';
    (currentChat.messages || []).forEach(m => {
      if (m.html) {
        feed.insertAdjacentHTML('beforeend', m.html);
      } else if (m.role === 'user') {
        feed.insertAdjacentHTML('beforeend', `<div class="msg user"><div class="final-out">${escapeHtml(m.text || '')}</div></div>`);
      } else {
        lastBotText = m.text || '';
        const stepsHtml = Array.isArray(m.steps_log) && m.steps_log.length
          ? `<div class="thinking-box"><div class="thinking-hdr"><span>⚡ Pipeline Log</span></div>${m.steps_log.map(renderStepLine).join('')}</div>`
          : '';
        feed.insertAdjacentHTML('beforeend',
          `<div class="msg bot">${stepsHtml}<div class="final-out">${escapeHtml(lastBotText)}${detectArtifacts(lastBotText, '')}</div></div>`
        );
      }
    });

    updateChatTokenHud(currentChat.tokens || 0, 0);
    attachMessageActions();
    feed.scrollTop = feed.scrollHeight;
    renderHistory();
    if (!isGenerating) renderSwarmBoard();
    populateSwarmOutputDrawer('Latest Output', lastBotText);
  } catch (e) {}
}

function attachMessageActions() {
  const feed = document.getElementById('chat-feed');
  if (!currentChat || !currentChat.messages) return;
  feed.querySelectorAll(':scope > .msg').forEach((el, idx) => {
    el.querySelector('.msg-actions')?.remove();
    if (!currentChat.messages[idx]) return;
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
  if (target && target.role === 'user') document.getElementById('chat-input').value = target.text || '';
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
    attachedFile = { name: file.name, type: file.type, isImage: file.type.startsWith('image/'), content: reader.result };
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
  const text = pre ? (pre.textContent || '') : '';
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

async function downloadArtifactBtn(btn) {
  const card = btn.closest('.artifact-card');
  const pre = card ? card.querySelector('pre.code-preview') : null;
  const content = pre ? (pre.textContent || '') : '';
  const fileName = btn.dataset.filename || 'ordix_code.txt';
  const target = btn.dataset.target || 'downloads';
  const oldText = btn.textContent;
  btn.textContent = 'Saving...';
  try {
    const r = await fetch('/api/download', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename: fileName, content, target })
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const d = await r.json();
    if (d.ok) { btn.textContent = '✓ Saved'; btn.classList.add('saved'); showToast(`✓ Saved to ${d.path}`); }
    else { btn.textContent = 'Error'; showToast(d.error || 'Failed to save file', true); }
  } catch (e) {
    btn.textContent = 'Error';
    showToast(`Save failed: ${e}`, true);
  }
  setTimeout(() => { btn.textContent = oldText; btn.classList.remove('saved'); }, 2000);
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
  let match, blockIdx = 0;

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
      previewFrame = `<iframe class="html-preview" sandbox="allow-scripts" src="data:text/html;charset=utf-8;base64,${toBase64Utf8(code)}"></iframe>`;
    } else if (ext === 'svg') {
      previewFrame = `<div style="background:#fff;padding:10px;border-radius:6px;margin-top:8px;text-align:center;"><img src="data:image/svg+xml;charset=utf-8;base64,${toBase64Utf8(code)}" alt="SVG Preview" style="max-width:100%;max-height:220px;"></div>`;
    }
    extraHtml += buildArtifactCard(fileName, langLabel, ext, code, previewFrame);
  }

  if (blockIdx === 0) {
    const unclosed = text.match(/```([A-Za-z0-9_+\-#.]*)\r?\n([\s\S]+)$/);
    if (unclosed && unclosed[2].trim()) {
      blockIdx++;
      const rawLang = (unclosed[1] || '').trim().toLowerCase();
      const code = unclosed[2].replace(/```\s*$/, '').trimEnd();
      const ext = LANG_EXT_MAP[rawLang] || (rawLang ? rawLang.replace(/[^a-z0-9]/g, '') : 'txt') || 'txt';
      const previewFrame = ext === 'html'
        ? `<iframe class="html-preview" sandbox="allow-scripts" src="data:text/html;charset=utf-8;base64,${toBase64Utf8(code)}"></iframe>` : '';
      extraHtml += buildArtifactCard(`ordix_code.${ext}`, `${rawLang ? rawLang.toUpperCase() : 'CODE'} • PARTIAL`, ext, code, previewFrame);
    }
  }

  if (blockIdx === 0 && (text.includes('<!DOCTYPE html>') || /html\s*file/i.test(userPrompt))) {
    const stripped = text.replace(/^```[A-Za-z0-9_+\-#.]*\r?\n?/, '').replace(/```\s*$/, '').trim();
    const code = stripped.includes('<!DOCTYPE html>')
      ? stripped : `<!DOCTYPE html><html><body style="font-family:sans-serif;padding:20px;">${escapeHtml(stripped)}</body></html>`;
    extraHtml += buildArtifactCard('ordix_output.html', 'HTML', 'html', code,
      `<iframe class="html-preview" sandbox="allow-scripts" src="data:text/html;charset=utf-8;base64,${toBase64Utf8(code)}"></iframe>`);
  }

  const svgMatch = text.match(/<svg[\s\S]*?<\/svg>/i);
  if (svgMatch && !extraHtml.includes('ordix_code.svg')) {
    extraHtml += buildArtifactCard('ordix_image.svg', 'SVG', 'svg', svgMatch[0],
      `<div style="background:#fff;padding:10px;border-radius:6px;margin-top:8px;text-align:center;"><img src="data:image/svg+xml;charset=utf-8;base64,${toBase64Utf8(svgMatch[0])}" alt="SVG Preview" style="max-width:100%;max-height:220px;"></div>`);
  }
  return extraHtml;
}

async function handleSlashCommand(cmdText) {
  const lower = cmdText.toLowerCase();
  const feed = document.getElementById('chat-feed');
  if (lower === '/help') { toggleHelp(true); return true; }
  if (lower === '/clear') {
    feed.innerHTML = '';
    if (currentChat) {
      currentChat.messages = []; currentChat.tokens = 0;
      updateChatTokenHud(0, 0);
      resetSwarmOutputDrawer();
      await persistChatObj(currentChat);
      renderSwarmBoard();
    }
    return true;
  }
  if (lower === '/info') { window.location.href = '/settings?tab=info'; return true; }
  if (lower === '/unload') {
    await fetch('/api/model/force_unload', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ all: true })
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
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cfg)
    });
    feed.insertAdjacentHTML('beforeend', `<div class="msg bot"><div class="final-out">⚡ Fast Mode set to <b>${turnOn ? 'ON (Skip Thinking)' : 'OFF (Full Reasoning)'}</b>.</div></div>`);
    pollStatus();
    return true;
  }
  return false;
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
  if (isLearnMode && !cleanPrompt && !attachedFile) { showToast('Add a topic after [LRN]', true); return; }

  toggleHelp(false);
  if (!currentChat) {
    currentChat = { id: 'chat_' + Date.now(), title: 'New Pipeline Chat', tokens: 0, messages: [] };
    localStorage.setItem('ordix_active_chat_id', currentChat.id);
    await persistChatObj(currentChat);
  }

  let fullPrompt = cleanPrompt || rawPrompt;
  if (attachedFile && !attachedFile.isImage) {
    fullPrompt += `\n\n[Attached File: ${attachedFile.name}]\n${attachedFile.content.slice(0, 6000)}`;
  }
  const imageData = (attachedFile && attachedFile.isImage) ? attachedFile.content : null;

  inp.value = '';
  clearAttachment();
  setGeneratingState(true);

  await fetch('/api/runs/start', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      prompt: fullPrompt, chat_id: currentChat.id, image: imageData,
      learn_mode: isLearnMode, hot_load: hotLoadEnabled
    })
  });
}

async function pollStatus() {
  try {
    const [r, sRes] = await Promise.all([fetch('/api/scan'), fetch('/api/settings')]);
    if (!r.ok || !sRes.ok) return;
    const d = await r.json();
    const sData = await sRes.json();
    document.getElementById('gpu-stat').textContent = d.gpu;
    const models = (d.state.nodes || []).filter(n => n.kind !== 'logic');
    const liveCount = models.filter(n => n.live !== false).length;
    document.getElementById('pipe-info').textContent = `${liveCount} Live / ${models.length} Model(s) • ${d.state.edges.length} Wire(s)`;
    const fastOn = !sData.settings || sData.settings.fast_mode !== false;
    document.getElementById('hud-mode').textContent = `Mode: ${fastOn ? 'Fast (No-Think)' : 'Deep Reasoning'} • Ready`;
    hotLoadEnabled = !sData.settings || sData.settings.hot_load !== false;
    renderHotLoadBtn();
  } catch (e) {}
}

(async () => {
  ORDIX.applySavedAppearance();
  await fetchChatList();
  const savedId = localStorage.getItem('ordix_active_chat_id');
  const startId = (savedId && sessions.some(s => s.id === savedId)) ? savedId : (sessions[0] && sessions[0].id);
  if (startId) await loadSession(startId);

  ORDIX.connectRunStream(async run => {
    lastLiveRun = run;
    const isBusy = run.status === 'running';
    setGeneratingState(isBusy);
    renderApprovalBanner(run.pending_approval);
    updateChatTokenHud((currentChat && currentChat.tokens) || run.turn_tokens || 0, run.speed || 0);

    const feed = document.getElementById('chat-feed');
    let liveBox = document.getElementById('live-run-box');

    if (isBusy) {
      if (!liveBox) {
        feed.insertAdjacentHTML('beforeend', `
          <div id="live-run-box" style="display:contents;">
            <div class="msg user" id="live-run-u"></div>
            <div class="msg bot">
              <div class="thinking-box">
                <div class="thinking-hdr">
                  <span>⚡ Live Pipeline Stream</span>
                  <span class="stream-speed-badge" id="live-run-stat">Running...</span>
                </div>
                <div id="live-run-steps"></div>
              </div>
              <div class="final-out" id="live-run-out"></div>
            </div>
          </div>`);
      }
      document.getElementById('live-run-u').textContent = run.prompt || '';
      const statEl = document.getElementById('live-run-stat');
      statEl.textContent = run.status_text || 'Running...';
      statEl.style.color = run.pending_approval ? 'var(--mcp-accent)' : 'var(--green)';
      document.getElementById('live-run-steps').innerHTML = (run.steps_log || []).map(renderStepLine).join('');
      document.getElementById('live-run-out').textContent = run.current_output || '';
      feed.scrollTop = feed.scrollHeight;
      if (swarmMode) syncLiveSwarmBoard(run);
    } else {
      const finishedNow = run.run_id && run.run_id !== lastFinishedRunId && run.status !== 'idle';
      if (lastChatRunStatus === 'running' || finishedNow) {
        lastFinishedRunId = run.run_id;
        if (liveBox) liveBox.remove();
        await fetchChatList();
        if (run.chat_id) await loadSession(run.chat_id);
        populateSwarmOutputDrawer('Pipeline Output', run.current_output || '');
      }
    }
    lastChatRunStatus = run.status;
  });

  pollStatus();
  setInterval(pollStatus, 4000);
})();
