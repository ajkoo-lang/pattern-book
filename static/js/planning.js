/* ===== 6-Step Planning Wizard ===== */

let planState = {};

const STEP_LABELS = ['아이디어', '레퍼런스', '기본 정보', 'AI 질문', '기획안', '완료'];

function initPlanning() {
  planState = {
    step: 1, idea: '', content_type: '', content_field: '',
    ref_mode: '', selected_refs: {},
    questions: [], answers: {},
    ai_questions: [], ai_answers: {},
    plan: null, storyboard: null,
    _matchingVideos: null, _selectedVideoIdx: null,
    _patternBook: null, _patternSelections: { '훅': {}, '전개방식': {}, 'CTA': {} },
    _loadingAI: false, _loadingPlan: false,
  };
  renderWizard();
}

function renderWizard() {
  const el = document.getElementById('planning-wizard');
  const s = planState;

  // Step indicator
  let html = '<div class="progress-steps">';
  for (let i = 1; i <= 6; i++) {
    const cls = i === s.step ? 'active' : i < s.step ? 'done' : '';
    html += `<div class="progress-step-item ${cls}">
      <div class="step-circle">${i < s.step ? '\u2713' : i}</div>
      <span class="step-label">${STEP_LABELS[i - 1]}</span>
    </div>`;
  }
  html += '</div>';

  const renderers = [null, renderStep1, renderStep2, renderStep3, renderStep4, renderStep5, renderStep6];
  html += (renderers[s.step] || (() => ''))();
  el.innerHTML = html;
  bindWizardEvents();
}

function wizardNav(backStep, nextId, nextLabel = '다음 단계') {
  return `<div style="display:flex;gap:0.5rem;margin-top:1.5rem;justify-content:space-between;">
    ${backStep ? `<button class="btn btn-secondary" id="btn-wiz-back">
      <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M15 19l-7-7 7-7"/></svg> 이전</button>` : '<span></span>'}
    <button class="btn btn-primary" id="${nextId}">${nextLabel}
      <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></svg></button>
  </div>`;
}

/* Step 1 */
function renderStep1() {
  return `<div class="card">
    <div class="card-title">어떤 영상을 만들고 싶으세요?</div>
    <p style="font-size:0.85rem;color:var(--text-secondary);margin-bottom:1rem;">아이디어를 자유롭게 입력하면 AI가 유형과 분야를 자동으로 감지합니다.</p>
    <div class="form-group">
      <textarea class="input" id="plan-idea" placeholder="예: 3일간 제주도 여행 브이로그, 요즘 핫한 카페 리뷰...">${esc(planState.idea)}</textarea>
    </div>
    ${planState.content_type ? `<div style="display:flex;gap:0.4rem;align-items:center;margin-bottom:0.5rem;">
      <svg width="16" height="16" fill="none" stroke="var(--success)" stroke-width="2" viewBox="0 0 24 24"><path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
      <span style="font-size:0.85rem;color:var(--text-secondary);">감지된 유형:</span>
      <span class="tag tag-blue">${esc(planState.content_type)}</span>
      <span class="tag tag-green">${esc(planState.content_field)}</span>
    </div>` : ''}
    <div style="display:flex;gap:0.5rem;margin-top:1rem;">
      <button class="btn btn-secondary" id="btn-detect">유형 감지</button>
      <button class="btn btn-primary" id="btn-step1-next">다음 단계
        <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></svg></button>
    </div>
  </div>`;
}

/* Step 2 */
function renderStep2() {
  let body = `<div class="card">
    <div class="card-title">레퍼런스 방식을 선택하세요</div>
    <p style="font-size:0.85rem;color:var(--text-secondary);margin-bottom:0.8rem;">기존 패턴을 참고하거나, AI가 자유롭게 구성하도록 할 수 있습니다.</p>
    <div class="choice-group">`;

  const modes = [
    { key: 'video', icon: '<svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg>', title: '영상 레퍼런스', desc: '분석된 영상에서 패턴 참고' },
    { key: 'pattern', icon: '<svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z"/></svg>', title: '패턴 직접 선택', desc: '패턴북에서 직접 골라 사용' },
    { key: 'none', icon: '<svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>', title: '레퍼런스 없이', desc: 'AI가 자유롭게 구성' },
  ];
  modes.forEach(m => {
    body += `<div class="choice-item ${planState.ref_mode === m.key ? 'selected' : ''}" data-mode="${m.key}">
      <div class="choice-radio"></div>
      <div>${m.icon}</div>
      <div><strong>${m.title}</strong><br><small>${m.desc}</small></div>
    </div>`;
  });
  body += `</div>`;

  // 영상 레퍼런스 선택 UI
  if (planState.ref_mode === 'video' && planState._matchingVideos) {
    if (planState._matchingVideos.length === 0) {
      body += `<div style="margin-top:1rem;padding:1rem;background:var(--bg);border-radius:var(--radius-sm);text-align:center;color:var(--text-muted);font-size:0.88rem;">관련 영상이 없습니다. 다른 방식을 선택해주세요.</div>`;
    } else {
      body += `<div style="margin-top:1rem;"><h4 style="font-size:0.9rem;margin-bottom:0.5rem;">관련 영상 선택</h4>
      <div class="choice-group">`;
      planState._matchingVideos.forEach((v, i) => {
        body += `<div class="choice-item ${planState._selectedVideoIdx === i ? 'selected' : ''}" data-vidx="${i}">
          <div class="choice-radio"></div>
          <div style="flex:1;"><strong>${esc(v.title)}</strong><br>
          <span class="tag tag-blue">${esc(v.content_type)}</span>
          <span class="tag tag-green">${esc(v.content_field)}</span></div>
        </div>`;
      });
      body += `</div></div>`;
    }
  }

  // 패턴 직접 선택 UI
  if (planState.ref_mode === 'pattern' && planState._patternBook) {
    const pb = planState._patternBook;
    const majorLabels = { '훅': 'tag-purple', '전개방식': 'tag-orange', 'CTA': 'tag-pink' };

    body += `<div style="margin-top:1rem;">
      <h4 style="font-size:0.9rem;margin-bottom:0.5rem;">각 구간의 패턴을 선택하세요</h4>`;

    for (const [major, subcats] of Object.entries(pb)) {
      const sel = planState._patternSelections[major] || {};
      const selectedSub = sel.category || '';
      const selectedTmpl = sel.template || '';
      const tagClass = majorLabels[major] || 'tag-gray';

      body += `<div class="card" style="margin-bottom:0.6rem;">
        <div style="display:flex;align-items:center;gap:0.5rem;margin-bottom:0.6rem;">
          <span class="tag ${tagClass}">${esc(major)}</span>
        </div>
        <div class="form-group" style="margin-bottom:0.5rem;">
          <label style="font-size:0.82rem;">소분류</label>
          <select class="input pattern-sub-select" data-major="${esc(major)}">
            <option value="">선택하세요</option>`;
      for (const subcat of Object.keys(subcats)) {
        body += `<option value="${esc(subcat)}" ${selectedSub === subcat ? 'selected' : ''}>${esc(subcat)}</option>`;
      }
      body += `</select></div>`;

      // 템플릿 선택 (선택된 소분류가 있을 때만)
      if (selectedSub && subcats[selectedSub]) {
        body += `<div class="form-group" style="margin-bottom:0;">
          <label style="font-size:0.82rem;">템플릿</label>
          <select class="input pattern-tmpl-select" data-major="${esc(major)}">
            <option value="">선택하세요</option>`;
        subcats[selectedSub].forEach(tmpl => {
          body += `<option value="${esc(tmpl)}" ${selectedTmpl === tmpl ? 'selected' : ''}>${esc(tmpl)}</option>`;
        });
        body += `</select></div>`;
      }

      body += `</div>`;
    }
    body += `</div>`;
  }

  body += wizardNav(1, 'btn-step2-next');
  body += `</div>`;
  return body;
}

/* Step 3 */
function renderStep3() {
  let body = `<div class="card">
    <div class="card-title">기본 정보를 입력해주세요</div>
    <p style="font-size:0.85rem;color:var(--text-secondary);margin-bottom:1rem;">더 좋은 기획을 위해 몇 가지 질문에 답해주세요.</p>`;
  planState.questions.forEach(q => {
    const val = planState.answers[q.key] || '';
    if (q.choices) {
      body += `<div class="form-group"><label>${esc(q.question)}</label>
        <select class="input q-input" data-key="${q.key}"><option value="">선택하세요</option>`;
      q.choices.forEach(c => {
        body += `<option value="${esc(c)}" ${val === c ? 'selected' : ''}>${esc(c)}</option>`;
      });
      body += `</select></div>`;
    } else {
      body += `<div class="form-group"><label>${esc(q.question)}</label>
        <input class="input q-input" data-key="${q.key}" value="${esc(val)}" placeholder="${esc(q.example || '')}">
        ${q.example ? `<p class="form-hint">예: ${esc(q.example)}</p>` : ''}</div>`;
    }
  });
  body += wizardNav(2, 'btn-step3-next');
  body += `</div>`;
  return body;
}

/* Step 4 */
function renderStep4() {
  if (planState._loadingAI) {
    return `<div class="card" style="text-align:center;padding:3rem;">
      <div class="spinner"></div>
      <p class="progress-text" style="margin-top:0.5rem;">AI가 추가 질문을 생성하고 있습니다...</p>
    </div>`;
  }
  let body = `<div class="card">
    <div class="card-title">AI 추가 질문</div>`;
  if (!planState.ai_questions.length) {
    body += `<p style="font-size:0.88rem;color:var(--text-secondary);margin-bottom:0.5rem;">추가 질문 없이 바로 기획안을 생성합니다.</p>`;
  } else {
    body += `<p style="font-size:0.85rem;color:var(--text-secondary);margin-bottom:1rem;">AI가 더 나은 기획을 위해 추가 질문을 준비했습니다.</p>`;
    planState.ai_questions.forEach(q => {
      const val = planState.ai_answers[q.key] || '';
      body += `<div class="form-group"><label>${esc(q.question)}</label>
        <input class="input ai-q-input" data-key="${q.key}" value="${esc(val)}" placeholder="${esc(q.example || '')}">
        ${q.example ? `<p class="form-hint">예: ${esc(q.example)}</p>` : ''}</div>`;
    });
  }
  body += wizardNav(3, 'btn-step4-next', '기획안 생성');
  body += `</div>`;
  return body;
}

/* Step 5 */
function renderStep5() {
  if (planState._loadingPlan) {
    return `<div class="card" style="text-align:center;padding:3rem;">
      <div class="spinner"></div>
      <p class="progress-text" style="margin-top:0.5rem;">AI가 기획안과 스토리보드를 생성하고 있습니다...</p>
      <p style="font-size:0.78rem;color:var(--text-muted);margin-top:0.3rem;">1~2분 정도 소요됩니다.</p>
    </div>`;
  }

  const plan = planState.plan;
  const sb = planState.storyboard;
  if (!plan || !sb) return '<div class="card"><p>기획안 데이터가 없습니다.</p></div>';

  let body = `<div class="card">
    <div class="card-title">기획안</div>
    <div style="display:flex;gap:0.4rem;margin:0.5rem 0;">
      <span class="tag tag-blue">${esc(plan.content_type)}</span>
      <span class="tag tag-green">${esc(plan.content_field)}</span>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:0.5rem;margin:0.8rem 0;">
      <div class="detail-section"><h4>핵심 메시지</h4><p>${esc(plan.key_message)}</p></div>
      <div class="detail-section"><h4>타겟</h4><p>${esc(plan.target)}</p></div>
      <div class="detail-section"><h4>길이</h4><p>${esc(plan.duration)}</p></div>
      <div class="detail-section"><h4>환경</h4><p>${esc(plan.environment || '-')}</p></div>
    </div>
  </div>

  <div class="card">
    <div class="card-title">영상 구성</div>`;
  const sectionColors = { '훅': 'tag-purple', '전개방식': 'tag-orange', 'CTA': 'tag-pink' };
  (plan.sections || []).forEach(sec => {
    body += `<div style="padding:0.6rem 0;border-bottom:1px solid var(--border-light);">
      <div style="display:flex;align-items:center;gap:0.5rem;">
        <span class="tag ${sectionColors[sec.name] || 'tag-gray'}">${esc(sec.name)}</span>
        <span style="font-size:0.8rem;color:var(--text-muted);">${esc(sec.time)}</span>
      </div>
      <p style="font-size:0.88rem;margin-top:0.3rem;">${esc(sec.direction)}</p>
      <p style="font-size:0.82rem;color:var(--text-muted);margin-top:0.15rem;">${esc(sec.pattern_category)} / ${esc(sec.pattern_template)}</p>
    </div>`;
  });
  body += `</div>

  <div class="card">
    <div class="card-title">스토리보드</div>
    ${sb.overview ? `<p style="font-size:0.88rem;color:var(--text-secondary);margin-bottom:1rem;">${esc(sb.overview)}</p>` : ''}
    <div class="timeline">`;
  (sb.timeline || []).forEach(item => {
    body += `<div class="timeline-item">
      <div class="timeline-time">${esc(item.time)}</div>
      <div class="timeline-section">${esc(item.section)}</div>
      <div class="timeline-desc">${esc(item.description)}</div>
      ${item.visual ? `<div class="timeline-detail"><strong>Visual:</strong> ${esc(item.visual)}</div>` : ''}
      ${item.audio ? `<div class="timeline-detail"><strong>Audio:</strong> ${esc(item.audio)}</div>` : ''}
      ${item.text_overlay ? `<div class="timeline-detail"><strong>Text:</strong> ${esc(item.text_overlay)}</div>` : ''}
    </div>`;
  });
  body += `</div></div>`;

  if (sb.production_tips && sb.production_tips.length) {
    body += `<div class="card"><div class="card-title">제작 팁</div><ul style="padding-left:1.2rem;">`;
    sb.production_tips.forEach(t => { body += `<li style="font-size:0.88rem;color:var(--text-secondary);padding:0.2rem 0;">${esc(t)}</li>`; });
    body += `</ul></div>`;
  }

  body += `<div style="display:flex;gap:0.5rem;margin-top:1rem;justify-content:space-between;">
    <button class="btn btn-secondary" id="btn-wiz-back">
      <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M15 19l-7-7 7-7"/></svg> 이전</button>
    <button class="btn btn-primary" id="btn-step5-save">
      <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M5 13l4 4L19 7"/></svg> 기획 저장하기</button>
  </div>`;
  return body;
}

/* Step 6 */
function renderStep6() {
  return `<div class="card" style="text-align:center;padding:3rem;">
    <div style="width:56px;height:56px;border-radius:50%;background:var(--success-light);display:inline-flex;align-items:center;justify-content:center;margin-bottom:1rem;">
      <svg width="28" height="28" fill="none" stroke="var(--success)" stroke-width="2.5" viewBox="0 0 24 24"><path d="M5 13l4 4L19 7"/></svg>
    </div>
    <div class="card-title" style="font-size:1.15rem;">기획이 저장되었습니다!</div>
    <p style="color:var(--text-secondary);margin-top:0.3rem;">기획 목록에서 확인하고 관리할 수 있습니다.</p>
    <div style="display:flex;gap:0.5rem;justify-content:center;margin-top:1.5rem;">
      <a href="#plans" class="btn btn-secondary">기획 목록 보기</a>
      <button class="btn btn-primary" id="btn-new-plan">새 기획 시작</button>
    </div>
  </div>`;
}

/* Event Binding */
function bindWizardEvents() {
  const s = planState;

  // Step 1
  const detectBtn = document.getElementById('btn-detect');
  if (detectBtn) detectBtn.addEventListener('click', async () => {
    s.idea = document.getElementById('plan-idea').value.trim();
    if (!s.idea) { showToast('아이디어를 입력하세요', 'error'); return; }
    detectBtn.disabled = true; detectBtn.textContent = '감지 중...';
    try {
      const resp = await fetchAPI('/api/plan/detect-type', { method: 'POST', body: JSON.stringify({ idea: s.idea }) });
      const d = await resp.json();
      s.content_type = d.content_type;
      s.content_field = d.content_field;
      renderWizard();
    } catch (e) { showToast(e.message, 'error'); }
    detectBtn.disabled = false; detectBtn.textContent = '유형 감지';
  });

  const step1Next = document.getElementById('btn-step1-next');
  if (step1Next) step1Next.addEventListener('click', async () => {
    s.idea = document.getElementById('plan-idea').value.trim();
    if (!s.idea) { showToast('아이디어를 입력하세요', 'error'); return; }
    if (!s.content_type) {
      try {
        const resp = await fetchAPI('/api/plan/detect-type', { method: 'POST', body: JSON.stringify({ idea: s.idea }) });
        const d = await resp.json(); s.content_type = d.content_type; s.content_field = d.content_field;
      } catch (e) { /* proceed anyway */ }
    }
    s.step = 2; renderWizard();
  });

  // Step 2 - mode selection
  document.querySelectorAll('.choice-item[data-mode]').forEach(item => {
    item.addEventListener('click', async () => {
      s.ref_mode = item.dataset.mode;
      if (s.ref_mode === 'video' && !s._matchingVideos) {
        try {
          const resp = await fetchAPI('/api/plan/matching-videos', { method: 'POST', body: JSON.stringify({ idea: s.idea }) });
          s._matchingVideos = await resp.json();
        } catch (e) { s._matchingVideos = []; }
      }
      if (s.ref_mode === 'pattern' && !s._patternBook) {
        try {
          const resp = await fetchAPI('/api/patterns');
          const data = await resp.json();
          s._patternBook = data.patterns;
        } catch (e) { s._patternBook = {}; }
      }
      renderWizard();
    });
  });

  // Step 2 - video selection
  document.querySelectorAll('.choice-item[data-vidx]').forEach(item => {
    item.addEventListener('click', () => {
      s._selectedVideoIdx = parseInt(item.dataset.vidx);
      const v = s._matchingVideos[s._selectedVideoIdx];
      s.selected_refs = {
        '\ud6c5': { category: v.hook?.category || '', templates: [v.hook?.template].filter(Boolean) },
        '\uc804\uac1c\ubc29\uc2dd': { category: v.development?.category || '', templates: [v.development?.template].filter(Boolean) },
        'CTA': { category: v.cta?.category || '', templates: [v.cta?.template].filter(Boolean) },
      };
      renderWizard();
    });
  });

  // Step 2 - pattern subcategory selection
  document.querySelectorAll('.pattern-sub-select').forEach(sel => {
    sel.addEventListener('change', () => {
      const major = sel.dataset.major;
      s._patternSelections[major] = { category: sel.value, template: '' };
      s.selected_refs[major] = { category: sel.value, templates: [] };
      renderWizard();
    });
  });

  // Step 2 - pattern template selection
  document.querySelectorAll('.pattern-tmpl-select').forEach(sel => {
    sel.addEventListener('change', () => {
      const major = sel.dataset.major;
      s._patternSelections[major].template = sel.value;
      s.selected_refs[major] = {
        category: s._patternSelections[major].category,
        templates: sel.value ? [sel.value] : [],
      };
    });
  });

  // Back buttons (generic)
  const backBtn = document.getElementById('btn-wiz-back');
  if (backBtn) backBtn.addEventListener('click', () => { s.step--; renderWizard(); });

  const step2Next = document.getElementById('btn-step2-next');
  if (step2Next) step2Next.addEventListener('click', async () => {
    if (!s.ref_mode) { showToast('레퍼런스 방식을 선택하세요', 'error'); return; }
    try {
      const resp = await fetchAPI('/api/plan/questions', { method: 'POST', body: JSON.stringify({ idea: s.idea, content_type: s.content_type }) });
      s.questions = await resp.json();
    } catch (e) { s.questions = []; }
    s.step = 3; renderWizard();
  });

  // Step 3
  const step3Next = document.getElementById('btn-step3-next');
  if (step3Next) step3Next.addEventListener('click', async () => {
    document.querySelectorAll('.q-input').forEach(input => { s.answers[input.dataset.key] = input.value.trim(); });
    s._loadingAI = true; s.step = 4; renderWizard();
    try {
      const resp = await fetchAPI('/api/plan/ai-questions', {
        method: 'POST', body: JSON.stringify({ idea: s.idea, content_type: s.content_type, content_field: s.content_field, selected_refs: s.selected_refs, answers: s.answers }),
      });
      s.ai_questions = await resp.json();
    } catch (e) { s.ai_questions = []; }
    s._loadingAI = false; renderWizard();
  });

  // Step 4
  const step4Next = document.getElementById('btn-step4-next');
  if (step4Next) step4Next.addEventListener('click', async () => {
    document.querySelectorAll('.ai-q-input').forEach(input => { s.ai_answers[input.dataset.key] = input.value.trim(); });
    s._loadingPlan = true; s.step = 5; renderWizard();
    try {
      const resp = await fetchAPI('/api/plan/generate', {
        method: 'POST', body: JSON.stringify({ idea: s.idea, content_type: s.content_type, content_field: s.content_field, selected_refs: s.selected_refs, answers: s.answers, ai_answers: s.ai_answers }),
      });
      const data = await resp.json(); s.plan = data.plan; s.storyboard = data.storyboard;
    } catch (e) { showToast('기획 생성 실패: ' + e.message, 'error'); s.step = 4; }
    s._loadingPlan = false; renderWizard();
  });

  // Step 5
  const step5Save = document.getElementById('btn-step5-save');
  if (step5Save) step5Save.addEventListener('click', async () => {
    step5Save.disabled = true; step5Save.textContent = '저장 중...';
    const record = {
      idea: s.idea, content_type: s.content_type, content_field: s.content_field,
      plan: s.plan, storyboard: s.storyboard,
      answers: { ...s.answers, ...s.ai_answers }, selected_refs: s.selected_refs,
      created_at: new Date().toISOString(),
    };
    try {
      await fetchAPI('/api/plan/save', { method: 'POST', body: JSON.stringify({ record }) });
      s.step = 6; refreshBadges(); renderWizard();
    } catch (e) { showToast('저장 실패: ' + e.message, 'error'); step5Save.disabled = false; }
  });

  // Step 6
  const newPlanBtn = document.getElementById('btn-new-plan');
  if (newPlanBtn) newPlanBtn.addEventListener('click', initPlanning);
}
