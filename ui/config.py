CONFIG_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ORDIX // Config</title>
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

  main { flex: 1; padding: 24px 32px; overflow-y: auto; }
  .page-hdr { display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; }
  .page-hdr h2 { margin: 0; font-size: 18px; letter-spacing: 0.5px; }
  .page-hdr p { margin: 4px 0 0; font-size: 12px; color: var(--muted); }

  .model-row {
    background: var(--card); border: 1.5px solid var(--border); border-radius: 12px;
    padding: 16px 20px; margin-bottom: 14px; display: flex; align-items: flex-start; gap: 20px;
    box-shadow: 0 6px 16px rgba(0,0,0,0.35);
  }
  .model-box {
    width: 240px; min-width: 240px; background: #16181d; border: 1px solid var(--border);
    border-radius: 9px; padding: 12px 14px;
  }
  .model-engine { font-size: 10px; font-weight: 800; color: var(--pink); letter-spacing: 1px; }
  .model-name { font-size: 15px; font-weight: 700; margin-top: 4px; word-break: break-all; }
  .model-sub { font-size: 11px; color: var(--muted); font-family: Consolas, monospace; margin-top: 4px; }

  .path-zone { flex: 1; display: flex; flex-direction: column; gap: 12px; }
  .path-strip { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
  .path-label { font-size: 13px; font-weight: 800; color: var(--orange); margin-right: 4px; font-family: Consolas, monospace; }

  .path-pill {
    display: inline-flex; align-items: center; gap: 6px;
    background: #15171c; border: 1.5px solid var(--border); color: var(--text);
    padding: 5px 10px; border-radius: 999px; font-size: 12px; font-weight: 700;
    cursor: pointer; transition: 0.15s;
  }
  .path-pill:hover { border-color: var(--pink); }
  .path-pill.selected {
    background: linear-gradient(90deg, rgba(255,107,26,0.22), rgba(255,42,133,0.18));
    border-color: var(--orange); color: #fff;
  }
  .path-del {
    background: transparent; border: none; color: var(--muted); font-size: 13px; font-weight: 800;
    cursor: pointer; padding: 0 3px; line-height: 1;
  }
  .path-del:hover { color: var(--pink); }
  .add-path-btn {
    background: #15171c; border: 1px dashed var(--orange); color: var(--orange);
    padding: 4px 10px; border-radius: 999px; font-size: 11px; font-weight: 700; cursor: pointer;
  }
  .add-path-btn:hover { background: rgba(255,107,26,0.15); }

  .slot-box {
    background: #15171c; border: 1px solid var(--border); border-radius: 9px;
    padding: 12px 14px; max-width: 440px;
  }
  .assigned-chip {
    display: inline-flex; align-items: center; gap: 10px;
    background: linear-gradient(90deg, rgba(255,107,26,0.22), rgba(255,42,133,0.18));
    border: 1.5px solid var(--orange); color: var(--text);
    padding: 7px 12px; border-radius: 8px; font-size: 13px; font-weight: 700;
  }
  .chip-x {
    background: rgba(255,42,133,0.18); border: 1px solid var(--pink); color: var(--pink);
    border-radius: 5px; font-size: 12px; font-weight: 800; padding: 1px 6px; cursor: pointer;
  }
  .chip-x:hover { background: var(--pink); color: #fff; }

  .search-wrap { display: flex; flex-direction: column; gap: 8px; }
  .search-inp {
    width: 100%; background: var(--card); border: 1.5px solid var(--orange); color: var(--text);
    padding: 8px 11px; border-radius: 7px; font-size: 13px; outline: none;
  }
  .recent-lbl { font-size: 11px; color: var(--muted); font-family: Consolas, monospace; }
  .brain-opt-list { display: flex; flex-wrap: wrap; gap: 6px; }
  .brain-opt {
    background: var(--card); border: 1px solid var(--border); color: var(--text);
    padding: 5px 10px; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;
  }
  .brain-opt:hover { border-color: var(--pink); color: var(--pink); }
</style>
</head>
<body>

<header>
  <div class="stat-pill"><span class="dot"></span><span id="gpu-stat">Scanning GPU...</span></div>
  <div class="brand-pill">ORDIX</div>
  <div class="stat-pill" id="save-status">Synced</div>
</header>

<div class="shell">
  <aside>
    <div class="nav-group">
      <a class="nav-btn" href="/">⌂ Home</a>
      <a class="nav-btn active" href="/config">⚙ Config</a>
      <a class="nav-btn" href="/chat">💬 Chat</a>
      <a class="nav-btn" href="/brains">🧠 Brains</a>
    </div>
    <div class="nav-group">
      <a class="nav-btn" href="/settings">☰ Settings</a>
    </div>
  </aside>

  <main>
    <div class="page-hdr">
      <div>
        <h2>Node → .md Brain &amp; Clone Names</h2>
        <p>Assign one Markdown brain directly to each model or clone, and optionally nickname clones for your pipeline.</p>
      </div>
    </div>
    <div id="models-container"></div>
  </main>
</div>

<script>
let state = { nodes: [], edges: [] };
let availableBrains = [];
let searchModeByNode = {};
let searchQueryByNode = {};
let isSaving = false;
let lastSignature = '';

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function getNodeBrain(node) {
  if (!node) return '';
  if (typeof node.brain === 'string') return node.brain;
  const entries = Object.entries(node.paths || {}).sort((a, b) => Number(a[0]) - Number(b[0]));
  const first = entries.find(([, v]) => Boolean(v));
  return first ? first[1] : '';
}

function getNodeDisplayName(node) {
  const nick = (node.nickname || '').trim();
  if (nick) return nick;
  if (node.is_clone) return node.clone_label || 'Clone';
  return node.title || 'Model';
}

function getRecentBrains() {
  try {
    return JSON.parse(localStorage.getItem('ordix_recent_brains') || '[]');
  } catch (e) {
    return [];
  }
}

function recordRecentBrain(name) {
  if (!name) return;
  let rec = getRecentBrains().filter(x => x !== name);
  rec.unshift(name);
  localStorage.setItem('ordix_recent_brains', JSON.stringify(rec.slice(0, 3)));
}

function getBrainMatches(query) {
  const q = (query || '').trim().toLowerCase();
  return q
    ? availableBrains.filter(b => b.toLowerCase().includes(q))
    : availableBrains;
}

function renderBrainOptionsHtml(nodeIdx, query) {
  if (!availableBrains.length) {
    return '<span class="recent-lbl">No .md brains found. Create one in the 🧠 Brains tab first.</span>';
  }
  const q = (query || '').trim().toLowerCase();
  const recent = getRecentBrains().filter(b => availableBrains.includes(b)).slice(0, 3);
  const matches = getBrainMatches(query);

  return `
    ${!q && recent.length ? `
      <div class="recent-lbl">Top 3 Recently Used:</div>
      <div class="brain-opt-list">
        ${recent.map(b => `<button class="brain-opt" data-idx="${nodeIdx}" data-brain="${escapeHtml(b)}" onclick="assignBrain(+this.dataset.idx, this.dataset.brain)">★ ${escapeHtml(b)}</button>`).join('')}
      </div>` : ''}
    <div class="recent-lbl">${q ? 'Matching Brains:' : 'All Created Brains:'}</div>
    <div class="brain-opt-list">
      ${matches.length
        ? matches.map(b => `<button class="brain-opt" data-idx="${nodeIdx}" data-brain="${escapeHtml(b)}" onclick="assignBrain(+this.dataset.idx, this.dataset.brain)">🧠 ${escapeHtml(b)}</button>`).join('')
        : '<span class="recent-lbl">No matching brain name.</span>'}
    </div>
  `;
}

async function pollData(forceRender = false) {
  if (isSaving) return;
  try {
    const [scanRes, brainsRes] = await Promise.all([fetch('/api/scan'), fetch('/api/brains')]);
    if (!scanRes.ok || !brainsRes.ok || isSaving) return;
    const scanData = await scanRes.json();
    const brainsData = await brainsRes.json();
    document.getElementById('gpu-stat').textContent = scanData.gpu || 'Local GPU Ready';

    const nextState = scanData.state || { nodes: [], edges: [] };
    const nextBrains = (brainsData.brains || []).map(b => b.name);
    const sig = JSON.stringify({ state: nextState, brains: nextBrains });

    const container = document.getElementById('models-container');
    const isTypingInput = container && container.contains(document.activeElement) && document.activeElement.tagName === 'INPUT';
    if (isTypingInput && !forceRender) return;

    state = nextState;
    availableBrains = nextBrains;
    if (forceRender || sig !== lastSignature) {
      lastSignature = sig;
      renderRows();
    }
  } catch (e) {}
}

async function saveState() {
  isSaving = true;
  document.getElementById('save-status').textContent = 'Saving...';
  try {
    const resp = await fetch('/api/state', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(state)
    });
    if (resp.ok) {
      const data = await resp.json();
      if (data && data.state) state = data.state;
      lastSignature = JSON.stringify({ state, brains: availableBrains });
      document.getElementById('save-status').textContent = 'Saved ✓';
    } else {
      document.getElementById('save-status').textContent = 'Save Error';
    }
  } catch (e) {
    document.getElementById('save-status').textContent = 'Save Error';
  } finally {
    isSaving = false;
  }
  setTimeout(() => { document.getElementById('save-status').textContent = 'Synced'; }, 1000);
}

async function saveNickname(nodeIdx, val) {
  const node = state.nodes[nodeIdx];
  if (!node) return;
  const clean = (val || '').trim();
  if ((node.nickname || '') === clean) return;
  node.nickname = clean;
  renderRows();
  await saveState();
}

async function saveContextLimit(nodeIdx, val) {
  const node = state.nodes[nodeIdx];
  if (!node) return;
  const num = Math.max(512, parseInt(val, 10) || 8192);
  if (Number(node.context_limit) === num) return;
  node.context_limit = num;
  renderRows();
  await saveState();
}


async function clearAssignedBrain(nodeIdx) {
  const node = state.nodes[nodeIdx];
  if (!node) return;
  node.brain = '';
  delete node.paths;
  searchModeByNode[node.id] = true;
  searchQueryByNode[node.id] = '';
  renderRows();
  await saveState();
}

async function assignBrain(nodeIdx, brainName) {
  const node = state.nodes[nodeIdx];
  if (!node) return;
  node.brain = brainName;
  delete node.paths;
  recordRecentBrain(brainName);
  searchModeByNode[node.id] = false;
  searchQueryByNode[node.id] = '';
  renderRows();
  await saveState();
}

function updateSearchQuery(nodeIdx, val) {
  const node = state.nodes[nodeIdx];
  if (!node) return;
  searchQueryByNode[node.id] = val;
  const resultsEl = document.getElementById('search-results-' + nodeIdx);
  if (resultsEl) {
    resultsEl.innerHTML = renderBrainOptionsHtml(nodeIdx, val);
  }
}

function handleSearchKeydown(event, nodeIdx) {
  if (event.key !== 'Enter') return;
  const node = state.nodes[nodeIdx];
  if (!node) return;
  const matches = getBrainMatches(searchQueryByNode[node.id] || '');
  if (matches.length > 0) {
    event.preventDefault();
    assignBrain(nodeIdx, matches[0]);
  }
}

function renderRows() {
  const container = document.getElementById('models-container');
  const modelEntries = (state.nodes || [])
    .map((n, nodeIdx) => ({ n, nodeIdx }))
    .filter(({ n }) => n.kind !== 'logic');
  if (!modelEntries.length) {
    container.innerHTML = '<div style="color:var(--muted);font-size:13px;">No models on canvas yet. Start a local LLM or add nodes on Home.</div>';
    return;
  }

  container.innerHTML = modelEntries.map(({ n, nodeIdx }) => {
    const assignedBrain = getNodeBrain(n);
    const inSearchMode = searchModeByNode[n.id] || !assignedBrain;
    const rawQuery = searchQueryByNode[n.id] || '';
    const displayName = getNodeDisplayName(n);
    const defaultLabel = n.is_clone ? (n.clone_label || `Clone #${nodeIdx + 1}`) : 'Base Model';

    const slotHtml = (!inSearchMode && assignedBrain)
      ? `
        <div class="assigned-chip">
          <span>🧠 ${escapeHtml(assignedBrain)}</span>
          <button class="chip-x" title="Unassign brain & open search" onclick="clearAssignedBrain(${nodeIdx})">×</button>
        </div>`
      : `
        <div class="search-wrap">
          <input class="search-inp" id="search-${nodeIdx}" value="${escapeHtml(rawQuery)}"
            placeholder="Search brain by name (or press Enter)..."
            oninput="updateSearchQuery(${nodeIdx}, this.value)"
            onkeydown="handleSearchKeydown(event, ${nodeIdx})">
          <div id="search-results-${nodeIdx}" style="display:flex;flex-direction:column;gap:8px;">
            ${renderBrainOptionsHtml(nodeIdx, rawQuery)}
          </div>
        </div>`;

    return `
      <div class="model-row">
        <div class="model-box">
          <div class="model-engine">${escapeHtml(n.engine || '')} • ${escapeHtml(defaultLabel)}</div>
          <div class="model-name">${escapeHtml(displayName)}</div>
          ${(n.nickname || n.is_clone) ? `<div class="model-sub" style="color:var(--orange);">${escapeHtml(n.title || '')}</div>` : ''}
          <div class="model-sub">${escapeHtml(n.sub || 'Ready')}</div>
        </div>
        <div class="path-zone">
          <div class="path-strip">
            <span class="path-label">Nickname:</span>
            <input class="search-inp" style="max-width:240px;padding:5px 9px;font-size:12px;border-color:var(--border);"
              value="${escapeHtml(n.nickname || '')}"
              placeholder="Default: ${escapeHtml(defaultLabel)}"
              onkeydown="if(event.key==='Enter'){ this.blur(); }"
              onblur="saveNickname(${nodeIdx}, this.value)">
          </div>
          <div class="path-strip">
              <span class="path-label">Context:</span>
              <input type="number" class="search-inp" style="max-width:110px;padding:5px 9px;font-size:12px;border-color:var(--border);"
                  value="${Number(n.context_limit) || 8192}" min="512" step="512"
                  onkeydown="if(event.key==='Enter'){ this.blur(); }"
                  onblur="saveContextLimit(${nodeIdx}, this.value)">
              ${[2048, 4096, 8192, 16384].map(c => `
                  <button class="path-pill ${(Number(n.context_limit) || 8192) === c ? 'selected' : ''}"
                    onclick="saveContextLimit(${nodeIdx}, ${c})">${c / 1024}k</button>
              `).join('')}
          </div>
          <div class="slot-box">
            <div class="recent-lbl" style="margin-bottom:8px;">Assigned Brain (.md):</div>
            ${slotHtml}
          </div>
        </div>
      </div>
    `;
  }).join('');
}

pollData(true);
setInterval(() => pollData(false), 4000);
</script>
</body>
</html>
"""
