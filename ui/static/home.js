const escapeHtml = ORDIX.escapeHtml;
const getNodeBrain = ORDIX.getNodeBrain;

let wireStyle = 'swirly';
let liveRun = { status: 'idle', node_status: {}, node_outputs: {}, active_edges: [], toll_progress: {}, pending_approval: null };
let lastVisualRunSig = '';
let lastRenderedApprovalId = null;
let lastLoadedHomeChatId = '';
let lastFinishedRunId = null;
let isLoadingHomeHistory = false;
let activeHomeChatId = localStorage.getItem('ordix_active_chat_id') || '';

let state = { nodes: [], edges: [] };
let mcpToolsByUid = {};
let activeMcpPopoverNodeId = null;

let draggingNode = null, dragOffX = 0, dragOffY = 0;
let wiringFrom = null, mousePos = { x: 0, y: 0 };
let isPanning = false, panStartX = 0, panStartY = 0;
let zoom = 1.0, panX = 0, panY = 0;
let hasCenteredOnce = false;
let isSyncing = false;
let syncSeq = 0;
let stateEpoch = 0;
let lastRenderSignature = '';
let wireRaf = null;
const nodeElMap = new Map();

let logicCatalog = [];
let activeLogicNodeId = null;
let activeLogicState = null;
let tollSelectedIn = null;
let modalReqSeq = 0;

let dlPollTimer = null;
const lastCompletedDownloads = new Set();

const wrap = document.getElementById('canvas-wrap');
const viewport = document.getElementById('viewport');
const svg = document.getElementById('wires');

function screenToWorld(clientX, clientY) {
  const rect = wrap.getBoundingClientRect();
  return { x: (clientX - rect.left - panX) / zoom, y: (clientY - rect.top - panY) / zoom };
}

function applyViewportTransform() {
  const tx = Math.round(panX), ty = Math.round(panY);
  viewport.style.transform = zoom === 1 ? `translate(${tx}px, ${ty}px)` : `translate(${tx}px, ${ty}px) scale(${zoom})`;
  const step = 22 * zoom;
  wrap.style.backgroundSize = `${step}px ${step}px`;
  wrap.style.backgroundPosition = `${tx}px ${ty}px`;
  const pctEl = document.getElementById('zoom-pct');
  if (pctEl) pctEl.textContent = Math.round(zoom * 100) + '%';
}

function zoomAroundPoint(newZoom, clientX, clientY) {
  const clamped = Math.max(0.4, Math.min(2.0, +newZoom.toFixed(2)));
  const rect = wrap.getBoundingClientRect();
  const sx = clientX - rect.left, sy = clientY - rect.top;
  const wx = (sx - panX) / zoom, wy = (sy - panY) / zoom;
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
  const cw = wrap.clientWidth || 960, ch = wrap.clientHeight || 540;
  if (!nodes.length) {
    zoom = 1.0; panX = 0; panY = 0;
    applyViewportTransform();
    return;
  }
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  nodes.forEach(n => {
    const el = nodeElMap.get(n.id);
    const w = el ? el.offsetWidth : 242, h = el ? el.offsetHeight : 140;
    const nx = Number(n.x) || 0, ny = Number(n.y) || 0;
    minX = Math.min(minX, nx); minY = Math.min(minY, ny);
    maxX = Math.max(maxX, nx + w); maxY = Math.max(maxY, ny + h);
  });
  const bw = Math.max(240, maxX - minX), bh = Math.max(140, maxY - minY), pad = 60;
  if (fit) {
    if (bw <= cw - pad * 2 && bh <= ch - pad * 2) zoom = 1.0;
    else zoom = Math.max(0.5, Math.min(1.0, Math.round(Math.min((cw - pad * 2) / bw, (ch - pad * 2) / bh) * 20) / 20));
  }
  panX = Math.round(cw / 2 - ((minX + maxX) / 2) * zoom);
  panY = Math.round(ch / 2 - ((minY + maxY) / 2) * zoom);
  applyViewportTransform();
}

function scheduleWireRender() {
  if (wireRaf) return;
  wireRaf = requestAnimationFrame(() => { wireRaf = null; renderWires(); });
}

function getSortedEdges() {
  return [...(state.edges || [])].sort((a, b) => (Number(a.id) || 0) - (Number(b.id) || 0));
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
  if (sorted.length && sorted[0].from) stepMap[sorted[0].from] = [step++];
  sorted.forEach(e => {
    if (!stepMap[e.to]) stepMap[e.to] = [];
    stepMap[e.to].push(step++);
  });
  return stepMap;
}

function updateCounter() {
  const models = state.nodes.filter(n => n.kind !== 'logic');
  const logicCount = state.nodes.length - models.length;
  const liveCount = models.filter(n => n.live !== false).length;
  document.getElementById('model-count').textContent =
    `${liveCount} Live / ${models.length} Model(s)` + (logicCount ? ` • ${logicCount} Logic` : '');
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
  scheduleWireRender();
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

// ---------------------------------------------------------------------------
// Yellow [MCP | n] Popover (Search Connected Tools + Remove) & Approval Gate
// ---------------------------------------------------------------------------

async function fetchMcpCatalog() {
  try {
    const r = await fetch('/api/mcp/servers');
    if (!r.ok) return;
    const d = await r.json();
    const map = {};
    (d.tools || []).forEach(t => { map[t.uid] = t; });
    mcpToolsByUid = map;
  } catch (e) {}
}

function getMcpToolLabel(uid) {
  const meta = mcpToolsByUid[uid];
  if (meta) return meta.nickname || meta.name;
  return uid.includes('::') ? uid.split('::', 2)[1] : uid;
}

function openMcpPopover(e, nodeId) {
  e.stopPropagation();
  closeCtxMenu();
  document.getElementById('nodes-dropdown')?.classList.remove('open');

  activeMcpPopoverNodeId = nodeId;
  const pop = document.getElementById('mcp-node-popover');
  const rect = e.currentTarget.getBoundingClientRect();
  pop.style.left = Math.max(12, Math.min(rect.left, window.innerWidth - 292)) + 'px';
  const topBelow = rect.bottom + 6;
  pop.style.top = (topBelow + 260 > window.innerHeight ? Math.max(60, rect.top - 266) : topBelow) + 'px';

  const inp = document.getElementById('mcp-pop-search');
  inp.value = '';
  pop.classList.add('open');
  renderMcpPopover();
  inp.focus();

  if (!Object.keys(mcpToolsByUid).length) {
    fetchMcpCatalog().then(() => {
      if (activeMcpPopoverNodeId === nodeId) renderMcpPopover();
    });
  }
}

function closeMcpPopover() {
  activeMcpPopoverNodeId = null;
  document.getElementById('mcp-node-popover')?.classList.remove('open');
}

function renderMcpPopover() {
  if (!activeMcpPopoverNodeId) return;
  const node = state.nodes.find(n => n.id === activeMcpPopoverNodeId);
  if (!node) { closeMcpPopover(); return; }

  const tools = Array.isArray(node.mcp_tools) ? node.mcp_tools : [];
  const q = (document.getElementById('mcp-pop-search').value || '').trim().toLowerCase();
  const titleEl = document.getElementById('mcp-pop-title');
  const countEl = document.getElementById('mcp-pop-count');
  const listEl = document.getElementById('mcp-pop-list');

  titleEl.textContent = `🔧 MCP • ${getNodeLabel(node) || node.title || 'Node'}`;
  countEl.textContent = `${tools.length} connected`;

  if (!tools.length) {
    listEl.innerHTML = '<div style="font-size:11.5px;color:var(--muted);padding:10px 6px;">No MCP tools connected to this node yet. Add tools in Config.</div>';
    return;
  }

  const filtered = tools.filter(uid => {
    if (!q) return true;
    const meta = mcpToolsByUid[uid];
    const hay = [uid, meta?.nickname, meta?.name, meta?.server_nickname].filter(Boolean).join(' ').toLowerCase();
    return hay.includes(q);
  });

  if (!filtered.length) {
    listEl.innerHTML = '<div style="font-size:11.5px;color:var(--muted);padding:8px 6px;">No connected tools match that search.</div>';
    return;
  }

  listEl.innerHTML = filtered.map(uid => {
    const meta = mcpToolsByUid[uid];
    const label = getMcpToolLabel(uid);
    const sub = meta ? `${meta.server_nickname} • ${meta.policy === 'auto' ? '⚡ Auto' : '⏸ Ask'}` : uid;
    return `
      <div class="mcp-pop-item">
        <div style="min-width:0;flex:1;">
          <div style="font-weight:800;color:var(--mcp-accent);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">🔧 ${escapeHtml(label)}</div>
          <div style="font-size:10px;font-family:Consolas,monospace;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(sub)}</div>
        </div>
        <button class="mcp-pop-rm" title="Remove tool from this node" data-nid="${escapeHtml(node.id)}" data-uid="${escapeHtml(uid)}"
          onclick="removeMcpToolFromNode(this.dataset.nid, this.dataset.uid)">×</button>
      </div>`;
  }).join('');
}

async function removeMcpToolFromNode(nodeId, uid) {
  const node = state.nodes.find(n => n.id === nodeId);
  if (!node) return;
  node.mcp_tools = (node.mcp_tools || []).filter(u => u !== uid);
  lastRenderSignature = JSON.stringify(state);

  // Update the card's [MCP | n] pill immediately without disturbing the open popover
  const el = nodeElMap.get(nodeId);
  if (el) {
    const pill = el.querySelector('.mcp-pill');
    const cnt = el.querySelector('.mcp-pill-cnt');
    if (cnt) cnt.textContent = String(node.mcp_tools.length);
    if (pill) pill.classList.toggle('empty-mcp', node.mcp_tools.length === 0);
  }
  renderMcpPopover();
  await syncStateToServer();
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

// ---------------------------------------------------------------------------
// Canvas Rendering
// ---------------------------------------------------------------------------

function applyLiveRunVisuals() {
  const statuses = liveRun.node_status || {};
  const tolls = liveRun.toll_progress || {};
  state.nodes.forEach(n => {
    const el = nodeElMap.get(n.id);
    if (!el) return;
    if (n.kind === 'logic' && n.logic_type === 'toll') {
      const badge = el.querySelector('.toll-badge');
      if (badge) {
        const q = state.edges.filter(e => e.to === n.id).length;
        const curN = tolls[n.id] ? tolls[n.id].n : 0;
        badge.textContent = `${curN}/${q}`;
      }
      return;
    }
    if (n.kind !== 'logic') {
      const st = statuses[n.id];
      el.classList.toggle('working', st === 'working');
      el.classList.toggle('approval-glow', st === 'approval');
      el.classList.toggle('done-glow', st === 'done');
      el.classList.toggle('err-glow', st === 'error');
    }
  });
  scheduleWireRender();
}

function renderNodes() {
  viewport.querySelectorAll('.node').forEach(el => el.remove());
  nodeElMap.clear();
  const stepMap = getWireStepsMap();

  state.nodes.forEach(n => {
    if (n.kind === 'logic') {
      const cfg = n.config || {};
      const ltype = n.logic_type || 'log';
      const icon = ltype === 'toll' ? '⦸' : (ltype === 'ledger' ? '☑' : '📄');
      const persistOn = ltype === 'ledger' ? (cfg.persistent && cfg.persistent !== 'off') : Boolean(cfg.persistent);
      const tollQ = ltype === 'toll' ? state.edges.filter(e => e.to === n.id).length : 0;
      const tollN = ltype === 'toll' ? (((liveRun.toll_progress || {})[n.id] || {}).n || 0) : 0;
      const bodyHtml = ltype === 'toll'
        ? `<div class="toll-badge" title="Finished / Total Inputs">${tollN}/${tollQ}</div>
           <div class="node-sub" style="text-align:center;">Right-click to wire routing</div>`
        : `<div class="node-sub" style="margin-bottom:6px;">${escapeHtml(cfg.prompt ? cfg.prompt.slice(0, 56) : (ltype === 'ledger' ? 'Connectors & Checkpoints' : 'Rolling 2k–4k Window Log'))}</div>
           <div class="node-paths">
             <span class="logic-pill">${persistOn ? '● Persistent' : '○ Per-Run'}</span>
             ${ltype === 'log' ? `<span class="ctx-pill">${Math.round(((cfg.window || {}).max_tokens || 3000) / 100) / 10}k win</span>` : ''}
           </div>`;

      const el = document.createElement('div');
      el.className = 'node logic-node';
      el.style.left = n.x + 'px';
      el.style.top = n.y + 'px';
      el.innerHTML = `
        <div class="port in" title="Wire IN to this ${escapeHtml(ltype)}"></div>
        <div class="node-hdr">
          <div style="display:flex; align-items:center; gap:5px;">
            <span class="node-tag">${icon} LOGIC • ${escapeHtml(ltype.toUpperCase())}</span>
            ${n.is_clone ? '<span class="clone-badge">SHARED .MD</span>' : ''}
          </div>
          <div style="display:flex; align-items:center; gap:4px;">
            ${ltype === 'toll' ? '' : '<button class="clone-btn" title="Clone (shares same .md file)">⧉</button>'}
            <button class="pwr-btn" title="${ltype === 'toll' ? 'Open Patchbay' : 'Open Inspector'}">↗ Open</button>
            <button class="node-del" title="Remove node">×</button>
          </div>
        </div>
        <div class="node-title">${escapeHtml(n.nickname || n.title || ltype.toUpperCase())}</div>
        ${bodyHtml}
        <div class="port out" title="Wire OUT to downstream node"></div>
      `;

      const lClone = el.querySelector('.clone-btn');
      if (lClone) lClone.addEventListener('click', e => { e.stopPropagation(); spawnLogicNode(ltype, n.id); });
      el.querySelector('.pwr-btn').addEventListener('click', e => {
        e.stopPropagation();
        if (ltype === 'toll') openTollPatchbay(n.id);
        else openLogicInspector(n.id);
      });
      el.querySelector('.node-del').addEventListener('click', e => { e.stopPropagation(); removeNode(n.id); });
      el.addEventListener('dblclick', e => {
        e.stopPropagation();
        if (ltype === 'toll') openTollPatchbay(n.id);
        else openLogicInspector(n.id);
      });
      el.addEventListener('contextmenu', e => {
        e.preventDefault(); e.stopPropagation();
        if (ltype === 'toll') openTollPatchbay(n.id);
        else openLogicContextMenu(e, n.id);
      });
      el.addEventListener('mousedown', e => {
        if (e.button !== 0 || e.target.closest('.port, button')) return;
        e.stopPropagation();
        stateEpoch++;
        const wPos = screenToWorld(e.clientX, e.clientY);
        draggingNode = n;
        dragOffX = wPos.x - (Number(n.x) || 0);
        dragOffY = wPos.y - (Number(n.y) || 0);
      });
      el.addEventListener('mouseenter', () => { if (wiringFrom && wiringFrom !== n.id) el.classList.add('wire-target'); });
      el.addEventListener('mouseleave', () => el.classList.remove('wire-target'));
      el.addEventListener('mouseup', async e => { if (wiringFrom && wiringFrom !== n.id) { e.stopPropagation(); await completeWireConnection(n.id); } });
      el.querySelector('.port.out').addEventListener('mousedown', e => {
        e.preventDefault(); e.stopPropagation(); stateEpoch++; draggingNode = null; wiringFrom = n.id;
        mousePos = screenToWorld(e.clientX, e.clientY); scheduleWireRender();
      });
      el.querySelector('.port.in').addEventListener('mouseup', async e => { if (wiringFrom) { e.stopPropagation(); await completeWireConnection(n.id); } });

      nodeElMap.set(n.id, el);
      viewport.appendChild(el);
      return;
    }

    const isLive = n.live !== false;
    const isErr = typeof n.sub === 'string' && n.sub.startsWith('ERR');
    const steps = stepMap[n.id];
    const stepLabel = steps ? '#' + steps.join(', #') : '#-';
    const brainName = getNodeBrain(n);
    const label = getNodeLabel(n);
    const mcpCount = Array.isArray(n.mcp_tools) ? n.mcp_tools.length : 0;
    const runSt = (liveRun.node_status || {})[n.id];

    const el = document.createElement('div');
    el.className = 'node'
      + (isLive ? '' : ' standby')
      + (runSt === 'working' ? ' working'
         : (runSt === 'approval' ? ' approval-glow'
            : (runSt === 'done' ? ' done-glow'
               : (runSt === 'error' ? ' err-glow' : ''))));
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
          <button class="clone-btn" title="Clone AI node">⧉ Clone</button>
          <span class="order-badge">${escapeHtml(stepLabel)}</span>
          ${(n.demo || n.is_clone) ? '<button class="node-del" title="Remove node">×</button>' : ''}
        </div>
      </div>
      <div class="nick-row">
        ${label ? `<span class="nick-tag">${escapeHtml(label)}</span>` : ''}
        <button class="nick-edit-btn" title="Set pipeline nickname">${label ? '✎' : '✎ Nickname'}</button>
      </div>
      <div class="work-wave">〰 working...</div>
      <div class="approval-wave">⏸ Approval needed...</div>
      <div class="node-title">${escapeHtml(n.title || '')}</div>
      <div class="node-sub-row">
        <span class="node-sub ${isLive ? 'is-live' : (isErr ? 'is-err' : '')}">${isLive ? '●' : '○'} ${escapeHtml(n.sub || (isLive ? 'LIVE' : 'STANDBY'))}</span>
        ${!n.demo && (n.kind === 'lmstudio' || n.kind === 'ollama' || n.kind === 'llamacpp_router')
          ? `<button class="pwr-btn">${isLive ? '■ Unload' : '⚡ Load'}</button>` : ''}
      </div>
      <div class="node-paths">
        <span class="mini-path ${brainName ? '' : 'empty-brain'}" title="Assign .md brain in Config">🧠 ${escapeHtml(brainName || 'ORDIX')}</span>
        <span class="ctx-pill" title="Per-node context limit (edit in Config)">${escapeHtml(formatCtxShort(n.context_limit))}</span>
        <button class="mcp-pill ${mcpCount ? '' : 'empty-mcp'}" title="Left-click to inspect or remove connected MCP tools">
          <span class="mcp-pill-lbl">MCP</span><span class="mcp-pill-cnt">${mcpCount}</span>
        </button>
      </div>
      <div class="port out" title="Drag wire to another node (or left port for self-loop)"></div>
    `;

    el.querySelector('.clone-btn')?.addEventListener('click', e => { e.stopPropagation(); cloneNode(n.id); });
    el.querySelector('.node-del')?.addEventListener('click', e => { e.stopPropagation(); removeNode(n.id); });
    el.querySelector('.nick-edit-btn')?.addEventListener('click', e => { e.stopPropagation(); startInlineNicknameEdit(n, el); });
    el.querySelector('.pwr-btn')?.addEventListener('click', e => { e.stopPropagation(); toggleModel(n.id); });
    el.querySelector('.mcp-pill')?.addEventListener('click', e => openMcpPopover(e, n.id));
    el.addEventListener('contextmenu', e => { e.preventDefault(); e.stopPropagation(); openNodeOutputModal(n.id); });
    el.addEventListener('mousedown', e => {
      if (e.button !== 0 || e.target.closest('.port, button, .nick-inp')) return;
      e.stopPropagation();
      stateEpoch++;
      const wPos = screenToWorld(e.clientX, e.clientY);
      draggingNode = n;
      dragOffX = wPos.x - (Number(n.x) || 0);
      dragOffY = wPos.y - (Number(n.y) || 0);
    });
    el.addEventListener('mouseenter', () => { if (wiringFrom && wiringFrom !== n.id) el.classList.add('wire-target'); });
    el.addEventListener('mouseleave', () => el.classList.remove('wire-target'));
    el.addEventListener('mouseup', async e => { if (wiringFrom && wiringFrom !== n.id) { e.stopPropagation(); await completeWireConnection(n.id); } });
    el.querySelector('.port.out').addEventListener('mousedown', e => {
      e.preventDefault(); e.stopPropagation(); stateEpoch++; draggingNode = null; wiringFrom = n.id;
      mousePos = screenToWorld(e.clientX, e.clientY); scheduleWireRender();
    });
    el.querySelector('.port.in').addEventListener('mouseup', async e => { if (wiringFrom) { e.stopPropagation(); await completeWireConnection(n.id); } });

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
  let defs = '', paths = '';
  const activeEdges = liveRun.active_edges || [];

  state.edges.forEach((ed, idx) => {
    const a = nodeElMap.get(ed.from), b = nodeElMap.get(ed.to);
    if (!a || !b) return;
    const x1 = a.offsetLeft + a.offsetWidth, y1 = a.offsetTop + a.offsetHeight / 2;
    const x2 = b.offsetLeft, y2 = b.offsetTop + b.offsetHeight / 2;
    const gid = `wg_${idx}`;
    const gx2 = (Math.abs(x2 - x1) < 1 && Math.abs(y2 - y1) < 1) ? x2 + 1 : x2;
    defs += `<linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${x1}" y1="${y1}" x2="${gx2}" y2="${y2}">
      <stop offset="0%" stop-color="#ff6b1a"/><stop offset="100%" stop-color="#ff2a85"/>
    </linearGradient>`;

    let d, mx, my;
    if (ed.from === ed.to) {
      const sameLoops = state.edges.filter((x, j) => j < idx && x.from === ed.from && x.to === ed.to).length;
      const arcLift = 52 + sameLoops * 24, topY = a.offsetTop;
      d = `M ${x1} ${y1} C ${x1 + 48} ${topY - arcLift}, ${x2 - 48} ${topY - arcLift}, ${x2} ${y2}`;
      mx = a.offsetLeft + a.offsetWidth / 2; my = topY - arcLift + 14;
    } else if (wireStyle === 'boxy') {
      if (x2 >= x1 + 24) {
        const midX = Math.round((x1 + x2) / 2);
        d = `M ${x1} ${y1} L ${midX} ${y1} L ${midX} ${y2} L ${x2} ${y2}`;
        mx = midX; my = (y1 + y2) / 2;
      } else {
        const detY = Math.min(a.offsetTop, b.offsetTop) - 28;
        d = `M ${x1} ${y1} L ${x1 + 24} ${y1} L ${x1 + 24} ${detY} L ${x2 - 24} ${detY} L ${x2 - 24} ${y2} L ${x2} ${y2}`;
        mx = (x1 + x2) / 2; my = detY;
      }
    } else {
      const dx = Math.max(50, Math.abs(x2 - x1) * 0.5);
      d = `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
      mx = (x1 + x2) / 2; my = (y1 + y2) / 2;
    }

    const label = escapeHtml(ed.id || String(idx + 1));
    const isMoving = activeEdges.includes(String(ed.id));
    paths += `<path class="wire-hit" fill="none" d="${d}" onclick="removeEdge(${idx})"></path>`;
    paths += `<path class="wire-path ${isMoving ? 'transferring' : ''}" fill="none" style="${isMoving ? '' : `stroke:url(#${gid});`}" d="${d}" onclick="removeEdge(${idx})"></path>`;
    paths += `<circle class="wire-label-bg" cx="${mx}" cy="${my}" r="11" onclick="removeEdge(${idx})"></circle>`;
    paths += `<text class="wire-label-txt" x="${mx}" y="${my}">${label}</text>`;
  });

  if (wiringFrom) {
    const a = nodeElMap.get(wiringFrom);
    if (a) {
      const x1 = a.offsetLeft + a.offsetWidth, y1 = a.offsetTop + a.offsetHeight / 2;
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
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ node })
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
    source_id: sourceId, is_clone: true, clone_label: `Clone #${existingClones + 1}`,
    nickname: '', brain: '', mcp_tools: [], max_tool_hops: src.max_tool_hops || 5,
    context_limit: src.context_limit || null,
    x: (Number(src.x) || 60) + 275, y: (Number(src.y) || 55) + 22
  };
  delete cloned.paths;
  state.nodes.push(cloned);
  lastRenderSignature = JSON.stringify(state);
  updateCounter();
  renderNodes();
  await syncStateToServer();
}

async function removeNode(nodeId) {
  if (activeMcpPopoverNodeId === nodeId) closeMcpPopover();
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

async function spawnDemo() {
  stateEpoch++;
  hasCenteredOnce = false;
  await fetch('/api/demo', { method: 'POST' });
  await refreshAll(true);
}

// Canvas pan / zoom / drag
wrap.addEventListener('mousedown', e => {
  const blocked = e.target.closest && e.target.closest('.node, .canvas-controls, .wire-hit, .wire-path, .wire-label-bg');
  if (e.button === 1 || (e.button === 0 && !blocked)) {
    e.preventDefault();
    closeMcpPopover();
    isPanning = true;
    panStartX = e.clientX - panX;
    panStartY = e.clientY - panY;
    wrap.classList.add('panning');
  }
});

wrap.addEventListener('wheel', e => {
  e.preventDefault();
  zoomAroundPoint(zoom * (e.deltaY < 0 ? 1.1 : 0.9), e.clientX, e.clientY);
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
    const el = nodeElMap.get(draggingNode.id);
    if (el) { el.style.left = draggingNode.x + 'px'; el.style.top = draggingNode.y + 'px'; }
    scheduleWireRender();
  } else if (wiringFrom) {
    mousePos = screenToWorld(e.clientX, e.clientY);
    scheduleWireRender();
  }
});

window.addEventListener('mouseup', async () => {
  if (isPanning) { isPanning = false; wrap.classList.remove('panning'); }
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
  draggingNode = null; isPanning = false; wiringFrom = null;
  wrap.classList.remove('panning');
  clearWireTargetHighlights();
});

async function refreshAll(forceRender = false) {
  if (draggingNode || wiringFrom || isPanning || isSyncing) return;
  if (document.activeElement && document.activeElement.classList.contains('nick-inp')) return;
  const reqEpoch = stateEpoch;
  try {
    const res = await fetch('/api/scan');
    if (!res.ok) return;
    const data = await res.json();
    document.getElementById('gpu-stat').textContent = data.gpu;
    if (draggingNode || wiringFrom || isPanning || isSyncing || reqEpoch !== stateEpoch) return;

    const posMap = {};
    state.nodes.forEach(n => { posMap[n.id] = { x: n.x, y: n.y }; });
    data.state.nodes.forEach(n => {
      if (posMap[n.id]) { n.x = posMap[n.id].x; n.y = posMap[n.id].y; }
    });

    const sig = JSON.stringify(data.state);
    state = data.state;
    updateCounter();
    if (forceRender || sig !== lastRenderSignature) {
      lastRenderSignature = sig;
      renderNodes();
      if (activeMcpPopoverNodeId) renderMcpPopover();
    }
  } catch (e) {}
}

// ---------------------------------------------------------------------------
// Modals: Node Output, Toll Patchbay, Log & Ledger Inspector (No Bleed)
// ---------------------------------------------------------------------------

function resetLogicModalShell(title, pill, showInspectorChrome) {
  document.getElementById('logic-modal').classList.add('open');
  document.getElementById('lm-title').textContent = title;
  document.getElementById('lm-store-pill').textContent = pill;
  document.getElementById('lm-prompt-box').style.display = 'none';
  document.getElementById('lm-prompt-toggle').style.display = showInspectorChrome ? 'inline-block' : 'none';
  document.getElementById('lm-commits-toggle').style.display = 'none';
  document.getElementById('lm-commits-drawer').classList.remove('open');
  document.getElementById('lm-pager-bar').style.display = 'none';
  document.getElementById('lm-footer').style.display = showInspectorChrome ? 'flex' : 'none';
  document.getElementById('lm-content-area').innerHTML = '';
}

function closeLogicModal() {
  modalReqSeq++;
  activeLogicNodeId = null;
  activeLogicState = null;
  document.getElementById('logic-modal').classList.remove('open');
}

function openNodeOutputModal(nodeId) {
  modalReqSeq++;
  activeLogicNodeId = null;
  const n = state.nodes.find(x => x.id === nodeId);
  if (!n) return;
  const out = (liveRun.node_outputs || {})[nodeId] || '(No output recorded for this node in the current run yet.)';
  resetLogicModalShell(`📤 Current Output: ${getNodeLabel(n) || n.title}`, (liveRun.node_status || {})[nodeId] || 'idle', false);
  document.getElementById('lm-content-area').innerHTML =
    `<pre style="margin:0;flex:1;overflow:auto;background:var(--surface-deep);border:1px solid var(--border);border-radius:8px;padding:12px;font-family:Consolas,monospace;font-size:12px;white-space:pre-wrap;">${escapeHtml(out)}</pre>`;
}

function openTollPatchbay(nodeId) {
  modalReqSeq++;
  activeLogicNodeId = nodeId;
  tollSelectedIn = null;
  resetLogicModalShell('⦸ Toll Patchbay', '...', false);
  renderTollPatchbay();
}

function formatPatchbayNode(n) {
  const icon = n.kind === 'logic' ? (n.logic_type === 'ledger' ? '☑ ' : '📄 ') : '● ';
  return icon + (getNodeLabel(n) || n.title || n.id);
}

function renderTollPatchbay() {
  const node = state.nodes.find(n => n.id === activeLogicNodeId);
  if (!node) return;
  const routes = (node.config && node.config.routes) || {};
  const inNodes = state.edges.filter(e => e.to === node.id).map(e => state.nodes.find(n => n.id === e.from)).filter(Boolean);
  const outNodes = state.edges.filter(e => e.from === node.id).map(e => state.nodes.find(n => n.id === e.to)).filter(Boolean);

  document.getElementById('lm-title').textContent = `⦸ Toll Patchbay: ${node.nickname || 'Toll'}`;
  document.getElementById('lm-store-pill').textContent = `${inNodes.length} IN → ${outNodes.length} OUT`;

  const rowH = 44;
  const svgH = Math.max(120, Math.max(inNodes.length, outNodes.length) * rowH + 20);
  let wiresSvg = '';
  inNodes.forEach((inN, i) => {
    const targets = routes[inN.id] || [];
    const y1 = i * rowH + 22;
    outNodes.forEach((outN, j) => {
      if (targets.includes(outN.id)) {
        wiresSvg += `<line x1="0" y1="${y1}" x2="180" y2="${j * rowH + 22}" stroke="var(--logic-accent)" stroke-width="2.5" />`;
      }
    });
  });

  document.getElementById('lm-content-area').innerHTML = `
    <div style="font-size:11.5px;color:var(--muted);">Click an <b>INPUT</b> node (Model, Log, or Ledger), then click an <b>OUTPUT</b> node to toggle a wire. Leave all unmapped to broadcast every input once <b>n = q</b>.</div>
    <div style="display:grid;grid-template-columns:1fr 180px 1fr;gap:8px;align-items:start;margin-top:8px;">
      <div style="display:flex;flex-direction:column;gap:8px;">
        <div style="font-size:11px;font-weight:800;color:var(--orange);">INPUTS (q = ${inNodes.length})</div>
        ${inNodes.map(n => `
          <button class="btn-sm" style="text-align:left;${tollSelectedIn === n.id ? 'border-color:var(--orange);color:var(--orange);' : ''}"
            onclick="tollSelectedIn='${n.id}';renderTollPatchbay()">${escapeHtml(formatPatchbayNode(n))}</button>
        `).join('') || '<span style="font-size:11px;color:var(--muted);">Wire models or logs into Toll IN</span>'}
      </div>
      <svg width="180" height="${svgH}" style="margin-top:20px;">${wiresSvg}</svg>
      <div style="display:flex;flex-direction:column;gap:8px;">
        <div style="font-size:11px;font-weight:800;color:var(--green);">OUTPUTS (${outNodes.length})</div>
        ${outNodes.map(n => `
          <button class="btn-sm" style="text-align:left;" onclick="toggleTollRoute('${n.id}')">○ ${escapeHtml(getNodeLabel(n) || n.title)}</button>
        `).join('') || '<span style="font-size:11px;color:var(--muted);">Wire models from Toll OUT</span>'}
      </div>
    </div>
  `;
}

async function toggleTollRoute(outId) {
  if (!tollSelectedIn) return;
  const node = state.nodes.find(n => n.id === activeLogicNodeId);
  if (!node) return;
  const routes = JSON.parse(JSON.stringify((node.config && node.config.routes) || {}));
  const cur = new Set(routes[tollSelectedIn] || []);
  if (cur.has(outId)) cur.delete(outId); else cur.add(outId);
  routes[tollSelectedIn] = [...cur];
  await updateActiveLogic({ action: 'config', routes });
}

async function openLogicInspector(nodeId, openPrompt = false) {
  const reqId = ++modalReqSeq;
  activeLogicNodeId = nodeId;
  activeLogicState = null;
  resetLogicModalShell('Loading Logic Node...', '...', true);
  document.getElementById('lm-prompt-box').style.display = openPrompt ? 'flex' : 'none';
  document.getElementById('lm-content-area').innerHTML = '<div style="color:var(--muted);font-size:12px;padding:12px;">Loading...</div>';
  await refreshLogicInspector(reqId);
}

function togglePromptArea() {
  const box = document.getElementById('lm-prompt-box');
  box.style.display = box.style.display === 'flex' ? 'none' : 'flex';
}

function toggleCommitsDrawer() {
  document.getElementById('lm-commits-drawer').classList.toggle('open');
}

async function refreshLogicInspector(reqId = modalReqSeq) {
  const node = state.nodes.find(n => n.id === activeLogicNodeId);
  if (!node || node.logic_type === 'toll') return;
  const cfg = node.config || {};
  const ltype = node.logic_type || 'log';
  const resp = await fetch(`/api/logic/state?type=${encodeURIComponent(ltype)}&store_id=${encodeURIComponent(cfg.store_id)}&node_id=${encodeURIComponent(node.id)}`);
  if (!resp.ok || reqId !== modalReqSeq || activeLogicNodeId !== node.id) return;
  activeLogicState = await resp.json();
  if (reqId !== modalReqSeq || activeLogicNodeId !== node.id) return;

  document.getElementById('lm-title').textContent = `${ltype === 'ledger' ? '☑ Ledger' : '📄 Log'}: ${node.nickname || node.title}`;
  document.getElementById('lm-store-pill').textContent = `${cfg.store_id}.md`;
  document.getElementById('lm-prompt-inp').value = cfg.prompt || '';
  document.getElementById('lm-prompt-toggle').style.display = 'inline-block';
  document.getElementById('lm-commits-toggle').style.display = ltype === 'log' ? 'inline-block' : 'none';
  document.getElementById('lm-footer').style.display = 'flex';

  const pBtn = document.getElementById('lm-persist-btn');
  if (ltype === 'log') {
    pBtn.textContent = cfg.persistent ? '● Persistent: ON' : '○ Persistent: OFF';
  } else {
    const mode = cfg.persistent || 'off';
    pBtn.textContent = `Persistent: ${mode === 'keep_all' ? 'KEEP ALL' : (mode === 'reset_ticks' ? 'RESET TICKS' : 'OFF')}`;
  }

  const contentEl = document.getElementById('lm-content-area');
  const pagerEl = document.getElementById('lm-pager-bar');

  if (ltype === 'log') {
    const win = activeLogicState.window || {};
    const blocks = win.blocks || [];
    contentEl.innerHTML = blocks.length
      ? `<pre style="margin:0;flex:1;overflow:auto;background:var(--surface-deep);border:1px solid var(--border);border-radius:8px;padding:10px;font-family:Consolas,monospace;font-size:12px;white-space:pre-wrap;">${escapeHtml(win.text || '')}</pre>`
      : `<div style="color:var(--muted);font-size:12px;padding:16px;background:var(--surface-deep);border-radius:8px;">Log is empty. Wire a model IN to start committing attributed blocks here.</div>`;

    const wCfg = cfg.window || { mode: 'rolling_tail', max_tokens: 3000, cursor_block: 0 };
    pagerEl.style.display = 'flex';
    pagerEl.innerHTML = `
      <div style="display:flex;align-items:center;gap:6px;">
        <button class="btn-sm" onclick="stepLogWindow(-1)">◄ Prev</button>
        <span>Blocks ${win.start_block || 0}–${win.end_block || 0} / ${win.total_blocks || 0} (${win.window_tokens || 0}/${win.max_tokens || 3000} tok)</span>
        <button class="btn-sm" onclick="stepLogWindow(1)">Next ►</button>
      </div>
      <div style="display:flex;align-items:center;gap:6px;">
        <button class="btn-sm" onclick="toggleLogWindowMode()">Mode: ${wCfg.mode === 'cursor_sweep' ? 'Cursor Sweep' : 'Rolling Tail'}</button>
        ${[2000, 3000, 4000].map(t => `<button class="btn-sm" style="${(wCfg.max_tokens || 3000) === t ? 'border-color:var(--logic-accent);color:var(--logic-accent);' : ''}" onclick="setLogBudget(${t})">${t / 1000}k</button>`).join('')}
      </div>
    `;

    const drawer = document.getElementById('lm-commits-drawer');
    const commits = activeLogicState.commits || [];
    drawer.innerHTML = `<div style="font-size:11px;font-weight:800;color:var(--logic-accent);">COMMITS (${commits.length})</div>` + (commits.length
      ? commits.slice().reverse().map(c => `
          <div class="commit-item">
            <div style="color:var(--orange);font-weight:800;">${escapeHtml(c.id)} • ${escapeHtml(c.model)}</div>
            <div style="color:var(--muted);font-size:10px;">${c.tokens} tok</div>
            <div style="margin-top:4px;white-space:pre-wrap;max-height:70px;overflow:hidden;">${escapeHtml(c.content.slice(0, 140))}</div>
          </div>
        `).join('')
      : '<div style="font-size:11px;color:var(--muted);">No commits yet.</div>');
  } else {
    pagerEl.style.display = 'none';
    const items = activeLogicState.items || [];
    contentEl.innerHTML = `
      <div class="dl-row">
        <input type="text" id="ledger-add-inp" placeholder="Add checkpoint (or prefix 'PIN:' for sticky connector)..." onkeydown="if(event.key==='Enter') addManualLedgerItem()">
        <button class="btn-run" onclick="addManualLedgerItem()">+ Add</button>
      </div>
      <div style="display:flex;flex-direction:column;gap:6px;overflow-y:auto;flex:1;">
        ${items.length ? items.map(it => `
          <div class="ledger-row ${it.checked ? 'done' : ''}">
            <label style="display:flex;align-items:center;gap:8px;cursor:pointer;flex:1;">
              ${it.kind === 'connector'
                ? '<span>📌</span>'
                : `<input type="checkbox" ${it.checked ? 'checked' : ''} onchange="toggleLedgerCheck('${escapeHtml(it.id)}', this.checked)">`}
              <span><b style="color:var(--logic-accent);">[${escapeHtml(it.id)}]</b> ${escapeHtml(it.text)}</span>
            </label>
            <span style="font-size:10.5px;font-family:Consolas,monospace;color:var(--muted);">
              ${escapeHtml(it.ticked_by ? '✓ ' + it.ticked_by : 'by ' + (it.added_by || 'user'))}
            </span>
            <button class="node-del" onclick="deleteLedgerItem('${escapeHtml(it.id)}')">×</button>
          </div>
        `).join('') : '<div style="color:var(--muted);font-size:12px;padding:12px;">No connectors or checkpoints yet.</div>'}
      </div>
    `;
  }
}

async function updateActiveLogic(payload) {
  const resp = await fetch('/api/logic/update', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ node_id: activeLogicNodeId, ...payload })
  });
  if (!resp.ok) return;
  const d = await resp.json();
  if (d.node) {
    const idx = state.nodes.findIndex(n => n.id === d.node.id);
    if (idx >= 0) state.nodes[idx] = d.node;
    lastRenderSignature = JSON.stringify(state);
    renderNodes();
    if (d.node.logic_type === 'toll') {
      renderTollPatchbay();
      return;
    }
  }
  await refreshLogicInspector(modalReqSeq);
}

function saveLogicPrompt() { updateActiveLogic({ action: 'config', prompt: document.getElementById('lm-prompt-inp').value }); }
function clearActiveLogicStore() { updateActiveLogic({ action: 'clear' }); }
function cloneActiveLogicNode() {
  const n = state.nodes.find(x => x.id === activeLogicNodeId);
  if (n) spawnLogicNode(n.logic_type, n.id);
}
function cycleLogicPersistent() {
  const n = state.nodes.find(x => x.id === activeLogicNodeId);
  if (!n) return;
  const cfg = n.config || {};
  if (n.logic_type === 'log') {
    updateActiveLogic({ action: 'config', persistent: !cfg.persistent });
  } else {
    const order = ['off', 'reset_ticks', 'keep_all'];
    updateActiveLogic({ action: 'config', persistent: order[(order.indexOf(cfg.persistent || 'off') + 1) % order.length] });
  }
}
function toggleLogWindowMode() {
  const n = state.nodes.find(x => x.id === activeLogicNodeId);
  const w = (n && n.config && n.config.window) || {};
  updateActiveLogic({ action: 'config', window: { mode: w.mode === 'cursor_sweep' ? 'rolling_tail' : 'cursor_sweep', cursor_block: 0 } });
}
function setLogBudget(tok) { updateActiveLogic({ action: 'config', window: { max_tokens: tok } }); }
function stepLogWindow(dir) {
  const n = state.nodes.find(x => x.id === activeLogicNodeId);
  const w = (n && n.config && n.config.window) || {};
  const total = (activeLogicState && activeLogicState.window && activeLogicState.window.total_blocks) || 1;
  const cur = Math.max(0, Math.min(total - 1, (w.cursor_block || 0) + dir));
  updateActiveLogic({ action: 'config', window: { mode: 'cursor_sweep', cursor_block: cur } });
}
function addManualLedgerItem() {
  const inp = document.getElementById('ledger-add-inp');
  if (inp && inp.value.trim()) updateActiveLogic({ action: 'add_item', text: inp.value.trim() });
}
function toggleLedgerCheck(id, checked) { updateActiveLogic({ action: 'toggle_item', item_id: id, checked }); }
function deleteLedgerItem(id) { updateActiveLogic({ action: 'delete_item', item_id: id }); }
async function downloadActiveLogicMd(target) {
  if (!activeLogicState) return;
  const fname = `${activeLogicState.store_id || 'ordix_logic'}.md`;
  const r = await fetch('/api/download', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ filename: fname, content: activeLogicState.md_text || '', target })
  });
  const d = await r.json();
  if (d.ok) alert(`Saved to: ${d.path}`);
}

// ---------------------------------------------------------------------------
// Nodes Dropdown & Context Menu
// ---------------------------------------------------------------------------

async function toggleNodesMenu(e) {
  e.stopPropagation();
  closeMcpPopover();
  const dd = document.getElementById('nodes-dropdown');
  const willOpen = !dd.classList.contains('open');
  dd.classList.toggle('open', willOpen);
  if (willOpen) {
    try {
      const r = await fetch('/api/logic/catalog');
      const d = await r.json();
      logicCatalog = d.nodes || [];
    } catch (err) {}
    const inp = document.getElementById('nodes-search-inp');
    inp.value = '';
    renderNodesMenu('');
    inp.focus();
  }
}

function renderNodesMenu(q) {
  const list = document.getElementById('nodes-menu-list');
  const term = (q || '').trim().toLowerCase();
  const items = logicCatalog.filter(n =>
    !term || n.title.toLowerCase().includes(term) || (n.description || '').toLowerCase().includes(term)
  );
  list.innerHTML = items.length ? items.map(item => `
    <button class="node-menu-item" onclick="spawnLogicNode('${escapeHtml(item.logic_type)}')">
      <div class="nm-title">${item.logic_type === 'toll' ? '⦸' : (item.logic_type === 'ledger' ? '☑' : '📄')} ${escapeHtml(item.title)}</div>
      <div class="nm-desc">${escapeHtml(item.description || '')}</div>
    </button>
  `).join('') : '<div style="font-size:11px;color:var(--muted);padding:8px;">No matching nodes.</div>';
}

async function spawnLogicNode(logicType, cloneFromId = null) {
  document.getElementById('nodes-dropdown').classList.remove('open');
  stateEpoch++;
  const rect = wrap.getBoundingClientRect();
  const center = screenToWorld(rect.left + rect.width / 2, rect.top + rect.height / 2);
  const resp = await fetch('/api/logic/spawn', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      logic_type: logicType, clone_from_id: cloneFromId,
      x: cloneFromId ? null : Math.round(center.x - 110),
      y: cloneFromId ? null : Math.round(center.y - 60)
    })
  });
  if (resp.ok) {
    const d = await resp.json();
    if (d.state) {
      state = d.state;
      lastRenderSignature = JSON.stringify(state);
      updateCounter();
      renderNodes();
    }
  }
}

function openLogicContextMenu(e, nodeId) {
  closeMcpPopover();
  const n = state.nodes.find(x => x.id === nodeId);
  if (!n) return;
  const menu = document.getElementById('node-ctx-menu');
  menu.style.left = Math.min(e.clientX, window.innerWidth - 210) + 'px';
  menu.style.top = Math.min(e.clientY, window.innerHeight - 180) + 'px';
  menu.innerHTML = `
    <button class="ctx-item" onclick="closeCtxMenu(); openLogicInspector('${n.id}', true)">✎ Set Extraction Prompt</button>
    <button class="ctx-item" onclick="closeCtxMenu(); openLogicInspector('${n.id}', false)">↗ Open Inspector</button>
    <button class="ctx-item" onclick="closeCtxMenu(); spawnLogicNode('${escapeHtml(n.logic_type)}', '${n.id}')">⧉ Create Clone (Shared .md)</button>
    <button class="ctx-item danger" onclick="closeCtxMenu(); removeNode('${n.id}')">× Delete Node</button>
  `;
  menu.classList.add('open');
}

function closeCtxMenu() { document.getElementById('node-ctx-menu').classList.remove('open'); }
window.addEventListener('click', () => {
  document.getElementById('nodes-dropdown')?.classList.remove('open');
  closeCtxMenu();
  closeMcpPopover();
});
window.addEventListener('keydown', e => {
  if (e.key === 'Escape') { closeMcpPopover(); closeCtxMenu(); }
});

// ---------------------------------------------------------------------------
// Mirrored Chat Drawer & Live SSE Stream
// ---------------------------------------------------------------------------

async function loadMirroredHistory(force = false) {
  const feed = document.getElementById('home-chat-feed');
  if (!feed || (isLoadingHomeHistory && !force)) return;
  let cid = liveRun.chat_id || activeHomeChatId;
  if (!force && cid && cid === lastLoadedHomeChatId && feed.dataset.rendered === '1') return;
  isLoadingHomeHistory = true;
  try {
    if (!cid) {
      const r = await fetch('/api/chats');
      const d = r.ok ? await r.json() : {};
      cid = (d.chats && d.chats[0] && d.chats[0].id) || '';
    }
    lastLoadedHomeChatId = cid;
    let html = '';
    if (cid) {
      const r = await fetch('/api/chats/' + encodeURIComponent(cid));
      const d = r.ok ? await r.json() : {};
      ((d.chat && d.chat.messages) || []).slice(-6).forEach(m => {
        html += `<div class="hc-msg ${m.role === 'user' ? 'user' : 'bot'}">${escapeHtml(m.text || '')}</div>`;
      });
    }
    feed.innerHTML = html || '<div style="color:var(--muted);font-size:11.5px;">Mirrored chat ready — send a prompt below or from the Chat tab.</div>';
    feed.dataset.rendered = '1';
    feed.scrollTop = feed.scrollHeight;
  } finally {
    isLoadingHomeHistory = false;
  }
}

function updateMirroredLiveBubble() {
  const feed = document.getElementById('home-chat-feed');
  if (!feed) return;
  let liveWrap = document.getElementById('home-live-turn');
  if (liveRun.status !== 'running') {
    if (liveWrap) liveWrap.remove();
    return;
  }
  if (!liveWrap) {
    liveWrap = document.createElement('div');
    liveWrap.id = 'home-live-turn';
    liveWrap.style.cssText = 'display:flex;flex-direction:column;gap:6px;';
    liveWrap.innerHTML = `<div class="hc-msg user" id="home-live-u"></div><div class="hc-msg bot" id="home-live-b"></div>`;
    feed.appendChild(liveWrap);
  }
  document.getElementById('home-live-u').textContent = liveRun.prompt || '';
  document.getElementById('home-live-b').textContent = liveRun.current_output || liveRun.status_text || 'Working...';
  feed.scrollTop = feed.scrollHeight;
}

async function runPipeline() {
  const inp = document.getElementById('pipe-input');
  const text = inp.value.trim();
  if (!text) return;
  inp.value = '';
  const chatId = activeHomeChatId || ('chat_' + Date.now());
  activeHomeChatId = chatId;
  localStorage.setItem('ordix_active_chat_id', chatId);
  await fetch('/api/runs/start', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt: text, chat_id: chatId })
  });
}

(function initHomeChatResize() {
  const bar = document.getElementById('home-chat-resizer');
  const drawer = document.getElementById('home-chat-drawer');
  let dragging = false, startY = 0, startH = 0;
  bar.addEventListener('mousedown', e => { dragging = true; startY = e.clientY; startH = drawer.offsetHeight; e.preventDefault(); });
  window.addEventListener('mousemove', e => {
    if (!dragging) return;
    drawer.style.height = Math.max(48, Math.min(window.innerHeight * 0.72, startH + (startY - e.clientY))) + 'px';
  });
  window.addEventListener('mouseup', () => { dragging = false; });
})();

// ---------------------------------------------------------------------------
// Hugging Face Downloader Modal
// ---------------------------------------------------------------------------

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
  const box = document.getElementById('hf-results');
  box.innerHTML = '<div style="font-size:12px;color:var(--orange);">Searching Hugging Face GGUF repos...</div>';
  try {
    const r = await fetch('/api/models/search?q=' + encodeURIComponent(q));
    const d = await r.json();
    if (typeof d.free_gb === 'number') document.getElementById('usb-free-badge').textContent = `USB Free: ${d.free_gb} GB`;
    if (!d.ok) { box.innerHTML = `<div style="font-size:12px;color:var(--pink);">Search error: ${escapeHtml(d.error || 'Failed')}</div>`; return; }
    if (!d.models.length) { box.innerHTML = '<div style="font-size:12px;color:var(--muted);">No GGUF repositories matched that query.</div>'; return; }
    box.innerHTML = d.models.map((m, idx) => `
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
    box.innerHTML = `<div style="font-size:12px;color:var(--pink);">Network error: ${escapeHtml(e)}</div>`;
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
    if (!d.ok || !d.files.length) { el.innerHTML = `<div style="font-size:11.5px;color:var(--pink);">${escapeHtml(d.error || 'No .gguf files found')}</div>`; return; }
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
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, filename })
  });
  const d = await r.json();
  if (!d.ok) { alert(d.error || 'Failed to start download'); return; }
  pollDownloads();
}

async function cancelDownload(id) {
  await fetch('/api/models/download_cancel', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id })
  });
  pollDownloads();
}

async function pollDownloads() {
  try {
    const r = await fetch('/api/models/downloads');
    if (!r.ok) return;
    const d = await r.json();
    if (typeof d.free_gb === 'number') document.getElementById('usb-free-badge').textContent = `USB Free: ${d.free_gb} GB`;
    const bar = document.getElementById('dl-jobs-bar');
    const jobs = d.jobs || [];
    if (!jobs.length) { bar.style.display = 'none'; return; }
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
            <span><b>${escapeHtml(j.filename)}</b> — <span style="color:${j.status === 'done' ? 'var(--green)' : (j.status === 'error' ? 'var(--pink)' : 'var(--orange)')};">${escapeHtml(statusTxt)}</span></span>
            ${j.status === 'downloading' ? `<button class="btn-sm" onclick="cancelDownload('${escapeHtml(j.id)}')">Cancel</button>` : ''}
          </div>
          <div class="dl-prog-track"><div class="dl-prog-fill" style="width:${j.pct || 0}%"></div></div>
        </div>
      `;
    }).join('');
    if (newlyFinished) refreshAll(true);
  } catch (e) {}
}

// ---------------------------------------------------------------------------
// Boot
// ---------------------------------------------------------------------------

ORDIX.applySavedAppearance().then(s => { wireStyle = s.wire_style || 'swirly'; scheduleWireRender(); });
fetchMcpCatalog();

ORDIX.connectRunStream(snap => {
  const prevStatus = liveRun.status;
  liveRun = snap;
  const isBusy = liveRun.status === 'running';
  const statusEl = document.getElementById('home-run-status');
  statusEl.textContent = liveRun.status_text || 'READY';
  statusEl.style.color = liveRun.pending_approval ? 'var(--mcp-accent)' : 'var(--orange)';
  document.getElementById('home-stop-btn').style.display = isBusy ? 'inline-block' : 'none';
  document.getElementById('run-btn').disabled = isBusy;

  renderApprovalBanner(liveRun.pending_approval);

  const visSig = JSON.stringify([liveRun.node_status, liveRun.active_edges, liveRun.toll_progress]);
  if (visSig !== lastVisualRunSig && !draggingNode && !wiringFrom) {
    lastVisualRunSig = visSig;
    applyLiveRunVisuals();
  }

  const finishedNow = liveRun.run_id && liveRun.run_id !== lastFinishedRunId && !isBusy && liveRun.status !== 'idle';
  if ((prevStatus === 'running' && !isBusy) || finishedNow) {
    lastFinishedRunId = liveRun.run_id;
    loadMirroredHistory(true);
    refreshAll(true);
  } else {
    loadMirroredHistory(false).then(updateMirroredLiveBubble);
  }
});

refreshAll(true);
setInterval(() => refreshAll(false), 4000);
