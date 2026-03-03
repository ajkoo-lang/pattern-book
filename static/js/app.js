/* ===== Client Router + Utilities ===== */

const PAGES = ['analysis', 'planning', 'videos', 'plans', 'patterns', 'categories', 'export'];

/* --- Fetch wrapper --- */
async function fetchAPI(url, options = {}) {
  const resp = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ error: resp.statusText }));
    throw new Error(err.error || '요청 실패');
  }
  return resp;
}

/* --- Toast --- */
function showToast(msg, type = 'info') {
  const el = document.getElementById('toast');
  const icons = { success: '\u2713', error: '\u2717', info: '\u2139' };
  el.innerHTML = `<span>${icons[type] || ''}</span> ${esc(msg)}`;
  el.className = `toast toast-${type}`;
  el.style.display = 'flex';
  clearTimeout(el._timer);
  el._timer = setTimeout(() => { el.style.display = 'none'; }, 3500);
}

/* --- HTML escape --- */
function esc(str) {
  if (str === null || str === undefined) return '';
  const d = document.createElement('div');
  d.textContent = String(str);
  return d.innerHTML;
}

/* --- Detail Panel --- */
function openDetailPanel(title, html) {
  document.getElementById('detail-panel-title').textContent = title;
  document.getElementById('detail-panel-body').innerHTML = html;
  document.getElementById('detail-panel').classList.add('open');
  document.getElementById('detail-overlay').classList.add('open');
}
function closeDetailPanel() {
  document.getElementById('detail-panel').classList.remove('open');
  document.getElementById('detail-overlay').classList.remove('open');
}

/* --- Search bar helper --- */
function setupSearch(inputId, clearId, callback) {
  const input = document.getElementById(inputId);
  const clear = document.getElementById(clearId);
  const bar = input.closest('.search-bar');
  let debounce;
  input.addEventListener('input', () => {
    clearTimeout(debounce);
    bar.classList.toggle('has-value', input.value.length > 0);
    debounce = setTimeout(() => callback(input.value.trim().toLowerCase()), 200);
  });
  clear.addEventListener('click', () => {
    input.value = '';
    bar.classList.remove('has-value');
    callback('');
  });
}

/* --- Badge counts (load once on init + on data change) --- */
async function refreshBadges() {
  try {
    const [vResp, pResp] = await Promise.all([fetch('/api/videos'), fetch('/api/plans')]);
    const videos = await vResp.json();
    const plans = await pResp.json();
    document.getElementById('badge-videos').textContent = videos.length || '0';
    document.getElementById('badge-plans').textContent = plans.length || '0';
  } catch (e) { /* silent */ }
}

/* --- Router --- */
function navigate(page) {
  if (!PAGES.includes(page)) page = 'analysis';
  document.querySelectorAll('.page').forEach(p => p.classList.remove('visible'));
  const target = document.getElementById('page-' + page);
  if (target) target.classList.add('visible');

  document.querySelectorAll('.nav-link').forEach(a => {
    a.classList.toggle('active', a.dataset.page === page);
  });

  document.getElementById('sidebar').classList.remove('open');
  document.getElementById('sidebar-overlay').classList.remove('visible');
  closeDetailPanel();

  if (page === 'videos') loadVideosList();
  else if (page === 'plans') loadPlansList();
  else if (page === 'patterns') loadPatterns();
  else if (page === 'categories') loadCategories();
  else if (page === 'export') loadExport();
  else if (page === 'planning') initPlanning();
}

/* --- Init --- */
document.addEventListener('DOMContentLoaded', () => {
  // Hamburger
  document.getElementById('hamburger').addEventListener('click', () => {
    document.getElementById('sidebar').classList.toggle('open');
    document.getElementById('sidebar-overlay').classList.toggle('visible');
  });
  document.getElementById('sidebar-overlay').addEventListener('click', () => {
    document.getElementById('sidebar').classList.remove('open');
    document.getElementById('sidebar-overlay').classList.remove('visible');
  });

  // Tabs (analysis page)
  document.querySelectorAll('.tab').forEach(tab => {
    tab.addEventListener('click', () => {
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(c => c.style.display = 'none');
      tab.classList.add('active');
      document.getElementById(tab.dataset.tab).style.display = 'block';
    });
  });

  // Detail panel close
  document.getElementById('detail-panel-close').addEventListener('click', closeDetailPanel);
  document.getElementById('detail-overlay').addEventListener('click', closeDetailPanel);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') closeDetailPanel(); });

  // Hash routing
  window.addEventListener('hashchange', () => navigate(location.hash.slice(1)));
  navigate(location.hash.slice(1) || 'analysis');

  refreshBadges();
});
