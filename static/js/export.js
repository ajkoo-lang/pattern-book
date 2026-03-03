/* ===== Export Page ===== */

async function loadExport() {
  const el = document.getElementById('export-view');

  // Load stats for preview
  let statsHtml = '';
  try {
    const [pResp, vResp] = await Promise.all([fetch('/api/patterns'), fetch('/api/videos')]);
    const pData = await pResp.json();
    const videos = await vResp.json();
    const stats = pData.stats;
    let totalTemplates = 0;
    Object.values(stats).forEach(s => { totalTemplates += s.templates; });

    statsHtml = `<div class="stats-row">
      <div class="stat-card"><div class="stat-value">${videos.length}</div><div class="stat-label">분석된 영상</div></div>
      <div class="stat-card"><div class="stat-value">${totalTemplates}</div><div class="stat-label">패턴 템플릿</div></div>
      <div class="stat-card"><div class="stat-value">${Object.keys(pData.patterns).length}</div><div class="stat-label">대분류</div></div>
    </div>`;
  } catch (e) { /* skip stats */ }

  el.innerHTML = `${statsHtml}
    <a href="/api/export/json" class="export-card" download>
      <div class="export-icon" style="background:var(--primary-light);color:var(--primary);">
        <svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/></svg>
      </div>
      <div class="export-info">
        <strong>JSON 다운로드</strong>
        <span>패턴, 통계, 분석 영상 수를 포함한 구조화된 데이터</span>
      </div>
    </a>
    <a href="/api/export/markdown" class="export-card" download>
      <div class="export-icon" style="background:var(--success-light);color:var(--success);">
        <svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
      </div>
      <div class="export-info">
        <strong>Markdown 다운로드</strong>
        <span>Notion, Obsidian 등에서 바로 사용할 수 있는 문서 형식</span>
      </div>
    </a>`;
}
