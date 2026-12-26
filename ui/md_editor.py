MD_EDITOR_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ORDIX // Markdown Studio</title>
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
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--text);
    font-family: 'Segoe UI', system-ui, sans-serif;
    height: 100vh; display: flex; flex-direction: column; overflow: hidden;
  }

  header {
    height: 48px; background: var(--panel); border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px; gap: 12px;
  }
  .file-info { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .badge {
    font-size: 11px; font-weight: 800; letter-spacing: 1px; padding: 3px 8px; border-radius: 5px;
    background: linear-gradient(90deg, rgba(255,107,26,0.2), rgba(255,42,133,0.2));
    border: 1px solid var(--orange); color: var(--orange);
  }
  .file-title { font-size: 13px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .file-path { font-size: 11px; font-family: Consolas, monospace; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .toolbar { display: flex; align-items: center; gap: 8px; }
  .btn {
    background: var(--card); border: 1px solid var(--border); color: var(--text);
    padding: 5px 11px; border-radius: 6px; font-size: 12px; font-weight: 700; cursor: pointer;
  }
  .btn:hover { border-color: var(--orange); color: var(--orange); }
  .btn.active { border-color: var(--pink); color: var(--pink); }
  .btn-save {
    background: linear-gradient(90deg, var(--orange), var(--pink)); border: none; color: #fff;
    padding: 6px 14px; border-radius: 6px; font-size: 12px; font-weight: 800; cursor: pointer;
  }

  .fmt-bar {
    height: 36px; background: #15171c; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; gap: 6px; padding: 0 16px;
  }
  .fmt-btn {
    background: transparent; border: 1px solid transparent; color: var(--muted);
    font-family: Consolas, monospace; font-size: 11.5px; font-weight: 700;
    padding: 3px 8px; border-radius: 5px; cursor: pointer;
  }
  .fmt-btn:hover { background: var(--card); border-color: var(--border); color: var(--text); }

  .workspace { flex: 1; display: flex; overflow: hidden; }
  .editor-pane {
    flex: 1; display: flex; background: var(--bg); border-right: 1px solid var(--border); overflow: hidden;
  }
  .gutter {
    width: 44px; background: #14161b; border-right: 1px solid var(--border);
    padding: 14px 6px; font-family: Consolas, monospace; font-size: 13px; line-height: 1.6;
    color: var(--muted); text-align: right; user-select: none; overflow: hidden;
  }
  textarea#md-input {
    flex: 1; background: var(--bg); color: var(--text); border: none; outline: none; resize: none;
    padding: 14px 16px; font-family: Consolas, monospace; font-size: 13.5px; line-height: 1.6;
    tab-size: 2; overflow-y: auto;
  }

  .preview-pane {
    flex: 1; background: #15171c; padding: 18px 24px; overflow-y: auto;
    font-size: 14px; line-height: 1.65; color: var(--text);
  }
  .preview-pane p { margin: 0 0 10px; }
  .preview-pane h1, .preview-pane h2, .preview-pane h3 {
    color: var(--orange); border-bottom: 1px solid var(--border); padding-bottom: 4px; margin: 16px 0 10px;
  }
  .preview-pane h2 { color: var(--pink); }
  .preview-pane ul, .preview-pane ol { margin: 6px 0 12px; padding-left: 22px; }
  .preview-pane li { margin: 3px 0; }
  .preview-pane hr { border: none; border-top: 1px solid var(--border); margin: 14px 0; }
  .preview-pane code {
    background: var(--card); border: 1px solid var(--border); padding: 1px 5px;
    border-radius: 4px; font-family: Consolas, monospace; font-size: 12.5px; color: var(--orange);
  }
  .preview-pane pre {
    background: #121316; border: 1px solid var(--border); border-left: 3px solid var(--pink);
    padding: 10px 12px; border-radius: 6px; overflow-x: auto; font-family: Consolas, monospace; font-size: 12.5px;
    margin: 10px 0; white-space: pre;
  }
  .preview-pane pre code {
    background: none; border: none; padding: 0; color: var(--text); font-size: 12.5px;
  }
  .code-lang {
    font-size: 10px; text-transform: uppercase; letter-spacing: 0.8px; color: var(--muted);
    margin-bottom: 6px; border-bottom: 1px solid #23262f; padding-bottom: 3px;
  }
  .preview-pane blockquote {
    border-left: 3px solid var(--orange); margin: 10px 0; padding: 4px 12px; color: var(--muted); background: rgba(255,107,26,0.06);
  }

  footer {
    height: 28px; background: var(--panel); border-top: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px;
    font-family: Consolas, monospace; font-size: 11px; color: var(--muted);
  }
  .status-ok { color: var(--green); }
</style>
</head>
<body>

<header>
  <div class="file-info">
    <span class="badge">ORDIX .MD</span>
    <span class="file-title" id="doc-name">Loading...</span>
    <span class="file-path" id="doc-path"></span>
  </div>
  <div class="toolbar">
    <button class="btn active" id="btn-split" onclick="setMode('split')">Split View</button>
    <button class="btn" id="btn-edit" onclick="setMode('edit')">Editor Only</button>
    <button class="btn" id="btn-prev" onclick="setMode('preview')">Preview Only</button>
    <button class="btn-save" onclick="saveDoc()">Save (Ctrl+S)</button>
  </div>
</header>

<div class="fmt-bar">
  <button class="fmt-btn" onclick="wrapSelection('# ', '')">H1</button>
  <button class="fmt-btn" onclick="wrapSelection('## ', '')">H2</button>
  <button class="fmt-btn" onclick="wrapSelection('**', '**')">Bold</button>
  <button class="fmt-btn" onclick="wrapSelection('*', '*')">Italic</button>
  <button class="fmt-btn" onclick="wrapSelection('`', '`')">Code</button>
  <button class="fmt-btn" onclick="wrapSelection('- ', '')">Bullet</button>
  <button class="fmt-btn" onclick="wrapSelection('> ', '')">Quote</button>
</div>

<div class="workspace">
  <div class="editor-pane" id="editor-pane">
    <div class="gutter" id="gutter">1</div>
    <textarea id="md-input" spellcheck="false" placeholder="Write Markdown brain rules here..."></textarea>
  </div>
  <div class="preview-pane" id="preview-pane"></div>
</div>

<footer>
  <span id="save-state" class="status-ok">● Synced</span>
  <span id="doc-stats">0 lines • 0 words • 0 B</span>
</footer>

<script>
const params = new URLSearchParams(window.location.search);
const brainName = params.get('name') || 'ORDIX';
let isDirty = false;

const textarea = document.getElementById('md-input');
const gutter = document.getElementById('gutter');
const preview = document.getElementById('preview-pane');

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function formatInline(text) {
  let out = escapeHtml(text);
  const inlineCode = [];
  out = out.replace(/`([^`\n]+)`/g, (_, c) => {
    const idx = inlineCode.push(`<code>${c}</code>`) - 1;
    return `@@ICODE_${idx}@@`;
  });
  out = out.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
  out = out.replace(/(^|[^*])\*([^*\n]+)\*(?!\*)/g, '$1<em>$2</em>');
  out = out.replace(/@@ICODE_(\d+)@@/g, (_, i) => inlineCode[Number(i)]);
  return out;
}

function renderMarkdown(md) {
  if (!md || !md.trim()) {
    return '<span style="color:var(--muted)">Empty Markdown brain. Start typing on the left...</span>';
  }
  const codeBlocks = [];
  const normalized = md.replace(/\r\n/g, '\n');
  const withPlaceholders = normalized.replace(/```([A-Za-z0-9_+\-#.]*)\n([\s\S]*?)```/g, (_, lang, code) => {
    const label = lang ? `<div class="code-lang">${escapeHtml(lang)}</div>` : '';
    const idx = codeBlocks.push(`<pre>${label}<code>${escapeHtml(code.replace(/\n$/, ''))}</code></pre>`) - 1;
    return `\n@@CBLOCK_${idx}@@\n`;
  });

  const lines = withPlaceholders.split('\n');
  const out = [];
  let inUl = false;
  let inOl = false;

  function closeLists() {
    if (inUl) { out.push('</ul>'); inUl = false; }
    if (inOl) { out.push('</ol>'); inOl = false; }
  }

  for (const line of lines) {
    const trimmed = line.trim();
    const cbMatch = trimmed.match(/^@@CBLOCK_(\d+)@@$/);
    if (cbMatch) {
      closeLists();
      out.push(codeBlocks[Number(cbMatch[1])]);
      continue;
    }
    if (!trimmed) {
      closeLists();
      continue;
    }
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
      closeLists();
      out.push('<hr>');
      continue;
    }

    const h3 = line.match(/^###\s+(.*)$/);
    if (h3) { closeLists(); out.push(`<h3>${formatInline(h3[1])}</h3>`); continue; }
    const h2 = line.match(/^##\s+(.*)$/);
    if (h2) { closeLists(); out.push(`<h2>${formatInline(h2[1])}</h2>`); continue; }
    const h1 = line.match(/^#\s+(.*)$/);
    if (h1) { closeLists(); out.push(`<h1>${formatInline(h1[1])}</h1>`); continue; }
    const bq = line.match(/^>\s?(.*)$/);
    if (bq) { closeLists(); out.push(`<blockquote>${formatInline(bq[1])}</blockquote>`); continue; }

    const ul = line.match(/^\s*[-*]\s+(.*)$/);
    if (ul) {
      if (inOl) { out.push('</ol>'); inOl = false; }
      if (!inUl) { out.push('<ul>'); inUl = true; }
      out.push(`<li>${formatInline(ul[1])}</li>`);
      continue;
    }
    const ol = line.match(/^\s*\d+\.\s+(.*)$/);
    if (ol) {
      if (inUl) { out.push('</ul>'); inUl = false; }
      if (!inOl) { out.push('<ol>'); inOl = true; }
      out.push(`<li>${formatInline(ol[1])}</li>`);
      continue;
    }

    closeLists();
    out.push(`<p>${formatInline(line)}</p>`);
  }
  closeLists();
  return out.join('');
}

function updateUI() {
  const val = textarea.value;
  const lines = val.split('\n').length;
  gutter.innerHTML = Array.from({ length: lines }, (_, i) => i + 1).join('<br>');
  gutter.scrollTop = textarea.scrollTop;
  preview.innerHTML = renderMarkdown(val);

  const words = val.trim() ? val.trim().split(/\s+/).length : 0;
  const bytes = new TextEncoder().encode(val).length;
  document.getElementById('doc-stats').textContent = `${lines} lines • ${words} words • ${bytes} B`;
}

function setMode(mode) {
  const ep = document.getElementById('editor-pane');
  const pp = document.getElementById('preview-pane');
  document.querySelectorAll('.toolbar .btn').forEach(b => b.classList.remove('active'));
  if (mode === 'split') {
    ep.style.display = 'flex'; pp.style.display = 'block';
    document.getElementById('btn-split').classList.add('active');
  } else if (mode === 'edit') {
    ep.style.display = 'flex'; pp.style.display = 'none';
    document.getElementById('btn-edit').classList.add('active');
  } else {
    ep.style.display = 'none'; pp.style.display = 'block';
    document.getElementById('btn-prev').classList.add('active');
  }
}

function wrapSelection(prefix, suffix) {
  const start = textarea.selectionStart;
  const end = textarea.selectionEnd;
  const selected = textarea.value.slice(start, end) || 'text';
  textarea.setRangeText(prefix + selected + suffix, start, end, 'select');
  textarea.focus();
  markDirty();
  updateUI();
}

function markDirty() {
  isDirty = true;
  const st = document.getElementById('save-state');
  st.textContent = '● Unsaved changes';
  st.style.color = 'var(--orange)';
}

async function loadDoc() {
  try {
    const res = await fetch('/api/brains');
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const b = (data.brains || []).find(x => x.name === brainName);
    document.getElementById('doc-name').textContent = `${brainName}.md`;
    document.getElementById('doc-path').textContent = b ? b.path : '';
    textarea.value = b ? (b.content || '') : '';
    isDirty = false;
    updateUI();
  } catch (e) {
    const st = document.getElementById('save-state');
    st.textContent = `● Load failed (${e})`;
    st.style.color = 'var(--pink)';
  }
}

async function saveDoc() {
  const st = document.getElementById('save-state');
  st.textContent = '● Saving...';
  st.style.color = 'var(--orange)';
  try {
    const res = await fetch('/api/brains', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        action: 'save',
        old_name: brainName,
        name: brainName,
        content: textarea.value
      })
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.ok === false) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    isDirty = false;
    st.textContent = '● Saved to USB';
    st.style.color = 'var(--green)';
    localStorage.setItem('ordix_brains_updated', String(Date.now()));
    updateUI();
  } catch (e) {
    st.textContent = `● Save error: ${e.message || e}`;
    st.style.color = 'var(--pink)';
  }
}

textarea.addEventListener('input', () => { markDirty(); updateUI(); });
textarea.addEventListener('scroll', () => { gutter.scrollTop = textarea.scrollTop; });
window.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
    e.preventDefault();
    saveDoc();
  }
});
window.addEventListener('beforeunload', e => {
  if (isDirty) {
    e.preventDefault();
    e.returnValue = '';
  }
});

loadDoc();
</script>
</body>
</html>
"""
