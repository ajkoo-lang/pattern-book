/* ===== Video Analysis Page ===== */

let analysisPollingTimer = null;

document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('btn-analyze-url').addEventListener('click', startUrlAnalysis);
  document.getElementById('btn-analyze-upload').addEventListener('click', startUploadAnalysis);

  // Drag & drop upload zone
  const zone = document.getElementById('upload-zone');
  const fileInput = document.getElementById('analysis-file');
  zone.addEventListener('click', () => fileInput.click());
  zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('dragover'); });
  zone.addEventListener('dragleave', () => zone.classList.remove('dragover'));
  zone.addEventListener('drop', e => {
    e.preventDefault();
    zone.classList.remove('dragover');
    if (e.dataTransfer.files.length) {
      fileInput.files = e.dataTransfer.files;
      showSelectedFile(e.dataTransfer.files[0]);
    }
  });
  fileInput.addEventListener('change', () => {
    if (fileInput.files.length) showSelectedFile(fileInput.files[0]);
  });

  // URL Enter key
  document.getElementById('analysis-url').addEventListener('keydown', e => {
    if (e.key === 'Enter') startUrlAnalysis();
  });
});

function showSelectedFile(file) {
  const el = document.getElementById('upload-filename');
  const sizeMB = (file.size / 1024 / 1024).toFixed(1);
  el.innerHTML = `<div class="card" style="display:flex;align-items:center;gap:0.8rem;">
    <svg width="20" height="20" fill="none" stroke="var(--success)" stroke-width="2" viewBox="0 0 24 24"><path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
    <div><strong style="font-size:0.88rem;">${esc(file.name)}</strong>
    <span style="font-size:0.78rem;color:var(--text-muted);margin-left:0.5rem;">${sizeMB}MB</span></div>
  </div>`;
  el.style.display = 'block';
}

async function startUrlAnalysis() {
  const url = document.getElementById('analysis-url').value.trim();
  if (!url) { showToast('URL을 입력하세요', 'error'); return; }
  try {
    const resp = await fetchAPI('/api/analysis/start-url', {
      method: 'POST', body: JSON.stringify({ url }),
    });
    const data = await resp.json();
    pollAnalysis(data.task_id);
  } catch (e) { showToast(e.message, 'error'); }
}

async function startUploadAnalysis() {
  const fileInput = document.getElementById('analysis-file');
  if (!fileInput.files.length) { showToast('파일을 선택하세요', 'error'); return; }
  const formData = new FormData();
  formData.append('file', fileInput.files[0]);
  try {
    const resp = await fetch('/api/analysis/start-upload', { method: 'POST', body: formData });
    if (!resp.ok) throw new Error('업로드 실패');
    const data = await resp.json();
    pollAnalysis(data.task_id);
  } catch (e) { showToast(e.message, 'error'); }
}

function pollAnalysis(taskId) {
  const progressEl = document.getElementById('analysis-progress');
  const resultEl = document.getElementById('analysis-result');
  resultEl.style.display = 'none';

  const steps = [
    { key: 'downloading', label: '다운로드' },
    { key: 'encoding', label: '인코딩' },
    { key: 'analyzing', label: 'AI 분석' },
    { key: 'done', label: '완료' },
  ];

  function renderProgress(currentStatus) {
    let html = '<div class="card"><div class="progress-steps">';
    let reached = false;
    steps.forEach((st, i) => {
      const isCurrent = st.key === currentStatus;
      const isDone = !reached && !isCurrent;
      if (isCurrent) reached = true;
      const cls = isCurrent ? 'active' : (isDone && currentStatus !== 'queued') ? 'done' : '';
      html += `<div class="progress-step-item ${cls}">
        <div class="step-circle">${isDone && currentStatus !== 'queued' ? '\u2713' : i + 1}</div>
        <span class="step-label">${st.label}</span>
      </div>`;
    });
    html += '</div>';
    const msgs = {
      queued: '분석 대기 중...',
      downloading: '영상을 다운로드하고 있습니다...',
      encoding: '영상을 인코딩하고 있습니다...',
      analyzing: 'AI가 영상을 분석하고 있습니다... (1~2분 소요)',
    };
    html += `<div class="progress-area" style="padding:1.5rem 0 0.5rem;"><div class="spinner"></div>
      <p class="progress-text">${msgs[currentStatus] || '처리 중...'}</p></div></div>`;
    progressEl.innerHTML = html;
    progressEl.style.display = 'block';
  }

  renderProgress('queued');

  if (analysisPollingTimer) clearInterval(analysisPollingTimer);
  analysisPollingTimer = setInterval(async () => {
    try {
      const resp = await fetchAPI(`/api/analysis/status/${taskId}`);
      const data = await resp.json();
      if (data.status === 'done') {
        clearInterval(analysisPollingTimer);
        progressEl.style.display = 'none';
        showAnalysisResult(data.result, data.video_info);
        refreshBadges();
      } else if (data.status === 'error') {
        clearInterval(analysisPollingTimer);
        progressEl.style.display = 'none';
        showToast('분석 실패: ' + (data.error || ''), 'error');
      } else {
        renderProgress(data.status);
      }
    } catch (e) {
      clearInterval(analysisPollingTimer);
      progressEl.style.display = 'none';
      showToast('상태 확인 실패', 'error');
    }
  }, 2000);
}

function showAnalysisResult(result, videoInfo) {
  const el = document.getElementById('analysis-result');
  const cls = result.classification || {};
  const pat = result.patterns || {};
  const exprs = result.key_expressions || [];

  let html = `<div class="card">
    <div class="card-title">분류 결과</div>
    <div style="display:flex;gap:0.4rem;margin:0.4rem 0;">
      <span class="tag tag-blue">${esc(cls.content_type)}</span>
      <span class="tag tag-green">${esc(cls.content_field)}</span>
    </div>
    <p style="margin-top:0.5rem;font-size:0.9rem;color:var(--text-secondary);">${esc(cls.summary)}</p>
  </div>

  <div class="card">
    <div class="card-title">패턴 분석</div>`;

  const patternLabels = { hook: '훅', development: '전개방식', cta: 'CTA' };
  const patternColors = { hook: 'tag-purple', development: 'tag-orange', cta: 'tag-pink' };

  ['hook', 'development', 'cta'].forEach(key => {
    const p = pat[key];
    if (!p) return;
    html += `<div class="detail-section">
      <h4>${patternLabels[key]}</h4>
      <p><span class="tag ${patternColors[key]}">${esc(p.category)}</span>
        <span style="font-size:0.88rem;margin-left:0.3rem;">${esc(p.template)}</span></p>
      ${p.actual_text ? `<p style="color:var(--text-muted);font-size:0.84rem;margin-top:0.2rem;font-style:italic;">"${esc(p.actual_text)}"</p>` : ''}
    </div>`;
  });

  if (pat.analysis_note) {
    html += `<div class="detail-section"><h4>분석 노트</h4><p>${esc(pat.analysis_note)}</p></div>`;
  }
  html += `</div>`;

  if (exprs.length) {
    html += `<div class="card"><div class="card-title">핵심 표현</div>`;
    exprs.forEach(e => {
      html += `<div style="display:flex;align-items:baseline;gap:0.5rem;padding:0.3rem 0;">
        <strong style="font-size:0.88rem;">${esc(e.phrase)}</strong>
        <span class="tag tag-gray">${e.count}회</span>
        <span style="font-size:0.82rem;color:var(--text-muted);">${esc(e.context)}</span>
      </div>`;
    });
    html += `</div>`;
  }

  // New patterns confirmation
  const newPatterns = [];
  ['hook', 'development', 'cta'].forEach(key => {
    const p = pat[key];
    if (p && (p.is_new_category || p.is_new_template)) newPatterns.push(key);
  });
  if (newPatterns.length) {
    html += `<div class="card" style="border-color:var(--primary-border);background:var(--primary-light);">
      <div class="card-title">새 패턴 확인</div>
      <p style="font-size:0.84rem;color:var(--text-secondary);margin-bottom:0.5rem;">추가할 패턴을 선택하세요.</p>
      <div class="checkbox-group">`;
    newPatterns.forEach(key => {
      const p = pat[key];
      const badge = p.is_new_category ? '새 카테고리' : '새 템플릿';
      html += `<label><input type="checkbox" class="new-pattern-check" data-key="${key}" checked>
        <span>${patternLabels[key]}: <strong>${esc(p.category)}</strong> &rarr; ${esc(p.template)}</span>
        <span class="tag tag-orange" style="margin-left:auto;">${badge}</span></label>`;
    });
    html += `</div></div>`;
  }

  html += `<div style="display:flex;gap:0.5rem;margin-top:0.5rem;">
    <button class="btn btn-primary" id="btn-save-analysis">
      <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M5 13l4 4L19 7"/></svg>
      저장하기</button>
  </div>`;

  el.innerHTML = html;
  el.style.display = 'block';
  el._result = result;
  el._videoInfo = videoInfo;
  document.getElementById('btn-save-analysis').addEventListener('click', saveAnalysis);
}

async function saveAnalysis() {
  const el = document.getElementById('analysis-result');
  const btn = document.getElementById('btn-save-analysis');
  const confirmed_new = {};
  el.querySelectorAll('.new-pattern-check').forEach(cb => {
    confirmed_new[cb.dataset.key] = cb.checked;
  });
  btn.disabled = true;
  btn.textContent = '저장 중...';
  try {
    await fetchAPI('/api/analysis/save', {
      method: 'POST',
      body: JSON.stringify({ result: el._result, video_info: el._videoInfo, confirmed_new }),
    });
    showToast('분석 결과가 저장되었습니다.', 'success');
    el.style.display = 'none';
    document.getElementById('analysis-url').value = '';
    document.getElementById('upload-filename').style.display = 'none';
    refreshBadges();
  } catch (e) {
    showToast('저장 실패: ' + e.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M5 13l4 4L19 7"/></svg> 저장하기`;
  }
}
