'use strict';

const $ = (id) => document.getElementById(id);
const els = {
  stage: $('stageWrap'),
  img: $('videoImg'),
  overlay: $('overlay'),
  camLost: $('camLost'),
  live: $('liveBadge'),
  liveText: document.querySelector('#liveBadge .live-text'),
  count: $('cardCount'),
  inferMs: $('cardInferMs'),
  inferFps: $('cardInferFps'),
  videoFps: $('cardVideoFps'),
  media: $('slidesMedia'),
  title: $('slideTitle'),
  text: $('slideText'),
  counter: $('slideCounter'),
  empty: $('slidesEmpty'),
};

const KPT_COLORS = ['#ff4757', '#2ed573', '#1e90ff', '#1e90ff'];
const BOX_COLOR = '#ffd32a';

let lastResult = null;
let resultArrivedAt = 0;

function fmt1(v) {
  return (v === null || v === undefined) ? '—' : Number(v).toFixed(1);
}

async function pollState() {
  try {
    const response = await fetch('/api/state', { cache: 'no-store' });
    if (!response.ok) return;
    const state = await response.json();
    if (state.result) {
      if (!lastResult || state.result.seq !== lastResult.seq) {
        resultArrivedAt = Date.now();
      }
      lastResult = state.result;
    }
    updateCards(state);
  } catch (e) {
    /* サーバ再起動中などは次の周期で再試行する */
  }
}

function updateCards(state) {
  els.count.textContent = state.result ? String(state.result.lugs.length) : '—';
  els.inferMs.textContent = (state.infer_ms === null || state.infer_ms === undefined)
    ? '—' : String(Math.round(state.infer_ms));
  els.inferFps.textContent = fmt1(state.infer_fps);
  els.videoFps.textContent = fmt1(state.video_fps);
  const lost = state.status === 'camera_lost';
  els.camLost.hidden = !lost;
  els.live.classList.toggle('off', state.status !== 'running');
  els.liveText.textContent = lost ? '接続中…'
    : (state.status === 'ended' ? '終了' : (state.status === 'starting' ? '起動中' : 'LIVE'));
}

function contentRect(wrap) {
  const natW = els.img.naturalWidth || 1280;
  const natH = els.img.naturalHeight || 720;
  const scale = Math.min(wrap.width / natW, wrap.height / natH);
  const w = natW * scale;
  const h = natH * scale;
  return { x: (wrap.width - w) / 2, y: (wrap.height - h) / 2, w, h };
}

function drawOverlay() {
  const wrap = els.stage.getBoundingClientRect();
  const canvas = els.overlay;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const pw = Math.max(1, Math.round(wrap.width * dpr));
  const ph = Math.max(1, Math.round(wrap.height * dpr));
  if (canvas.width !== pw || canvas.height !== ph) {
    canvas.width = pw;
    canvas.height = ph;
  }
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, wrap.width, wrap.height);
  if (!lastResult) return;

  const ageMs = (lastResult.age_ms || 0) + (Date.now() - resultArrivedAt);
  if (ageMs > 1500) return;
  const alpha = ageMs <= 600 ? 1 : 1 - (ageMs - 600) / 900;
  const rect = contentRect(wrap);
  ctx.globalAlpha = Math.max(0, alpha);
  ctx.lineWidth = 4;

  for (const lug of lastResult.lugs || []) {
    const x1 = rect.x + lug.box[0] * rect.w;
    const y1 = rect.y + lug.box[1] * rect.h;
    const x2 = rect.x + lug.box[2] * rect.w;
    const y2 = rect.y + lug.box[3] * rect.h;
    ctx.strokeStyle = BOX_COLOR;
    ctx.lineWidth = 3;
    ctx.strokeRect(x1, y1, Math.max(0, x2 - x1), Math.max(0, y2 - y1));

    if (x2 - x1 >= 18) {
      ctx.font = 'bold 20px sans-serif';
      ctx.fillStyle = BOX_COLOR;
      ctx.fillText(String(Math.round((lug.conf || 0) * 100)) + '%', x1, Math.max(24, y1 - 8));
    }

    const pts = (lug.kpts || []).map((p) => [rect.x + p[0] * rect.w, rect.y + p[1] * rect.h]);
    if (pts.length >= 4) {
      ctx.strokeStyle = KPT_COLORS[2];
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(pts[2][0], pts[2][1]);
      ctx.lineTo(pts[3][0], pts[3][1]);
      ctx.stroke();
      ctx.lineWidth = 4;
    }
    const r = Math.min(7, Math.max(2.5, (x2 - x1) * 0.12));
    pts.forEach((p, i) => {
      ctx.beginPath();
      ctx.arc(p[0], p[1], r, 0, Math.PI * 2);
      ctx.fillStyle = KPT_COLORS[i] || '#ffffff';
      ctx.fill();
      ctx.lineWidth = r < 4 ? 1 : 2;
      ctx.strokeStyle = '#ffffff';
      ctx.stroke();
    });
  }
  ctx.globalAlpha = 1;
}

function frameLoop() {
  drawOverlay();
  requestAnimationFrame(frameLoop);
}

// 映像が途切れたら 2 秒ごとに開き直す
let streamTimer = null;
els.img.addEventListener('error', () => {
  if (streamTimer) return;
  streamTimer = setTimeout(() => {
    streamTimer = null;
    els.img.src = '/stream.mjpg?retry=' + Date.now();
  }, 2000);
});
els.img.addEventListener('load', () => {
  if (streamTimer) {
    clearTimeout(streamTimer);
    streamTimer = null;
  }
});

// --- スライド -----------------------------------------------------------
let slidesData = { slides: [], warnings: [] };
let slideIndex = 0;
let slideTimer = null;

async function fetchSlides() {
  try {
    const response = await fetch('/api/slides', { cache: 'no-store' });
    if (response.ok) {
      slidesData = await response.json();
    }
  } catch (e) {
    /* 次の周期で再試行する */
  }
  if (!slidesData || !Array.isArray(slidesData.slides)) {
    slidesData = { slides: [], warnings: [] };
  }
}

function clearSlideTimer() {
  if (slideTimer) {
    clearTimeout(slideTimer);
    slideTimer = null;
  }
}

async function nextSlide() {
  clearSlideTimer();
  slideIndex += 1;
  if (slideIndex >= slidesData.slides.length) {
    await fetchSlides();
    slideIndex = 0;
  }
  renderSlide();
}

function renderSlide() {
  clearSlideTimer();
  const slides = slidesData.slides;
  els.media.innerHTML = '';
  els.media.style.opacity = '0';
  if (!slides.length) {
    els.empty.hidden = false;
    els.title.textContent = '';
    els.text.textContent = '';
    els.counter.textContent = '';
    els.media.hidden = true;
    return;
  }
  els.media.hidden = false;
  els.empty.hidden = true;
  slideIndex = Math.min(Math.max(0, slideIndex), slides.length - 1);
  const slide = slides[slideIndex];

  let advanced = false;
  const advance = () => {
    if (advanced) return;
    advanced = true;
    nextSlide();
  };

  if (slide.media) {
    const url = '/slides/' + encodeURIComponent(slide.media);
    if (slide.is_video) {
      const video = document.createElement('video');
      video.src = url;
      video.muted = true;
      video.playsInline = true;
      video.autoplay = true;
      video.onended = advance;
      els.media.appendChild(video);
    } else {
      const image = document.createElement('img');
      image.src = url;
      image.alt = slide.title || '';
      els.media.appendChild(image);
    }
  }
  els.title.textContent = slide.title || '';
  els.text.textContent = slide.text || '';
  els.counter.textContent = String(slideIndex + 1) + ' / ' + String(slides.length);
  requestAnimationFrame(() => { els.media.style.opacity = '1'; });

  if (slide.seconds !== null && slide.seconds !== undefined) {
    slideTimer = setTimeout(advance, Math.max(0, Number(slide.seconds)) * 1000);
  }
}

pollState();
setInterval(pollState, 100);
requestAnimationFrame(frameLoop);
fetchSlides().then(renderSlide);
