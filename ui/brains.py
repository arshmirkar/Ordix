BRAINS_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ORDIX // Brains</title>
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

  main { flex: 1; overflow-y: auto; padding: 18px 24px; display: flex; flex-direction: column; gap: 16px; }

  .map-shell {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    display: flex; flex-direction: column; overflow: hidden; flex-shrink: 0;
  }
  .map-card {
    position: relative; height: 340px; min-height: 200px; max-height: 75vh; overflow: hidden;
    background-image: radial-gradient(#2a2e38 1px, transparent 1px);
    background-size: 20px 20px;
  }
  .map-topbar {
    position: absolute; top: 12px; left: 14px; right: 14px; z-index: 4;
    display: flex; justify-content: space-between; align-items: center; pointer-events: none;
  }
  .map-title {
    font-size: 12px; font-weight: 800; letter-spacing: 1px; color: var(--muted);
    background: rgba(24,26,31,0.92); padding: 5px 10px; border-radius: 6px; border: 1px solid var(--border);
  }
  .map-controls { display: flex; align-items: center; gap: 6px; pointer-events: auto; }
  .zoom-btn {
    background: rgba(32,35,42,0.95); border: 1px solid var(--border); color: var(--text);
    padding: 5px 10px; border-radius: 6px; font-size: 12px; font-weight: 800; font-family: Consolas, monospace;
    cursor: pointer;
  }
  .zoom-btn:hover { border-color: var(--orange); color: var(--orange); }
  .btn-add-brain {
    pointer-events: auto;
    background: linear-gradient(90deg, var(--orange), var(--pink)); color: #fff; border: none;
    padding: 7px 14px; border-radius: 7px; font-size: 12px; font-weight: 800; cursor: pointer;
    box-shadow: 0 4px 14px rgba(255, 42, 133, 0.3);
  }
  .map-resizer {
    height: 9px; background: #14161b; border-top: 1px solid var(--border);
    cursor: ns-resize; display: flex; align-items: center; justify-content: center;
  }
  .map-resizer:hover { background: rgba(255, 107, 26, 0.16); }
  .map-resizer::after {
    content: ""; width: 42px; height: 3px; border-radius: 99px; background: var(--border);
  }
  .map-resizer:hover::after { background: var(--orange); }

  svg#brain-map { width: 100%; height: 100%; display: block; cursor: grab; user-select: none; }
  svg#brain-map:active { cursor: grabbing; }
  .map-link { stroke: #3a3f4d; stroke-width: 1.5; }
  .map-link.active-link { stroke: url(#brainGrad); stroke-width: 2.2; }
  .map-node-central { fill: #181a1f; stroke: var(--orange); stroke-width: 2.8; cursor: grab; filter: drop-shadow(0 0 8px rgba(255,107,26,0.35)); }
  .map-node-core { fill: var(--card); stroke: var(--orange); stroke-width: 2; cursor: grab; }
  .map-node-core.used { stroke: var(--pink); }
  .map-node-leaf { fill: #15171c; stroke: var(--muted); stroke-width: 1.5; cursor: grab; }
  .map-node-leaf:hover, .map-node-core:hover, .map-node-central:hover { stroke: var(--pink); stroke-width: 2.6; }
  .map-node-central:active, .map-node-core:active, .map-node-leaf:active { cursor: grabbing; }
  .map-lbl { fill: var(--text); font-size: 11px; font-weight: 700; text-anchor: middle; pointer-events: none; }
  .map-sub { fill: var(--muted); font-size: 9.5px; font-family: Consolas, monospace; text-anchor: middle; pointer-events: none; }

  .sec-hdr { display: flex; justify-content: space-between; align-items: center; }
  .sec-hdr h3 { margin: 0; font-size: 14px; letter-spacing: 0.8px; color: var(--text); }
  .sec-hdr span { font-size: 12px; color: var(--muted); }

  .brain-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 14px; padding-bottom: 24px;
  }
  .b-card {
    background: var(--card); border: 1px solid var(--border); border-radius: 10px;
    padding: 13px 14px; display: flex; flex-direction: column; justify-content: space-between; gap: 10px;
    transition: 0.15s; cursor: pointer;
  }
  .b-card.central { border-color: var(--orange); box-shadow: 0 0 14px rgba(255,107,26,0.14); }
  .b-card:hover { border-color: var(--pink); }
  .b-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
  .b-name { font-size: 14px; font-weight: 800; color: var(--text); word-break: break-word; }
  .b-badge {
    font-size: 10px; font-weight: 800; color: #121316; background: var(--orange);
    padding: 1px 6px; border-radius: 4px; margin-left: 6px; vertical-align: middle;
  }
  .b-size {
    font-size: 11px; font-family: Consolas, monospace; color: var(--orange);
    background: #15171c; border: 1px solid var(--border); padding: 2px 7px; border-radius: 5px; white-space: nowrap;
  }
  .b-preview {
    font-size: 11.5px; color: var(--muted); font-family: Consolas, monospace;
    background: #15171c; padding: 7px 9px; border-radius: 6px; height: 54px; overflow: hidden; white-space: pre-wrap;
  }
  .b-actions { display: flex; gap: 6px; justify-content: flex-end; }
  .btn-xs {
    background: #15171c; border: 1px solid var(--border); color: var(--text);
    padding: 4px 9px; border-radius: 5px; font-size: 11px; font-weight: 700; cursor: pointer;
  }
  .btn-xs:hover { border-color: var(--orange); color: var(--orange); }
  .btn-xs.del:hover { border-color: var(--pink); color: var(--pink); }

  .modal-bg {
    position: fixed; inset: 0; background: rgba(0,0,0,0.72); display: none;
    align-items: center; justify-content: center; z-index: 20;
  }
  .modal {
    width: 520px; max-width: 92vw; background: var(--panel); border: 1.5px solid var(--orange);
    border-radius: 12px; padding: 18px; display: flex; flex-direction: column; gap: 12px;
  }
  .modal h4 { margin: 0; font-size: 15px; color: var(--orange); }
  .modal-path { font-size: 11px; font-family: Consolas, monospace; color: var(--muted); word-break: break-all; }
  .modal-err {
    display: none; font-size: 12px; font-family: Consolas, monospace; color: var(--pink);
    background: rgba(255,42,133,0.12); border: 1px solid var(--pink); padding: 6px 10px; border-radius: 6px;
  }
  .modal input, .modal textarea {
    width: 100%; background: var(--card); border: 1px solid var(--border); color: var(--text);
    padding: 9px 11px; border-radius: 7px; font-size: 13px; font-family: Consolas, monospace; outline: none;
  }
  .modal textarea { height: 210px; resize: vertical; }
  .modal input:focus, .modal textarea:focus { border-color: var(--pink); }
</style>
</head>
<body>

<header>
  <div class="stat-pill"><span class="dot"></span><span id="gpu-stat">Scanning GPU...</span></div>
  <div class="brand-pill">ORDIX</div>
  <div class="stat-pill" id="brain-count">1 Brain (.md)</div>
</header>

<div class="shell">
  <aside>
    <div class="nav-group">
      <a class="nav-btn" href="/">⌂ Home</a>
      <a class="nav-btn" href="/config">⚙ Config</a>
      <a class="nav-btn" href="/chat">💬 Chat</a>
      <a class="nav-btn active" href="/brains">🧠 Brains</a>
    </div>
    <div class="nav-group">
      <a class="nav-btn" href="/settings">☰ Settings</a>
    </div>
  </aside>

  <main>
    <div class="map-shell">
      <div class="map-card" id="map-card">
        <div class="map-topbar">
          <span class="map-title">INTERACTIVE BRAIN MAP • DRAG ANY NODE OR .MD • CLICK TO OPEN</span>
          <div class="map-controls">
            <button class="zoom-btn" title="Zoom Out" onclick="changeZoom(-0.18)">−</button>
            <button class="zoom-btn" id="zoom-pct" title="Reset Zoom & Positions" onclick="resetView()">100%</button>
            <button class="zoom-btn" title="Zoom In" onclick="changeZoom(0.18)">+</button>
            <button class="btn-add-brain" onclick="openCreateModal()">+ Add Brain</button>
          </div>
        </div>
        <svg id="brain-map">
          <defs>
            <linearGradient id="brainGrad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stop-color="#ff6b1a"/>
              <stop offset="100%" stop-color="#ff2a85"/>
            </linearGradient>
          </defs>
        </svg>
      </div>
      <div class="map-resizer" id="map-resizer" title="Drag up or down to resize Brain Map height"></div>
    </div>

    <div class="sec-hdr">
      <h3>ALL BRAINS (brains/*.md)</h3>
      <span>Click any card or map node to inspect/open its local .md file • Use <b>[LRN] topic</b> in Chat to train.</span>
    </div>

    <div class="brain-grid" id="brain-grid"></div>
  </main>
</div>

<div class="modal-bg" id="brain-modal">
  <div class="modal">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <h4 id="modal-title">Brain (.md)</h4>
      <button class="btn-xs" id="open-local-btn" onclick="openLocalFile()">📂 Open Local .md File</button>
    </div>
    <div class="modal-path" id="modal-path"></div>
    <div class="modal-err" id="modal-err"></div>
    <input type="text" id="brain-name-inp" placeholder="Brain name">
    <textarea id="brain-body-inp" placeholder="Leave blank for [LRN] training in Chat, or enter Markdown instructions..."></textarea>
    <div style="display:flex; justify-content:flex-end; gap:8px;">
      <button class="btn-xs" onclick="closeModal()">Cancel</button>
      <button class="btn-add-brain" onclick="saveBrainModal()">Save Brain</button>
    </div>
  </div>
</div>

<script>
let brains = [];
let pipelineState = { nodes: [], edges: [] };
let nodePositions = {};
try {
  nodePositions = JSON.parse(localStorage.getItem('ordix_brain_map_pos') || '{}');
} catch (e) {
  nodePositions = {};
}
let draggingKey = null;
let dragStartClient = { x: 0, y: 0 };
let dragMoved = false;
let isPanning = false, panStart = { x: 0, y: 0 };
let zoomScale = 1.0, panX = 0, panY = 0;
let editingOriginalName = null;
let editingFixed = false;

function saveMapPositions() {
  localStorage.setItem('ordix_brain_map_pos', JSON.stringify(nodePositions));
}

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + ' B';
  return (bytes / 1024).toFixed(1) + ' KB';
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function showModalError(msg) {
  const el = document.getElementById('modal-err');
  if (!el) return;
  if (!msg) {
    el.style.display = 'none';
    el.textContent = '';
  } else {
    el.style.display = 'block';
    el.textContent = msg;
  }
}

function changeZoom(delta) {
  zoomScale = Math.min(2.5, Math.max(0.4, +(zoomScale + delta).toFixed(2)));
  document.getElementById('zoom-pct').textContent = Math.round(zoomScale * 100) + '%';
  renderMap();
}

function resetView() {
  zoomScale = 1.0;
  panX = 0;
  panY = 0;
  nodePositions = {};
  localStorage.removeItem('ordix_brain_map_pos');
  document.getElementById('zoom-pct').textContent = '100%';
  renderMap();
}

async function loadBrains() {
  try {
    const [bRes, sRes] = await Promise.all([fetch('/api/brains'), fetch('/api/scan')]);
    if (!bRes.ok || !sRes.ok) return;
    const bData = await bRes.json();
    const sData = await sRes.json();
    brains = bData.brains || [];
    pipelineState = sData.state || { nodes: [], edges: [] };
    document.getElementById('gpu-stat').textContent = sData.gpu || 'Local GPU Ready';
    document.getElementById('brain-count').textContent = `${brains.length} Brain(s) (.md)`;
    renderMap();
    renderGrid();
  } catch (e) {}
}

function renderMap() {
  const svg = document.getElementById('brain-map');
  const w = svg.clientWidth || 860;
  const h = svg.clientHeight || 340;
  const defs = svg.querySelector('defs').outerHTML;

  const centralBrain = brains.find(b => b.fixed) || { name: 'ORDIX', size: 0, fixed: true, headings: [] };
  const subBrains = brains.filter(b => !b.fixed);

  const activeBrainSet = new Set();
  const coUsedPairSet = new Set();
  const coUsedPairs = [];
  (pipelineState.nodes || []).forEach(n => {
    const assigned = [...new Set([n.brain, ...Object.values(n.paths || {})].filter(Boolean))];
    assigned.forEach(b => activeBrainSet.add(b));
    for (let i = 0; i < assigned.length; i++) {
      for (let j = i + 1; j < assigned.length; j++) {
        const pairKey = [assigned[i], assigned[j]].sort().join('||');
        if (!coUsedPairSet.has(pairKey)) {
          coUsedPairSet.add(pairKey);
          coUsedPairs.push([assigned[i], assigned[j]]);
        }
      }
    }
  });

  const defaultCx = w / 2, defaultCy = h / 2 + 12;
  if (!nodePositions['ORDIX']) {
    nodePositions['ORDIX'] = { x: defaultCx, y: defaultCy };
  }
  const cPos = nodePositions['ORDIX'];

  const rad = Math.min(w, h) * 0.30;
  subBrains.forEach((b, idx) => {
    if (!nodePositions[b.name]) {
      const ang = (idx / Math.max(1, subBrains.length)) * Math.PI * 2 - Math.PI / 6;
      nodePositions[b.name] = {
        x: cPos.x + Math.cos(ang) * rad,
        y: cPos.y + Math.sin(ang) * rad
      };
    }
  });

  let inner = '';

  const centralLeaves = (centralBrain.headings || []).slice(0, 4);
  centralLeaves.forEach((heading, k) => {
    const leafKey = `leaf::ORDIX::${k}`;
    if (!nodePositions[leafKey]) {
      const ang = -Math.PI / 2 + (k - (centralLeaves.length - 1) / 2) * 0.7;
      nodePositions[leafKey] = { x: cPos.x + Math.cos(ang) * 58, y: cPos.y + Math.sin(ang) * 58 };
    }
    const lPos = nodePositions[leafKey];
    inner += `<line class="map-link" x1="${cPos.x}" y1="${cPos.y}" x2="${lPos.x}" y2="${lPos.y}"></line>`;
    inner += `<circle class="map-node-leaf" cx="${lPos.x}" cy="${lPos.y}" r="6" data-drag-key="${escapeHtml(leafKey)}" data-open-brain="ORDIX"></circle>`;
    inner += `<text class="map-sub" x="${lPos.x}" y="${lPos.y - 10}">${escapeHtml(heading.slice(0, 16))}</text>`;
  });

  subBrains.forEach((b, idx) => {
    const pos = nodePositions[b.name];
    const isUsed = activeBrainSet.has(b.name);
    const escName = escapeHtml(b.name);
    inner += `<line class="map-link ${isUsed ? 'active-link' : ''}" x1="${cPos.x}" y1="${cPos.y}" x2="${pos.x}" y2="${pos.y}"></line>`;

    const leafCount = Math.min(4, Math.max(1, (b.headings || []).length || 1));
    for (let k = 0; k < leafCount; k++) {
      const leafKey = `leaf::${b.name}::${k}`;
      if (!nodePositions[leafKey]) {
        const leafAng = (idx * 1.1) + (k - (leafCount - 1) / 2) * 0.65;
        nodePositions[leafKey] = {
          x: pos.x + Math.cos(leafAng) * 56,
          y: pos.y + Math.sin(leafAng) * 56
        };
      }
      const lPos = nodePositions[leafKey];
      const leafLabel = (b.headings && b.headings[k]) ? b.headings[k].slice(0, 16) : `${b.name}.md`;
      inner += `<line class="map-link" x1="${pos.x}" y1="${pos.y}" x2="${lPos.x}" y2="${lPos.y}"></line>`;
      inner += `<circle class="map-node-leaf" cx="${lPos.x}" cy="${lPos.y}" r="6" data-drag-key="${escapeHtml(leafKey)}" data-open-brain="${escName}"></circle>`;
      inner += `<text class="map-sub" x="${lPos.x}" y="${lPos.y - 10}">${escapeHtml(leafLabel)}</text>`;
    }
  });

  coUsedPairs.forEach(([aName, bName]) => {
    const pa = nodePositions[aName], pb = nodePositions[bName];
    if (pa && pb) {
      inner += `<line class="map-link active-link" stroke-dasharray="4,3" x1="${pa.x}" y1="${pa.y}" x2="${pb.x}" y2="${pb.y}"></line>`;
    }
  });

  inner += `<circle class="map-node-central" cx="${cPos.x}" cy="${cPos.y}" r="24" data-drag-key="ORDIX" data-open-brain="ORDIX"></circle>`;
  inner += `<text class="map-lbl" x="${cPos.x}" y="${cPos.y + 4}">ORDIX</text>`;
  inner += `<text class="map-sub" x="${cPos.x}" y="${cPos.y + 36}">ORDIX.md • ${formatBytes(centralBrain.size)}</text>`;

  subBrains.forEach(b => {
    const pos = nodePositions[b.name];
    const isUsed = activeBrainSet.has(b.name);
    const escName = escapeHtml(b.name);
    inner += `<circle class="map-node-core ${isUsed ? 'used' : ''}" cx="${pos.x}" cy="${pos.y}" r="21" data-drag-key="${escName}" data-open-brain="${escName}"></circle>`;
    inner += `<text class="map-lbl" x="${pos.x}" y="${pos.y + 33}">${escName}</text>`;
    inner += `<text class="map-sub" x="${pos.x}" y="${pos.y + 45}">${formatBytes(b.size)}</text>`;
  });

  const tx = panX + (w / 2) * (1 - zoomScale);
  const ty = panY + (h / 2) * (1 - zoomScale);
  svg.innerHTML = `${defs}<g transform="translate(${tx}, ${ty}) scale(${zoomScale})">${inner}</g>`;
}

const mapSvg = document.getElementById('brain-map');
mapSvg.addEventListener('wheel', e => {
  e.preventDefault();
  changeZoom(e.deltaY < 0 ? 0.12 : -0.12);
}, { passive: false });

mapSvg.addEventListener('mousedown', e => {
  const dragNode = e.target.closest ? e.target.closest('[data-drag-key]') : null;
  if (dragNode) {
    e.stopPropagation();
    draggingKey = dragNode.dataset.dragKey;
    dragStartClient = { x: e.clientX, y: e.clientY };
    dragMoved = false;
    return;
  }
  if (e.target === mapSvg || e.target.tagName.toLowerCase() === 'svg') {
    isPanning = true;
    panStart = { x: e.clientX - panX, y: e.clientY - panY };
  }
});

mapSvg.addEventListener('click', e => {
  if (dragMoved) {
    dragMoved = false;
    return;
  }
  const openNode = e.target.closest ? e.target.closest('[data-open-brain]') : null;
  if (openNode) {
    openEditModal(openNode.dataset.openBrain);
  }
});

window.addEventListener('mousemove', e => {
  if (isPanning) {
    panX = e.clientX - panStart.x;
    panY = e.clientY - panStart.y;
    renderMap();
    return;
  }
  if (!draggingKey) return;
  if (!dragMoved) {
    const dist = Math.hypot(e.clientX - dragStartClient.x, e.clientY - dragStartClient.y);
    if (dist <= 4) return;
    dragMoved = true;
  }

  const rect = mapSvg.getBoundingClientRect();
  const w = rect.width, h = rect.height;
  const tx = panX + (w / 2) * (1 - zoomScale);
  const ty = panY + (h / 2) * (1 - zoomScale);
  const nx = (e.clientX - rect.left - tx) / zoomScale;
  const ny = (e.clientY - rect.top - ty) / zoomScale;

  if (!draggingKey.startsWith('leaf::') && nodePositions[draggingKey]) {
    const dx = nx - nodePositions[draggingKey].x;
    const dy = ny - nodePositions[draggingKey].y;
    const prefix = `leaf::${draggingKey}::`;
    Object.keys(nodePositions).forEach(k => {
      if (k.startsWith(prefix)) {
        nodePositions[k].x += dx;
        nodePositions[k].y += dy;
      }
    });
  }

  nodePositions[draggingKey] = { x: nx, y: ny };
  renderMap();
});

window.addEventListener('mouseup', () => {
  if (draggingKey) {
    if (dragMoved) saveMapPositions();
    draggingKey = null;
  }
  isPanning = false;
});

const resizer = document.getElementById('map-resizer');
const mapCard = document.getElementById('map-card');
let resizingMap = false, resizeStartY = 0, resizeStartH = 0;

resizer.addEventListener('mousedown', e => {
  e.preventDefault();
  resizingMap = true;
  resizeStartY = e.clientY;
  resizeStartH = mapCard.offsetHeight;
});
window.addEventListener('mousemove', e => {
  if (!resizingMap) return;
  const newH = Math.max(200, Math.min(window.innerHeight * 0.75, resizeStartH + (e.clientY - resizeStartY)));
  mapCard.style.height = newH + 'px';
  renderMap();
});
window.addEventListener('mouseup', () => { resizingMap = false; });
window.addEventListener('resize', renderMap);

function renderGrid() {
  const grid = document.getElementById('brain-grid');
  grid.innerHTML = brains.map(b => {
    const escName = escapeHtml(b.name);
    return `
      <div class="b-card ${b.fixed ? 'central' : ''}" data-name="${escName}" onclick="openEditModal(this.dataset.name)">
        <div class="b-top">
          <div class="b-name">🧠 ${escName}${b.fixed ? '<span class="b-badge">CENTRAL • FIXED</span>' : ''}</div>
          <span class="b-size">${formatBytes(b.size)}</span>
        </div>
        <div class="b-preview">${escapeHtml(b.content || '(Blank brain — ready for [LRN] training in Chat)')}</div>
        <div class="b-actions">
          <button class="btn-xs" data-name="${escName}" onclick="event.stopPropagation(); openLocalDirect(this.dataset.name)">📂 Open .md</button>
          <button class="btn-xs" data-name="${escName}" onclick="event.stopPropagation(); openEditModal(this.dataset.name)">${b.fixed ? 'Edit .md' : 'Edit / Rename'}</button>
          ${b.fixed ? '' : `<button class="btn-xs del" data-name="${escName}" onclick="event.stopPropagation(); deleteBrain(this.dataset.name)">Delete ×</button>`}
        </div>
      </div>`;
  }).join('');
}

function openCreateModal() {
  editingOriginalName = null;
  editingFixed = false;
  showModalError('');
  document.getElementById('modal-title').textContent = '+ Create Brain (.md)';
  document.getElementById('modal-path').textContent = '';
  document.getElementById('open-local-btn').style.display = 'none';
  const nameInp = document.getElementById('brain-name-inp');
  nameInp.disabled = false;
  nameInp.value = '';
  document.getElementById('brain-body-inp').value = '';
  document.getElementById('brain-modal').style.display = 'flex';
}

function openEditModal(name) {
  const b = brains.find(x => x.name === name);
  if (!b) return;
  editingOriginalName = b.name;
  editingFixed = !!b.fixed;
  showModalError('');
  document.getElementById('modal-title').textContent = b.fixed ? 'Central Brain: ORDIX.md (Fixed)' : `Brain: ${b.name}.md`;
  document.getElementById('modal-path').textContent = b.path || '';
  document.getElementById('open-local-btn').style.display = 'inline-block';
  const nameInp = document.getElementById('brain-name-inp');
  nameInp.value = b.name;
  nameInp.disabled = !!b.fixed;
  document.getElementById('brain-body-inp').value = b.content || '';
  document.getElementById('brain-modal').style.display = 'flex';
}

function closeModal() {
  showModalError('');
  document.getElementById('brain-modal').style.display = 'none';
}

function openLocalFile() {
  if (!editingOriginalName) return;
  openLocalDirect(editingOriginalName);
}

async function openLocalDirect(name) {
  try {
    const resp = await fetch('/api/brains', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'open', name })
    });
    if (!resp.ok) throw new Error('Backend open failed');
  } catch (e) {
    const url = `/md_editor?name=${encodeURIComponent(name)}`;
    window.open(url, '_blank', 'width=980,height=680,resizable=yes');
  }
}

function migrateNodePositions(oldName, newName) {
  if (!oldName || !newName || oldName === newName) return;
  if (nodePositions[oldName]) {
    nodePositions[newName] = nodePositions[oldName];
    delete nodePositions[oldName];
  }
  const oldPrefix = `leaf::${oldName}::`;
  Object.keys(nodePositions).forEach(k => {
    if (k.startsWith(oldPrefix)) {
      const suffix = k.slice(oldPrefix.length);
      nodePositions[`leaf::${newName}::${suffix}`] = nodePositions[k];
      delete nodePositions[k];
    }
  });
  saveMapPositions();
}

async function saveBrainModal() {
  const name = editingFixed ? 'ORDIX' : document.getElementById('brain-name-inp').value.trim();
  const content = document.getElementById('brain-body-inp').value;
  if (!name) {
    showModalError('Please enter a brain name.');
    return;
  }
  showModalError('');
  try {
    const resp = await fetch('/api/brains', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'save', old_name: editingOriginalName, name, content })
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok || data.ok === false) {
      showModalError(data.error || `Save failed (HTTP ${resp.status})`);
      return;
    }
    const cleanNew = name.replace(/[^A-Za-z0-9_\- ]+/g, '').trim() || 'UnnamedBrain';
    if (editingOriginalName && editingOriginalName !== cleanNew && !editingFixed) {
      migrateNodePositions(editingOriginalName, cleanNew);
    }
    closeModal();
    await loadBrains();
  } catch (e) {
    showModalError(`Save failed: ${e}`);
  }
}

async function deleteBrain(name) {
  await fetch('/api/brains', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'delete', name })
  });
  delete nodePositions[name];
  Object.keys(nodePositions).forEach(k => {
    if (k.startsWith(`leaf::${name}::`)) delete nodePositions[k];
  });
  saveMapPositions();
  await loadBrains();
}

window.addEventListener('storage', e => {
  if (e.key === 'ordix_brains_updated') loadBrains();
});
window.addEventListener('focus', () => {
  if (document.getElementById('brain-modal').style.display !== 'flex') {
    loadBrains();
  }
});

loadBrains();
</script>
</body>
</html>
"""
