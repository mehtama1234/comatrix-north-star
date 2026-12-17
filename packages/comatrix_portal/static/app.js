/*
 * CoMatrix North Star — 2.5D Architectural Illustration & Interactive Proof Engine
 * Zero external assets, zero forbidden hues (no green), HiDPI 2x archival ink-and-paper Canvas.
 */
(function () {
  'use strict';

  var LIGHT = {
    paper: '#f3ede2', card: '#fbf7f0', sand: '#ece4d5', studio: '#ede6d8',
    ink: '#2b2622', muted: '#5a5047', rust: '#9a4a22', steel: '#4a6572',
    topFace: '#f7f1e6', leftFace: '#e4dac9', rightFace: '#d5c8b3',
    rustTop: '#b55c2e', rustLeft: '#9a4a22', rustRight: '#783615',
    steelTop: '#647f8c', steelLeft: '#4a6572', steelRight: '#384e59',
    grid: 'rgba(43,38,34,0.08)', rule: 'rgba(43,38,34,0.28)', shadow: 'rgba(43,38,34,0.14)'
  };
  var DARK = {
    paper: '#1c1815', card: '#26211d', sand: '#322b25', studio: '#211c18',
    ink: '#f3ede2', muted: '#c4b8a8', rust: '#d97742', steel: '#7693a1',
    topFace: '#342d27', leftFace: '#28221e', rightFace: '#1e1916',
    rustTop: '#e38856', rustLeft: '#d97742', rustRight: '#a85426',
    steelTop: '#7693a1', steelLeft: '#577380', steelRight: '#3d535e',
    grid: 'rgba(243,237,226,0.07)', rule: 'rgba(243,237,226,0.25)', shadow: 'rgba(0,0,0,0.4)'
  };

  function pal() {
    return document.documentElement.getAttribute('data-theme') === 'dark' ? DARK : LIGHT;
  }

  var state = {
    step: 1,
    techMode: false,
    wipePct: 54,
    explodePct: 62,
    selectedLayer: 1,
    data: null,
    stamps: { fabric: false, power: false, silicon: false, ops: false }
  };

  var LAYERS = [
    {
      title: 'Layer 1 · Spine Switch Fabric',
      plain: 'Connects all 8 server racks together. Without CoMatrix, bursts collide here and build deep queues; with CoMatrix, traffic glides through without pausing.',
      tech: '400G/800G RoCEv2 & Ultra-Ethernet Leaf-Spine · Zero PFC pause storms'
    },
    {
      title: 'Layer 2 · SmartNIC Precision Pacer',
      plain: 'Releases each chip\'s messages on an exact nanosecond beat so two packets never collide at the same receiving port.',
      tech: 'C99 zero-malloc table + comatrix_slot_pacer.sv (750 MHz @ 0.9 V, PTP <= 250 ns)'
    },
    {
      title: 'Layer 3 · GPU Compute Plane',
      plain: 'The 64 AI accelerator chips doing the real math. Because messages arrive in step, chips spend their time computing instead of waiting.',
      tech: 'AllReduce / MoE All-to-All / Disaggregated KV-Cache · Zero CUDA/PyTorch changes'
    },
    {
      title: 'Layer 4 · 48V Power Rail & Liquid Cooling',
      plain: 'Feeds 120 kW per rack. Micro-staggering rack start times by 20 millionths of a second keeps electrical voltage steady and chips cool.',
      tech: 'SenseToSiliconPhysicsGuard · 4-group di/dt stagger · Droop 1.28% (< 5% limit)'
    }
  ];

  var STEP_TITLES = {
    1: 'Step 1 of 4 · Overview',
    2: 'Step 2 of 4 · Explore the Fabric',
    3: 'Step 3 of 4 · Physics & Proof',
    4: 'Step 4 of 4 · Specialists & Sign-Off'
  };

  function setupCanvas(canvas) {
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var rect = canvas.getBoundingClientRect();
    var w = Math.max(300, Math.round(rect.width || canvas.width));
    var h = Math.round((canvas.height / canvas.width) * w);
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    var ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx: ctx, w: w, h: h };
  }

  function isoBox(ctx, cx, cy, wx, wy, hz, topC, leftC, rightC, strokeC) {
    var dx = wx * 0.866, dy = wx * 0.5;
    var ex = wy * 0.866, ey = wy * 0.5;
    // Top face
    ctx.beginPath();
    ctx.moveTo(cx, cy - hz);
    ctx.lineTo(cx + dx, cy - hz + dy);
    ctx.lineTo(cx + dx - ex, cy - hz + dy + ey);
    ctx.lineTo(cx - ex, cy - hz + ey);
    ctx.closePath();
    ctx.fillStyle = topC; ctx.fill();
    ctx.strokeStyle = strokeC; ctx.lineWidth = 1; ctx.stroke();
    // Left face
    ctx.beginPath();
    ctx.moveTo(cx - ex, cy - hz + ey);
    ctx.lineTo(cx + dx - ex, cy - hz + dy + ey);
    ctx.lineTo(cx + dx - ex, cy + dy + ey);
    ctx.lineTo(cx - ex, cy + ey);
    ctx.closePath();
    ctx.fillStyle = leftC; ctx.fill(); ctx.stroke();
    // Right face
    ctx.beginPath();
    ctx.moveTo(cx + dx - ex, cy - hz + dy + ey);
    ctx.lineTo(cx + dx, cy - hz + dy);
    ctx.lineTo(cx + dx, cy + dy);
    ctx.lineTo(cx + dx - ex, cy + dy + ey);
    ctx.closePath();
    ctx.fillStyle = rightC; ctx.fill(); ctx.stroke();
  }

  function drawGrid(ctx, w, h, p) {
    ctx.fillStyle = p.studio;
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = p.grid;
    ctx.lineWidth = 1;
    for (var x = 24; x < w; x += 28) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
    }
    for (var y = 24; y < h; y += 28) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    }
  }

  function drawWipeCanvas() {
    var c = document.getElementById('canvas-wipe');
    if (!c) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    var splitX = Math.round(w * (state.wipePct / 100));

    function drawClusterSide(coordinated) {
      drawGrid(ctx, w, h, p);
      // Isometric base plinth
      isoBox(ctx, w * 0.52, h * 0.62, w * 0.34, w * 0.20, 12, p.sand, p.leftFace, p.rightFace, p.rule);
      // 8 isometric racks in 2 rows of 4
      for (var row = 0; row < 2; row++) {
        for (var col = 0; col < 4; col++) {
          var idx = row * 4 + col;
          var rx = w * 0.33 + col * (w * 0.10) - row * (w * 0.085);
          var ry = h * 0.44 + col * (h * 0.068) + row * (h * 0.13);
          var congested = !coordinated && (idx === 1 || idx === 2 || idx === 5);
          var topC = coordinated ? p.rustTop : (congested ? p.ink : p.steelTop);
          var leftC = coordinated ? p.rustLeft : (congested ? p.muted : p.steelLeft);
          var rightC = coordinated ? p.rustRight : (congested ? p.ink : p.steelRight);
          var rackH = coordinated ? 46 : (congested ? 68 : 34);
          isoBox(ctx, rx, ry, 28, 22, rackH, topC, leftC, rightC, p.ink);

          // Queue indicator dots above congested racks vs clean lockstep beat
          if (!coordinated && congested) {
            for (var q = 0; q < 5; q++) {
              ctx.fillStyle = p.ink;
              ctx.fillRect(rx - 4, ry - rackH - 10 - q * 7, 8, 4);
            }
          } else if (coordinated) {
            ctx.strokeStyle = p.rust;
            ctx.lineWidth = 1.5;
            ctx.beginPath();
            ctx.moveTo(rx, ry - rackH - 6);
            ctx.lineTo(rx, ry - rackH - 22);
            ctx.stroke();
            ctx.fillStyle = p.rust;
            ctx.beginPath();
            ctx.arc(rx, ry - rackH - 22, 3, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }
      // Corner label
      ctx.font = '600 12px "IBM Plex Sans Condensed", sans-serif';
      ctx.fillStyle = coordinated ? p.rust : p.ink;
      var lbl = coordinated ? 'WITH COMATRIX · LOCKSTEP ARRIVAL (MAX Q <= 2)' : 'WITHOUT COMATRIX · INCAST TRAFFIC JAM (MAX Q 24+)';
      ctx.fillText(lbl, coordinated ? Math.max(splitX + 14, w * 0.46) : 18, 28);
    }

    // Left clip: Uncoordinated
    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, splitX, h); ctx.clip();
    drawClusterSide(false);
    ctx.restore();

    // Right clip: CoMatrix
    ctx.save();
    ctx.beginPath(); ctx.rect(splitX, 0, w - splitX, h); ctx.clip();
    drawClusterSide(true);
    ctx.restore();

    // Vertical wipe divider line + architectural handle
    ctx.strokeStyle = p.rust;
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(splitX, 0); ctx.lineTo(splitX, h); ctx.stroke();
    ctx.fillStyle = p.card;
    ctx.beginPath(); ctx.arc(splitX, h * 0.5, 13, 0, Math.PI * 2); ctx.fill();
    ctx.stroke();
    ctx.fillStyle = p.rust;
    ctx.font = '700 12px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('<>', splitX, h * 0.5 + 4);
    ctx.textAlign = 'left';
  }

  function drawExplodeCanvas() {
    var c = document.getElementById('canvas-explode');
    if (!c) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    drawGrid(ctx, w, h, p);

    var sep = 16 + (state.explodePct / 100) * 58;
    var cx = w * 0.44;
    var baseY = h * 0.78;
    var names = [
      '01 · Spine Switch Fabric',
      '02 · SmartNIC Precision Pacer',
      '03 · 64-GPU Compute Plane',
      '04 · 48V Busbar & Liquid Cooling'
    ];

    // Draw bottom-to-top (layer 3 -> 0) for proper painter's order
    for (var i = 3; i >= 0; i--) {
      var y = baseY - (3 - i) * sep;
      var sel = (state.selectedLayer === i);
      var topC = sel ? p.rustTop : (i === 1 ? p.steelTop : p.topFace);
      var leftC = sel ? p.rustLeft : (i === 1 ? p.steelLeft : p.leftFace);
      var rightC = sel ? p.rustRight : (i === 1 ? p.steelRight : p.rightFace);
      isoBox(ctx, cx, y, w * 0.19, w * 0.13, 16, topC, leftC, rightC, p.ink);

      // Leader pin to right side
      var pinX = cx + w * 0.165;
      var pinY = y - 8;
      ctx.strokeStyle = sel ? p.rust : p.rule;
      ctx.lineWidth = sel ? 1.8 : 1;
      ctx.beginPath();
      ctx.moveTo(pinX, pinY);
      ctx.lineTo(w * 0.66, pinY);
      ctx.stroke();

      ctx.fillStyle = sel ? p.rust : p.ink;
      ctx.font = (sel ? '700' : '500') + ' 13px "IBM Plex Sans Condensed", sans-serif';
      ctx.fillText(names[i], w * 0.675, pinY + 4);
    }
  }

  function drawQueueChart() {
    var c = document.getElementById('canvas-queue-chart');
    if (!c || !state.data) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    ctx.fillStyle = p.card; ctx.fillRect(0, 0, w, h);

    var padL = 42, padR = 16, padT = 18, padB = 28;
    var cw = w - padL - padR, ch = h - padT - padB;
    var maxQ = Math.max(30, state.data.outcome.baseline_max_queue_depth + 4);

    // Axes
    ctx.strokeStyle = p.rule; ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(padL, padT); ctx.lineTo(padL, h - padB); ctx.lineTo(w - padR, h - padB);
    ctx.stroke();

    // Baseline dashed spike curve
    var peakBase = state.data.outcome.baseline_max_queue_depth;
    ctx.strokeStyle = p.ink; ctx.lineWidth = 1.8; ctx.setLineDash([5, 4]);
    ctx.beginPath();
    for (var i = 0; i <= 24; i++) {
      var u = i / 24;
      var qv = peakBase * Math.exp(-Math.pow((u - 0.34) / 0.16, 2)) + 2 * Math.sin(u * 12) * Math.exp(-u * 2);
      qv = Math.max(0, qv);
      var x = padL + u * cw;
      var y = h - padB - (qv / maxQ) * ch;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
    ctx.setLineDash([]);

    // CoMatrix solid flat rust line
    var peakCo = state.data.outcome.comatrix_max_queue_depth;
    ctx.strokeStyle = p.rust; ctx.lineWidth = 2.4;
    ctx.beginPath();
    for (var j = 0; j <= 24; j++) {
      var u2 = j / 24;
      var q2 = u2 < 0.08 || u2 > 0.72 ? 0.2 : peakCo;
      var x2 = padL + u2 * cw;
      var y2 = h - padB - (q2 / maxQ) * ch;
      if (j === 0) ctx.moveTo(x2, y2); else ctx.lineTo(x2, y2);
    }
    ctx.stroke();

    ctx.fillStyle = p.muted; ctx.font = '11px monospace';
    ctx.fillText(maxQ + ' pkt', 4, padT + 8);
    ctx.fillText('0', 24, h - padB);
    ctx.fillText('Time across collective barrier ->', padL, h - 8);
  }

  function drawDroopChart() {
    var c = document.getElementById('canvas-droop-chart');
    if (!c || !state.data) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    ctx.fillStyle = p.card; ctx.fillRect(0, 0, w, h);

    var phys = state.data.physics;
    var maxV = Math.max(8, phys.naive_lockstep_droop_pct + 1.5, phys.staggered_pdn_droop_pct + 1.5);
    var padL = 138, padR = 26, padT = 22, padB = 26;
    var cw = w - padL - padR;

    // 5% Safety Limit vertical line
    var limX = padL + (phys.max_pdn_droop_pct / maxV) * cw;
    ctx.strokeStyle = p.ink; ctx.lineWidth = 1.5; ctx.setLineDash([4, 3]);
    ctx.beginPath(); ctx.moveTo(limX, padT - 6); ctx.lineTo(limX, h - padB); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = p.ink; ctx.font = '600 11px "IBM Plex Sans Condensed", sans-serif';
    ctx.fillText('5.0% SAFE LIMIT', limX - 38, padT - 10);

    var rows = [
      { label: 'Naive Lockstep', val: phys.naive_lockstep_droop_pct, fill: p.muted, unsafe: phys.naive_lockstep_droop_pct > phys.max_pdn_droop_pct },
      { label: 'CoMatrix Staggered', val: phys.staggered_pdn_droop_pct, fill: p.rust, unsafe: !phys.pdn_safe }
    ];
    rows.forEach(function (r, idx) {
      var y = padT + 20 + idx * 60;
      var bw = Math.min(cw, (r.val / maxV) * cw);
      ctx.fillStyle = p.ink; ctx.font = '600 13px "IBM Plex Sans Condensed", sans-serif';
      ctx.fillText(r.label, 8, y + 18);
      ctx.fillStyle = r.fill;
      ctx.fillRect(padL, y, bw, 28);
      if (r.unsafe) {
        ctx.strokeStyle = p.rust; ctx.lineWidth = 2;
        ctx.strokeRect(padL - 2, y - 2, bw + 4, 32);
      }
      ctx.fillStyle = p.ink; ctx.font = '600 12px monospace';
      ctx.fillText(r.val.toFixed(2) + '%', padL + bw + 8, y + 18);
    });
  }

  function renderData(d) {
    state.data = d;
    var o = d.outcome, p = d.physics, c = d.critic, f = d.finops;

    document.getElementById('kpi-train').textContent = '-' + o.training_time_reduction_pct + '%';
    document.getElementById('kpi-infer').textContent = '+' + o.inference_tokens_per_sec_gain_pct + '%';
    document.getElementById('kpi-droop').textContent = p.staggered_pdn_droop_pct.toFixed(2) + '%';
    document.getElementById('kpi-critic').textContent = (c.attacks_run - c.failed_attacks.length) + ' / ' + c.attacks_run;

    var physBadge = document.getElementById('physics-badge');
    physBadge.textContent = p.physics_passed ? 'Safe Envelope' : 'CONFLICT · Limit Exceeded';
    physBadge.className = 'state-tag ' + (p.physics_passed ? 'state-verified' : 'state-conflict');

    var critBadge = document.getElementById('critic-badge');
    critBadge.textContent = c.critic_passed ? '7 / 7 Defended' : 'CONFLICT · ' + c.failed_attacks.length + ' Blocked';
    critBadge.className = 'state-tag ' + (c.critic_passed ? 'state-verified' : 'state-conflict');

    document.getElementById('finops-line').textContent =
      'Fleet CapEx Avoided: $' + Math.round(f.equivalent_gpu_capex_avoided_usd).toLocaleString() +
      ' · Junction Temp: ' + p.junction_temp_c + '°C (max ' + p.max_junction_temp_c + '°C)' +
      ' · Energy/Token Saved: ' + p.energy_per_token_saved_pct + '%';

    // Render 7-attack critic board safely (no innerHTML injection)
    var grid = document.getElementById('critic-grid');
    grid.textContent = '';
    c.details.forEach(function (item) {
      var div = document.createElement('div');
      div.className = 'critic-item' + (item.passed ? '' : ' failed');
      var nameSpan = document.createElement('span');
      nameSpan.textContent = item.attack.replace(/_/g, ' ');
      var tag = document.createElement('span');
      tag.className = 'state-tag ' + (item.passed ? 'state-verified' : 'state-conflict');
      tag.textContent = item.passed ? 'Defended' : 'Conflict';
      div.appendChild(nameSpan);
      div.appendChild(tag);
      grid.appendChild(div);
    });

    drawWipeCanvas();
    drawExplodeCanvas();
    drawQueueChart();
    drawDroopChart();
  }

  function runInteractiveEval(overrides) {
    var payload = Object.assign({
      workload: document.getElementById('lv-workload').value,
      racks: parseInt(document.getElementById('lv-racks').value, 10),
      phase_stagger_groups: parseInt(document.getElementById('lv-groups').value, 10),
      phase_stagger_step_us: parseFloat(document.getElementById('lv-step').value),
      pdn_inductance_nh: 18.0,
      physical_execution_authorized: false
    }, overrides || {});

    document.getElementById('val-racks').textContent = payload.racks + ' racks (' + (payload.racks * 8) + ' GPUs)';
    document.getElementById('val-groups').textContent = payload.phase_stagger_groups + ' group' + (payload.phase_stagger_groups > 1 ? 's' : '');
    document.getElementById('val-step').textContent = payload.phase_stagger_step_us + ' µs';

    fetch('/api/interactive-eval', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    }).then(function (r) { return r.json(); }).then(renderData);
  }

  function setStep(n) {
    state.step = n;
    document.querySelectorAll('[data-step-panel]').forEach(function (el) {
      el.classList.toggle('active', parseInt(el.getAttribute('data-step-panel'), 10) === n);
    });
    document.querySelectorAll('[data-step]').forEach(function (btn) {
      btn.classList.toggle('active', parseInt(btn.getAttribute('data-step'), 10) === n);
    });
    document.getElementById('step-indicator').textContent = STEP_TITLES[n] || '';
    drawWipeCanvas(); drawExplodeCanvas(); drawQueueChart(); drawDroopChart();
  }

  function selectLayer(idx) {
    state.selectedLayer = idx;
    var info = LAYERS[idx];
    document.getElementById('insp-title').textContent = info.title;
    document.getElementById('insp-plain').textContent = info.plain;
    document.getElementById('insp-tech').textContent = info.tech;
    document.querySelectorAll('[data-select-layer]').forEach(function (b) {
      b.classList.toggle('focal', parseInt(b.getAttribute('data-select-layer'), 10) === idx);
    });
    drawExplodeCanvas();
  }

  // Event wiring
  document.querySelectorAll('[data-step], [data-step-jump]').forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.preventDefault();
      var n = parseInt(b.getAttribute('data-step') || b.getAttribute('data-step-jump'), 10);
      setStep(n);
    });
  });

  document.getElementById('wipe-slider').addEventListener('input', function (e) {
    state.wipePct = parseInt(e.target.value, 10);
    document.getElementById('wipe-readout').textContent = 'Wipe ' + state.wipePct + '%';
    drawWipeCanvas();
  });

  document.getElementById('explode-slider').addEventListener('input', function (e) {
    state.explodePct = parseInt(e.target.value, 10);
    document.getElementById('explode-readout').textContent = 'Separation ' + state.explodePct + '%';
    drawExplodeCanvas();
  });

  document.querySelectorAll('[data-select-layer]').forEach(function (b) {
    b.addEventListener('click', function () { selectLayer(parseInt(b.getAttribute('data-select-layer'), 10)); });
  });

  ['lv-workload', 'lv-racks', 'lv-groups', 'lv-step'].forEach(function (id) {
    document.getElementById(id).addEventListener('change', function () { runInteractiveEval(); });
  });

  document.getElementById('btn-fail-pdn').addEventListener('click', function () {
    document.getElementById('lv-groups').value = '1';
    document.getElementById('lv-step').value = '0';
    runInteractiveEval({ phase_stagger_groups: 1, phase_stagger_step_us: 0, pdn_inductance_nh: 42.0 });
  });

  document.getElementById('btn-fail-cutover').addEventListener('click', function () {
    runInteractiveEval({ physical_execution_authorized: true });
  });

  document.getElementById('btn-reset-safe').addEventListener('click', function () {
    document.getElementById('lv-groups').value = '4';
    document.getElementById('lv-step').value = '20';
    runInteractiveEval({ phase_stagger_groups: 4, phase_stagger_step_us: 20, pdn_inductance_nh: 18.0, physical_execution_authorized: false });
  });

  // Plain words <-> Technical codes toggle (Law 1)
  document.getElementById('btn-jargon').addEventListener('click', function (e) {
    state.techMode = !state.techMode;
    e.target.setAttribute('aria-pressed', String(state.techMode));
    e.target.textContent = state.techMode ? 'Technical codes' : 'Plain words';
    document.querySelectorAll('[data-plain][data-tech]').forEach(function (el) {
      el.textContent = el.getAttribute(state.techMode ? 'data-tech' : 'data-plain');
    });
  });

  // Warm Dark Mode toggle (Law 3)
  document.getElementById('btn-theme').addEventListener('click', function (e) {
    var dark = document.documentElement.getAttribute('data-theme') !== 'dark';
    document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
    e.target.setAttribute('aria-pressed', String(dark));
    e.target.textContent = dark ? 'Light paper' : 'Dark paper';
    drawWipeCanvas(); drawExplodeCanvas(); drawQueueChart(); drawDroopChart();
  });

  // 4-Specialist Circular Stamp Seals (Law 5)
  document.querySelectorAll('[data-seal]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var key = btn.getAttribute('data-seal');
      state.stamps[key] = !state.stamps[key];
      btn.classList.toggle('stamped', state.stamps[key]);
      btn.textContent = state.stamps[key] ? 'STAMPED\nREVIEWED' : 'Not yet\nstamped';
      var count = Object.keys(state.stamps).filter(function (k) { return state.stamps[k]; }).length;
      var sum = document.getElementById('stamp-summary');
      sum.textContent = count + ' of 4 specialists stamped';
      sum.className = 'state-tag ' + (count === 4 ? 'state-verified' : 'state-waiting');
    });
  });

  // Cmd/Ctrl+K + 1-4 keyboard navigation
  var dlg = document.getElementById('cmdk-dialog');
  document.getElementById('btn-cmdk').addEventListener('click', function () { dlg.showModal(); });
  document.getElementById('cmdk-close').addEventListener('click', function () { dlg.close(); });
  document.querySelectorAll('[data-cmd-step]').forEach(function (b) {
    b.addEventListener('click', function () { setStep(parseInt(b.getAttribute('data-cmd-step'), 10)); dlg.close(); });
  });
  document.getElementById('cmdk-deck').addEventListener('click', function () { window.location.href = '/deck'; });

  document.addEventListener('keydown', function (e) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); dlg.showModal(); return; }
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
    if (['1', '2', '3', '4'].indexOf(e.key) >= 0) setStep(parseInt(e.key, 10));
  });

  window.addEventListener('resize', function () { drawWipeCanvas(); drawExplodeCanvas(); drawQueueChart(); drawDroopChart(); });

  // Initial load from live backend
  runInteractiveEval();
})();
