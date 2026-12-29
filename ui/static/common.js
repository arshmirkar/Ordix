window.ORDIX = {
  escapeHtml(str) {
    return String(str ?? '').replace(/[&<>"']/g, c => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));
  },

  getNodeBrain(node) {
    if (!node) return '';
    if (typeof node.brain === 'string') return node.brain;
    const entries = Object.entries(node.paths || {}).sort((a, b) => Number(a[0]) - Number(b[0]));
    const first = entries.find(([, v]) => Boolean(v));
    return first ? first[1] : '';
  },

  async applySavedAppearance() {
    try {
      const r = await fetch('/api/settings');
      if (!r.ok) return {};
      const d = await r.json();
      const s = d.settings || {};
      document.documentElement.dataset.theme = s.theme === 'light' ? 'light' : 'dark';
      return s;
    } catch (e) {
      return {};
    }
  },

  connectRunStream(onSnapshot) {
    let es = null;
    const close = () => {
      if (es) {
        try { es.close(); } catch (e) {}
        es = null;
      }
    };
    const open = () => {
      close();
      es = new EventSource('/api/runs/stream');
      es.onmessage = ev => {
        try { onSnapshot(JSON.parse(ev.data)); } catch (e) {}
      };
    };
    window.addEventListener('pagehide', close);
    window.addEventListener('beforeunload', close);
    // Close SSE immediately when clicking sidebar nav links so threads free before navigation
    document.addEventListener('click', e => {
      const a = e.target.closest && e.target.closest('a[href]');
      if (a && a.getAttribute('href').startsWith('/')) close();
    }, true);
    open();
    return { close, reconnect: open };
  }
};
