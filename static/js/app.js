// AutoClip V3 Pro - 6-Stage AI Video Clipper & Shorts Factory

let currentVideo = null;
let currentTranscriptAssessment = null;
let currentBatchId = null;
let currentDiscoveredClips = [];
let currentRenderedClips = [];
let currentSEOCaptions = [];
let selectedExportFilenames = new Set();

// Stage 3 Configurations
let configClipCount = 10;
let configClipDuration = 60; // Strict duration (default 60s)
let configCaptionsEnabled = true;
let configBottomGradient = true;
let configStyleId = 'hormozi';
let configFaceTracking = true;
let configAspectRatio = '9:16';
let configLayout = 'fullscreen';
let configBrollFile = '';
let configRetentionBar = false;
let configRetentionColor = 'red';
let configTrimSilence = false;
let configBrandingText = '';

// Mode Configuration (Podcast vs. Gaming)
let configMode = 'podcast';                          // 'podcast' or 'gaming'
let configGamingSubMode = 'long_form';               // 'long_form' or 'short_clip'
let configGamingLayout = 'gaming_gameplay_only';     // 'gaming_gameplay_only' or 'gaming_gameplay_cam'

let captionStyles = [];
let brollList = [];
let pollTimer = null;

// Initialization
document.addEventListener("DOMContentLoaded", () => {
  setupStepperTabs();
  setupDropZone();
  loadCaptionStyles();
  loadBrolls();
  loadExistingExports();
});

// ----------------- STEPPER NAVIGATION -----------------

function setupStepperTabs() {
  document.querySelectorAll(".step-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      const step = tab.dataset.step;
      switchStep(step);
    });
  });
}

function switchStep(stepNumber) {
  // Update tabs
  document.querySelectorAll(".step-tab").forEach(tab => {
    const isCurrent = tab.dataset.step === String(stepNumber);
    tab.classList.toggle("active", isCurrent);
  });

  // Update workflow sections
  document.querySelectorAll(".workflow-step").forEach(sec => {
    sec.style.display = sec.id === `step-${stepNumber}` ? "block" : "none";
  });

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function markStepCompleted(stepNumber) {
  const tab = document.getElementById(`tab-step-${stepNumber}`);
  if (tab) tab.classList.add("completed");
}

// ----------------- STAGE 1: VIDEO INTAKE -----------------

function setupDropZone() {
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("file-input");
  if (!dropzone || !fileInput) return;

  dropzone.addEventListener("click", () => fileInput.click());

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });

  dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("dragover");
  });

  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) {
      handleFileUpload(e.target.files[0]);
    }
  });
}

async function handleFileUpload(file) {
  const statusEl = document.getElementById("intake-status");
  statusEl.innerHTML = `<span style="color: #6366f1;">⏳ Uploading and analyzing video: ${file.name}...</span>`;

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/ingest/upload", {
      method: "POST",
      body: formData
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Upload failed");
    onVideoLoaded(data.video);
  } catch (err) {
    statusEl.innerHTML = `<span style="color: #ef4444;">❌ Error: ${err.message}</span>`;
  }
}

async function handleYoutubeIngest() {
  const urlInput = document.getElementById("yt-url-input");
  const statusEl = document.getElementById("intake-status");
  const url = urlInput.value.trim();

  if (!url) {
    statusEl.innerHTML = `<span style="color: #f59e0b;">⚠️ Please paste a valid YouTube video URL</span>`;
    return;
  }

  statusEl.innerHTML = `<span style="color: #6366f1;">⏳ Downloading YouTube video stream... (May take 10-30s)</span>`;

  try {
    const res = await fetch("/api/ingest/youtube", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Download failed");
    onVideoLoaded(data.video);
  } catch (err) {
    statusEl.innerHTML = `<span style="color: #ef4444;">❌ YouTube Download Error: ${err.message}</span>`;
  }
}

async function loadSampleVideo() {
  const statusEl = document.getElementById("intake-status");
  statusEl.innerHTML = `<span style="color: #6366f1;">⏳ Loading built-in demo podcast video...</span>`;
  try {
    const res = await fetch("/api/ingest/sample");
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to load sample");
    onVideoLoaded(data.video);
  } catch (err) {
    statusEl.innerHTML = `<span style="color: #ef4444;">❌ Error: ${err.message}</span>`;
  }
}

function onVideoLoaded(video) {
  currentVideo = video;
  const statusEl = document.getElementById("intake-status");
  statusEl.innerHTML = `<span style="color: #10b981;">✅ Video loaded: <strong>${video.title || video.filename}</strong>. Ready for Stage 2!</span>`;

  const infoCard = document.getElementById("loaded-video-info");
  document.getElementById("loaded-video-title").textContent = video.title || video.filename;
  document.getElementById("loaded-video-duration").textContent = formatDuration(video.duration);
  document.getElementById("loaded-video-res").textContent = `${video.width}x${video.height} (${video.fps} FPS)`;
  document.getElementById("loaded-video-size").textContent = `${video.size_mb} MB`;
  
  if (video.thumbnail) {
    document.getElementById("loaded-video-thumb").src = video.thumbnail;
  }

  infoCard.style.display = "block";
  markStepCompleted("1");
}

// ----------------- STAGE 2: TRANSCRIPTION & ASSESSMENT -----------------

async function startStage2Transcription() {
  if (!currentVideo) return;
  switchStep("2");

  const container = document.getElementById("transcript-sentences-container");
  container.innerHTML = `
    <div style="text-align: center; padding: 40px; color: var(--text-muted);">
      <div class="pulse-dot" style="margin: 0 auto 12px auto; width: 20px; height: 20px;"></div>
      <h3 style="font-size: 18px; margin-bottom: 6px; color: #ffffff;">Transcribing Full Video with Whisper AI...</h3>
      <p style="font-size: 13px;">Extracting speech timestamps, detecting viral hooks, and calculating speech pace...</p>
    </div>
  `;

  try {
    const res = await fetch("/api/stage2/transcribe_full", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        filepath: currentVideo.filepath,
        max_duration: currentVideo.duration
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Transcription failed");

    currentTranscriptAssessment = data;
    renderTranscriptAssessment(data);
    markStepCompleted("2");
  } catch (err) {
    container.innerHTML = `<div style="color: #ef4444; padding: 20px;">❌ Transcription Error: ${err.message}</div>`;
  }
}

function renderTranscriptAssessment(data) {
  document.getElementById("assess-word-count").textContent = data.word_count || 0;
  document.getElementById("assess-duration").textContent = formatDuration(data.duration || currentVideo?.duration || 0);
  document.getElementById("assess-wpm").textContent = `${data.wpm || 150} WPM`;
  document.getElementById("assess-language").textContent = (data.language || "en").toUpperCase();
  document.getElementById("assess-hooks-count").textContent = data.key_hooks?.length || 0;

  // Render Keyword Chips
  const kwList = document.getElementById("assess-keywords-list");
  kwList.innerHTML = "";
  if (data.top_keywords && data.top_keywords.length > 0) {
    data.top_keywords.forEach(kw => {
      const chip = document.createElement("span");
      chip.className = "keyword-chip";
      chip.textContent = `#${kw}`;
      kwList.appendChild(chip);
    });
  } else {
    kwList.innerHTML = `<span class="keyword-chip">#Video</span><span class="keyword-chip">#ViralShorts</span><span class="keyword-chip">#Creator</span>`;
  }

  // Render Sentences Box
  renderSentencesList(data.sentences || []);
}

function renderSentencesList(sentences) {
  const container = document.getElementById("transcript-sentences-container");
  container.innerHTML = "";

  if (!sentences || sentences.length === 0) {
    container.innerHTML = `<p style="color: var(--text-muted); text-align: center; padding: 20px;">No speech sentences detected.</p>`;
    return;
  }

  sentences.forEach((s, idx) => {
    const item = document.createElement("div");
    item.className = "transcript-sentence-item";
    item.id = `sent-item-${idx}`;

    const hasHook = ["why", "how", "secret", "never", "truth", "crazy", "money", "best"].some(k => s.text.toLowerCase().includes(k));
    const hookBadge = hasHook ? `<span style="background: rgba(239, 68, 68, 0.2); color: #f87171; font-size: 11px; padding: 2px 6px; border-radius: 4px; margin-left: 6px;">🔥 Viral Hook</span>` : "";

    item.innerHTML = `
      <span class="transcript-time-badge">${formatDuration(s.start)} - ${formatDuration(s.end)}</span>
      <div style="flex: 1;">
        <span style="color: #f1f5f9; font-weight: 500;">${s.text}</span>
        ${hookBadge}
      </div>
    `;
    container.appendChild(item);
  });
}

function filterTranscriptSentences(query) {
  if (!currentTranscriptAssessment) return;
  const q = query.toLowerCase().trim();
  const sentences = currentTranscriptAssessment.sentences || [];

  if (!q) {
    renderSentencesList(sentences);
    return;
  }

  const filtered = sentences.filter(s => s.text.toLowerCase().includes(q));
  renderSentencesList(filtered);
}

function acceptTranscriptionAndProceed() {
  markStepCompleted("2");
  switchStep("3");
}

// ----------------- STAGE 3: CLIP CONFIGURATION -----------------

function setClipCount(count) {
  configClipCount = parseInt(count);
  const customInput = document.getElementById("custom-clip-count");
  if (customInput) customInput.value = configClipCount;

  const display = document.getElementById("clip-count-display");
  if (display) display.textContent = `${configClipCount} clips selected`;

  const gamingDisplay = document.getElementById("gaming-count-display");
  if (gamingDisplay) gamingDisplay.textContent = `${configClipCount} clips selected`;

  document.querySelectorAll("#clip-count-presets .preset-pill, #gaming-count-selector .preset-pill").forEach(pill => {
    const pillCount = parseInt(pill.getAttribute("data-count") || pill.textContent);
    pill.classList.toggle("active", pillCount === configClipCount);
  });
}

function onCustomClipCountChange(val) {
  const num = Math.max(1, Math.min(60, parseInt(val) || 10));
  configClipCount = num;
  const customInput = document.getElementById("custom-clip-count");
  if (customInput) customInput.value = num;

  const display = document.getElementById("clip-count-display");
  if (display) display.textContent = `${num} clips selected`;

  const gamingDisplay = document.getElementById("gaming-count-display");
  if (gamingDisplay) gamingDisplay.textContent = `${num} clips selected`;

  document.querySelectorAll("#clip-count-presets .preset-pill, #gaming-count-selector .preset-pill").forEach(p => {
    const pillCount = parseInt(p.getAttribute("data-count") || p.textContent);
    p.classList.toggle("active", pillCount === num);
  });
}

function setClipDuration(seconds) {
  configClipDuration = parseFloat(seconds);
  const customInput = document.getElementById("custom-clip-duration");
  if (customInput) customInput.value = configClipDuration;

  const strictBadge = document.getElementById("strict-duration-badge");
  if (strictBadge) strictBadge.textContent = `⏱️ Strict: All clips = ${configClipDuration}s`;

  const gamingDisplay = document.getElementById("gaming-duration-display");
  if (gamingDisplay) gamingDisplay.textContent = `${configClipDuration}s`;

  document.querySelectorAll("#clip-duration-presets .preset-pill, #gaming-duration-selector .preset-pill").forEach(pill => {
    const pillSec = parseFloat(pill.textContent);
    pill.classList.toggle("active", pillSec === configClipDuration);
  });
}

function onCustomClipDurationChange(val) {
  const sec = Math.max(5, parseFloat(val) || 60);
  configClipDuration = sec;
  const strictBadge = document.getElementById("strict-duration-badge");
  if (strictBadge) strictBadge.textContent = `⏱️ Strict: All clips = ${sec}s`;

  const gamingDisplay = document.getElementById("gaming-duration-display");
  if (gamingDisplay) gamingDisplay.textContent = `${sec}s`;

  document.querySelectorAll("#clip-duration-presets .preset-pill, #gaming-duration-selector .preset-pill").forEach(p => p.classList.remove("active"));
}

function toggleCaptionVisibility(enabled) {
  configCaptionsEnabled = enabled;
  const wrap = document.getElementById("caption-style-selection-wrap");
  wrap.style.opacity = enabled ? "1" : "0.4";
  wrap.style.pointerEvents = enabled ? "auto" : "none";
}

async function loadCaptionStyles() {
  try {
    const res = await fetch("/api/caption/styles");
    const data = await res.json();
    captionStyles = data.styles || [];
    renderStage3CaptionStyles(captionStyles);
  } catch (e) {
    console.error("Caption styles error:", e);
  }
}

function setMode(mode) {
    configMode = mode;
    const podcastPanel = document.getElementById('podcast-mode-panel');
    const gamingPanel = document.getElementById('gaming-mode-panel');
    if (podcastPanel) podcastPanel.style.display = mode === 'podcast' ? 'block' : 'none';
    if (gamingPanel) gamingPanel.style.display = mode === 'gaming' ? 'block' : 'none';
    document.querySelectorAll('.mode-switch-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.mode === mode);
    });
    // Auto-recommend MrBeast caption style for Gaming Mode if on default Hormozi
    if (mode === 'gaming' && configStyleId === 'hormozi') {
        configStyleId = 'mrbeast';
        document.querySelectorAll(".style-preset-card").forEach(c => {
            c.classList.toggle("selected", c.dataset.styleId === 'mrbeast');
        });
    }
    // Ensure gaming caption styles grid is rendered when switching
    if (mode === 'gaming' && captionStyles.length > 0) {
        renderStage3CaptionStyles(captionStyles, 'gaming-style-cards-grid');
    }
}

function setGamingSubMode(subMode) {
    configGamingSubMode = subMode;
    const durationEl = document.getElementById('gaming-duration-display');
    const countEl = document.getElementById('gaming-count-display');
    const durSel = document.getElementById('gaming-duration-selector');
    const countSel = document.getElementById('gaming-count-selector');
    const shortNotice = document.getElementById('gaming-shortclip-notice');

    if (subMode === 'short_clip') {
        configClipDuration = 60;
        configClipCount = 1;
        if (durationEl) durationEl.textContent = '60s (locked)';
        if (countEl) countEl.textContent = '1 clip (locked)';
        if (durSel) durSel.style.display = 'none';
        if (countSel) countSel.style.display = 'none';
        if (shortNotice) shortNotice.style.display = 'block';
    } else {
        if (durSel) durSel.style.display = 'block';
        if (countSel) countSel.style.display = 'block';
        if (shortNotice) shortNotice.style.display = 'none';
        if (durationEl) durationEl.textContent = `${configClipDuration}s`;
        if (countEl) countEl.textContent = `${configClipCount} clips`;
    }
    document.querySelectorAll('.gaming-submode-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.submode === subMode);
    });
}

function setGamingLayout(layout) {
    configGamingLayout = layout;
    document.querySelectorAll('.gaming-layout-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.layout === layout);
    });
}

function renderStage3CaptionStyles(styles, targetGridId = null) {
  const gridIds = targetGridId ? [targetGridId] : ["stage3-style-cards-grid", "gaming-style-cards-grid"];

  gridIds.forEach(gridId => {
    const grid = document.getElementById(gridId);
    if (!grid) return;
    grid.innerHTML = "";

    styles.forEach(st => {
      const card = document.createElement("div");
      card.className = "style-preset-card" + (st.id === configStyleId ? " selected" : "");
      card.dataset.styleId = st.id;
      card.onclick = () => {
        configStyleId = st.id;
        document.querySelectorAll(".style-preset-card").forEach(c => {
          c.classList.toggle("selected", c.dataset.styleId === st.id);
        });
      };

      let hexHighlight = "#00e6ff";
      if (st.highlight_color && st.highlight_color.startsWith("&H")) {
        const raw = st.highlight_color.replace("&H00", "").replace("&", "");
        if (raw.length === 6) {
          hexHighlight = `#${raw.substring(4,6)}${raw.substring(2,4)}${raw.substring(0,2)}`;
        }
      }

      card.innerHTML = `
        <div style="font-size: 11px; text-transform: uppercase; font-weight: 700; color: #a5b4fc; margin-bottom: 2px;">${st.creator}</div>
        <h4 style="font-size: 13px; font-weight: 800; margin-bottom: 4px; color: #ffffff;">${st.name}</h4>
        <div style="font-size: 12px; font-weight: 900; color: #ffffff; background: rgba(0,0,0,0.5); padding: 4px; border-radius: 4px; text-align: center;">
          VIRAL <span style="color: ${hexHighlight};">${st.name.split(' ')[0].toUpperCase()}</span>
        </div>
      `;
      grid.appendChild(card);
    });
  });
}

function selectAspect(aspect, element) {
  configAspectRatio = aspect;
  document.querySelectorAll(".aspect-card").forEach(c => c.classList.remove("selected"));
  element.classList.add("selected");
}

function onLayoutChange(val) {
  configLayout = val;
  const brollWrap = document.getElementById("stage3-broll-wrap");
  brollWrap.style.display = val === "split_broll" ? "block" : "none";
}

async function loadBrolls() {
  try {
    const res = await fetch("/api/broll/list");
    const data = await res.json();
    brollList = data.brolls || [];
    const select = document.getElementById("stage3-broll-select");
    if (!select) return;
    select.innerHTML = "";
    brollList.forEach(b => {
      const opt = document.createElement("option");
      opt.value = b.filename;
      opt.textContent = `${b.name} (${b.size_mb} MB)`;
      select.appendChild(opt);
    });
  } catch (e) {
    console.error("B-roll error:", e);
  }
}

// ----------------- STAGE 4: AI HIGHLIGHTS & COMPLETE RENDER -----------------

async function startStage4HighlightAndRender() {
  if (!currentVideo) {
    alert("Please load a video first!");
    return;
  }

  // Pull latest inputs
  configFaceTracking = document.getElementById("toggle-face-tracking") ? document.getElementById("toggle-face-tracking").checked : true;
  configCaptionsEnabled = document.getElementById("toggle-captions") ? document.getElementById("toggle-captions").checked : true;
  configBottomGradient = document.getElementById("toggle-bottom-gradient") ? document.getElementById("toggle-bottom-gradient").checked : true;
  configTrimSilence = document.getElementById("toggle-stage3-silence") ? document.getElementById("toggle-stage3-silence").checked : false;
  
  const gamingBranding = document.getElementById("gaming-branding-text")?.value.trim();
  const podcastBranding = document.getElementById("branding-text-input")?.value.trim();
  configBrandingText = (configMode === 'gaming' && gamingBranding) ? gamingBranding : (podcastBranding || gamingBranding || '');

  configBrollFile = document.getElementById("stage3-broll-select")?.value || "";

  if (configMode === 'gaming' && configGamingSubMode === 'short_clip') {
    configClipCount = 1;
    configClipDuration = 60;
  }

  markStepCompleted("3");
  switchStep("4");

  // Reset stage 4 UI
  document.getElementById("stage4-progress-bar").style.width = "5%";
  document.getElementById("stage4-progress-pct").textContent = "5%";
  document.getElementById("stage4-progress-status").textContent = `Discovering top ${configClipCount} highlight moments with strict ${configClipDuration}s duration...`;
  document.getElementById("stage4-duration-callout").textContent = `All clips set to: ${configClipDuration}s`;
  document.getElementById("stage4-completion-banner").style.display = "none";

  const previewGrid = document.getElementById("stage4-clips-preview-grid");
  previewGrid.innerHTML = `
    <div style="grid-column: 1/-1; text-align: center; padding: 30px; color: var(--text-muted);">
      <div class="pulse-dot" style="margin: 0 auto 10px auto;"></div>
      Analyzing transcription sentences and aligning clips strictly to ${configClipDuration} seconds...
    </div>
  `;

  try {
    const res = await fetch("/api/stage4/discover_and_render", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        filepath: currentVideo.filepath,
        duration: currentVideo.duration,
        clip_count: configClipCount,
        clip_duration: configClipDuration,
        enable_captions: configCaptionsEnabled,
        enable_bottom_gradient: configBottomGradient,
        style_id: configStyleId,
        enable_face_tracking: configFaceTracking,
        watermark_text: configBrandingText || null,
        aspect_ratio: configAspectRatio,
        mode: configMode,
        gaming_sub_mode: configGamingSubMode,
        gaming_layout: configMode === 'gaming' ? configGamingLayout : configLayout,
        layout: configMode === 'gaming' ? configGamingLayout : configLayout,
        broll_filename: configBrollFile,
        trim_silence: configTrimSilence,
        sentences: currentTranscriptAssessment?.sentences || null
      })
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Stage 4 failed to initialize");

    currentBatchId = data.batch_id;
    currentDiscoveredClips = data.discovered_clips || [];
    document.getElementById("stage4-discovered-count").textContent = currentDiscoveredClips.length;

    renderStage4DiscoveredPreview(currentDiscoveredClips);
    startBatchPolling(data.batch_id);

  } catch (err) {
    document.getElementById("stage4-progress-status").innerHTML = `<span style="color: #ef4444;">❌ Error: ${err.message}</span>`;
  }
}

function renderStage4DiscoveredPreview(clips) {
  const grid = document.getElementById("stage4-clips-preview-grid");
  grid.innerHTML = "";

  clips.forEach(clip => {
    const card = document.createElement("div");
    card.className = "clip-card glass-panel";
    card.id = `stage4-clip-${clip.id}`;
    card.innerHTML = `
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
        <span class="clip-score-badge" style="background: ${clip.color || '#6366f1'}20; color: ${clip.color || '#a5b4fc'}; border: 1px solid ${clip.color || '#6366f1'}40; margin: 0;">
          ${clip.tag || '🔥 Viral Hook'} · Score: ${clip.score || 95}/100
        </span>
        <span class="meta-badge" style="background: rgba(16, 185, 129, 0.2); color: #34d399; font-weight: 800;">
          ${clip.duration}s
        </span>
      </div>
      <h4 style="font-size: 15px; font-weight: 800; color: #ffffff; margin-bottom: 4px;">Clip #${clip.id}: ${clip.title}</h4>
      <p style="font-size: 12px; color: var(--text-muted); font-style: italic; margin-bottom: 8px;">"${clip.quote || ''}"</p>
      <div style="font-size: 11px; color: #a5b4fc;">
        ⏱️ Time: ${formatDuration(clip.start)} - ${formatDuration(clip.end)} (${clip.duration}s)
      </div>
    `;
    grid.appendChild(card);
  });
}

function startBatchPolling(batchId) {
  if (pollTimer) clearInterval(pollTimer);

  pollTimer = setInterval(async () => {
    try {
      const res = await fetch(`/api/batch_jobs/${batchId}`);
      if (!res.ok) return;
      const job = await res.json();

      const pct = job.progress || 5;
      document.getElementById("stage4-progress-bar").style.width = `${pct}%`;
      document.getElementById("stage4-progress-pct").textContent = `${pct}%`;
      document.getElementById("stage4-progress-status").textContent = job.step || "Rendering clips...";
      document.getElementById("stage4-clips-counter").textContent = `Clips Rendered: ${job.completed_count || 0} / ${job.total || configClipCount}`;
      document.getElementById("stage4-current-action").textContent = job.current_title ? `Rendering: ${job.current_title}` : "Encoding...";

      if (job.status === "completed") {
        clearInterval(pollTimer);
        pollTimer = null;

        currentRenderedClips = job.rendered_clips || [];
        currentSEOCaptions = job.seo_captions || [];

        document.getElementById("stage4-progress-bar").style.width = "100%";
        document.getElementById("stage4-progress-pct").textContent = "100%";
        document.getElementById("stage4-completion-banner").style.display = "block";
        document.getElementById("stage4-progress-title").textContent = `🎉 Complete Render Finished! (${job.completed_count} Shorts Generated)`;

        markStepCompleted("4");
        renderStage5Gallery(currentRenderedClips);
        renderStage6SEOCaptions(currentSEOCaptions);
      }
    } catch (e) {
      console.error("Polling error:", e);
    }
  }, 1200);
}

// ----------------- STAGE 5: DOWNLOAD & BATCH ZIP -----------------

function renderStage5Gallery(renderedClips) {
  const grid = document.getElementById("stage5-exports-grid");
  grid.innerHTML = "";

  const total = renderedClips.length;
  document.getElementById("zip-clips-count").textContent = total;
  document.getElementById("btn-zip-count").textContent = total;
  document.getElementById("gallery-count").textContent = total;
  document.getElementById("export-count-badge").textContent = total;

  selectedExportFilenames = new Set(renderedClips.map(c => c.filename));
  updateSelectedZipCount();

  if (total === 0) {
    grid.innerHTML = `<p style="grid-column: 1/-1; text-align: center; color: var(--text-muted); padding: 40px;">No rendered clips found. Please complete Stage 4 rendering.</p>`;
    return;
  }

  renderedClips.forEach(c => {
    const card = document.createElement("div");
    card.className = "export-card glass-panel";
    card.id = `export-card-${c.clip_num}`;

    card.innerHTML = `
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
        <span class="seo-clip-badge">Clip #${c.clip_num}</span>
        <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 700; color: #a5b4fc; cursor: pointer;">
          <input type="checkbox" checked onchange="toggleSelectExportFile('${c.filename}', this.checked)" style="accent-color: #6366f1; width: 16px; height: 16px;">
          Include in ZIP
        </label>
      </div>

      <video class="export-video-player" src="${c.url}" controls preload="metadata"></video>

      <div style="margin-top: 10px;">
        <h4 style="font-size: 14px; font-weight: 800; color: #ffffff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
          ${c.title || c.filename}
        </h4>
        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 4px; font-size: 12px; color: var(--text-muted);">
          <span>⏱️ ${c.duration}s (${c.size_mb} MB)</span>
          <span style="color: #34d399; font-weight: 700;">1080p HD</span>
        </div>
      </div>

      <div class="export-card-actions">
        <a href="${c.url}" download="${c.filename}" class="btn-primary" style="padding: 8px 16px; font-size: 12px; text-decoration: none; width: 100%; text-align: center;">
          ⬇️ Download This Video (MP4)
        </a>
      </div>
    `;
    grid.appendChild(card);
  });
}

function toggleSelectExportFile(filename, isChecked) {
  if (isChecked) {
    selectedExportFilenames.add(filename);
  } else {
    selectedExportFilenames.delete(filename);
  }
  updateSelectedZipCount();
}

function toggleSelectAllExports(selectAll) {
  if (selectAll) {
    selectedExportFilenames = new Set(currentRenderedClips.map(c => c.filename));
  } else {
    selectedExportFilenames.clear();
  }
  document.querySelectorAll("#stage5-exports-grid input[type='checkbox']").forEach(cb => cb.checked = selectAll);
  updateSelectedZipCount();
}

function updateSelectedZipCount() {
  document.getElementById("selected-zip-count").textContent = selectedExportFilenames.size;
}

async function clearAllExports() {
  if (!confirm("Are you sure you want to clear all exported videos from disk? This cannot be undone.")) return;
  try {
    const res = await fetch("/api/exports/clear_all", { method: "POST" });
    if (res.ok) {
      currentRenderedClips = [];
      selectedExportFilenames.clear();
      renderStage5Gallery([]);
      loadExistingExports();
    }
  } catch (e) {
    alert("Error clearing exports: " + e.message);
  }
}

function downloadBatchZip() {
  if (!currentBatchId) {
    window.location.href = "/api/exports/zip";
    return;
  }
  window.location.href = `/api/batch_jobs/${currentBatchId}/zip`;
}

async function downloadSelectedClipsZip() {
  const filenames = Array.from(selectedExportFilenames);
  if (filenames.length === 0) {
    alert("Please select at least one video checkbox to download as ZIP!");
    return;
  }

  try {
    const res = await fetch("/api/exports/zip_selected", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filenames })
    });
    if (!res.ok) throw new Error("Failed to generate zip");
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `autoclip_selected_${filenames.length}_shorts.zip`;
    document.body.appendChild(a);
    a.click();
    a.remove();
  } catch (err) {
    alert("ZIP error: " + err.message);
  }
}

// ----------------- STAGE 6: SEO READY-TO-COPY CAPTIONS & 5 HASHTAGS -----------------

function renderStage6SEOCaptions(captions) {
  const container = document.getElementById("stage6-seo-cards-container");
  container.innerHTML = "";

  if (!captions || captions.length === 0) {
    container.innerHTML = `<p style="text-align: center; color: var(--text-muted); padding: 40px;">No captions generated yet. Finish Stage 4 rendering first.</p>`;
    return;
  }

  captions.forEach(c => {
    const card = document.createElement("div");
    card.className = "seo-card glass-panel";
    card.id = `seo-card-${c.clip_index}`;

    const hashtagsHtml = (c.hashtags || []).map(tag => `<span class="seo-hashtag-pill">${tag}</span>`).join("");

    card.innerHTML = `
      <div class="seo-header">
        <div style="display: flex; align-items: center; gap: 10px;">
          <span class="seo-clip-badge">Video #${c.clip_index}</span>
          <h3 style="font-size: 16px; font-weight: 800; color: #ffffff;">${c.title}</h3>
        </div>
        <button class="btn-copy-caption" id="btn-copy-${c.clip_index}" onclick="copySingleCaption(${c.clip_index})">
          📋 Copy Caption & 5 Hashtags
        </button>
      </div>

      <div class="seo-caption-box" id="caption-text-${c.clip_index}">${c.formatted_copy}</div>

      <div style="margin-top: 10px;">
        <span style="font-size: 12px; color: var(--text-muted); display: block; margin-bottom: 6px;">Targeted 5 Viral Hashtags:</span>
        <div class="seo-hashtags-row">
          ${hashtagsHtml}
        </div>
      </div>
    `;
    container.appendChild(card);
  });
}

function copySingleCaption(clipIndex) {
  const textEl = document.getElementById(`caption-text-${clipIndex}`);
  const btn = document.getElementById(`btn-copy-${clipIndex}`);
  if (!textEl) return;

  navigator.clipboard.writeText(textEl.textContent).then(() => {
    btn.classList.add("copied");
    btn.innerHTML = `✓ Copied! Ready to Paste`;
    setTimeout(() => {
      btn.classList.remove("copied");
      btn.innerHTML = `📋 Copy Caption & 5 Hashtags`;
    }, 2500);
  });
}

function copyAllCaptionsToClipboard() {
  if (!currentSEOCaptions || currentSEOCaptions.length === 0) {
    alert("No captions available to copy yet!");
    return;
  }

  const allFormatted = currentSEOCaptions.map((c, i) => {
    return `=== VIDEO #${c.clip_index || (i + 1)}: ${c.title} ===\n\n${c.formatted_copy}\n\n--------------------------------------------`;
  }).join("\n\n");

  navigator.clipboard.writeText(allFormatted).then(() => {
    alert(`🎉 Successfully copied all ${currentSEOCaptions.length} SEO captions and hashtags to clipboard!`);
  });
}

function exportCaptionsAsTxt() {
  if (!currentSEOCaptions || currentSEOCaptions.length === 0) {
    alert("No captions available to export yet!");
    return;
  }

  const content = currentSEOCaptions.map((c, i) => {
    return `=== VIDEO #${c.clip_index || (i + 1)}: ${c.title} ===\n\n${c.formatted_copy}\n\n============================================\n`;
  }).join("\n");

  const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `autoclip_seo_captions_and_hashtags.txt`;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

// ----------------- UTILITIES & HELPERS -----------------

async function loadExistingExports() {
  try {
    const res = await fetch("/api/exports");
    const data = await res.json();
    const countBadge = document.getElementById("export-count-badge");
    if (countBadge) countBadge.textContent = data.exports?.length || 0;
  } catch (e) {}
}

function formatDuration(sec) {
  const sTotal = Math.max(0, parseFloat(sec) || 0);
  const h = Math.floor(sTotal / 3600);
  const m = Math.floor((sTotal % 3600) / 60);
  const s = Math.floor(sTotal % 60);
  if (h > 0) {
    return `${h}:${m < 10 ? '0' : ''}${m}:${s < 10 ? '0' : ''}${s}`;
  }
  return `${m}:${s < 10 ? '0' : ''}${s}`;
}
