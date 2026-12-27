SETTINGS_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ORDIX // Settings</title>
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
  aside {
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

  .sub-nav {
    width: 165px; background: #15171c; border-right: 1px solid var(--border);
    padding: 16px 10px; display: flex; flex-direction: column; gap: 8px;
  }
  .sub-title { font-size: 11px; font-weight: 800; color: var(--muted); letter-spacing: 1px; padding: 0 8px 6px; text-transform: uppercase; }
  .tab-btn {
    background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 9px 12px; border-radius: 7px; text-align: left; font-size: 13px; font-weight: 700; cursor: pointer;
  }
  .tab-btn:hover { background: var(--card); color: var(--text); }
  .tab-btn.active { background: var(--card); border-color: var(--pink); color: var(--text); }

  main { flex: 1; padding: 20px 26px; overflow-y: auto; display: flex; flex-direction: column; gap: 18px; }
  .section-card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 16px 18px;
  }
  .section-hdr { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; gap: 10px; flex-wrap: wrap; }
  .section-hdr h3 { margin: 0; font-size: 14px; color: var(--orange); letter-spacing: 0.5px; }
  .hint { font-size: 12px; color: var(--muted); margin: 0 0 12px; }

  .provider-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }
  .provider-box { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 12px; }
  .provider-name { font-size: 13px; font-weight: 800; color: var(--pink); margin-bottom: 8px; }
  .port-row { display: flex; align-items: center; gap: 6px; margin-bottom: 6px; font-family: Consolas, monospace; font-size: 12px; }
  .port-idx { color: var(--muted); width: 22px; }
  input[type="text"], input[type="number"] {
    background: #14161b; border: 1px solid var(--border); color: var(--text);
    padding: 6px 9px; border-radius: 6px; font-family: Consolas, monospace; font-size: 12px; outline: none;
  }
  input:focus { border-color: var(--orange); }
  .btn-sm {
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    padding: 5px 10px; border-radius: 6px; font-size: 11px; font-weight: 700; cursor: pointer;
  }
  .btn-sm:hover { border-color: var(--orange); color: var(--orange); }
  .btn-accent {
    background: linear-gradient(90deg, var(--orange), var(--pink)); color: #fff; border: none;
    padding: 6px 12px; border-radius: 6px; font-size: 11px; font-weight: 700; cursor: pointer;
  }
  .btn-danger {
    background: rgba(255,42,133,0.14); color: var(--pink); border: 1px solid var(--pink);
    padding: 6px 12px; border-radius: 6px; font-size: 11px; font-weight: 800; cursor: pointer;
  }
  .btn-danger:hover { background: var(--pink); color: #fff; }

  .info-toolbar {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
    background: #14161b; border: 1px solid var(--border); border-radius: 8px; padding: 9px 12px; margin-bottom: 14px;
  }
  .info-card {
    background: var(--card); border: 1.5px solid var(--border); border-radius: 9px;
    padding: 12px 14px; margin-bottom: 12px;
  }
  .info-card.live { border-color: var(--orange); }
  .info-grid {
    display: grid; grid-template-columns: 1fr 1fr; border: 1px solid var(--border); border-radius: 7px; overflow: hidden;
  }
  .info-cell {
    padding: 9px 12px; border-bottom: 1px solid var(--border); border-right: 1px solid var(--border);
    font-family: Consolas, monospace; font-size: 12px; display: flex; align-items: center; justify-content: space-between; gap: 8px;
  }
  .info-cell:nth-child(2n) { border-right: none; }
  .info-cell:nth-last-child(-n+2) { border-bottom: none; }
  .info-footer { display: flex; justify-content: space-between; align-items: center; margin-top: 10px; flex-wrap: wrap; gap: 8px; }
  .pill-toggle {
    display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-family: Consolas, monospace;
    background: var(--card); border: 1px solid var(--border); padding: 5px 10px; border-radius: 6px; cursor: pointer;
  }
</style>
</head>
<body>

<header>
  <div class="stat-pill"><span class="dot"></span><span id="gpu-stat">Scanning GPU...</span></div>
  <div class="brand-pill">ORDIX</div>
  <div class="stat-pill" id="model-count">0 Live / 0 Total</div>
</header>

<div class="shell">
  <aside>
    <div class="nav-group">
      <a class="nav-btn" href="/">⌂ Home</a>
      <a class="nav-btn" href="/config">⚙ Config</a>
      <a class="nav-btn" href="/chat">💬 Chat</a>
      <a class="nav-btn" href="/brains">🧠 Brains</a>
    </div>
    <div class="nav-group">
      <a class="nav-btn active" href="/settings">☰ Settings</a>
    </div>
  </aside>

  <div class="sub-nav">
    <div class="sub-title">Settings</div>
    <button class="tab-btn active" id="tab-ports" onclick="switchTab('ports')">🔌 Ports</button>
    <button class="tab-btn" id="tab-info" onclick="switchTab('info')">📊 Info</button>
    <button class="tab-btn" id="tab-layouts" onclick="switchTab('layouts')">🗂 Layouts</button>
  </div>

  <main>
    <!-- PORTS TAB -->
    <div id="view-ports">
      <div class="section-card">
        <div class="section-hdr">
          <h3>Engine Ports (Local Backends)</h3>
          <button class="btn-accent" id="save-ports-btn" onclick="savePorts()">Save Ports</button>
        </div>
        <p class="hint">Edit or add ports per backend so ORDIX discovers local servers automatically.</p>
        <div class="provider-grid" id="provider-grid"></div>
      </div>

      <div class="section-card" style="margin-top:16px;">
        <div class="section-hdr">
          <h3>Tailscale & Remote Endpoints</h3>
        </div>
        <p class="hint">Add remote IP or Tailscale host:port endpoints (e.g., <code>100.x.y.z:8080</code>) so models running on another computer appear on your canvas.</p>
        <div style="display:flex; gap:8px; margin-bottom:12px;">
          <input type="text" id="remote-input" placeholder="100.84.12.9:8080 or 192.168.1.50:11434" style="flex:1;" onkeydown="if(event.key==='Enter') addRemote()">
          <button class="btn-accent" onclick="addRemote()">Enter</button>
        </div>
        <div id="remote-list"></div>
      </div>
    </div>

    <!-- INFO TAB -->
    <div id="view-info" style="display:none;">
      <div class="section-card">
        <div class="section-hdr">
          <h3>Model Telemetry, Context Limits & Force Unload</h3>
          <button class="btn-danger" onclick="forceUnloadAll()">■ Force Unload All VRAM</button>
        </div>
        <p class="hint">Live token generation speed, total generated tokens, locked context windows, global Fast Mode, and per-model Force Unload.</p>
        <div class="info-toolbar">
          <label class="pill-toggle">
            <input type="checkbox" id="global-fast-mode" checked onchange="toggleFastMode(this.checked)">
            ⚡ Global Fast Mode (Skip Thinking)
          </label>
          <span style="font-size:11px;color:var(--muted);">Loop Mode: wire node → self on Home</span>
        </div>
        <div id="info-models-list"></div>
      </div>
    </div>
    <!-- LAYOUTS TAB -->
    <div id="view-layouts" style="display:none;">
      <div class="section-card">
        <div class="section-hdr">
          <h3>Pipeline Layout Presets</h3>
        </div>
        <p class="hint">Save your current Home canvas (node positions, wires, and Markdown brain bindings) and one-click switch between presets.</p>
        <div style="display:flex; gap:8px; margin-bottom:14px;">
          <input type="text" id="layout-name-inp" placeholder="Preset name (e.g. 3-Pass ThreeJS, Python Coder Loop)..." style="flex:1;" onkeydown="if(event.key==='Enter') saveCurrentLayout()">
          <button class="btn-accent" onclick="saveCurrentLayout()">💾 Save Current Layout</button>
        </div>
        <div id="layout-status" style="font-size:12px;font-family:Consolas,monospace;color:var(--green);margin-bottom:10px;display:none;"></div>
        <div id="layouts-list"></div>
      </div>
    </div>
  </main>
</div>

<script>
const DEFAULT_CTX = 8192;
let settings = {
  provider_ports: {
    "llama.cpp": [8082, 8080],
    "Ollama": [11434],
    "LM Studio": [1234],
    "Custom OpenAI": [8000, 5000]
  },
  remote_endpoints: [],
  context_limits: {},
  fast_mode: true
};
let scanState = { nodes: [] };
let telemetry = {};
let isSaving = false;

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function safeId(s) {
  return String(s).replace(/[^A-Za-z0-9_-]/g, '_');
}

let layouts = [];

function switchTab(tab) {
  document.getElementById('tab-ports').classList.toggle('active', tab === 'ports');
  document.getElementById('tab-info').classList.toggle('active', tab === 'info');
  document.getElementById('tab-layouts').classList.toggle('active', tab === 'layouts');
  document.getElementById('view-ports').style.display = tab === 'ports' ? 'block' : 'none';
  document.getElementById('view-info').style.display = tab === 'info' ? 'block' : 'none';
  document.getElementById('view-layouts').style.display = tab === 'layouts' ? 'block' : 'none';
  if (tab === 'info') renderInfoModels();
  if (tab === 'layouts') fetchLayouts();
}

function showLayoutStatus(msg, isWarn = false) {
  const el = document.getElementById('layout-status');
  if (!el) return;
  el.textContent = msg;
  el.style.color = isWarn ? 'var(--orange)' : 'var(--green)';
  el.style.display = 'block';
}

async function fetchLayouts() {
  try {
    const r = await fetch('/api/layouts');
    if (!r.ok) return;
    const d = await r.json();
    layouts = d.layouts || [];
    renderLayouts();
  } catch (e) {}
}

function renderLayouts() {
  const wrap = document.getElementById('layouts-list');
  if (!wrap) return;
  if (!layouts.length) {
    wrap.innerHTML = '<div style="font-size:12px;color:var(--muted);">No saved pipeline layouts yet. Wire your nodes on Home, then save a preset above.</div>';
    return;
  }
  wrap.innerHTML = layouts.map(l => `
    <div class="info-card" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
      <div>
        <div style="font-weight:800;color:var(--text);font-size:13px;">🗂 ${escapeHtml(l.name)}</div>
        <div style="font-family:Consolas,monospace;font-size:11.5px;color:var(--muted);margin-top:3px;">
          ${l.nodes} node(s) • ${l.edges} wire(s)${l.brains && l.brains.length ? ' • 🧠 ' + escapeHtml(l.brains.join(', ')) : ''}
        </div>
      </div>
      <div style="display:flex;gap:8px;">
        <button class="btn-accent" data-name="${escapeHtml(l.name)}" onclick="loadLayoutPreset(this.dataset.name)">⚡ Load Preset</button>
        <button class="btn-danger" data-name="${escapeHtml(l.name)}" onclick="deleteLayoutPreset(this.dataset.name)">Delete</button>
      </div>
    </div>
  `).join('');
}

async function saveCurrentLayout() {
  const inp = document.getElementById('layout-name-inp');
  const name = inp ? inp.value.trim() : '';
  if (!name) return;
  const r = await fetch('/api/layouts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'save', name })
  });
  if (r.ok) {
    const d = await r.json();
    layouts = d.layouts || [];
    inp.value = '';
    renderLayouts();
    showLayoutStatus(`✓ Saved layout "${d.saved.name}" to layouts/${d.saved.name}.json`);
  }
}

async function loadLayoutPreset(name) {
  const r = await fetch('/api/layouts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'load', name })
  });
  if (r.ok) {
    const d = await r.json();
    if (d.missing && d.missing.length) {
      showLayoutStatus(`✓ Loaded "${name}" (missing models skipped: ${d.missing.join(', ')})`, true);
    } else {
      showLayoutStatus(`✓ Switched active pipeline to "${name}" — ready on Home & Chat`);
    }
    refreshAll();
  }
}

async function deleteLayoutPreset(name) {
  const r = await fetch('/api/layouts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'delete', name })
  });
  if (r.ok) {
    const d = await r.json();
    layouts = d.layouts || [];
    renderLayouts();
    showLayoutStatus(`Deleted layout "${name}"`, true);
  }
}


function renderProviders() {
  const grid = document.getElementById('provider-grid');
  grid.innerHTML = '';
  Object.entries(settings.provider_ports || {}).forEach(([prov, ports]) => {
    const sid = safeId(prov);
    const escProv = escapeHtml(prov);
    const box = document.createElement('div');
    box.className = 'provider-box';
    let rowsHtml = `<div class="provider-name">${escProv}</div>`;
    ports.forEach((p, idx) => {
      rowsHtml += `
        <div class="port-row">
          <span class="port-idx">${idx + 1})</span>
          <input type="number" class="port-edit-inp" id="port-${sid}-${idx}" data-prov="${escProv}" data-idx="${idx}" value="${Number(p) || ''}" style="width:95px;">
          <button class="btn-sm" data-prov="${escProv}" data-idx="${idx}" onclick="updatePort(this.dataset.prov, +this.dataset.idx)">Edit</button>
          <button class="btn-sm" data-prov="${escProv}" data-idx="${idx}" onclick="removePort(this.dataset.prov, +this.dataset.idx)">×</button>
        </div>`;
    });
    rowsHtml += `
      <div class="port-row">
        <span class="port-idx">${ports.length + 1})</span>
        <input type="number" id="new-port-${sid}" data-prov="${escProv}" placeholder="Port" style="width:95px;" onkeydown="if(event.key==='Enter') addPort(this.dataset.prov)">
        <button class="btn-accent" data-prov="${escProv}" onclick="addPort(this.dataset.prov)">Enter</button>
      </div>`;
    box.innerHTML = rowsHtml;
    grid.appendChild(box);
  });

  const remList = document.getElementById('remote-list');
  const remotes = settings.remote_endpoints || [];
  remList.innerHTML = remotes.length
    ? remotes.map((ep, idx) => `
        <div class="port-row">
          <span class="port-idx">${idx + 1})</span>
          <input type="text" value="${escapeHtml(ep)}" readonly style="flex:1;">
          <button class="btn-sm" onclick="removeRemote(${idx})">Remove</button>
        </div>`).join('')
    : '<div style="font-size:12px;color:var(--muted);">No remote Tailscale/LAN endpoints added yet.</div>';
}

function collectPortEdits() {
  document.querySelectorAll('.port-edit-inp').forEach(inp => {
    const prov = inp.dataset.prov;
    const idx = parseInt(inp.dataset.idx, 10);
    const val = parseInt(inp.value, 10);
    if (prov && settings.provider_ports && settings.provider_ports[prov] && val >= 1 && val <= 65535) {
      settings.provider_ports[prov][idx] = val;
    }
  });
}

async function savePorts() {
  collectPortEdits();
  const btn = document.getElementById('save-ports-btn');
  if (btn) btn.textContent = 'Saving...';
  await saveSettings(true);
  if (btn) {
    btn.textContent = 'Saved ✓';
    setTimeout(() => { btn.textContent = 'Save Ports'; }, 1200);
  }
}

async function addPort(prov) {
  collectPortEdits();
  const inp = document.getElementById(`new-port-${safeId(prov)}`);
  const val = inp ? parseInt(inp.value, 10) : NaN;
  if (!val || val < 1 || val > 65535) return;
  settings.provider_ports[prov] = settings.provider_ports[prov] || [];
  if (!settings.provider_ports[prov].includes(val)) settings.provider_ports[prov].push(val);
  await saveSettings(true);
}

async function updatePort(prov, idx) {
  const inp = document.getElementById(`port-${safeId(prov)}-${idx}`);
  const val = inp ? parseInt(inp.value, 10) : NaN;
  if (!val || val < 1 || val > 65535) return;
  settings.provider_ports[prov][idx] = val;
  await saveSettings(true);
}

async function removePort(prov, idx) {
  collectPortEdits();
  settings.provider_ports[prov].splice(idx, 1);
  await saveSettings(true);
}

async function addRemote() {
  const inp = document.getElementById('remote-input');
  const val = inp.value.trim().replace(/^https?:\/\//i, '');
  if (!val) return;
  settings.remote_endpoints = settings.remote_endpoints || [];
  if (!settings.remote_endpoints.includes(val)) settings.remote_endpoints.push(val);
  inp.value = '';
  await saveSettings(true);
}

async function removeRemote(idx) {
  settings.remote_endpoints.splice(idx, 1);
  await saveSettings(true);
}

async function saveSettings(rerenderPorts = false) {
  isSaving = true;
  try {
    const res = await fetch('/api/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(settings)
    });
    if (res.ok) {
      const data = await res.json();
      if (data && data.settings) settings = data.settings;
    }
  } finally {
    isSaving = false;
  }
  if (rerenderPorts) renderProviders();
}

function renderInfoModels() {
  const fastCb = document.getElementById('global-fast-mode');
  if (fastCb) fastCb.checked = settings.fast_mode !== false;

  const wrap = document.getElementById('info-models-list');
  const modelEntries = (scanState.nodes || [])
    .map((n, idx) => ({ n, idx }))
    .filter(({ n }) => n.kind !== 'logic');
  if (!modelEntries.length) {
    wrap.innerHTML = '<div style="font-size:12px;color:var(--muted);">No models detected yet. Add a .gguf to models/ or configure a port.</div>';
    return;
  }
  wrap.innerHTML = modelEntries.map(({ n, idx }) => {
    const t = telemetry[n.title] || telemetry[n.id] || { tok_per_sec: 0, total_tokens: 0 };
    const ctxVal = Number(n.context_limit) || (settings.context_limits && (settings.context_limits[n.id] || settings.context_limits[n.title])) || DEFAULT_CTX;
    const displayTitle = n.nickname ? `${n.nickname} (${n.title})` : (n.is_clone ? `${n.clone_label || 'Clone'} (${n.title})` : n.title);
    const isLive = n.live !== false;
    const escTitle = escapeHtml(n.title);
    const escEngine = escapeHtml(n.engine || '');
    const escSub = escapeHtml(n.sub || (isLive ? 'LIVE • In VRAM' : 'STANDBY • Disk'));
    return `
      <div class="info-card ${isLive ? 'live' : ''}">
        <div class="info-grid">
          <div class="info-cell"><strong style="color:var(--text);">${escapeHtml(displayTitle)}</strong><span style="color:var(--pink);font-size:11px;">${escEngine}</span></div>
          <div class="info-cell"><span>token speed =</span><strong style="color:var(--green);">${t.tok_per_sec || 0} tok/s</strong></div>
          <div class="info-cell">
            <span>context limit =</span>
            <div style="display:flex;gap:5px;">
              <input type="number" id="ctx-inp-${idx}" data-title="${escTitle}" data-idx="${idx}" value="${ctxVal}" style="width:88px;" onkeydown="if(event.key==='Enter') saveCtx(this.dataset.title, +this.dataset.idx)">
              <button class="btn-sm" id="ctx-btn-${idx}" data-title="${escTitle}" data-idx="${idx}" onclick="saveCtx(this.dataset.title, +this.dataset.idx)">Set</button>
            </div>
          </div>
          <div class="info-cell"><span>total tokens =</span><strong style="color:var(--orange);">${t.total_tokens || 0}</strong></div>
        </div>
        <div class="info-footer">
          <span style="font-family:Consolas,monospace;font-size:12px;color:${isLive ? 'var(--green)' : 'var(--muted)'};">status = <b>${escSub}</b></span>
          <button class="btn-danger" onclick="forceUnloadNode(${idx})">■ Force Unload</button>
        </div>
      </div>`;
  }).join('');
}

async function saveCtx(title, idx) {
  const inp = document.getElementById('ctx-inp-' + idx);
  const btn = document.getElementById('ctx-btn-' + idx);
  if (!inp) return;
  const val = Math.max(512, parseInt(inp.value, 10) || DEFAULT_CTX);
  inp.value = val;
  inp.blur();

  const node = (scanState.nodes || [])[idx];
  settings.context_limits = settings.context_limits || {};
  settings.context_limits[node ? node.id : title] = val;
  settings.context_limits[title] = val;
  if (btn) btn.textContent = 'Saving...';

  if (node) {
    node.context_limit = val;
    await fetch('/api/state', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(scanState)
    });
  }
  await saveSettings(false);
  if (btn) {
    btn.textContent = 'Locked ✓';
    btn.style.borderColor = 'var(--green)';
    btn.style.color = 'var(--green)';
  }
  setTimeout(() => refreshAll(), 600);
}


async function toggleFastMode(checked) {
  settings.fast_mode = checked;
  await saveSettings(false);
}

async function forceUnloadNode(idx) {
  const node = (scanState.nodes || [])[idx];
  if (!node) return;
  await fetch('/api/model/force_unload', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ node })
  });
  await refreshAll();
}

async function forceUnloadAll() {
  await fetch('/api/model/force_unload', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ all: true })
  });
  await refreshAll();
}

async function refreshAll() {
  if (isSaving) return;
  try {
    const [sRes, scanRes] = await Promise.all([fetch('/api/settings'), fetch('/api/scan')]);
    if (isSaving || !sRes.ok || !scanRes.ok) return;
    const sData = await sRes.json();
    const scanData = await scanRes.json();
    settings = sData.settings || settings;
    telemetry = sData.telemetry || {};
    scanState = scanData.state || { nodes: [] };
    document.getElementById('gpu-stat').textContent = scanData.gpu;
    const modelNodes = (scanState.nodes || []).filter(n => n.kind !== 'logic');
    const liveCount = modelNodes.filter(n => n.live !== false).length;
    document.getElementById('model-count').textContent = `${liveCount} Live / ${modelNodes.length} Total`;


    const infoWrap = document.getElementById('info-models-list');
    const isEditingInput = infoWrap && infoWrap.contains(document.activeElement) && document.activeElement.tagName === 'INPUT';
    if (document.getElementById('view-info').style.display === 'block' && !isEditingInput) {
      renderInfoModels();
    }
  } catch (e) {}
}

(async () => {
  const params = new URLSearchParams(window.location.search);
  await refreshAll();
  renderProviders();
  if (params.get('tab') === 'info') switchTab('info');
  setInterval(refreshAll, 3000);
})();
</script>
</body>
</html>
"""
