HOME_HTML = r"""<!DOCTYPE html>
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
  :root {
    --surface-deep: #14161b;
    --logic-accent: #00d4ff;
    --wire-flow: #38bdf8;
  }
  [data-theme="light"] {
    --bg: #f4f6fa;
    --panel: #ffffff;
    --card: #edf1f7;
    --surface-deep: #e2e8f2;
    --border: #cbd5e1;
    --text: #0f172a;
    --muted: #475569;
    --orange: #2563eb;
    --pink: #1e3a8a;
    --logic-accent: #e11d74;
    --green: #15803d;
    --wire-flow: #2563eb;
  }

  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; user-select: none; }
  body { margin: 0; background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; overflow: hidden; }

  header {
    height: 54px; background: var(--panel); border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 20px; position: relative;
  }
  .node.working {
    border-color: var(--orange) !important;
    animation: ordixWorkPulse 1.1s ease-in-out infinite;
  }
  .node.done-glow {
    border-color: var(--green) !important;
    box-shadow: 0 0 18px rgba(61, 220, 132, 0.38);
  }
  .node.err-glow {
    border-color: var(--pink) !important;
    box-shadow: 0 0 18px rgba(255, 42, 133, 0.45);
  }
  @keyframes ordixWorkPulse {
    0%, 100% { box-shadow: 0 0 8px rgba(255, 107, 26, 0.35); }
    50%      { box-shadow: 0 0 24px rgba(255, 107, 26, 0.78); }
  }
  .work-wave {
    font-size: 10px; font-family: Consolas, monospace; font-weight: 800;
    color: var(--orange); letter-spacing: 0.6px; margin-bottom: 4px;
  }
  .toll-badge {
    display: flex; align-items: center; justify-content: center;
    width: 44px; height: 44px; border-radius: 50%; margin: 4px auto 6px;
    border: 2px solid var(--logic-accent); background: var(--surface-deep);
    font-family: Consolas, monospace; font-weight: 800; font-size: 13px; color: var(--logic-accent);
  }
  .wire-path.transferring {
    stroke: var(--wire-flow) !important;
    stroke-width: 3.5;
    stroke-dasharray: 2 10;
    stroke-linecap: round;
    animation: wireDotsMove 0.55s linear infinite;
    filter: drop-shadow(0 0 6px var(--wire-flow));
  }
  @keyframes wireDotsMove {
    from { stroke-dashoffset: 24; }
    to   { stroke-dashoffset: 0; }
  }
  .home-chat-drawer {
    display: flex; flex-direction: column; background: var(--panel);
    border-top: 1px solid var(--border); height: 155px; min-height: 48px; max-height: 70vh;
  }
  .chat-resize-bar {
    height: 8px; cursor: ns-resize; background: var(--surface-deep);
    display: flex; align-items: center; justify-content: center; border-bottom: 1px solid var(--border);
  }
  .chat-resize-bar::after { content: ""; width: 46px; height: 3px; border-radius: 99px; background: var(--border); }
  .chat-resize-bar:hover::after { background: var(--orange); }
  .home-chat-feed {
    flex: 1; overflow-y: auto; padding: 8px 16px; display: flex; flex-direction: column; gap: 6px;
    font-size: 12.5px; user-select: text;
  }
  .hc-msg { padding: 6px 10px; border-radius: 7px; border: 1px solid var(--border); max-width: 85%; white-space: pre-wrap; word-break: break-word; }
  .hc-msg.user { align-self: flex-end; border-color: var(--orange); background: rgba(255,107,26,0.12); }
  .hc-msg.bot  { align-self: flex-start; background: var(--card); }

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
    background: var(--surface-deep); border: 1px solid var(--border); color: var(--muted);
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
    width: 155px; background: var(--surface-deep); border: 1px solid var(--orange); color: var(--text);
    padding: 2px 6px; border-radius: 5px; font-size: 11px; font-family: Consolas, monospace;
    outline: none; user-select: text;
  }
  .mini-path.empty-brain {
    border-style: dashed; border-color: var(--border); color: var(--muted);
  }


  .modal-body { padding: 14px 16px; overflow-y: auto; flex: 1; display: flex; flex-direction: column; gap: 12px; user-select: text; }
  .dl-row { display: flex; gap: 8px; }
  .dl-row input {
    flex: 1; background: var(--surface-deep); border: 1px solid var(--border); color: var(--text);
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
    border-top: 1px solid var(--border); background: var(--surface-deep); padding: 10px 16px;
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
    height: 42px; background: var(--surface-deep); border-bottom: 1px solid var(--border);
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
    background: var(--surface-deep); border: 1px solid var(--border); color: var(--muted);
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
    background: var(--surface-deep); border: 1px solid var(--border); color: var(--text);
    font-size: 10px; font-weight: 700; padding: 2px 7px; border-radius: 5px; cursor: pointer; white-space: nowrap;
  }
  .pwr-btn:hover { border-color: var(--orange); color: var(--orange); }
  .node-paths { margin-top: 6px; display: flex; flex-wrap: wrap; gap: 4px; }
  .mini-path {
    font-size: 10px; font-family: Consolas, monospace; font-weight: 700;
    background: var(--surface-deep); border: 1px solid var(--orange); color: var(--orange);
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
    max-height: 165px; overflow-y: auto; background: var(--surface-deep); border-top: 1px solid var(--border);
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
    /* Searchable Nodes Menu */
  .nodes-menu-wrap { position: relative; }
  .nodes-dropdown {
    display: none; position: absolute; right: 0; top: 34px; width: 250px; max-height: 320px;
    background: var(--panel); border: 1.5px solid var(--logic-accent); border-radius: 9px;
    box-shadow: 0 12px 28px rgba(0,0,0,0.7); z-index: 40; flex-direction: column; overflow: hidden;
  }
  .nodes-dropdown.open { display: flex; }
  .nodes-search {
    width: 100%; background: var(--surface-deep); border: none; border-bottom: 1px solid var(--border);
    color: var(--text); padding: 8px 10px; font-size: 12px; font-family: Consolas, monospace;
    outline: none; user-select: text;
  }
  .nodes-list { overflow-y: auto; max-height: 265px; padding: 6px; display: flex; flex-direction: column; gap: 6px; }
  .node-menu-item {
    background: var(--card); border: 1px solid var(--border); border-radius: 7px; padding: 8px 10px;
    cursor: pointer; text-align: left; color: var(--text); transition: 0.12s;
  }
  .node-menu-item:hover { border-color: var(--logic-accent); background: rgba(0, 212, 255, 0.08); }
  .node-menu-item .nm-title { font-size: 12.5px; font-weight: 800; color: var(--logic-accent); }
  .node-menu-item .nm-desc { font-size: 10.5px; color: var(--muted); margin-top: 2px; line-height: 1.3; }

  /* Logic Node Card Styling */
  .node.logic-node { border-color: var(--logic-accent); box-shadow: 0 8px 22px rgba(0, 212, 255, 0.14); }
  .node.logic-node .node-tag { color: var(--logic-accent); background: rgba(0, 212, 255, 0.14); }
  .node.logic-node .port { border-color: var(--logic-accent); }
  .logic-pill {
    font-size: 10px; font-family: Consolas, monospace; font-weight: 700;
    background: var(--surface-deep); border: 1px solid var(--logic-accent); color: var(--logic-accent);
    padding: 1px 6px; border-radius: 999px;
  }

  /* Right-Click Context Menu */
  .ctx-menu {
    display: none; position: fixed; z-index: 120; min-width: 190px;
    background: var(--panel); border: 1.5px solid var(--logic-accent); border-radius: 8px;
    padding: 5px; box-shadow: 0 12px 28px rgba(0,0,0,0.75); flex-direction: column; gap: 3px;
  }
  .ctx-menu.open { display: flex; }
  .ctx-item {
    background: transparent; border: none; color: var(--text); text-align: left;
    padding: 6px 10px; border-radius: 5px; font-size: 12px; font-weight: 600; cursor: pointer;
  }
  .ctx-item:hover { background: var(--card); color: var(--logic-accent); }
  .ctx-item.danger:hover { color: var(--pink); }

  /* Log & Ledger Inspector Split Layout */
  .logic-split { display: flex; gap: 12px; flex: 1; min-height: 290px; overflow: hidden; }
  .logic-main { flex: 1; display: flex; flex-direction: column; gap: 8px; min-width: 0; }
  .commits-drawer {
    width: 245px; background: var(--surface-deep); border: 1px solid var(--border); border-radius: 8px;
    padding: 8px; overflow-y: auto; display: none; flex-direction: column; gap: 7px;
  }
  .commits-drawer.open { display: flex; }
  .commit-item {
    background: var(--card); border: 1px solid var(--border); border-left: 3px solid var(--logic-accent);
    border-radius: 6px; padding: 6px 8px; font-family: Consolas, monospace; font-size: 11px;
  }
  .pager-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
    background: var(--surface-deep); border: 1px solid var(--border); border-radius: 7px; padding: 6px 10px;
    font-family: Consolas, monospace; font-size: 11px;
  }
  .ledger-row {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    background: var(--card); border: 1px solid var(--border); border-radius: 7px; padding: 7px 10px; font-size: 12px;
  }
  .ledger-row.done { opacity: 0.65; text-decoration: line-through; }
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
         <div class="nodes-menu-wrap">
          <button class="btn-sm" style="border-color:var(--logic-accent);color:var(--logic-accent);" onclick="toggleNodesMenu(event)">❖ Nodes ▾</button>
          <div class="nodes-dropdown" id="nodes-dropdown" onclick="event.stopPropagation()">
            <input class="nodes-search" id="nodes-search-inp" placeholder="Search logic nodes..." oninput="renderNodesMenu(this.value)">
            <div class="nodes-list" id="nodes-menu-list"></div>
          </div>
        </div>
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

    <div class="home-chat-drawer" id="home-chat-drawer">
      <div class="chat-resize-bar" id="home-chat-resizer" title="Drag up to expand mirrored chat"></div>
      <div class="home-chat-feed" id="home-chat-feed"></div>
      <div class="io-bar" style="border-top:1px solid var(--border);">
        <span id="home-run-status" style="color:var(--orange);font-weight:800;font-size:11.5px;font-family:Consolas,monospace;">READY</span>
        <input id="pipe-input" placeholder="Send prompt to live pipeline (mirrors Chat tab)..." onkeydown="if(event.key==='Enter') runPipeline()">
        <button class="btn-sm" id="home-stop-btn" style="display:none;border-color:var(--pink);color:var(--pink);" onclick="fetch('/api/runs/stop',{method:'POST'})">⚡ Stop</button>
        <button class="btn-run" id="run-btn" onclick="runPipeline()">RUN ▶</button>
      </div>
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

<div class="ctx-menu" id="node-ctx-menu"></div>

<div class="modal-backdrop" id="logic-modal" onclick="if(event.target===this) closeLogicModal()">
  <div class="modal-box" style="width:840px; border-color:var(--logic-accent);">
    <div class="modal-hdr">
      <div style="display:flex; align-items:center; gap:8px;">
        <span id="lm-title" style="font-weight:800; color:var(--logic-accent);">Logic Node Inspector</span>
        <span class="stat-pill" id="lm-store-pill">store</span>
      </div>
      <div style="display:flex; align-items:center; gap:6px;">
        <button class="btn-sm" id="lm-prompt-toggle" onclick="togglePromptArea()">✎ Prompt</button>
        <button class="btn-sm" id="lm-commits-toggle" onclick="toggleCommitsDrawer()">⏱ Open Commits</button>
        <button class="btn-sm" onclick="closeLogicModal()">✕</button>
      </div>
    </div>

    <div class="modal-body">
      <div id="lm-prompt-box" style="display:none; flex-direction:column; gap:6px;">
        <label style="font-size:11px; color:var(--muted); font-family:Consolas,monospace;">
          Extraction Prompt (appended to upstream node's prompt when wired IN):
        </label>
        <div class="dl-row">
          <input type="text" id="lm-prompt-inp" placeholder="e.g. Add checkpoint of created functions & stats to log...">
          <button class="btn-run" onclick="saveLogicPrompt()">Save Prompt</button>
        </div>
      </div>

      <div class="logic-split">
        <div class="logic-main" id="lm-content-area"></div>
        <div class="commits-drawer" id="lm-commits-drawer"></div>
      </div>

      <div class="pager-bar" id="lm-pager-bar" style="display:none;"></div>
    </div>

    <div id="lm-footer" class="modal-hdr" style="border-top:1px solid var(--border); border-bottom:none;">
      <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
        <button class="btn-sm" onclick="cloneActiveLogicNode()">⧉ Create Clone</button>
        <button class="btn-sm" id="lm-persist-btn" onclick="cycleLogicPersistent()">Persistent: OFF</button>
        <button class="btn-sm" style="border-color:var(--pink);color:var(--pink);" onclick="clearActiveLogicStore()">Clear</button>
      </div>
      <div style="display:flex; align-items:center; gap:6px;">
        <button class="btn-sm" onclick="downloadActiveLogicMd('usb')">💾 Save to USB</button>
        <button class="btn-sm" style="border-color:var(--green);color:var(--green);" onclick="downloadActiveLogicMd('downloads')">⬇ Download .md</button>
      </div>
    </div>
  </div>
</div>


<script>
let wireStyle = 'swirly';
let liveRun = { status: 'idle', node_status: {}, node_outputs: {}, active_edges: [], toll_progress: {} };
let lastVisualRunSig = '';
let lastLoadedHomeChatId = '';
let activeHomeChatId = localStorage.getItem('ordix_active_chat_id') || '';
let tollSelectedIn = null;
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

async function applySavedAppearance() {
  try {
    const r = await fetch('/api/settings');
    if (!r.ok) return {};
    const d = await r.json();
    const s = d.settings || {};
    document.documentElement.dataset.theme = s.theme === 'light' ? 'light' : 'dark';
    return s;
  } catch (e) { return {}; }
}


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
  const models = state.nodes.filter(n => n.kind !== 'logic');
  const logicCount = state.nodes.length - models.length;
  const liveCount = models.filter(n => n.live !== false).length;
  document.getElementById('model-count').textContent =
    `${liveCount} Live / ${models.length} Model(s)` + (logicCount ? ` • ${logicCount} Logic` : '');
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
    if (n.kind === 'logic') {
      const cfg = n.config || {};
      const ltype = n.logic_type || 'log';
      const icon = ltype === 'toll' ? '⦸' : (ltype === 'ledger' ? '☑' : '📄');
      const persistOn = ltype === 'ledger' ? (cfg.persistent && cfg.persistent !== 'off') : Boolean(cfg.persistent);
      const tollQ = ltype === 'toll' ? state.edges.filter(e => e.to === n.id).length : 0;
      const tollN = ltype === 'toll' ? ((liveRun.toll_progress || {})[n.id]?.n || 0) : 0;
      const bodyHtml = ltype === 'toll'
        ? `<div class="toll-badge" title="Finished / Total Inputs">${tollN}/${tollQ}</div>
           <div class="node-sub" style="text-align:center;">Right-click to wire routing</div>`
        : `<div class="node-sub" style="margin-bottom:6px;">${escapeHtml(cfg.prompt ? cfg.prompt.slice(0, 56) : (ltype === 'ledger' ? 'Connectors & Checkpoints' : 'Rolling 2k–4k Window Log'))}</div>
           <div class="node-paths">
             <span class="logic-pill">${persistOn ? '● Persistent' : '○ Per-Run'}</span>
             ${ltype === 'log' ? `<span class="ctx-pill">${Math.round(((cfg.window || {}).max_tokens || 3000) / 1000 * 10) / 10}k win</span>` : ''}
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
        <div class="port out" title="Wire OUT to downstream model"></div>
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
        e.preventDefault();
        e.stopPropagation();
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

    const el = document.createElement('div');
    const runSt = (liveRun.node_status || {})[n.id];
    el.className = 'node'
      + (isLive ? '' : ' standby')
      + (runSt === 'working' ? ' working' : (runSt === 'done' ? ' done-glow' : (runSt === 'error' ? ' err-glow' : '')));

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
      ${runSt === 'working' ? '<div class="work-wave">〰 working...</div>' : ''}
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
    
    el.addEventListener('contextmenu', e => {
      e.preventDefault();
      e.stopPropagation();
      openNodeOutputModal(n.id);
    });

    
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
      mx = (x1 + x2) / 2;
      my = (y1 + y2) / 2;
    }
    const label = escapeHtml(ed.id || String(idx + 1));
    const isMoving = (liveRun.active_edges || []).includes(String(ed.id));

    paths += `<path class="wire-hit" fill="none" d="${d}" onclick="removeEdge(${idx})"></path>`;
    paths += `<path class="wire-path ${isMoving ? 'transferring' : ''}" fill="none" style="${isMoving ? '' : `stroke:url(#${gid});`}" d="${d}" onclick="removeEdge(${idx})"></path>`;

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

function openNodeOutputModal(nodeId) {
  const n = state.nodes.find(x => x.id === nodeId);
  if (!n) return;
  const out = (liveRun.node_outputs || {})[nodeId] || '(No output recorded for this node in the current run yet.)';
  document.getElementById('logic-modal').classList.add('open');
  document.getElementById('lm-title').textContent = `📤 Current Output: ${getNodeLabel(n) || n.title}`;
  document.getElementById('lm-store-pill').textContent = (liveRun.node_status || {})[nodeId] || 'idle';
  document.getElementById('lm-prompt-box').style.display = 'none';
  document.getElementById('lm-prompt-toggle').style.display = 'none';
  document.getElementById('lm-commits-toggle').style.display = 'none';
  document.getElementById('lm-pager-bar').style.display = 'none';
  document.getElementById('lm-footer').style.display = 'none';
  document.getElementById('lm-content-area').innerHTML =
    `<pre style="margin:0;flex:1;overflow:auto;background:var(--surface-deep);border:1px solid var(--border);border-radius:8px;padding:12px;font-family:Consolas,monospace;font-size:12px;white-space:pre-wrap;">${escapeHtml(out)}</pre>`;
}

function openTollPatchbay(nodeId) {
  activeLogicNodeId = nodeId;
  tollSelectedIn = null;
  document.getElementById('logic-modal').classList.add('open');
  document.getElementById('lm-prompt-box').style.display = 'none';
  document.getElementById('lm-prompt-toggle').style.display = 'none';
  document.getElementById('lm-commits-toggle').style.display = 'none';
  document.getElementById('lm-pager-bar').style.display = 'none';
  document.getElementById('lm-footer').style.display = 'none';
  renderTollPatchbay();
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
    <div style="font-size:11.5px;color:var(--muted);">Click an <b>INPUT</b> node, then click an <b>OUTPUT</b> node to toggle a wire. Leave all unmapped to broadcast every input once <b>n = q</b>.</div>
    <div style="display:grid;grid-template-columns:1fr 180px 1fr;gap:8px;align-items:start;margin-top:8px;">
      <div style="display:flex;flex-direction:column;gap:8px;">
        <div style="font-size:11px;font-weight:800;color:var(--orange);">INPUTS (q = ${inNodes.length})</div>
        ${inNodes.map(n => `
          <button class="btn-sm" style="text-align:left;${tollSelectedIn === n.id ? 'border-color:var(--orange);color:var(--orange);' : ''}"
            onclick="tollSelectedIn='${n.id}';renderTollPatchbay()">● ${escapeHtml(getNodeLabel(n) || n.title)}</button>
        `).join('') || '<span style="font-size:11px;color:var(--muted);">Wire models into Toll IN</span>'}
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
  renderTollPatchbay();
}

async function loadMirroredHistory(force = false) {
  const feed = document.getElementById('home-chat-feed');
  if (!feed) return;
  let cid = liveRun.chat_id || activeHomeChatId;
  if (!cid) {
    const r = await fetch('/api/chats');
    const d = r.ok ? await r.json() : {};
    cid = (d.chats && d.chats[0] && d.chats[0].id) || '';
  }
  if (!force && cid && cid === lastLoadedHomeChatId && feed.dataset.rendered === '1') return;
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
    liveWrap.innerHTML = `
      <div class="hc-msg user" id="home-live-u"></div>
      <div class="hc-msg bot" id="home-live-b"></div>`;
    feed.appendChild(liveWrap);
  }
  document.getElementById('home-live-u').textContent = liveRun.prompt || '';
  document.getElementById('home-live-b').textContent = liveRun.current_output || liveRun.status_text || 'Working...';
  feed.scrollTop = feed.scrollHeight;
}

function connectLiveRunStream() {
  const es = new EventSource('/api/runs/stream');
  es.onmessage = ev => {
    try {
      const prevStatus = liveRun.status;
      liveRun = JSON.parse(ev.data);
      const isBusy = liveRun.status === 'running';
      document.getElementById('home-run-status').textContent = liveRun.status_text || 'READY';
      document.getElementById('home-stop-btn').style.display = isBusy ? 'inline-block' : 'none';
      document.getElementById('run-btn').disabled = isBusy;

      // Only rebuild canvas DOM when node/wire/toll states actually change (keeps 60fps during token streaming)
      const visSig = JSON.stringify([liveRun.node_status, liveRun.active_edges, liveRun.toll_progress]);
      if (visSig !== lastVisualRunSig && !draggingNode && !wiringFrom) {
        lastVisualRunSig = visSig;
        renderNodes();
      }
      if (prevStatus === 'running' && !isBusy) {
        loadMirroredHistory(true);
        refreshAll(true);
      } else {
        loadMirroredHistory(false).then(updateMirroredLiveBubble);
      }
    } catch (e) {}
  };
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
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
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

applySavedAppearance().then(s => { wireStyle = s.wire_style || 'swirly'; renderWires(); });
connectLiveRunStream();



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
}let logicCatalog = [];
let activeLogicNodeId = null;
let activeLogicState = null;

async function toggleNodesMenu(e) {
  e.stopPropagation();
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
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      logic_type: logicType,
      clone_from_id: cloneFromId,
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
});

async function openLogicInspector(nodeId, openPrompt = false) {
  activeLogicNodeId = nodeId;
  document.getElementById('logic-modal').classList.add('open');
  document.getElementById('lm-prompt-box').style.display = openPrompt ? 'flex' : 'none';
  document.getElementById('lm-commits-drawer').classList.remove('open');
  await refreshLogicInspector();
}

function closeLogicModal() {
  activeLogicNodeId = null;
  document.getElementById('logic-modal').classList.remove('open');
}

function togglePromptArea() {
  const box = document.getElementById('lm-prompt-box');
  box.style.display = box.style.display === 'flex' ? 'none' : 'flex';
}

function toggleCommitsDrawer() {
  document.getElementById('lm-commits-drawer').classList.toggle('open');
}

async function refreshLogicInspector() {
  document.getElementById('lm-prompt-toggle').style.display = 'inline-block';
  const node = state.nodes.find(n => n.id === activeLogicNodeId);
  if (!node) return;
  const cfg = node.config || {};
  const ltype = node.logic_type || 'log';
  const resp = await fetch(`/api/logic/state?type=${encodeURIComponent(ltype)}&store_id=${encodeURIComponent(cfg.store_id)}&node_id=${encodeURIComponent(node.id)}`);
  if (!resp.ok) return;
  activeLogicState = await resp.json();

  document.getElementById('lm-title').textContent = `${ltype === 'ledger' ? '☑ Ledger' : '📄 Log'}: ${node.nickname || node.title}`;
  document.getElementById('lm-store-pill').textContent = `${cfg.store_id}.md`;
  document.getElementById('lm-prompt-inp').value = cfg.prompt || '';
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
      ? `<pre style="margin:0;flex:1;overflow:auto;background:#101216;border:1px solid var(--border);border-radius:8px;padding:10px;font-family:Consolas,monospace;font-size:12px;white-space:pre-wrap;">${escapeHtml(win.text || '')}</pre>`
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
        ${[2000, 3000, 4000].map(t => `<button class="btn-sm" style="${(wCfg.max_tokens || 3000) === t ? 'border-color:var(--logic-accent);color:var(--logic-accent);' : ''}" onclick="setLogBudget(${t})">${t/1000}k</button>`).join('')}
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
  if (resp.ok) {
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
    await refreshLogicInspector();
  }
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
    const next = order[(order.indexOf(cfg.persistent || 'off') + 1) % order.length];
    updateActiveLogic({ action: 'config', persistent: next });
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
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ filename: fname, content: activeLogicState.md_text || '', target })
  });
  const d = await r.json();
  if (d.ok) alert(`Saved to: ${d.path}`);
}

refreshAll(true);
setInterval(() => refreshAll(false), 4000);
</script>
</body>
</html>
"""

if __name__ == "__main__":
    import pathlib
    import sys

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
    from ui.server import start_ui

    start_ui()

