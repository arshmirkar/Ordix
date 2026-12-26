HOME_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ORDIX // Home Pipeline</title>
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
  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; user-select: none; }
  body { margin: 0; background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; overflow: hidden; }

  header {
    height: 54px; background: var(--panel); border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 20px; position: relative;
  }
  .modal-backdrop {
    display: none; position: fixed; inset: 0; z-index: 100;
    background: rgba(0, 0, 0, 0.72); align-items: center; justify-content: center;
  }
  .modal-backdrop.open { display: flex; }
  .modal-box {
    width: 760px; max-width: 92vw; max-height: 84vh;
    background: var(--panel); border: 1.5px solid var(--orange); border-radius: 12px;
    display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 18px 45px rgba(0,0,0,0.75);
  }
  .modal-hdr {
    padding: 12px 16px; background: var(--card); border-bottom: 1px solid var(--border);
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
  }
  .clone-badge {
    font-size: 9.5px; font-weight: 800; font-family: Consolas, monospace;
    color: var(--bg); background: var(--pink); padding: 1px 5px; border-radius: 4px;
  }
  .clone-btn {
    background: #15171c; border: 1px solid var(--border); color: var(--muted);
    font-size: 10px; font-weight: 700; padding: 2px 6px; border-radius: 5px; cursor: pointer; white-space: nowrap;
  }
  .clone-btn:hover { border-color: var(--pink); color: var(--pink); }
  .nick-row { display: flex; align-items: center; gap: 5px; margin-bottom: 4px; }
  .nick-tag {
    font-size: 11px; font-weight: 800; color: var(--orange);
    background: rgba(255, 107, 26, 0.14); border: 1px solid rgba(255, 107, 26, 0.4);
    padding: 1px 7px; border-radius: 5px; max-width: 165px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .nick-edit-btn {
    background: transparent; border: 1px solid transparent; color: var(--muted);
    font-size: 11px; padding: 1px 5px; border-radius: 4px; cursor: pointer;
  }
  .nick-edit-btn:hover { border-color: var(--orange); color: var(--orange); }
  .nick-inp {
    width: 155px; background: #14161b; border: 1px solid var(--orange); color: var(--text);
    padding: 2px 6px; border-radius: 5px; font-size: 11px; font-family: Consolas, monospace;
    outline: none; user-select: text;
  }
  .mini-path.empty-brain {
    border-style: dashed; border-color: var(--border); color: var(--muted);
  }


  .modal-body { padding: 14px 16px; overflow-y: auto; flex: 1; display: flex; flex-direction: column; gap: 12px; user-select: text; }
  .dl-row { display: flex; gap: 8px; }
  .dl-row input {
    flex: 1; background: #14161b; border: 1px solid var(--border); color: var(--text);
    padding: 8px 11px; border-radius: 7px; font-family: Consolas, monospace; font-size: 12px; outline: none;
  }
  .dl-row input:focus { border-color: var(--orange); }
  .repo-card { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; }
  .repo-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .repo-id { font-family: Consolas, monospace; font-size: 12.5px; font-weight: 700; color: var(--text); }
  .repo-meta { font-size: 11px; color: var(--muted); font-family: Consolas, monospace; }
  .file-list { margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--border); display: flex; flex-direction: column; gap: 6px; }
  .file-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-family: Consolas, monospace; font-size: 11.5px; }
  .dl-jobs-bar {
    border-top: 1px solid var(--border); background: #14161b; padding: 10px 16px;
    display: flex; flex-direction: column; gap: 6px; max-height: 150px; overflow-y: auto;
  }
  .dl-prog-track { height: 6px; background: #262a33; border-radius: 999px; overflow: hidden; margin-top: 4px; }
  .dl-prog-fill { height: 100%; background: linear-gradient(90deg, var(--orange), var(--pink)); transition: width 0.25s; }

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

  main { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
  .toolbar {
    height: 42px; background: #15171c; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px; font-size: 12px; color: var(--muted);
  }
  .btn-sm {
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    padding: 5px 11px; border-radius: 6px; font-size: 12px; cursor: pointer; font-weight: 600;
  }
  .btn-sm:hover { border-color: var(--pink); color: var(--pink); }
  .btn-run {
    background: linear-gradient(90deg, var(--orange), var(--pink)); color: #fff; border: none;
    padding: 7px 18px; border-radius: 6px; font-size: 12px; font-weight: 700; cursor: pointer;
  }
  .btn-run:disabled { opacity: 0.55; cursor: not-allowed; }

  #canvas-wrap {
    flex: 1; position: relative; overflow: hidden; cursor: grab;
    background-image: radial-gradient(#2a2e38 1px, transparent 1px);
    background-size: 22px 22px;
  }
  #canvas-wrap.panning { cursor: grabbing; }
  #viewport {
    position: absolute; left: 0; top: 0; width: 0; height: 0;
    transform-origin: 0 0;
  }
  svg#wires {
    position: absolute; left: 0; top: 0; width: 1px; height: 1px;
    overflow: visible; pointer-events: none; z-index: 1;
  }
  .wire-hit {
    fill: none; stroke: transparent; stroke-width: 14;
    pointer-events: stroke; cursor: pointer;
  }
  .wire-path {
    fill: none; stroke-width: 2.6; stroke-linecap: round;
    pointer-events: stroke; cursor: pointer;
  }
  .wire-hit:hover + .wire-path,
  .wire-path:hover {
    stroke-width: 4; filter: drop-shadow(0 0 6px var(--pink));
  }
  .wire-label-bg {
    fill: var(--bg); stroke: var(--pink); stroke-width: 1.8;
    pointer-events: all; cursor: pointer;
  }
  .wire-label-bg:hover { fill: #261420; stroke: var(--orange); }
  .wire-label-txt {
    fill: var(--orange); font-size: 11px; font-weight: 800;
    font-family: Consolas, monospace; text-anchor: middle;
    dominant-baseline: central; pointer-events: none;
  }
  .node.wire-target {                                    
    border-color: var(--pink) !important;
    box-shadow: 0 0 18px rgba(255, 42, 133, 0.5);
  }
  .canvas-controls {
    position: absolute; right: 14px; bottom: 14px; z-index: 15;
    display: flex; align-items: center; gap: 6px;
    background: rgba(24, 26, 31, 0.92); border: 1px solid var(--border);
    padding: 5px 7px; border-radius: 8px; box-shadow: 0 6px 18px rgba(0,0,0,0.5);
  }
  .zoom-btn {
    background: var(--card); border: 1px solid var(--border); color: var(--text);
    padding: 4px 9px; border-radius: 5px; font-size: 12px; font-weight: 800;
    font-family: Consolas, monospace; cursor: pointer;
  }
  .zoom-btn:hover { border-color: var(--orange); color: var(--orange); }
  .ctx-pill {
    font-size: 10px; font-family: Consolas, monospace; font-weight: 700;
    background: #15171c; border: 1px solid var(--border); color: var(--muted);
    padding: 1px 6px; border-radius: 999px;
  }

  .node {
    position: absolute; width: 235px; background: var(--card);
    border: 1.5px solid var(--border); border-radius: 10px; padding: 10px 12px;
    box-shadow: 0 8px 20px rgba(0,0,0,0.45); cursor: grab; z-index: 2;
  }
  .node:active { cursor: grabbing; }
  .node.standby { border-style: dashed; opacity: 0.80; }
  .node.running { border-color: var(--pink); border-style: solid; opacity: 1; box-shadow: 0 0 18px rgba(255,42,133,0.45); }
  .node-hdr { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
  .node-tag { font-size: 10px; font-weight: 700; color: var(--pink); background: rgba(255,42,133,0.14); padding: 2px 6px; border-radius: 4px; }
  .order-badge {
    font-size: 11px; font-weight: 800; font-family: Consolas, monospace;
    background: var(--orange); color: #121316; padding: 1px 6px; border-radius: 4px;
  }
  .node-title { font-size: 13px; font-weight: 700; word-break: break-all; margin-bottom: 4px; }
  .node-sub-row { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
  .node-sub { font-size: 11px; color: var(--muted); font-family: Consolas, monospace; word-break: break-word; }
  .node-sub.is-live { color: var(--green); }
  .node-sub.is-err { color: var(--pink); }
  .pwr-btn {
    background: #15171c; border: 1px solid var(--border); color: var(--text);
    font-size: 10px; font-weight: 700; padding: 2px 7px; border-radius: 5px; cursor: pointer; white-space: nowrap;
  }
  .pwr-btn:hover { border-color: var(--orange); color: var(--orange); }
  .node-paths { margin-top: 6px; display: flex; flex-wrap: wrap; gap: 4px; }
  .mini-path {
    font-size: 10px; font-family: Consolas, monospace; font-weight: 700;
    background: #15171c; border: 1px solid var(--orange); color: var(--orange);
    padding: 1px 6px; border-radius: 999px;
  }
  .node-del {
    background: transparent; border: 1px solid transparent; color: var(--muted);
    font-size: 13px; font-weight: 800; line-height: 1; padding: 1px 5px;
    border-radius: 4px; cursor: pointer;
  }
  .node-del:hover { color: var(--pink); border-color: var(--pink); background: rgba(255,42,133,0.12); }

  .port {
    position: absolute; top: 50%; transform: translateY(-50%);
    width: 14px; height: 14px; border-radius: 50%; background: var(--panel);
    border: 2px solid var(--orange); cursor: crosshair; z-index: 3;
  }
  .port:hover { background: var(--pink); border-color: var(--pink); transform: translateY(-50%) scale(1.25); }
  .port.in { left: -8px; }
  .port.out { right: -8px; }

  #output-drawer {
    max-height: 165px; overflow-y: auto; background: #14161b; border-top: 1px solid var(--border);
    padding: 10px 16px; font-family: Consolas, monospace; font-size: 12px; color: var(--text);
    display: none; user-select: text; white-space: pre-wrap; word-break: break-word;
  }
  .io-bar {
    background: var(--panel); border-top: 1px solid var(--border);
    padding: 10px 16px; display: flex; gap: 10px; align-items: center;
  }
  .io-bar input {
    flex: 1; background: var(--card); border: 1px solid var(--border); color: var(--text);
    padding: 8px 12px; border-radius: 7px; font-size: 13px; outline: none; user-select: text;
  }
  .io-bar input:focus { border-color: var(--orange); }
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
      <a class="nav-btn active" href="/">⌂ Home</a>
      <a class="nav-btn" href="/config">⚙ Config</a>
      <a class="nav-btn" href="/chat">💬 Chat</a>
      <a class="nav-btn" href="/brains">🧠 Brains</a>
    </div>
    <div class="nav-group">
      <a class="nav-btn" href="/settings">☰ Settings</a>
    </div>
  </aside>

  <main>
    <div class="toolbar">
       <span>Solid = LIVE in VRAM • Dashed = STANDBY on disk (auto-loads on turn & unloads if next model differs)</span>
       <div style="display:flex; gap:8px;">
         <button class="btn-sm" style="border-color:var(--orange);color:var(--orange);" onclick="openModelModal()">⬇ Search &amp; Download Models</button>
         <button class="btn-sm" onclick="spawnDemo()">+ Demo Pipeline</button>
         <button class="btn-sm" onclick="clearDemoNodes()">Clear Demo</button>
         <button class="btn-sm" onclick="clearWires()">Clear Wires</button>
       </div>
     </div>

    <div id="canvas-wrap">
      <div id="viewport">
        <svg id="wires"></svg>
      </div>
      <div class="canvas-controls">
        <button class="zoom-btn" title="Zoom Out" onclick="zoomAtCenter(-0.15)">−</button>
        <button class="zoom-btn" id="zoom-pct" title="Reset Zoom & Center Pipeline" onclick="centerPipeline(true)">100%</button>
        <button class="zoom-btn" title="Zoom In" onclick="zoomAtCenter(0.15)">+</button>
        <button class="zoom-btn" title="Fit & Center Pipeline in Grid" onclick="centerPipeline(true)">⌖ Center</button>
      </div>
    </div>

    <div id="output-drawer"></div>
    <div class="io-bar">
      <span style="color:var(--orange);font-weight:800;font-size:12px;">INP #1</span>
      <input id="pipe-input" placeholder="Enter prompt to flow through wired model pipeline..." onkeydown="if(event.key==='Enter') runPipeline()">
      <button class="btn-run" id="run-btn" onclick="runPipeline()">RUN PIPELINE ▶</button>
    </div>
  </main>
</div>
<div class="modal-backdrop" id="model-modal" onclick="if(event.target===this) closeModelModal()">
  <div class="modal-box">
    <div class="modal-hdr">
      <div style="font-weight:800;color:var(--orange);letter-spacing:0.5px;">⬇ Model Search &amp; USB Downloader (→ models/)</div>
      <div style="display:flex;align-items:center;gap:10px;">
        <span class="stat-pill" id="usb-free-badge">USB Free: -- GB</span>
        <button class="btn-sm" onclick="closeModelModal()">✕</button>
      </div>
    </div>
    <div class="modal-body">
      <div class="dl-row">
        <input type="text" id="hf-search-inp" placeholder="Search Hugging Face GGUF (e.g. Qwen3.5-4B, Llama-3.2, DeepSeek)..." onkeydown="if(event.key==='Enter') searchModels()">
        <button class="btn-run" onclick="searchModels()">Search</button>
      </div>
      <div class="dl-row">
        <input type="text" id="direct-url-inp" placeholder="Or paste any direct .gguf URL to download straight to USB..." onkeydown="if(event.key==='Enter') downloadDirectUrl()">
        <button class="btn-sm" style="border-color:var(--pink);color:var(--pink);" onclick="downloadDirectUrl()">⬇ Download URL</button>
      </div>
      <div id="hf-results" style="display:flex;flex-direction:column;gap:8px;">
        <div style="font-size:12px;color:var(--muted);">Search for a GGUF model above or paste a direct download link. Files stream as <code>.part</code> and auto-appear on your canvas once finished.</div>
      </div>
    </div>
    <div class="dl-jobs-bar" id="dl-jobs-bar" style="display:none;"></div>
  </div>
</div>

<script>
let state = { nodes: [], edges: [] };
let draggingNode = null, dragOffX = 0, dragOffY = 0;
let wiringFrom = null, mousePos = { x: 0, y: 0 };
let isPanning = false, panStartX = 0, panStartY = 0;
let zoom = 1.0, panX = 0, panY = 0;
let hasCenteredOnce = false;
let isSyncing = false;
let syncSeq = 0;
let isRunningPipeline = false;
let runningNodeId = null;
let stateEpoch = 0;
let lastRenderSignature = '';
let wireRaf = null;
const nodeElMap = new Map();

const wrap = document.getElementById('canvas-wrap');
const viewport = document.getElementById('viewport');
const svg = document.getElementById('wires');

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function screenToWorld(clientX, clientY) {
  const rect = wrap.getBoundingClientRect();
  return {
    x: (clientX - rect.left - panX) / zoom,
    y: (clientY - rect.top - panY) / zoom
  };
}

function applyViewportTransform() {
  const tx = Math.round(panX);
  const ty = Math.round(panY);
  viewport.style.transform = zoom === 1
    ? `translate(${tx}px, ${ty}px)`
    : `translate(${tx}px, ${ty}px) scale(${zoom})`;
  const step = 22 * zoom;
  wrap.style.backgroundSize = `${step}px ${step}px`;
  wrap.style.backgroundPosition = `${tx}px ${ty}px`;
  const pctEl = document.getElementById('zoom-pct');
  if (pctEl) pctEl.textContent = Math.round(zoom * 100) + '%';
}

function zoomAroundPoint(newZoom, clientX, clientY) {
  const clamped = Math.max(0.4, Math.min(2.0, +newZoom.toFixed(2)));
  const rect = wrap.getBoundingClientRect();
  const sx = clientX - rect.left;
  const sy = clientY - rect.top;
  const wx = (sx - panX) / zoom;
  const wy = (sy - panY) / zoom;
  zoom = clamped;
  panX = Math.round(sx - wx * zoom);
  panY = Math.round(sy - wy * zoom);
  applyViewportTransform();
}

function zoomAtCenter(delta) {
  const rect = wrap.getBoundingClientRect();
  zoomAroundPoint(zoom + delta, rect.left + rect.width / 2, rect.top + rect.height / 2);
}

function centerPipeline(fit = true) {
  const nodes = state.nodes || [];
  const cw = wrap.clientWidth || 960;
  const ch = wrap.clientHeight || 540;
  if (!nodes.length) {
    zoom = 1.0;
    panX = 0;
    panY = 0;
    applyViewportTransform();
    return;
  }
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  nodes.forEach(n => {
    const el = getNodeEl(n.id);
    const w = el ? el.offsetWidth : 235;
    const h = el ? el.offsetHeight : 140;
    const nx = Number(n.x) || 0;
    const ny = Number(n.y) || 0;
    minX = Math.min(minX, nx);
    minY = Math.min(minY, ny);
    maxX = Math.max(maxX, nx + w);
    maxY = Math.max(maxY, ny + h);
  });
  const bw = Math.max(240, maxX - minX);
  const bh = Math.max(140, maxY - minY);
  const pad = 60;
  if (fit) {
    if (bw <= cw - pad * 2 && bh <= ch - pad * 2) {
      zoom = 1.0;
    } else {
      const fitScale = Math.min((cw - pad * 2) / bw, (ch - pad * 2) / bh);
      zoom = Math.max(0.5, Math.min(1.0, Math.round(fitScale * 20) / 20));
    }
  }
  const cx = (minX + maxX) / 2;
  const cy = (minY + maxY) / 2;
  panX = Math.round(cw / 2 - cx * zoom);
  panY = Math.round(ch / 2 - cy * zoom);
  applyViewportTransform();
}

function scheduleWireRender() {
  if (wireRaf) return;
  wireRaf = requestAnimationFrame(() => {
    wireRaf = null;
    renderWires();
  });
}

function getNodeEl(id) {
  return nodeElMap.get(id) || null;
}

function getSortedEdges() {
  return [...(state.edges || [])].sort((a, b) => (Number(a.id) || 0) - (Number(b.id) || 0));
}

function getNodeBrain(node) {
  if (!node) return '';
  if (typeof node.brain === 'string') return node.brain;
  const entries = Object.entries(node.paths || {}).sort((a, b) => Number(a[0]) - Number(b[0]));
  const first = entries.find(([, v]) => Boolean(v));
  return first ? first[1] : '';
}

function getNodeLabel(node) {
  if (!node) return '';
  const nick = (node.nickname || '').trim();
  if (nick) return nick;
  if (node.is_clone) return node.clone_label || 'Clone';
  return '';
}

function formatCtxShort(ctx) {
  const n = Number(ctx);
  if (!n) return '8k ctx';
  return n >= 1024 && n % 1024 === 0 ? `${n / 1024}k ctx` : `${n} ctx`;
}

function getWireStepsMap() {
  const stepMap = {};
  const sorted = getSortedEdges();
  let step = 1;
  if (sorted.length && sorted[0].from) {
    stepMap[sorted[0].from] = [step++];
  }
  sorted.forEach(e => {
    if (!stepMap[e.to]) stepMap[e.to] = [];
    stepMap[e.to].push(step++);
  });
  return stepMap;
}

function updateCounter() {
  const liveCount = state.nodes.filter(n => n.live !== false).length;
  document.getElementById('model-count').textContent = `${liveCount} Live / ${state.nodes.length} Total`;
}

function setRunningNode(id) {
  runningNodeId = id;
  nodeElMap.forEach((el, nid) => {
    el.classList.toggle('running', Boolean(id) && nid === id);
  });
}

function clearWireTargetHighlights() {
  nodeElMap.forEach(el => el.classList.remove('wire-target'));
}

async function completeWireConnection(targetNodeId) {
  if (!wiringFrom) return;
  const fromId = wiringFrom;
  wiringFrom = null;
  clearWireTargetHighlights();

  const isSelfLoop = fromId === targetNodeId;
  const exists = !isSelfLoop && state.edges.some(ed => ed.from === fromId && ed.to === targetNodeId);
  if (!exists) {
    const usedEdgeNums = state.edges.map(ed => Number(ed.id) || 0);
    const nextWireNum = String((usedEdgeNums.length ? Math.max(...usedEdgeNums) : 0) + 1);
    state.edges.push({ id: nextWireNum, from: fromId, to: targetNodeId });
    lastRenderSignature = JSON.stringify(state);
    renderNodes();
    await syncStateToServer();
    return;
  }
  renderWires();
}

async function syncStateToServer() {
  const mySeq = ++syncSeq;
  stateEpoch++;
  isSyncing = true;
  try {
    const resp = await fetch('/api/state', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(state)
    });
    if (resp.ok && mySeq === syncSeq && !draggingNode && !wiringFrom) {
      const data = await resp.json();
      if (data && data.state && mySeq === syncSeq && !draggingNode && !wiringFrom) {
        state = data.state;
        lastRenderSignature = JSON.stringify(state);
      }
    }
  } finally {
    if (mySeq === syncSeq) isSyncing = false;
  }
}

function startInlineNicknameEdit(node, el) {
  const row = el.querySelector('.nick-row');
  if (!row) return;
  const inp = document.createElement('input');
  inp.type = 'text';
  inp.className = 'nick-inp';
  inp.value = node.nickname || '';
  inp.placeholder = node.is_clone ? (node.clone_label || 'Clone nickname') : 'Pipeline nickname...';
  row.innerHTML = '';
  row.appendChild(inp);
  inp.focus();
  inp.select();

  let done = false;
  const commit = async (save) => {
    if (done) return;
    done = true;
    if (save) {
      node.nickname = inp.value.trim();
      lastRenderSignature = JSON.stringify(state);
      renderNodes();
      await syncStateToServer();
    } else {
      renderNodes();
    }
  };
  inp.addEventListener('keydown', e => {
    e.stopPropagation();
    if (e.key === 'Enter') commit(true);
    else if (e.key === 'Escape') commit(false);
  });
  inp.addEventListener('blur', () => commit(true));
}

function renderNodes() {
  viewport.querySelectorAll('.node').forEach(el => el.remove());
  nodeElMap.clear();
  const stepMap = getWireStepsMap();

  state.nodes.forEach(n => {
    const isLive = n.live !== false;
    const isErr = typeof n.sub === 'string' && n.sub.startsWith('ERR');
    const steps = stepMap[n.id];
    const stepLabel = steps ? '#' + steps.join(', #') : '#-';
    const brainName = getNodeBrain(n);
    const label = getNodeLabel(n);

    const el = document.createElement('div');
    el.className = 'node' + (isLive ? '' : ' standby') + (runningNodeId === n.id ? ' running' : '');
    el.style.left = n.x + 'px';
    el.style.top = n.y + 'px';
    el.innerHTML = `
      <div class="port in" title="Input Port (drop wire here or anywhere on card)"></div>
      <div class="node-hdr">
        <div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">
          <span class="node-tag">${escapeHtml(n.engine || '')}</span>
          ${n.is_clone ? `<span class="clone-badge">${escapeHtml(n.clone_label || 'CLONE')}</span>` : ''}
        </div>
        <div style="display:flex; align-items:center; gap:4px;">
          <button class="clone-btn" title="Clone AI node (shares VRAM, separate brain & context)">⧉ Clone</button>
          <span class="order-badge">${escapeHtml(stepLabel)}</span>
          ${(n.demo || n.is_clone) ? '<button class="node-del" title="Remove node">×</button>' : ''}
        </div>
      </div>
      <div class="nick-row">
        ${label ? `<span class="nick-tag" title="Pipeline nickname">${escapeHtml(label)}</span>` : ''}
        <button class="nick-edit-btn" title="Set pipeline nickname">${label ? '✎' : '✎ Nickname'}</button>
      </div>
      <div class="node-title">${escapeHtml(n.title || '')}</div>
      <div class="node-sub-row">
        <span class="node-sub ${isLive ? 'is-live' : (isErr ? 'is-err' : '')}">${isLive ? '●' : '○'} ${escapeHtml(n.sub || (isLive ? 'LIVE' : 'STANDBY'))}</span>
        ${!n.demo && (n.kind === 'lmstudio' || n.kind === 'ollama' || n.kind === 'llamacpp_router')
          ? `<button class="pwr-btn">${isLive ? '■ Unload' : '⚡ Load'}</button>`
          : ''}
      </div>
      <div class="node-paths">
        <span class="mini-path ${brainName ? '' : 'empty-brain'}" title="Assign .md brain in Config">🧠 ${escapeHtml(brainName || 'ORDIX (default)')}</span>
        <span class="ctx-pill" title="Per-node context limit (edit in Config)">${escapeHtml(formatCtxShort(n.context_limit))}</span>
      </div>
      <div class="port out" title="Drag wire to another node (or left port for self-loop)"></div>
    `;

    const cloneBtn = el.querySelector('.clone-btn');
    if (cloneBtn) cloneBtn.addEventListener('click', e => { e.stopPropagation(); cloneNode(n.id); });

    const delBtn = el.querySelector('.node-del');
    if (delBtn) delBtn.addEventListener('click', e => { e.stopPropagation(); removeNode(n.id); });

    const nickBtn = el.querySelector('.nick-edit-btn');
    if (nickBtn) nickBtn.addEventListener('click', e => { e.stopPropagation(); startInlineNicknameEdit(n, el); });

    const pwrBtn = el.querySelector('.pwr-btn');
    if (pwrBtn) pwrBtn.addEventListener('click', e => { e.stopPropagation(); toggleModel(n.id); });

    el.addEventListener('mousedown', e => {
      if (
        e.button !== 0 ||
        e.target.classList.contains('port') ||
        e.target.classList.contains('node-del') ||
        e.target.classList.contains('pwr-btn') ||
        e.target.classList.contains('clone-btn') ||
        e.target.classList.contains('nick-edit-btn') ||
        e.target.classList.contains('nick-inp')
      ) return;
      e.stopPropagation();
      stateEpoch++;
      const wPos = screenToWorld(e.clientX, e.clientY);
      draggingNode = n;
      dragOffX = wPos.x - (Number(n.x) || 0);
      dragOffY = wPos.y - (Number(n.y) || 0);
    });

    // Highlight card when dragging a wire over it & allow dropping anywhere on the target card
    el.addEventListener('mouseenter', () => {
      if (wiringFrom && wiringFrom !== n.id) el.classList.add('wire-target');
    });
    el.addEventListener('mouseleave', () => {
      el.classList.remove('wire-target');
    });
    el.addEventListener('mouseup', async e => {
      if (wiringFrom && wiringFrom !== n.id) {
        e.stopPropagation();
        await completeWireConnection(n.id);
      }
    });

    el.querySelector('.port.out').addEventListener('mousedown', e => {
      e.preventDefault();
      e.stopPropagation();
      stateEpoch++;
      draggingNode = null;
      wiringFrom = n.id;
      mousePos = screenToWorld(e.clientX, e.clientY);
      scheduleWireRender();
    });

    // Left port also allows self-loop drop (only stops propagation when actively wiring)
    el.querySelector('.port.in').addEventListener('mouseup', async e => {
      if (wiringFrom) {
        e.stopPropagation();
        await completeWireConnection(n.id);
      }
    });

    nodeElMap.set(n.id, el);
    viewport.appendChild(el);
  });

  renderWires();
  if (!hasCenteredOnce && state.nodes.length) {
    hasCenteredOnce = true;
    centerPipeline(true);
  }
}

function renderWires() {
  let defs = '';
  let paths = '';

  state.edges.forEach((ed, idx) => {
    const a = getNodeEl(ed.from);
    const b = getNodeEl(ed.to);
    if (!a || !b) return;
    const x1 = a.offsetLeft + a.offsetWidth;
    const y1 = a.offsetTop + a.offsetHeight / 2;
    const x2 = b.offsetLeft;
    const y2 = b.offsetTop + b.offsetHeight / 2;

    const gid = `wg_${idx}`;
    const gx2 = (Math.abs(x2 - x1) < 1 && Math.abs(y2 - y1) < 1) ? x2 + 1 : x2;
    defs += `<linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${x1}" y1="${y1}" x2="${gx2}" y2="${y2}">
      <stop offset="0%" stop-color="#ff6b1a"/>
      <stop offset="100%" stop-color="#ff2a85"/>
    </linearGradient>`;

    let d, mx, my;
    if (ed.from === ed.to) {
      const sameLoops = state.edges.filter((x, j) => j < idx && x.from === ed.from && x.to === ed.to).length;
      const arcLift = 52 + sameLoops * 24;
      const topY = a.offsetTop;
      d = `M ${x1} ${y1} C ${x1 + 48} ${topY - arcLift}, ${x2 - 48} ${topY - arcLift}, ${x2} ${y2}`;
      mx = a.offsetLeft + a.offsetWidth / 2;
      my = topY - arcLift + 14;
    } else {
      const dx = Math.max(50, Math.abs(x2 - x1) * 0.5);
      d = `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
      mx = (x1 + x2) / 2;
      my = (y1 + y2) / 2;
    }
    const label = escapeHtml(ed.id || String(idx + 1));

    paths += `<path class="wire-hit" fill="none" d="${d}" onclick="removeEdge(${idx})"></path>`;
    paths += `<path class="wire-path" fill="none" style="stroke:url(#${gid});" d="${d}" onclick="removeEdge(${idx})"></path>`;
    paths += `<circle class="wire-label-bg" cx="${mx}" cy="${my}" r="11" onclick="removeEdge(${idx})"></circle>`;
    paths += `<text class="wire-label-txt" x="${mx}" y="${my}">${label}</text>`;
  });

  if (wiringFrom) {
    const a = getNodeEl(wiringFrom);
    if (a) {
      const x1 = a.offsetLeft + a.offsetWidth;
      const y1 = a.offsetTop + a.offsetHeight / 2;
      paths += `<path class="wire-path" fill="none" style="stroke:#ff2a85;pointer-events:none;" stroke-dasharray="6,4" d="M ${x1} ${y1} L ${mousePos.x} ${mousePos.y}"></path>`;
    }
  }
  svg.innerHTML = `<defs>${defs}</defs>${paths}`;
}

async function toggleModel(nodeId) {
  if (isSyncing) return;
  const node = state.nodes.find(n => n.id === nodeId);
  if (!node) return;
  stateEpoch++;
  isSyncing = true;
  node.sub = node.live ? 'Unloading...' : 'Loading into VRAM...';
  renderNodes();
  try {
    const resp = await fetch('/api/model/toggle', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ node })
    });
    if (resp.ok) {
      const data = await resp.json();
      if (data && data.state) {
        state = data.state;
        lastRenderSignature = JSON.stringify(state);
        updateCounter();
        renderNodes();
      }
    }
  } finally {
    isSyncing = false;
  }
}

async function removeEdge(idx) {
  state.edges.splice(idx, 1);
  state.edges.forEach((ed, i) => { ed.id = String(i + 1); });
  lastRenderSignature = JSON.stringify(state);
  renderNodes();
  await syncStateToServer();
}

async function clearWires() {
  state.edges = [];
  lastRenderSignature = JSON.stringify(state);
  renderNodes();
  await syncStateToServer();
}

async function cloneNode(nodeId) {
  const src = state.nodes.find(n => n.id === nodeId);
  if (!src) return;
  const sourceId = src.source_id || src.id;
  const existingClones = state.nodes.filter(n => (n.source_id || n.id) === sourceId).length;

  const cloned = {
    ...src,
    id: `${sourceId}__clone_${Date.now()}_${Math.floor(Math.random() * 1000)}`,
    source_id: sourceId,
    is_clone: true,
    clone_label: `Clone #${existingClones + 1}`,
    nickname: '',
    brain: '',
    context_limit: src.context_limit || null,
    x: (Number(src.x) || 60) + 275,
    y: (Number(src.y) || 55) + 22
  };
  delete cloned.paths;

  state.nodes.push(cloned);
  lastRenderSignature = JSON.stringify(state);
  updateCounter();
  renderNodes();
  await syncStateToServer();
}

async function removeNode(nodeId) {
  state.nodes = state.nodes.filter(n => n.id !== nodeId);
  state.edges = state.edges.filter(e => e.from !== nodeId && e.to !== nodeId);
  state.edges.forEach((ed, i) => { ed.id = String(i + 1); });
  lastRenderSignature = JSON.stringify(state);
  updateCounter();
  renderNodes();
  await syncStateToServer();
}

async function clearDemoNodes() {
  const demoIds = new Set(state.nodes.filter(n => n.demo).map(n => n.id));
  if (!demoIds.size) return;
  state.nodes = state.nodes.filter(n => !n.demo);
  state.edges = state.edges.filter(e => !demoIds.has(e.from) && !demoIds.has(e.to));
  state.edges.forEach((ed, i) => { ed.id = String(i + 1); });
  lastRenderSignature = JSON.stringify(state);
  updateCounter();
  renderNodes();
  await syncStateToServer();
}

// Pan whole pipeline by dragging empty grid (or middle-mouse anywhere)
wrap.addEventListener('mousedown', e => {
  const onNode = e.target.closest && e.target.closest('.node');
  const onCtrl = e.target.closest && e.target.closest('.canvas-controls');
  const onWire = e.target.closest && e.target.closest('.wire-hit, .wire-path, .wire-label-bg');
  if (e.button === 1 || (e.button === 0 && !onNode && !onCtrl && !onWire)) {
    e.preventDefault();
    isPanning = true;
    panStartX = e.clientX - panX;
    panStartY = e.clientY - panY;
    wrap.classList.add('panning');
  }
});

// Smooth mouse-wheel zoom around cursor
wrap.addEventListener('wheel', e => {
  e.preventDefault();
  const factor = e.deltaY < 0 ? 1.1 : 0.9;
  zoomAroundPoint(zoom * factor, e.clientX, e.clientY);
}, { passive: false });

window.addEventListener('mousemove', e => {
  if (isPanning) {
    panX = Math.round(e.clientX - panStartX);
    panY = Math.round(e.clientY - panStartY);
    applyViewportTransform();
    return;
  }
  if (draggingNode) {
    const wPos = screenToWorld(e.clientX, e.clientY);
    draggingNode.x = Math.round(wPos.x - dragOffX);
    draggingNode.y = Math.round(wPos.y - dragOffY);
    const el = getNodeEl(draggingNode.id);
    if (el) { el.style.left = draggingNode.x + 'px'; el.style.top = draggingNode.y + 'px'; }
    scheduleWireRender();
  } else if (wiringFrom) {
    mousePos = screenToWorld(e.clientX, e.clientY);
    scheduleWireRender();
  }
});

window.addEventListener('mouseup', async () => {
  if (isPanning) {
    isPanning = false;
    wrap.classList.remove('panning');
  }
  if (draggingNode) {
    draggingNode = null;
    lastRenderSignature = JSON.stringify(state);
    await syncStateToServer();
  }
  if (wiringFrom) {
    wiringFrom = null;
    clearWireTargetHighlights();
    scheduleWireRender();
  }
});

window.addEventListener('blur', () => {
  draggingNode = null;
  isPanning = false;
  wiringFrom = null;
  wrap.classList.remove('panning');
  clearWireTargetHighlights();
});

async function refreshAll(forceRender = false) {
  if (draggingNode || wiringFrom || isPanning || isSyncing || isRunningPipeline) return;
  if (document.activeElement && document.activeElement.classList.contains('nick-inp')) return;
  const reqEpoch = stateEpoch;
  try {
    const res = await fetch('/api/scan');
    if (!res.ok) return;
    const data = await res.json();
    document.getElementById('gpu-stat').textContent = data.gpu;
    if (draggingNode || wiringFrom || isPanning || isSyncing || isRunningPipeline || reqEpoch !== stateEpoch) return;

    const posMap = {};
    state.nodes.forEach(n => { posMap[n.id] = { x: n.x, y: n.y }; });
    data.state.nodes.forEach(n => {
      if (posMap[n.id]) {
        n.x = posMap[n.id].x;
        n.y = posMap[n.id].y;
      }
    });

    const sig = JSON.stringify(data.state);
    state = data.state;
    updateCounter();
    if (forceRender || sig !== lastRenderSignature) {
      lastRenderSignature = sig;
      renderNodes();
    }
  } catch (e) {}
}

async function spawnDemo() {
  stateEpoch++;
  hasCenteredOnce = false;
  await fetch('/api/demo', { method: 'POST' });
  await refreshAll(true);
}
async function execStep(payloadObj) {
  const resp = await fetch('/api/exec', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payloadObj)
  });
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  return await resp.json();
}

async function runPipeline() {
  if (isRunningPipeline) return;
  const inp = document.getElementById('pipe-input').value.trim();
  if (!inp) return;

  isRunningPipeline = true;
  const runBtn = document.getElementById('run-btn');
  if (runBtn) { runBtn.disabled = true; runBtn.textContent = 'RUNNING...'; }

  const drawer = document.getElementById('output-drawer');
  drawer.style.display = 'block';
  drawer.innerHTML = `<span style="color:var(--orange)">▶ Starting pipeline:</span> "${escapeHtml(inp)}"\n`;

  try {
    const sortedEdges = getSortedEdges();
    let currentPayload = inp;

    if (!sortedEdges.length && state.nodes.length) {
      const node = state.nodes.find(n => n.live !== false) || state.nodes[0];
      setRunningNode(node.id);
      const role = getNodeBrain(node);
      const tag = getNodeLabel(node) ? `${getNodeLabel(node)} (${node.title})` : node.title;
      const res = await execStep({ node, prompt: currentPayload, role, next_node: null });
      if (res.vram_note) drawer.innerHTML += `<span style="color:var(--green)">[VRAM] ${escapeHtml(res.vram_note)}</span>\n`;
      drawer.innerHTML += `<span style="color:var(--pink)">[${escapeHtml(tag)}${role ? ' • Brain: ' + escapeHtml(role) : ''}]</span> → ${escapeHtml(res.output || '')}\n`;
      drawer.scrollTop = drawer.scrollHeight;
    } else if (sortedEdges.length) {
      const startNode = state.nodes.find(n => n.id === sortedEdges[0].from);
      const firstTarget = state.nodes.find(n => n.id === sortedEdges[0].to) || null;
      if (startNode) {
        setRunningNode(startNode.id);
        const startRole = getNodeBrain(startNode);
        const tag = getNodeLabel(startNode) ? `${getNodeLabel(startNode)} (${startNode.title})` : startNode.title;
        const d0 = await execStep({ node: startNode, prompt: currentPayload, role: startRole, next_node: firstTarget });
        currentPayload = d0.output || '';
        if (d0.vram_note) drawer.innerHTML += `<span style="color:var(--green)">[VRAM] ${escapeHtml(d0.vram_note)}</span>\n`;
        drawer.innerHTML += `<span style="color:var(--pink)">[Start • ${escapeHtml(tag)}${startRole ? ' • Brain: ' + escapeHtml(startRole) : ''}]</span> → ${escapeHtml(currentPayload)}\n`;
        drawer.scrollTop = drawer.scrollHeight;
      }

      for (let i = 0; i < sortedEdges.length; i++) {
        const edge = sortedEdges[i];
        const targetNode = state.nodes.find(n => n.id === edge.to);
        if (!targetNode) continue;
        const nextEdge = sortedEdges[i + 1];
        const nextNode = nextEdge ? (state.nodes.find(n => n.id === nextEdge.to) || null) : null;

        setRunningNode(targetNode.id);
        const wireId = String(edge.id);
        const brainRole = getNodeBrain(targetNode);
        const loopTag = edge.from === edge.to ? ' ↻ LOOP' : '';
        const tag = getNodeLabel(targetNode) ? `${getNodeLabel(targetNode)} (${targetNode.title})` : targetNode.title;

        const res = await execStep({ node: targetNode, prompt: currentPayload, role: brainRole, path_id: wireId, next_node: nextNode });
        currentPayload = res.output || '';
        if (res.vram_note) drawer.innerHTML += `<span style="color:var(--green)">[VRAM] ${escapeHtml(res.vram_note)}</span>\n`;
        drawer.innerHTML += `<span style="color:var(--pink)">[Path (${escapeHtml(wireId)})${loopTag} • ${escapeHtml(tag)}${brainRole ? ' • Brain: ' + escapeHtml(brainRole) : ''}]</span> → ${escapeHtml(currentPayload)}\n`;
        drawer.scrollTop = drawer.scrollHeight;
      }
    } else {
      drawer.innerHTML += `<span style="color:var(--muted)">No models found on canvas.</span>\n`;
    }
  } catch (err) {
    drawer.innerHTML += `<span style="color:var(--pink)">[Pipeline Error] ${escapeHtml(err && err.message ? err.message : err)}</span>\n`;
    drawer.scrollTop = drawer.scrollHeight;
  } finally {
    setRunningNode(null);
    isRunningPipeline = false;
    if (runBtn) { runBtn.disabled = false; runBtn.textContent = 'RUN PIPELINE ▶'; }
    await refreshAll(true);
  }
}


let dlPollTimer = null;
let lastCompletedDownloads = new Set();

function openModelModal() {
  document.getElementById('model-modal').classList.add('open');
  pollDownloads();
  clearInterval(dlPollTimer);
  dlPollTimer = setInterval(pollDownloads, 1000);
}

function closeModelModal() {
  document.getElementById('model-modal').classList.remove('open');
  clearInterval(dlPollTimer);
}

async function searchModels() {
  const q = document.getElementById('hf-search-inp').value.trim();
  const wrap = document.getElementById('hf-results');
  wrap.innerHTML = '<div style="font-size:12px;color:var(--orange);">Searching Hugging Face GGUF repos...</div>';
  try {
    const r = await fetch('/api/models/search?q=' + encodeURIComponent(q));
    const d = await r.json();
    if (typeof d.free_gb === 'number') {
      document.getElementById('usb-free-badge').textContent = `USB Free: ${d.free_gb} GB`;
    }
    if (!d.ok) {
      wrap.innerHTML = `<div style="font-size:12px;color:var(--pink);">Search error: ${escapeHtml(d.error || 'Failed')}</div>`;
      return;
    }
    if (!d.models.length) {
      wrap.innerHTML = '<div style="font-size:12px;color:var(--muted);">No GGUF repositories matched that query.</div>';
      return;
    }
    wrap.innerHTML = d.models.map((m, idx) => `
      <div class="repo-card">
        <div class="repo-top">
          <div>
            <div class="repo-id">${escapeHtml(m.id)}</div>
            <div class="repo-meta">⬇ ${m.downloads.toLocaleString()} • ♥ ${m.likes}</div>
          </div>
          <button class="btn-sm" data-repo="${escapeHtml(m.id)}" onclick="loadRepoFiles(this.dataset.repo, 'repo-files-${idx}')">Show .gguf Files</button>
        </div>
        <div class="file-list" id="repo-files-${idx}" style="display:none;"></div>
      </div>
    `).join('');
  } catch (e) {
    wrap.innerHTML = `<div style="font-size:12px;color:var(--pink);">Network error: ${escapeHtml(e)}</div>`;
  }
}

async function loadRepoFiles(repo, containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.style.display = 'flex';
  el.innerHTML = '<div style="font-size:11.5px;color:var(--muted);">Fetching GGUF quants...</div>';
  try {
    const r = await fetch('/api/models/files?repo=' + encodeURIComponent(repo));
    const d = await r.json();
    if (!d.ok || !d.files.length) {
      el.innerHTML = `<div style="font-size:11.5px;color:var(--pink);">${escapeHtml(d.error || 'No .gguf files found in main branch')}</div>`;
      return;
    }
    el.innerHTML = d.files.map(f => `
      <div class="file-row">
        <span>${escapeHtml(f.name)} <b style="color:var(--orange);">(${f.size_gb} GB)</b></span>
        <button class="btn-sm" style="border-color:var(--green);color:var(--green);" data-url="${escapeHtml(f.url)}" data-name="${escapeHtml(f.name)}" onclick="queueModelDownload(this.dataset.url, this.dataset.name)">⬇ USB</button>
      </div>
    `).join('');
  } catch (e) {
    el.innerHTML = `<div style="font-size:11.5px;color:var(--pink);">Error: ${escapeHtml(e)}</div>`;
  }
}

async function downloadDirectUrl() {
  const inp = document.getElementById('direct-url-inp');
  const url = inp.value.trim();
  if (!url) return;
  await queueModelDownload(url, '');
  inp.value = '';
}

async function queueModelDownload(url, filename) {
  const r = await fetch('/api/models/download', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, filename })
  });
  const d = await r.json();
  if (!d.ok) {
    alert(d.error || 'Failed to start download');
    return;
  }
  pollDownloads();
}

async function cancelDownload(id) {
  await fetch('/api/models/download_cancel', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id })
  });
  pollDownloads();
}

async function pollDownloads() {
  try {
    const r = await fetch('/api/models/downloads');
    if (!r.ok) return;
    const d = await r.json();
    if (typeof d.free_gb === 'number') {
      document.getElementById('usb-free-badge').textContent = `USB Free: ${d.free_gb} GB`;
    }
    const bar = document.getElementById('dl-jobs-bar');
    const jobs = d.jobs || [];
    if (!jobs.length) {
      bar.style.display = 'none';
      return;
    }
    bar.style.display = 'flex';
    let newlyFinished = false;
    bar.innerHTML = jobs.map(j => {
      if (j.status === 'done' && !lastCompletedDownloads.has(j.id)) {
        lastCompletedDownloads.add(j.id);
        newlyFinished = true;
      }
      const dlMb = (j.downloaded / (1024 * 1024)).toFixed(1);
      const totMb = j.total ? (j.total / (1024 * 1024)).toFixed(1) : '?';
      const statusTxt = j.status === 'downloading'
        ? `${j.pct}% (${dlMb}/${totMb} MB • ${j.speed_mb} MB/s)`
        : (j.status === 'done' ? '✓ Saved to models/' : (j.status === 'cancelled' ? 'Cancelled' : `Error: ${j.error}`));
      return `
        <div style="font-family:Consolas,monospace;font-size:11.5px;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span><b>${escapeHtml(j.filename)}</b> — <span style="color:${j.status==='done'?'var(--green)':(j.status==='error'?'var(--pink)':'var(--orange)')};">${escapeHtml(statusTxt)}</span></span>
            ${j.status === 'downloading' ? `<button class="btn-sm" onclick="cancelDownload('${escapeHtml(j.id)}')">Cancel</button>` : ''}
          </div>
          <div class="dl-prog-track"><div class="dl-prog-fill" style="width:${j.pct || 0}%"></div></div>
        </div>
      `;
    }).join('');

    if (newlyFinished) refreshAll(true);
  } catch (e) {}
}

refreshAll(true);
setInterval(() => refreshAll(false), 4000);
</script>
</body>
</html>
"""

if __name__ == "__main__":
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
    from ui.server import start_ui
    start_ui()
