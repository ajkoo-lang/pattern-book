/* ===== List Pages (Videos, Plans, Patterns, Categories) ===== */

let _videosCache = [];
let _plansCache = [];
let _patternsCache = null;

/* ========== Videos ========== */
async function loadVideosList() {
  const el = document.getElementById('videos-list');
  el.innerHTML = '<div class="progress-area"><div class="spinner"></div><p class="progress-text">로딩 중...</p></div>';

  try {
    const resp = await fetchAPI('/api/videos');
    _videosCache = await resp.json();
    renderVideosList('');
    setupSearch('videos-search-input', 'videos-search-clear', q => renderVideosList(q));
    renderVideoFilters();
  } catch (e) {
    el.innerHTML = `<div class="empty-state"><div class="empty-icon">!</div><p>${esc(e.message)}</p></div>`;
  }
}

function renderVideoFilters() {
  const types = {};
  _videosCache.forEach(v => {
    const t = v.content_type || '기타';
    types[t] = (types[t] || 0) + 1;
  });
  const el = document.getElementById('videos-filters');
  let html = `<span class="filter-chip active" data-filter="">전체 (${_videosCache.length})</span>`;
  Object.entries(types).sort((a, b) => b[1] - a[1]).forEach(([t, c]) => {
    html += `<span class="filter-chip" data-filter="${esc(t)}">${esc(t)} (${c})</span>`;
  });
  el.innerHTML = html;
  el.querySelectorAll('.filter-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      el.querySelectorAll('.filter-chip').forEach(c => c.classList.remove('active'));
      chip.classList.add('active');
      renderVideosList(document.getElementById('videos-search-input').value.trim().toLowerCase(), chip.dataset.filter);
    });
  });
}

function renderVideosList(query, typeFilter = '') {
  const el = document.getElementById('videos-list');
  let filtered = _videosCache;

  if (typeFilter) {
    filtered = filtered.filter(v => v.content_type === typeFilter);
  }
  if (query) {
    filtered = filtered.filter(v =>
      (v.title || '').toLowerCase().includes(query) ||
      (v.content_type || '').toLowerCase().includes(query) ||
      (v.content_field || '').toLowerCase().includes(query) ||
      (v.platform || '').toLowerCase().includes(query) ||
      (v.uploader || '').toLowerCase().includes(query)
    );
  }

  if (!_videosCache.length) {
    el.innerHTML = `<div class="empty-state">
      <div class="empty-icon"><svg width="48" height="48" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 24 24"><path d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg></div>
      <h3>분석된 영상이 없습니다</h3>
      <p>영상 분석 페이지에서 첫 영상을 분석해보세요.</p>
      <a href="#analysis" class="btn btn-primary" style="margin-top:1rem;">영상 분석하기</a>
    </div>`;
    return;
  }

  if (!filtered.length) {
    el.innerHTML = `<div class="empty-state"><h3>검색 결과가 없습니다</h3><p>다른 검색어를 시도해보세요.</p></div>`;
    return;
  }

  let html = `<div class="card-grid">`;
  filtered.forEach((v, i) => {
    const idx = _videosCache.indexOf(v);
    const platformIcon = v.platform === 'youtube' ? 'YT' : v.platform === 'tiktok' ? 'TT' : v.platform === 'instagram' ? 'IG' : v.platform?.charAt(0)?.toUpperCase() || '?';
    html += `<div class="card card-interactive" data-vidx="${idx}">
      <div style="display:flex;align-items:start;gap:0.7rem;">
        <div style="width:36px;height:36px;border-radius:8px;background:var(--bg);display:flex;align-items:center;justify-content:center;font-size:0.75rem;font-weight:700;color:var(--text-secondary);flex-shrink:0;">${platformIcon}</div>
        <div style="flex:1;min-width:0;">
          <div class="card-title" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(v.title)}</div>
          <div class="card-meta">
            <span class="tag tag-blue">${esc(v.content_type)}</span>
            <span class="tag tag-green">${esc(v.content_field)}</span>
          </div>
        </div>
      </div>
      <p style="font-size:0.84rem;color:var(--text-secondary);margin-top:0.5rem;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;">${esc(v.summary)}</p>
      <div style="display:flex;align-items:center;justify-content:space-between;margin-top:0.5rem;">
        <span style="font-size:0.75rem;color:var(--text-muted);">${v.analyzed_at ? v.analyzed_at.slice(0, 10) : ''}</span>
        ${v.url ? `<a href="${esc(v.url)}" target="_blank" rel="noopener" class="btn btn-ghost btn-sm video-link-btn" title="원본 영상 보기" onclick="event.stopPropagation();">
          <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"/></svg>
          원본</a>` : ''}
      </div>
    </div>`;
  });
  html += `</div>`;
  el.innerHTML = html;

  el.querySelectorAll('.card-interactive').forEach(card => {
    card.addEventListener('click', () => showVideoDetail(parseInt(card.dataset.vidx)));
  });
}

async function showVideoDetail(idx) {
  const v = _videosCache[idx];
  if (!v) return;

  let html = `
    ${v.url ? `<a href="${esc(v.url)}" target="_blank" rel="noopener" class="btn btn-primary btn-sm" style="margin-bottom:1rem;">
      <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"/></svg>
      원본 영상 보기</a>` : ''}
    <div style="display:flex;gap:0.4rem;margin-bottom:0.8rem;">
      <span class="tag tag-blue">${esc(v.content_type)}</span>
      <span class="tag tag-green">${esc(v.content_field)}</span>
    </div>
    <div class="detail-section"><h4>요약</h4><p>${esc(v.summary)}</p></div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:0.5rem;margin-bottom:1rem;">
      <div class="detail-section"><h4>플랫폼</h4><p>${esc(v.platform)}</p></div>
      <div class="detail-section"><h4>업로더</h4><p>${esc(v.uploader || '-')}</p></div>
      <div class="detail-section"><h4>길이</h4><p>${v.duration}초</p></div>
      <div class="detail-section"><h4>분석일</h4><p>${v.analyzed_at ? v.analyzed_at.slice(0, 10) : '-'}</p></div>
    </div>`;

  const patternLabels = { hook: '훅', development: '전개방식', cta: 'CTA' };
  const patternColors = { hook: 'tag-purple', development: 'tag-orange', cta: 'tag-pink' };
  ['hook', 'development', 'cta'].forEach(key => {
    const p = v[key];
    if (!p || !p.category) return;
    html += `<div class="detail-section">
      <h4>${patternLabels[key]}</h4>
      <p><span class="tag ${patternColors[key]}">${esc(p.category)}</span>
        <span style="margin-left:0.3rem;">${esc(p.template)}</span></p>
      ${p.actual_text ? `<p style="font-style:italic;color:var(--text-muted);font-size:0.84rem;margin-top:0.2rem;">"${esc(p.actual_text)}"</p>` : ''}
    </div>`;
  });

  if (v.key_expressions && v.key_expressions.length) {
    html += `<div class="detail-section"><h4>핵심 표현</h4>`;
    v.key_expressions.forEach(e => {
      html += `<div style="display:flex;align-items:baseline;gap:0.5rem;padding:0.2rem 0;">
        <strong style="font-size:0.88rem;">${esc(e.phrase)}</strong>
        <span class="tag tag-gray">${e.count}회</span>
      </div>`;
    });
    html += `</div>`;
  }

  if (v.analysis_note) {
    html += `<div class="detail-section"><h4>분석 노트</h4><p>${esc(v.analysis_note)}</p></div>`;
  }

  openDetailPanel(v.title || '영상 상세', html);
}

/* ========== Plans ========== */
async function loadPlansList() {
  const el = document.getElementById('plans-list');
  el.innerHTML = '<div class="progress-area"><div class="spinner"></div><p class="progress-text">로딩 중...</p></div>';

  try {
    const resp = await fetchAPI('/api/plans');
    _plansCache = await resp.json();
    renderPlansList('');
    setupSearch('plans-search-input', 'plans-search-clear', q => renderPlansList(q));
  } catch (e) {
    el.innerHTML = `<div class="empty-state"><p>${esc(e.message)}</p></div>`;
  }
}

function renderPlansList(query) {
  const el = document.getElementById('plans-list');
  let filtered = _plansCache;
  if (query) {
    filtered = filtered.filter(p =>
      (p.idea || '').toLowerCase().includes(query) ||
      (p.content_type || '').toLowerCase().includes(query) ||
      (p.content_field || '').toLowerCase().includes(query)
    );
  }

  if (!_plansCache.length) {
    el.innerHTML = `<div class="empty-state">
      <div class="empty-icon"><svg width="48" height="48" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 24 24"><path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/></svg></div>
      <h3>저장된 기획이 없습니다</h3>
      <p>영상 기획 페이지에서 첫 기획을 만들어보세요.</p>
      <a href="#planning" class="btn btn-primary" style="margin-top:1rem;">기획 시작하기</a>
    </div>`;
    return;
  }
  if (!filtered.length) {
    el.innerHTML = `<div class="empty-state"><h3>검색 결과가 없습니다</h3></div>`;
    return;
  }

  let html = '';
  filtered.forEach((p, fi) => {
    const idx = _plansCache.indexOf(p);
    const plan = p.plan || {};
    const sb = p.storyboard || {};
    html += `<div class="card">
      <div style="display:flex;justify-content:space-between;align-items:start;gap:0.5rem;">
        <div style="flex:1;min-width:0;">
          <div class="card-title">${esc(p.idea)}</div>
          <div class="card-meta">
            <span class="tag tag-blue">${esc(p.content_type)}</span>
            <span class="tag tag-green">${esc(p.content_field)}</span>
            <span>${p.created_at ? p.created_at.slice(0, 10) : ''}</span>
          </div>
        </div>
        <button class="btn btn-ghost btn-sm btn-del-plan" data-delidx="${idx}" title="삭제">
          <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
        </button>
      </div>`;

    if (plan.key_message) {
      html += `<p style="margin-top:0.5rem;font-size:0.88rem;color:var(--text-secondary);">${esc(plan.key_message)}</p>`;
    }

    if (sb.timeline && sb.timeline.length) {
      html += `<details style="margin-top:0.6rem;">
        <summary>스토리보드 (${sb.timeline.length}개 구간)</summary>
        <div class="timeline" style="margin-top:0.6rem;">`;
      sb.timeline.forEach(item => {
        html += `<div class="timeline-item">
          <div class="timeline-time">${esc(item.time)}</div>
          <div class="timeline-section">${esc(item.section)}</div>
          <div class="timeline-desc">${esc(item.description)}</div>
        </div>`;
      });
      html += `</div></details>`;
    }

    if (sb.production_tips && sb.production_tips.length) {
      html += `<details style="margin-top:0.3rem;">
        <summary>제작 팁 (${sb.production_tips.length})</summary>
        <ul style="padding-left:1.2rem;margin-top:0.3rem;">`;
      sb.production_tips.forEach(t => { html += `<li style="font-size:0.84rem;color:var(--text-secondary);padding:0.15rem 0;">${esc(t)}</li>`; });
      html += `</ul></details>`;
    }

    html += `</div>`;
  });
  el.innerHTML = html;

  el.querySelectorAll('.btn-del-plan').forEach(btn => {
    btn.addEventListener('click', async e => {
      e.stopPropagation();
      if (!confirm('이 기획을 삭제하시겠습니까?')) return;
      try {
        await fetchAPI(`/api/plans/${btn.dataset.delidx}`, { method: 'DELETE' });
        showToast('삭제되었습니다.', 'success');
        refreshBadges();
        loadPlansList();
      } catch (err) { showToast('삭제 실패', 'error'); }
    });
  });
}

/* ========== Patterns ========== */
async function loadPatterns() {
  const el = document.getElementById('patterns-view');
  el.innerHTML = '<div class="progress-area"><div class="spinner"></div><p class="progress-text">로딩 중...</p></div>';

  try {
    const resp = await fetchAPI('/api/patterns');
    _patternsCache = await resp.json();
    renderPatterns('');
    setupSearch('patterns-search-input', 'patterns-search-clear', q => renderPatterns(q));
  } catch (e) {
    el.innerHTML = `<div class="empty-state"><p>${esc(e.message)}</p></div>`;
  }
}

function renderPatterns(query) {
  const el = document.getElementById('patterns-view');
  const { patterns, stats } = _patternsCache;

  // Stats row
  let totalTemplates = 0, totalSubs = 0;
  Object.values(stats).forEach(s => { totalTemplates += s.templates; totalSubs += s.subcategories; });

  let html = `<div class="stats-row">
    <div class="stat-card"><div class="stat-value">${Object.keys(patterns).length}</div><div class="stat-label">대분류</div></div>
    <div class="stat-card"><div class="stat-value">${totalSubs}</div><div class="stat-label">소분류</div></div>
    <div class="stat-card"><div class="stat-value">${totalTemplates}</div><div class="stat-label">템플릿</div></div>
  </div>`;

  const majorColors = { '훅': 'tag-purple', '전개방식': 'tag-orange', 'CTA': 'tag-pink' };

  for (const [major, subcats] of Object.entries(patterns)) {
    const s = stats[major] || { subcategories: 0, templates: 0 };

    // Filter
    let filteredSubs = {};
    if (query) {
      for (const [subcat, templates] of Object.entries(subcats)) {
        const matchingTemplates = templates.filter(t => t.toLowerCase().includes(query));
        const subcatMatch = subcat.toLowerCase().includes(query);
        if (subcatMatch) filteredSubs[subcat] = templates;
        else if (matchingTemplates.length) filteredSubs[subcat] = matchingTemplates;
      }
      if (major.toLowerCase().includes(query)) filteredSubs = subcats;
      if (!Object.keys(filteredSubs).length) continue;
    } else {
      filteredSubs = subcats;
    }

    html += `<div class="pattern-major">
      <div class="pattern-major-header">
        <h3><span class="tag ${majorColors[major] || 'tag-gray'}">${esc(major)}</span></h3>
        <span class="badge">${s.subcategories}개 소분류 / ${s.templates}개 템플릿</span>
      </div>
      <div class="pattern-major-body">`;

    for (const [subcat, templates] of Object.entries(filteredSubs)) {
      html += `<div class="pattern-sub"><h4>${esc(subcat)}</h4><ul>`;
      templates.forEach(t => {
        if (query) {
          const idx = t.toLowerCase().indexOf(query);
          if (idx >= 0) {
            html += `<li>${esc(t.slice(0, idx))}<mark style="background:#fef08a;padding:0 2px;border-radius:2px;">${esc(t.slice(idx, idx + query.length))}</mark>${esc(t.slice(idx + query.length))}</li>`;
            return;
          }
        }
        html += `<li>${esc(t)}</li>`;
      });
      html += `</ul></div>`;
    }
    html += `</div></div>`;
  }

  if (query && !html.includes('pattern-major')) {
    html += `<div class="empty-state"><h3>검색 결과가 없습니다</h3><p>"${esc(query)}"에 맞는 패턴이 없습니다.</p></div>`;
  }

  el.innerHTML = html;
}

/* ========== Categories ========== */
async function loadCategories() {
  const el = document.getElementById('categories-view');
  el.innerHTML = '<div class="progress-area"><div class="spinner"></div><p class="progress-text">로딩 중...</p></div>';

  try {
    const resp = await fetchAPI('/api/categories');
    const data = await resp.json();

    let html = `<div class="stats-row">
      <div class="stat-card"><div class="stat-value">${data.content_types.length}</div><div class="stat-label">콘텐츠 유형</div></div>
      <div class="stat-card"><div class="stat-value">${data.content_fields.length}</div><div class="stat-label">콘텐츠 분야</div></div>
    </div>

    <div class="card">
      <div class="card-title">콘텐츠 유형</div>
      <div style="display:flex;flex-wrap:wrap;gap:0.35rem;margin-top:0.5rem;">`;
    data.content_types.forEach(t => { html += `<span class="tag tag-blue">${esc(t)}</span>`; });
    html += `</div></div>

    <div class="card">
      <div class="card-title">콘텐츠 분야</div>
      <div style="display:flex;flex-wrap:wrap;gap:0.35rem;margin-top:0.5rem;">`;
    data.content_fields.forEach(f => { html += `<span class="tag tag-green">${esc(f)}</span>`; });
    html += `</div></div>`;

    el.innerHTML = html;
  } catch (e) {
    el.innerHTML = `<div class="empty-state"><p>${esc(e.message)}</p></div>`;
  }
}
