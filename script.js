(() => {
  const data = window.BU_DATA;
  if (!data) return;

  // ---------- 1. Multi-Agent Gallery with 4D Video, Interactive 3D & Rule/Rubric Verdicts ----------
  const galleryList = document.getElementById("gallery-list");
  const filterBtns = document.querySelectorAll("[data-gallery-filter]");
  let activeFilter = "all";

  const DIM_META = [
    { key: "instr", label: "Instr." },
    { key: "geom", label: "Geom." },
    { key: "phys", label: "Phys." },
    { key: "mat", label: "Mat." },
    { key: "light", label: "Light." },
    { key: "cam", label: "Cam." },
    { key: "motion", label: "Motion" }
  ];

  const taskState = {};
  const live3dQueue = [];
  const MAX_LIVE_3D = 2;

  data.tasks.forEach((t) => {
    const defaultMode =
      t.primaryKind === "3d"
        ? "split"
        : t.primaryKind === "renders"
        ? "renders"
        : "video";
    const hasVideoInput = t.inputs.some((x) => x.type === "video");
    const hasImageInput = t.inputs.some((x) => x.type === "image");
    taskState[t.id] = {
      agentIdx: 0,
      mode: defaultMode, // "video" | "sync" | "split" | "3d" | "renders" | "compare"
      renderIdx: 0,
      inputTab: hasVideoInput ? "video" : hasImageInput ? "images" : "text",
      live3d: false,
      autoRotate: false,
      promptOpen: false,
      ruleFilter: "all", // "all" | "pass" | "missed"
      rulesExpanded: false
    };
  });

  // Auto-activate live 3D for the first 3D-primary task
  const first3d = data.tasks.find((t) => t.primaryKind === "3d");
  if (first3d) {
    taskState[first3d.id].live3d = true;
    live3dQueue.push(first3d.id);
  }

  function activateLive3d(taskId) {
    const st = taskState[taskId];
    if (!st) return;
    st.live3d = true;
    const pos = live3dQueue.indexOf(taskId);
    if (pos >= 0) live3dQueue.splice(pos, 1);
    live3dQueue.push(taskId);
    while (live3dQueue.length > MAX_LIVE_3D) {
      const evicted = live3dQueue.shift();
      if (evicted && evicted !== taskId && taskState[evicted]) {
        taskState[evicted].live3d = false;
        updateTaskStage(evicted);
      }
    }
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function scoreTier(v) {
    if (v >= 8.0) return "hi";
    if (v >= 6.0) return "mid";
    return "lo";
  }

  function formatGlbSize(kb) {
    if (!kb) return "";
    return kb >= 1024 ? `${(kb / 1024).toFixed(1)} MB` : `${Math.round(kb)} KB`;
  }

  function renderRuleDots(rules) {
    if (!rules || !rules.length) return "";
    return `<div class="rule-dot-row" title="Per-rule pass/partial/fail">${rules
      .map((r) => `<span class="rule-dot ${r.status}"></span>`)
      .join("")}</div>`;
  }

  function renderInputPane(task) {
    const st = taskState[task.id];
    const videos = task.inputs.filter((i) => i.type === "video");
    const images = task.inputs.filter((i) => i.type === "image");
    const audios = task.inputs.filter((i) => i.type === "audio");
    const hasBothMedia = videos.length > 0 && images.length > 0;

    let stageHtml = "";
    if (task.inputKind === "text") {
      stageHtml = `
        <div class="input-text-spec">
          <strong>Text-Only Specification (No Reference Image)</strong>
          <ul>
            ${(task.specBullets || []).map((b) => `<li>${escapeHtml(b)}</li>`).join("")}
          </ul>
        </div>`;
    } else if (videos.length > 0 && (!hasBothMedia || st.inputTab === "video")) {
      const v = videos[0];
      stageHtml = `
        <div class="input-video-box">
          <video src="${v.src}" controls muted loop playsinline preload="metadata"></video>
        </div>`;
    } else if (images.length === 1) {
      const img = images[0];
      stageHtml = `
        <div class="input-img-single">
          <img src="${img.src}" alt="${escapeHtml(img.label)}"
            data-zoom-img="${img.src}"
            data-zoom-title="${escapeHtml(task.id)} — Initial Input (${escapeHtml(img.label)})"
            data-zoom-foot="${escapeHtml(task.inputNotes)}" />
        </div>`;
    } else if (images.length > 1) {
      stageHtml = `
        <div class="input-img-grid">
          ${images
            .slice(0, 6)
            .map(
              (img) => `
            <div class="input-img-tile"
              data-zoom-img="${img.src}"
              data-zoom-title="${escapeHtml(task.id)} — Initial Input (${escapeHtml(img.label)})"
              data-zoom-foot="${escapeHtml(task.inputNotes)}">
              <img src="${img.src}" alt="${escapeHtml(img.label)}" />
              <span>${escapeHtml(img.label)}</span>
            </div>`
            )
            .join("")}
        </div>`;
    }

    return `
      <div class="pane-header">
        <span class="pane-label">Initial Input</span>
        ${
          hasBothMedia
            ? `<div class="input-mode-tabs">
                <button class="mini-tab ${st.inputTab === "video" ? "active" : ""}" data-input-tab="video" type="button">Motion Ref</button>
                <button class="mini-tab ${st.inputTab === "images" ? "active" : ""}" data-input-tab="images" type="button">Views (${images.length})</button>
              </div>`
            : `<span class="pane-sub">${escapeHtml(task.inputBadge)}</span>`
        }
      </div>
      <div class="input-stage">${stageHtml}</div>
      ${
        audios.length
          ? `<div class="input-audio-bar">
              <span class="input-audio-label">Audio Driving Track &middot; ${escapeHtml(audios[0].label)}</span>
              <audio src="${audios[0].src}" controls preload="metadata"></audio>
            </div>`
          : ""
      }
      ${
        task.roleMap && task.roleMap.length
          ? `<div class="role-map-box">
              <div class="role-map-title">Constraint &amp; Reference Roles</div>
              ${task.roleMap
                .map(
                  (rm) => `
                <div class="role-map-item">
                  <span class="role-map-key ${rm.neg ? "neg" : ""}">${escapeHtml(rm.key)}</span>
                  <span>${escapeHtml(rm.desc)}</span>
                </div>`
                )
                .join("")}
            </div>`
          : ""
      }
      <p class="input-notes">${escapeHtml(task.inputNotes)}</p>
      <div class="constraint-chips">
        ${(task.constraints || []).map((c) => `<span class="constraint-chip">${escapeHtml(c)}</span>`).join("")}
      </div>`;
  }

  function renderStageContent(task) {
    const st = taskState[task.id];
    const agent = task.agents[st.agentIdx] || task.agents[0];
    const posterSrc =
      agent.poster || (agent.renders && agent.renders[0] ? agent.renders[0].src : "");

    // 2x2 Synchronized Video Compare
    if (st.mode === "sync") {
      return `
        <div class="sync-bar">
          <span>Synchronized 4-agent video comparison &middot; click any panel to inspect rules</span>
          <div class="sync-actions">
            <button class="hud-btn" data-sync-action="play" type="button">Play All</button>
            <button class="hud-btn" data-sync-action="pause" type="button">Pause</button>
            <button class="hud-btn" data-sync-action="restart" type="button">Restart</button>
          </div>
        </div>
        <div class="stage-compare-grid">
          ${task.agents
            .map((ag, idx) => {
              const p = ag.poster || (ag.renders && ag.renders[0] ? ag.renders[0].src : "");
              return `
                <div class="compare-cell" data-pick-agent-focus="${idx}">
                  <div class="compare-cell-head">
                    <span class="compare-cell-model">
                      <img src="${ag.icon}" alt="" />
                      <span>${escapeHtml(ag.name)}</span>
                    </span>
                    <span class="hud-metric">${ag.rubric !== null ? ag.rubric.toFixed(2) : "—"} &middot; ${ag.rulesPct !== null ? ag.rulesPct.toFixed(0) + "%" : "—"}</span>
                  </div>
                  ${
                    ag.video
                      ? `<video class="compare-cell-video" data-sync-video src="${ag.video}" poster="${p}" muted loop playsinline autoplay preload="metadata"></video>`
                      : `<img class="compare-cell-img" src="${p}" alt="${escapeHtml(ag.name)}" />`
                  }
                </div>`;
            })
            .join("")}
        </div>`;
    }

    // 2x2 Static Render Compare (for 3D tasks)
    if (st.mode === "compare") {
      return `
        <div class="stage-compare-grid">
          ${task.agents
            .map((ag, idx) => {
              const p = ag.poster || (ag.renders && ag.renders[0] ? ag.renders[0].src : "");
              return `
                <div class="compare-cell" data-pick-agent-focus="${idx}">
                  <div class="compare-cell-head">
                    <span class="compare-cell-model">
                      <img src="${ag.icon}" alt="" />
                      <span>${escapeHtml(ag.name)}</span>
                    </span>
                    <span class="hud-metric">${ag.rubric !== null ? ag.rubric.toFixed(2) : "—"} &middot; ${ag.rulesPct !== null ? ag.rulesPct.toFixed(0) + "%" : "—"}</span>
                  </div>
                  <img class="compare-cell-img" src="${p}" alt="${escapeHtml(ag.name)} render" />
                </div>`;
            })
            .join("")}
        </div>`;
    }

    // Single-agent Native Blender Cycles 4D Video
    if (st.mode === "video" && agent.video) {
      return `
        <div class="stage-video-wrap">
          <div class="stage-meta-bar">
            <div class="stage-meta-left">
              <img src="${agent.icon}" alt="" />
              <strong>${escapeHtml(agent.name)}</strong>
              <span class="hud-metric">Rubric ${agent.rubric !== null ? agent.rubric.toFixed(2) : "—"}</span>
              <span class="hud-metric">Rules ${agent.rulesPct !== null ? agent.rulesPct.toFixed(1) + "%" : "—"}</span>
              ${agent.allPerfect ? `<span class="hud-ap">All-Perfect</span>` : ""}
            </div>
            <div class="stage-meta-right">
              <button class="link-btn" data-open-video-modal type="button">Expand video</button>
            </div>
          </div>
          <video src="${agent.video}" ${posterSrc ? `poster="${posterSrc}"` : ""} controls autoplay muted loop playsinline preload="metadata"></video>
        </div>`;
    }

    // Multi-View Renders
    if (st.mode === "renders" || (!agent.glb && !agent.video)) {
      const renders = agent.renders || [];
      const curIdx = Math.min(st.renderIdx, Math.max(0, renders.length - 1));
      const cur = renders[curIdx];
      return `
        <div class="stage-renders">
          <div class="stage-meta-bar">
            <div class="stage-meta-left">
              <img src="${agent.icon}" alt="" />
              <strong>${escapeHtml(agent.name)}</strong>
              <span class="hud-metric">${cur ? escapeHtml(cur.label) : "Renders"}</span>
            </div>
            <div class="stage-meta-right">
              <span class="hud-metric">Click image to expand</span>
            </div>
          </div>
          <div class="stage-render-main">
            ${
              cur
                ? `<img src="${cur.src}" alt="${escapeHtml(cur.label)}"
                    data-zoom-img="${cur.src}"
                    data-zoom-title="${escapeHtml(task.id)} — ${escapeHtml(agent.name)} (${escapeHtml(cur.label)})"
                    data-zoom-foot="Rubric ${agent.rubric.toFixed(2)} / 10 · Rules ${agent.rulesPct.toFixed(1)}%" />`
                : `<div style="padding:40px;text-align:center;color:#555;">No render preview available.</div>`
            }
          </div>
          ${
            renders.length > 1
              ? `<div class="stage-render-thumbs">
                  ${renders
                    .map(
                      (r, idx) => `
                    <button class="render-thumb ${idx === curIdx ? "active" : ""}" data-pick-render="${idx}" title="${escapeHtml(r.label)}" type="button">
                      <img src="${r.src}" alt="${escapeHtml(r.label)}" />
                    </button>`
                    )
                    .join("")}
                </div>`
              : ""
          }
        </div>`;
    }

    // Side-by-Side Cycles Render + Interactive 3D Split View (default for 3D tasks)
    if (st.mode === "split" && agent.glb) {
      const renders = agent.renders || [];
      const curIdx = Math.min(st.renderIdx, Math.max(0, renders.length - 1));
      const cur = renders[curIdx];
      const orbit = agent.cameraOrbit || "35deg 68deg 102%";
      const glbLabel = formatGlbSize(agent.glbKB);

      const right3d = st.live3d
        ? `
          <div class="stage-3d">
            <div class="split-col-bar">
              <strong>Interactive 3D</strong>
              <span>Basic PBR &middot; ${glbLabel}</span>
            </div>
            <model-viewer
              id="mv-${task.id}"
              src="${agent.glb}?v=8"
              ${posterSrc ? `poster="${posterSrc}"` : ""}
              camera-controls
              bounds="tight"
              camera-orbit="${orbit}"
              min-camera-orbit="auto auto 30%"
              max-camera-orbit="auto auto 220%"
              field-of-view="34deg"
              touch-action="pan-y"
              shadow-intensity="0.85"
              environment-image="neutral"
              exposure="1.05"
              ${st.autoRotate ? "auto-rotate" : ""}
              alt="${escapeHtml(task.id)} 3D model by ${escapeHtml(agent.name)}"
            ></model-viewer>
            <div class="viewport-controls-bar">
              <div class="hud-actions">
                <button class="hud-btn ${st.autoRotate ? "active" : ""}" data-3d-action="rotate" type="button">Auto-Rotate</button>
                <button class="hud-btn" data-3d-action="reset" type="button">Reset</button>
              </div>
              <button class="link-btn" data-3d-action="fullscreen" type="button">Expand 3D</button>
            </div>
          </div>`
        : `
          <div class="split-col-bar">
            <strong>Interactive 3D</strong>
            <span>Basic PBR &middot; ${glbLabel}</span>
          </div>
          <div class="lazy-3d-poster" data-activate-3d>
            ${
              posterSrc
                ? `<img src="${posterSrc}" alt="${escapeHtml(agent.name)} 3D preview" />`
                : ""
            }
            <span class="lazy-3d-cta">Load Interactive 3D</span>
          </div>`;

      return `
        <div class="stage-split">
          <div class="split-render-col">
            <div class="split-col-bar">
              <strong>Cycles Render</strong>
              <span>${cur ? escapeHtml(cur.label) : escapeHtml(agent.name)}</span>
            </div>
            <div class="split-render-hero">
              ${
                cur
                  ? `<img src="${cur.src}" alt="${escapeHtml(cur.label)}"
                      data-zoom-img="${cur.src}"
                      data-zoom-title="${escapeHtml(task.id)} — ${escapeHtml(agent.name)} (${escapeHtml(cur.label)})"
                      data-zoom-foot="Rubric ${agent.rubric.toFixed(2)} / 10 · Rules ${agent.rulesPct.toFixed(1)}%" />`
                  : `<div style="padding:32px;color:#555;font-size:13px;">No render available.</div>`
              }
            </div>
            ${
              renders.length > 1
                ? `<div class="split-render-thumbs">
                    ${renders
                      .map(
                        (r, idx) => `
                      <button class="render-thumb ${idx === curIdx ? "active" : ""}" data-pick-render="${idx}" title="${escapeHtml(r.label)}" type="button">
                        <img src="${r.src}" alt="${escapeHtml(r.label)}" />
                      </button>`
                      )
                      .join("")}
                  </div>`
                : ""
            }
          </div>
          <div class="split-3d-col">${right3d}</div>
        </div>`;
    }

    // Full-Width Interactive 3D
    const orbit = agent.cameraOrbit || "35deg 68deg 102%";
    const glbLabel = formatGlbSize(agent.glbKB);
    const metaBar = `
      <div class="stage-meta-bar">
        <div class="stage-meta-left">
          <img src="${agent.icon}" alt="" />
          <strong>${escapeHtml(agent.name)}</strong>
          <span class="hud-metric">Rubric ${agent.rubric !== null ? agent.rubric.toFixed(2) : "—"}</span>
          <span class="hud-metric">Rules ${agent.rulesPct !== null ? agent.rulesPct.toFixed(1) + "%" : "—"}</span>
          ${agent.allPerfect ? `<span class="hud-ap">All-Perfect</span>` : ""}
        </div>
        <div class="stage-meta-right">
          <span class="hud-metric">Basic PBR 3D &middot; ${glbLabel}</span>
        </div>
      </div>`;

    if (!st.live3d) {
      return `
        <div>
          ${metaBar}
          <div class="lazy-3d-poster" data-activate-3d>
            ${
              posterSrc
                ? `<img src="${posterSrc}" alt="${escapeHtml(agent.name)} 3D preview" />`
                : ""
            }
            <span class="lazy-3d-cta">Load Interactive 3D Scene</span>
          </div>
        </div>`;
    }

    return `
      <div class="stage-3d">
        ${metaBar}
        <model-viewer
          id="mv-${task.id}"
          src="${agent.glb}?v=8"
          ${posterSrc ? `poster="${posterSrc}"` : ""}
          camera-controls
          bounds="tight"
          camera-orbit="${orbit}"
          min-camera-orbit="auto auto 30%"
          max-camera-orbit="auto auto 220%"
          field-of-view="34deg"
          touch-action="pan-y"
          shadow-intensity="0.85"
          environment-image="neutral"
          exposure="1.05"
          ${st.autoRotate ? "auto-rotate" : ""}
          alt="${escapeHtml(task.id)} deliverable by ${escapeHtml(agent.name)}"
        ></model-viewer>
        <div class="viewport-controls-bar">
          <div class="hud-actions">
            <button class="hud-btn ${st.autoRotate ? "active" : ""}" data-3d-action="rotate" type="button">Auto-Rotate</button>
            <button class="hud-btn" data-3d-action="reset" type="button">Reset View</button>
          </div>
          <button class="link-btn" data-3d-action="fullscreen" type="button">Expand 3D</button>
        </div>
      </div>`;
  }

  function renderEvalPanel(task) {
    const st = taskState[task.id];
    const ag = task.agents[st.agentIdx] || task.agents[0];
    const dims = ag.dimensions || {};
    const rules = ag.rules || [];
    const missedCount = ag.partialCount + ag.failCount;

    const filteredRules =
      st.ruleFilter === "pass"
        ? rules.filter((r) => r.status === "pass")
        : st.ruleFilter === "missed"
        ? rules.filter((r) => r.status !== "pass")
        : rules;

    return `
      <div class="eval-panel" data-eval-panel>
        <div class="eval-panel-head">
          <div class="eval-agent-title">
            <img src="${ag.icon}" alt="" />
            <span>${escapeHtml(ag.name)} &mdash; Rubric &amp; Verifiable Rules</span>
          </div>
          <div class="eval-summary-pills">
            <span class="verdict-pill pass">&#10003; ${ag.passCount} Pass</span>
            ${ag.partialCount > 0 ? `<span class="verdict-pill partial">&#9680; ${ag.partialCount} Partial</span>` : ""}
            ${ag.failCount > 0 ? `<span class="verdict-pill fail">&#10007; ${ag.failCount} Fail</span>` : ""}
          </div>
        </div>

        <div class="rubric-dim-grid">
          ${DIM_META.map((dm) => {
            const val = dims[dm.key];
            if (typeof val !== "number") {
              return `
                <div class="dim-box">
                  <div class="dim-box-top"><span class="dim-name">${dm.label}</span><span class="dim-val">—</span></div>
                  <div class="dim-bar"><div class="dim-bar-fill" style="width:0%"></div></div>
                </div>`;
            }
            const tier = scoreTier(val);
            return `
              <div class="dim-box">
                <div class="dim-box-top"><span class="dim-name">${dm.label}</span><span class="dim-val ${tier}">${val.toFixed(1)}</span></div>
                <div class="dim-bar"><div class="dim-bar-fill ${tier}" style="width:${Math.min(100, val * 10)}%"></div></div>
              </div>`;
          }).join("")}
        </div>

        <div class="rules-toolbar">
          <div class="rules-filter-group">
            <button class="rule-filter-btn ${st.ruleFilter === "all" ? "active" : ""}" data-rule-filter="all" type="button">All Rules (${rules.length})</button>
            <button class="rule-filter-btn ${st.ruleFilter === "pass" ? "active" : ""}" data-rule-filter="pass" type="button">Passed (${ag.passCount})</button>
            <button class="rule-filter-btn ${st.ruleFilter === "missed" ? "active" : ""}" data-rule-filter="missed" type="button">Partial &amp; Failed (${missedCount})</button>
          </div>
          ${
            filteredRules.length > 4
              ? `<button class="link-btn" data-toggle-rules-expand type="button">${st.rulesExpanded ? "Collapse list" : "Expand all"}</button>`
              : ""
          }
        </div>

        <div class="rules-list ${st.rulesExpanded ? "expanded" : ""}">
          ${
            filteredRules.length
              ? filteredRules
                  .map((r) => {
                    const label = r.status === "pass" ? "✓ 2/2" : r.status === "partial" ? "◐ 1/2" : "✗ 0/2";
                    return `
                      <div class="rule-row ${r.status}">
                        <span class="rule-badge ${r.status}">${label}</span>
                        <span class="rule-id">${escapeHtml(r.id)}</span>
                        <span class="rule-reason">${escapeHtml(r.reason)}</span>
                      </div>`;
                  })
                  .join("")
              : `<div style="font-size:13px;color:#555;padding:8px 4px;">No rules in this filter category.</div>`
          }
        </div>
      </div>`;
  }

  function renderTaskCardInner(task) {
    const st = taskState[task.id];
    const activeAgent = task.agents[st.agentIdx] || task.agents[0];
    const hasAnyVideo = task.agents.some((a) => Boolean(a.video));
    const hasAny3d = task.agents.some((a) => Boolean(a.glb));

    return `
      <div class="task-card-head">
        <div class="task-head-left">
          <div class="task-badges">
            <span class="badge-id">${escapeHtml(task.id)}</span>
            <span class="badge-modality">${escapeHtml(task.modalityLabel)}</span>
            <span class="badge-sep">&middot;</span>
            <span class="badge-input-type">${escapeHtml(task.inputBadge)}</span>
          </div>
          <h3 class="task-card-title">${escapeHtml(task.title)}</h3>
          <p class="task-card-goal">${escapeHtml(task.goal)}</p>
        </div>
        <button class="prompt-toggle-btn" data-toggle-prompt type="button">
          ${st.promptOpen ? "Hide prompt" : "View prompt"}
        </button>
      </div>

      <div class="task-prompt-drawer ${st.promptOpen ? "open" : ""}">
        <div class="prompt-drawer-label">Original Benchmark Task Prompt (${escapeHtml(task.id)})</div>
        <div>${escapeHtml(task.fullPrompt)}</div>
      </div>

      <div class="task-card-grid">
        <div class="input-pane" data-input-pane>
          ${renderInputPane(task)}
        </div>

        <div class="output-pane">
          <div class="output-controls-row">
            <div class="agent-tabs" role="tablist" aria-label="Select agent deliverable">
              ${task.agents
                .map(
                  (ag, idx) => `
                <button class="agent-tab ${idx === st.agentIdx ? "active" : ""}" data-pick-agent="${idx}" type="button">
                  <img src="${ag.icon}" alt="" />
                  <span>${escapeHtml(ag.name)}</span>
                  <span class="agent-score-pill">${ag.rubric !== null ? ag.rubric.toFixed(2) : "—"}</span>
                </button>`
                )
                .join("")}
            </div>
            <div class="mode-bar">
              ${
                hasAnyVideo
                  ? `<button class="mode-btn ${st.mode === "video" ? "active" : ""}" data-pick-mode="video" type="button">4D Video</button>
                     <button class="mode-btn ${st.mode === "sync" ? "active" : ""}" data-pick-mode="sync" type="button">2&times;2 Sync</button>`
                  : ""
              }
              ${
                hasAny3d && !hasAnyVideo
                  ? `<button class="mode-btn ${st.mode === "split" ? "active" : ""}" data-pick-mode="split" type="button">Render + 3D</button>
                     <button class="mode-btn ${st.mode === "3d" ? "active" : ""}" data-pick-mode="3d" type="button">Full 3D</button>`
                  : hasAny3d
                  ? `<button class="mode-btn ${st.mode === "3d" ? "active" : ""}" data-pick-mode="3d" type="button">Interactive 3D</button>`
                  : ""
              }
              ${
                activeAgent.renders && activeAgent.renders.length > 0
                  ? `<button class="mode-btn ${st.mode === "renders" ? "active" : ""}" data-pick-mode="renders" type="button">Renders (${activeAgent.renders.length})</button>`
                  : ""
              }
              ${
                !hasAnyVideo
                  ? `<button class="mode-btn ${st.mode === "compare" ? "active" : ""}" data-pick-mode="compare" type="button">Compare 4</button>`
                  : ""
              }
            </div>
          </div>

          <div class="stage-frame" data-stage-frame>
            ${renderStageContent(task)}
          </div>

          <div class="agent-strip">
            ${task.agents
              .map((ag, idx) => {
                const thumb = ag.poster || (ag.renders && ag.renders[0] ? ag.renders[0].src : "");
                const badge = ag.video && ag.glb ? "4D+3D" : ag.video ? "4D" : ag.glb ? "3D" : "IMG";
                return `
                  <button class="agent-mini-card ${idx === st.agentIdx ? "active" : ""}" data-pick-agent="${idx}" type="button">
                    <div class="agent-mini-thumb">
                      ${
                        thumb
                          ? `<img src="${thumb}" alt="${escapeHtml(ag.name)} output" />`
                          : `<div class="thumb-3d-placeholder">3D GLB</div>`
                      }
                      <span class="mini-3d-badge">${badge}</span>
                    </div>
                    <div class="agent-mini-info">
                      <div class="agent-mini-name">
                        <img src="${ag.icon}" alt="" />
                        <span>${escapeHtml(ag.name)}</span>
                      </div>
                      <div class="agent-mini-scores">
                        <span>Rubric <strong>${ag.rubric !== null ? ag.rubric.toFixed(2) : "—"}</strong></span>
                        <span>${ag.rulesPct !== null ? ag.rulesPct.toFixed(0) + "%" : "—"}</span>
                      </div>
                      ${renderRuleDots(ag.rules)}
                    </div>
                  </button>`;
              })
              .join("")}
          </div>

          ${renderEvalPanel(task)}
        </div>
      </div>`;
  }

  function wireStageListeners(cardEl, task) {
    const st = taskState[task.id];
    const stageEl = cardEl.querySelector("[data-stage-frame]");
    if (!stageEl) return;

    stageEl.querySelectorAll("[data-pick-agent-focus]").forEach((el) => {
      el.addEventListener("click", () => {
        st.agentIdx = Number(el.dataset.pickAgentFocus);
        st.mode =
          task.primaryKind === "3d"
            ? "split"
            : task.primaryKind === "renders"
            ? "renders"
            : "video";
        if (st.mode === "3d" || st.mode === "split") activateLive3d(task.id);
        updateTaskCard(task.id);
      });
    });

    stageEl.querySelectorAll("[data-sync-action]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const act = btn.dataset.syncAction;
        const vids = stageEl.querySelectorAll("[data-sync-video]");
        vids.forEach((v) => {
          if (act === "play") v.play().catch(() => {});
          else if (act === "pause") v.pause();
          else if (act === "restart") {
            v.currentTime = 0;
            v.play().catch(() => {});
          }
        });
      });
    });

    const fullVidBtn = stageEl.querySelector("[data-open-video-modal]");
    if (fullVidBtn) {
      fullVidBtn.addEventListener("click", () => {
        const ag = task.agents[st.agentIdx];
        if (ag && ag.video) {
          openVideoModal(
            ag.video,
            `${task.id} — ${ag.name} (${task.title})`,
            `Rubric ${ag.rubric.toFixed(2)} / 10 · Rules ${ag.rulesPct.toFixed(1)}% (${ag.passCount} Pass, ${ag.partialCount} Partial, ${ag.failCount} Fail)`
          );
        }
      });
    }

    stageEl.querySelectorAll("[data-pick-render]").forEach((btn) => {
      btn.addEventListener("click", () => {
        st.renderIdx = Number(btn.dataset.pickRender);
        updateTaskStage(task.id);
      });
    });

    const activateBtn = stageEl.querySelector("[data-activate-3d]");
    if (activateBtn) {
      activateBtn.addEventListener("click", () => {
        activateLive3d(task.id);
        updateTaskStage(task.id);
      });
    }

    stageEl.querySelectorAll("[data-3d-action]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const action = btn.dataset["3dAction"];
        const mv = stageEl.querySelector(`#mv-${task.id}`);
        const agent = task.agents[st.agentIdx];
        if (action === "rotate") {
          st.autoRotate = !st.autoRotate;
          if (mv) {
            if (st.autoRotate) mv.setAttribute("auto-rotate", "");
            else mv.removeAttribute("auto-rotate");
          }
          btn.classList.toggle("active", st.autoRotate);
        } else if (action === "reset" && mv) {
          mv.cameraOrbit = (agent && agent.cameraOrbit) || "35deg 68deg 102%";
          mv.cameraTarget = "auto auto auto";
          if (typeof mv.resetTurntableRotation === "function") {
            mv.resetTurntableRotation();
          }
        } else if (action === "fullscreen" && agent && agent.glb) {
          open3DModal(
            agent.glb,
            `${task.id} — ${agent.name} (${task.title})`,
            `Rubric ${agent.rubric.toFixed(2)} / 10 · Rules ${agent.rulesPct.toFixed(1)}% · Drag to orbit, scroll to zoom.`,
            agent.cameraOrbit
          );
        }
      });
    });

    stageEl.querySelectorAll("[data-zoom-img]").forEach((el) => {
      el.addEventListener("click", () => {
        openImageModal(el.dataset.zoomImg, el.dataset.zoomTitle, el.dataset.zoomFoot);
      });
    });
  }

  function wireEvalListeners(cardEl, task) {
    const st = taskState[task.id];
    const evalEl = cardEl.querySelector("[data-eval-panel]");
    if (!evalEl) return;

    evalEl.querySelectorAll("[data-rule-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        st.ruleFilter = btn.dataset.ruleFilter;
        const wrap = cardEl.querySelector("[data-eval-panel]");
        if (wrap) {
          wrap.outerHTML = renderEvalPanel(task);
          wireEvalListeners(cardEl, task);
        }
      });
    });

    const expBtn = evalEl.querySelector("[data-toggle-rules-expand]");
    if (expBtn) {
      expBtn.addEventListener("click", () => {
        st.rulesExpanded = !st.rulesExpanded;
        const wrap = cardEl.querySelector("[data-eval-panel]");
        if (wrap) {
          wrap.outerHTML = renderEvalPanel(task);
          wireEvalListeners(cardEl, task);
        }
      });
    }
  }

  function wireTaskCard(cardEl, task) {
    const st = taskState[task.id];

    const promptBtn = cardEl.querySelector("[data-toggle-prompt]");
    if (promptBtn) {
      promptBtn.addEventListener("click", () => {
        st.promptOpen = !st.promptOpen;
        updateTaskCard(task.id);
      });
    }

    cardEl.querySelectorAll("[data-input-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        st.inputTab = btn.dataset.inputTab;
        updateTaskCard(task.id);
      });
    });

    cardEl.querySelectorAll("[data-pick-agent]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.pickAgent);
        st.agentIdx = idx;
        st.renderIdx = 0;
        const ag = task.agents[idx];
        if (st.mode === "sync" || st.mode === "compare") {
          st.mode =
            ag.video && task.primaryKind !== "3d"
              ? "video"
              : ag.glb
              ? "split"
              : "renders";
        }
        if (st.mode === "3d" || st.mode === "split") activateLive3d(task.id);
        updateTaskCard(task.id);
      });
    });

    cardEl.querySelectorAll("[data-pick-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        st.mode = btn.dataset.pickMode;
        if (st.mode === "3d" || st.mode === "split") activateLive3d(task.id);
        updateTaskCard(task.id);
      });
    });

    const inputPane = cardEl.querySelector("[data-input-pane]");
    if (inputPane) {
      inputPane.querySelectorAll("[data-zoom-img]").forEach((el) => {
        el.addEventListener("click", () => {
          openImageModal(el.dataset.zoomImg, el.dataset.zoomTitle, el.dataset.zoomFoot);
        });
      });
    }

    wireStageListeners(cardEl, task);
    wireEvalListeners(cardEl, task);
  }

  function updateTaskStage(taskId) {
    const cardEl = galleryList.querySelector(`[data-task-card="${taskId}"]`);
    const task = data.tasks.find((t) => t.id === taskId);
    if (!cardEl || !task) return;
    const stageEl = cardEl.querySelector("[data-stage-frame]");
    if (!stageEl) return;
    stageEl.innerHTML = renderStageContent(task);
    wireStageListeners(cardEl, task);
  }

  function updateTaskCard(taskId) {
    const cardEl = galleryList.querySelector(`[data-task-card="${taskId}"]`);
    const task = data.tasks.find((t) => t.id === taskId);
    if (!cardEl || !task) return;
    cardEl.innerHTML = renderTaskCardInner(task);
    wireTaskCard(cardEl, task);
  }

  function filterTasks(filterKey) {
    if (filterKey === "all") return data.tasks;
    if (filterKey === "video-kind") {
      return data.tasks.filter((t) => t.primaryKind === "video" || t.primaryKind === "both");
    }
    if (filterKey === "3d-kind") {
      return data.tasks.filter((t) => t.primaryKind === "3d" || t.primaryKind === "both");
    }
    return data.tasks.filter((t) => t.category === filterKey);
  }

  function renderGallery() {
    const items = filterTasks(activeFilter);
    galleryList.innerHTML = items
      .map(
        (task) => `
      <article class="task-card" data-task-card="${task.id}">
        ${renderTaskCardInner(task)}
      </article>`
      )
      .join("");

    items.forEach((task) => {
      const cardEl = galleryList.querySelector(`[data-task-card="${task.id}"]`);
      if (cardEl) wireTaskCard(cardEl, task);
    });
  }

  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeFilter = btn.dataset.galleryFilter;
      filterBtns.forEach((b) =>
        b.setAttribute("aria-selected", b === btn ? "true" : "false")
      );
      const matched = filterTasks(activeFilter);
      const first3dMatch = matched.find((t) => t.primaryKind === "3d");
      if (first3dMatch) activateLive3d(first3dMatch.id);
      renderGallery();
    });
  });

  renderGallery();

  // ---------- 2. BlenderFORGE Booktabs Main Benchmark Leaderboard ----------
  const mainTbody = document.getElementById("main-lb-body");
  const sortHeaders = document.querySelectorAll("#main-lb-table th[data-sort]");
  const searchInput = document.getElementById("model-search");
  const resetOrderBtn = document.getElementById("reset-order");
  const exportCsvBtn = document.getElementById("export-csv");
  const resultCountEl = document.getElementById("result-count");

  const numericCols = [
    "instr",
    "geom",
    "phys",
    "mat",
    "light",
    "cam",
    "motion",
    "avg",
    "rules",
    "ac",
    "ap"
  ];

  let sortKey = null; // null = original paper order
  let sortDesc = true;
  let searchQuery = "";

  function computeRanks(rows) {
    const ranks = {};
    numericCols.forEach((col) => {
      const uniq = [...new Set(rows.map((r) => r[col]))].sort((a, b) => b - a);
      ranks[col] = { first: uniq[0], second: uniq[1], third: uniq[2] };
    });
    return ranks;
  }

  function formatMetricCell(col, val, ranks) {
    const num = val.toFixed(2);
    if (val === ranks[col].first) {
      return `<span class="metric-strong">${num}</span>`;
    }
    if (val === ranks[col].second) {
      return `<span class="metric-second">${num}</span>`;
    }
    return num;
  }

  function colCellClasses(col) {
    const cls = [];
    if (col === "avg" || col === "rules") cls.push("col-highlight");
    if (col === "rules") cls.push("group-divider");
    return cls.join(" ");
  }

  function getFilteredSortedRows() {
    const q = searchQuery.trim().toLowerCase();
    const filtered = q
      ? data.mainLeaderboard.filter(
          (r) =>
            r.model.toLowerCase().includes(q) ||
            (r.provider && r.provider.toLowerCase().includes(q))
        )
      : [...data.mainLeaderboard];

    if (!sortKey) return filtered;
    return filtered.sort((a, b) => {
      if (sortKey === "model") {
        return sortDesc
          ? b.model.localeCompare(a.model)
          : a.model.localeCompare(b.model);
      }
      return sortDesc ? b[sortKey] - a[sortKey] : a[sortKey] - b[sortKey];
    });
  }

  function renderMainLeaderboard() {
    const ranks = computeRanks(data.mainLeaderboard);
    const rows = getFilteredSortedRows();

    sortHeaders.forEach((th) => {
      const k = th.dataset.sort;
      if (k === sortKey) {
        th.setAttribute("aria-sort", sortDesc ? "descending" : "ascending");
      } else {
        th.setAttribute("aria-sort", "none");
      }
      const btn = th.querySelector("button");
      if (btn) {
        const base = btn.dataset.baseLabel || btn.textContent.replace(/\s*[↑↓]$/, "");
        btn.dataset.baseLabel = base;
        btn.textContent = k === sortKey ? `${base} ${sortDesc ? "↓" : "↑"}` : base;
      }
    });

    if (!rows.length) {
      mainTbody.innerHTML = `<tr><td colspan="12" class="empty-results">No matching models.</td></tr>`;
    } else {
      mainTbody.innerHTML = rows
        .map((r, idx) => {
          const rankNum = idx + 1;
          const rankClass =
            rankNum <= 3 ? `rank-badge rank-${rankNum}` : "rank-badge";
          return `
        <tr class="${rankNum === 1 && !searchQuery ? "is-top-row" : ""}">
          <td class="model-cell">
            <span class="model-name-wrap">
              <span class="${rankClass}">${rankNum}</span>
              <img src="${r.icon}" alt="" />
              <span class="model-label">${escapeHtml(r.model)}</span>
            </span>
          </td>
          ${numericCols
            .map(
              (c) =>
                `<td class="${colCellClasses(c)}">${formatMetricCell(c, r[c], ranks)}</td>`
            )
            .join("")}
        </tr>`;
        })
        .join("");
    }

    if (resultCountEl) {
      const orderText = sortKey
        ? `sorted by ${sortKey.toUpperCase()} (${sortDesc ? "descending" : "ascending"})`
        : "paper order";
      resultCountEl.textContent = `Showing ${rows.length} of ${data.mainLeaderboard.length} models (${orderText}).`;
    }
  }

  sortHeaders.forEach((th) => {
    const btn = th.querySelector("button");
    if (!btn) return;
    btn.addEventListener("click", () => {
      const k = th.dataset.sort;
      if (sortKey === k) {
        sortDesc = !sortDesc;
      } else {
        sortKey = k;
        sortDesc = k !== "model";
      }
      renderMainLeaderboard();
    });
  });

  if (searchInput) {
    searchInput.addEventListener("input", () => {
      searchQuery = searchInput.value || "";
      renderMainLeaderboard();
    });
  }

  if (resetOrderBtn) {
    resetOrderBtn.addEventListener("click", () => {
      sortKey = null;
      sortDesc = true;
      if (searchInput) searchInput.value = "";
      searchQuery = "";
      renderMainLeaderboard();
    });
  }

  if (exportCsvBtn) {
    exportCsvBtn.addEventListener("click", () => {
      const rows = getFilteredSortedRows();
      const header = [
        "Model",
        "Instr.",
        "Geom.",
        "Phys.",
        "Mat.",
        "Light.",
        "Cam.",
        "Motion",
        "Avg.",
        "Rules (%)",
        "AC (%)",
        "AP (%)"
      ];
      const csvLines = [
        header.join(","),
        ...rows.map((r) =>
          [
            `"${r.model.replace(/"/g, '""')}"`,
            ...numericCols.map((c) => r[c].toFixed(2))
          ].join(",")
        )
      ];
      const blob = new Blob([csvLines.join("\n") + "\n"], {
        type: "text/csv;charset=utf-8"
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "blenderuniverse_main_leaderboard.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    });
  }

  renderMainLeaderboard();

  // ---------- 3. Quickstart Tabs & Copy Buttons ----------
  document.querySelectorAll('[data-tab-group="quick"]').forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tabTarget;
      document.querySelectorAll('[data-tab-group="quick"]').forEach((b) =>
        b.setAttribute("aria-selected", b === btn ? "true" : "false")
      );
      document.querySelectorAll('[data-panel-group="quick"]').forEach((p) => {
        p.style.display = p.dataset.panelId === target ? "block" : "none";
      });
    });
  });

  document.querySelectorAll("[data-copy-target]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const el = document.getElementById(btn.dataset.copyTarget);
      if (!el) return;
      navigator.clipboard.writeText(el.textContent.trim()).then(() => {
        const old = btn.textContent;
        btn.textContent = "✓ Copied";
        btn.classList.add("copied");
        setTimeout(() => {
          btn.textContent = old;
          btn.classList.remove("copied");
        }, 1500);
      });
    });
  });

  // ---------- 4. Fullscreen Lightbox Modal (3D, Video, Image) ----------
  const modal = document.getElementById("lightbox");
  const modalTitle = document.getElementById("modal-title");
  const modalMedia = document.getElementById("modal-media");
  const modalFoot = document.getElementById("modal-foot");
  const modalClose = document.getElementById("modal-close");

  function openImageModal(src, title, caption) {
    modalTitle.textContent = title || "Image Preview";
    modalMedia.innerHTML = `<img src="${src}" alt="${escapeHtml(title)}" />`;
    modalFoot.textContent = caption || "";
    modal.classList.add("open");
  }

  function openVideoModal(src, title, caption) {
    modalTitle.textContent = title || "Video Preview";
    modalMedia.innerHTML = `<video src="${src}" controls autoplay loop playsinline></video>`;
    modalFoot.textContent = caption || "";
    modal.classList.add("open");
  }

  function open3DModal(glbSrc, title, caption, cameraOrbit) {
    modalTitle.textContent = title || "Interactive 3D Preview";
    modalMedia.innerHTML = `
      <model-viewer
        src="${glbSrc}?v=8"
        camera-controls
        bounds="tight"
        camera-orbit="${cameraOrbit || "35deg 68deg 102%"}"
        min-camera-orbit="auto auto 30%"
        max-camera-orbit="auto auto 220%"
        field-of-view="34deg"
        touch-action="pan-y"
        shadow-intensity="0.85"
        environment-image="neutral"
        exposure="1.05"
      ></model-viewer>`;
    modalFoot.textContent = caption || "";
    modal.classList.add("open");
  }

  function closeModal() {
    modal.classList.remove("open");
    modalMedia.innerHTML = "";
  }

  modalClose.addEventListener("click", closeModal);
  modal.addEventListener("click", (e) => {
    if (e.target === modal) closeModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modal.classList.contains("open")) closeModal();
  });

  document.querySelectorAll("[data-zoomable]").forEach((img) => {
    img.addEventListener("click", () => {
      openImageModal(
        img.src,
        img.dataset.title || img.alt,
        img.dataset.caption || ""
      );
    });
  });
})();
