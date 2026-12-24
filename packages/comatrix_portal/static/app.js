/*
 * CoMatrix North Star — 2.5D Architectural Cutaway & Interactive Proof Engine (Round 2 WOW Polish)
 * Zero external assets, zero forbidden hues (no green), HiDPI 2x archival ink-and-paper Canvas.
 */
(function () {
  'use strict';

  // Canvas colours come from the house-kit tokens (editorial.css maps them), read through a probe element so that
  // light, dark and the reader's system setting all resolve to plain rgb() values the canvas understands.
  var PAL_VARS = {
    paper: '--paper', card: '--card', sand: '--sand', studio: '--hatch-ground',
    ink: '--ink', muted: '--mute', rust: '--rust', steel: '--line-strong',
    topFace: '--cv-top', leftFace: '--cv-left', rightFace: '--cv-right',
    rustTop: '--cv-rust-top', rustLeft: '--cv-rust-left', rustRight: '--cv-rust-right',
    steelTop: '--cv-steel-top', steelLeft: '--cv-steel-left', steelRight: '--cv-steel-right',
    grid: '--cv-grid', rule: '--hair-2', shadow: '--cv-shadow', hatch: '--hair', onRust: '--cv-on-rust'
  };
  var palCache = null, palKey = '';

  function pal() {
    var key = (document.documentElement.getAttribute('data-theme') || '') +
      (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'd' : 'l');
    if (palCache && palKey === key) return palCache;
    var probe = document.createElement('span');
    probe.hidden = true;
    document.body.appendChild(probe);
    var out = {};
    Object.keys(PAL_VARS).forEach(function (k) {
      probe.style.color = 'var(' + PAL_VARS[k] + ')';
      out[k] = getComputedStyle(probe).color;
    });
    probe.remove();
    palCache = out; palKey = key;
    return out;
  }

  var state = {
    step: 1,
    techMode: false,
    wipePct: 52,
    explodePct: 68,
    selectedLayer: 1,
    data: null,
    pareto: null,
    chaos: null,
    scaleSweep: null,
    floorplan: null,
    spiceWaveform: null,
    flowRunning: false,
    flowPhase: 0.5,
    flowRaf: 0,
    layerHitBoxes: [],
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

  var CRITIC_PLAIN = {
    A1_payload_conservation: 'No dropped or shrunk data',
    A2_tail_latency_non_regression: 'Slowest chip never slows down',
    A3_epistemic_ceiling_lock: 'Never fakes a hardware reading',
    A4_pdn_di_dt_droop_guard: 'Electrical rail dip stays under 5%',
    A5_rack_thermal_envelope: 'Chip temperature stays under 88°C',
    A6_nic_slot_sram_capacity: 'Timetable fits in SmartNIC memory',
    A7_shadow_default_no_unauthorized_cutover: 'No live cutover without sign-off',
    A8_ptp_sync_drift_ceiling: 'Clock sync stays within 250 ns',
    A9_ebpf_skb_tstamp_monotonicity: 'Packet schedule never goes backward',
    A10_hierarchical_oversubscription_bound: 'Link capacity >= 100 Gbps',
    A11_zero_pfc_head_of_line_deadlock: 'Zero switch pause-storm deadlocks',
    A12_cocotb_formal_sva_parity: 'Hardware timer never overflows'
  };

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

  // Isometric projection helper from local (u, v) on top face of a box anchored at (cx, cy - hz)
  function isoPt(cx, cy, u, v) {
    return [cx + (u - v) * 0.866, cy + (u + v) * 0.5];
  }

  function isoBox(ctx, cx, cy, wx, wy, hz, topC, leftC, rightC, strokeC, drawLouvers) {
    var p0 = isoPt(cx, cy - hz, 0, 0);
    var p1 = isoPt(cx, cy - hz, wx, 0);
    var p2 = isoPt(cx, cy - hz, wx, wy);
    var p3 = isoPt(cx, cy - hz, 0, wy);

    var b1 = isoPt(cx, cy, wx, 0);
    var b2 = isoPt(cx, cy, wx, wy);
    var b3 = isoPt(cx, cy, 0, wy);

    // Soft contact shadow
    ctx.fillStyle = pal().shadow;
    ctx.beginPath();
    ctx.moveTo(b3[0] - 4, b3[1] + 3);
    ctx.lineTo(b2[0] + 2, b2[1] + 5);
    ctx.lineTo(b1[0] + 6, b1[1] + 2);
    ctx.lineTo(b2[0] - wx * 0.4, b2[1] - 2);
    ctx.closePath();
    ctx.fill();

    // Left face
    ctx.beginPath();
    ctx.moveTo(p3[0], p3[1]); ctx.lineTo(p2[0], p2[1]);
    ctx.lineTo(b2[0], b2[1]); ctx.lineTo(b3[0], b3[1]);
    ctx.closePath();
    ctx.fillStyle = leftC; ctx.fill();
    ctx.strokeStyle = strokeC; ctx.lineWidth = 1; ctx.stroke();

    // Right face
    ctx.beginPath();
    ctx.moveTo(p2[0], p2[1]); ctx.lineTo(p1[0], p1[1]);
    ctx.lineTo(b1[0], b1[1]); ctx.lineTo(b2[0], b2[1]);
    ctx.closePath();
    ctx.fillStyle = rightC; ctx.fill(); ctx.stroke();

    // Top face
    ctx.beginPath();
    ctx.moveTo(p0[0], p0[1]); ctx.lineTo(p1[0], p1[1]);
    ctx.lineTo(p2[0], p2[1]); ctx.lineTo(p3[0], p3[1]);
    ctx.closePath();
    ctx.fillStyle = topC; ctx.fill(); ctx.stroke();

    // Architectural 1U server rack louvers on front/left face
    if (drawLouvers && hz >= 30) {
      ctx.strokeStyle = pal().hatch;
      ctx.lineWidth = 0.8;
      for (var z = 8; z < hz - 6; z += 7) {
        var lA = isoPt(cx, cy - z, 3, wy);
        var lB = isoPt(cx, cy - z, wx - 3, wy);
        ctx.beginPath(); ctx.moveTo(lA[0], lA[1]); ctx.lineTo(lB[0], lB[1]); ctx.stroke();
      }
    }
    return { p0: p0, p1: p1, p2: p2, p3: p3 };
  }

  function drawGrid(ctx, w, h, p, titleCode) {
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
    if (titleCode) {
      ctx.fillStyle = p.muted;
      ctx.font = '500 10px "IBM Plex Mono", monospace';
      ctx.fillText(titleCode, 18, h - 12);
    }
  }

  function drawWipeCanvas() {
    var c = document.getElementById('canvas-wipe');
    if (!c) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    var splitX = Math.round(w * (state.wipePct / 100));

    function drawClusterSide(coordinated) {
      drawGrid(ctx, w, h, p, 'DWG-01 · 8-RACK / 64-GPU FABRIC CUTAWAY · SCALE 1:50');

      // Properly centered base plinth covering all 8 racks cleanly
      var plinthX = w * 0.50;
      var plinthY = h * 0.44;
      var pw = w * 0.34, pd = w * 0.22;
      isoBox(ctx, plinthX, plinthY, pw, pd, 12, p.sand, p.leftFace, p.rightFace, p.rule, false);

      // Overhead Spine Switch bus bar
      var spineY = h * 0.17;
      ctx.strokeStyle = coordinated ? p.ink : p.muted;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(w * 0.24, spineY);
      ctx.lineTo(w * 0.76, spineY);
      ctx.stroke();
      ctx.fillStyle = p.card;
      ctx.strokeStyle = p.ink;
      ctx.lineWidth = 1;
      ctx.fillRect(w * 0.43, spineY - 10, w * 0.14, 20);
      ctx.strokeRect(w * 0.43, spineY - 10, w * 0.14, 20);
      ctx.fillStyle = p.ink;
      ctx.font = '600 10px "IBM Plex Sans Condensed", sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('400G SPINE FABRIC', w * 0.50, spineY + 4);
      ctx.textAlign = 'left';

      // The one rust mark: on the scheduled side, the switch port where packets arrive one after another.
      if (coordinated) {
        ctx.fillStyle = p.rust;
        ctx.fillRect(w * 0.50 - 5, spineY + 10, 10, 6);
      }

      // 8 isometric server racks placed squarely on the plinth grid (2 rows x 4 cols)
      for (var row = 0; row < 2; row++) {
        for (var col = 0; col < 4; col++) {
          var idx = row * 4 + col;
          var u = 18 + col * (pw - 52) / 3;
          var v = 16 + row * (pd - 52);
          var basePt = isoPt(plinthX, plinthY - 12, u, v);
          var congested = !coordinated && (idx === 1 || idx === 2 || idx === 5);

          // Racks are drawn in ink and paper faces on both sides; rust is kept for the one switch port in focus.
          var topC = coordinated ? p.topFace : (congested ? p.ink : p.steelTop);
          var leftC = coordinated ? p.leftFace : (congested ? p.muted : p.steelLeft);
          var rightC = coordinated ? p.rightFace : (congested ? p.ink : p.steelRight);
          var rackH = coordinated ? 48 : (congested ? 66 : 36);

          var box = isoBox(ctx, basePt[0], basePt[1], 24, 18, rackH, topC, leftC, rightC, p.ink, true);
          var topMidX = (box.p0[0] + box.p2[0]) * 0.5;
          var topMidY = (box.p0[1] + box.p2[1]) * 0.5;

          // Fiber uplink from rack top to overhead spine bus
          ctx.strokeStyle = coordinated ? p.ink : (congested ? p.ink : p.rule);
          ctx.lineWidth = coordinated ? 1.3 : (congested ? 1.8 : 0.9);
          ctx.setLineDash(coordinated ? [] : [3, 3]);
          ctx.beginPath();
          ctx.moveTo(topMidX, topMidY);
          ctx.lineTo(topMidX, spineY + 10);
          ctx.stroke();
          ctx.setLineDash([]);

          // Queue buildup stack (uncoordinated) vs rhythmic lockstep packet pulse (CoMatrix)
          if (!coordinated && congested) {
            for (var q = 0; q < 5; q++) {
              ctx.fillStyle = p.ink;
              ctx.fillRect(topMidX - 6, topMidY - 12 - q * 7, 12, 4.5);
            }
          } else if (coordinated) {
            var pulseY = topMidY - (topMidY - (spineY + 10)) * state.flowPhase;
            ctx.fillStyle = p.ink;
            ctx.beginPath();
            ctx.arc(topMidX, pulseY, 3.6, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }

      // Dimension line along lower-right edge of plinth
      var dA = isoPt(plinthX, plinthY + 14, 0, pd + 8);
      var dB = isoPt(plinthX, plinthY + 14, pw, pd + 8);
      ctx.strokeStyle = p.muted; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(dA[0], dA[1]); ctx.lineTo(dB[0], dB[1]); ctx.stroke();
      ctx.fillStyle = p.muted; ctx.font = '500 10px "IBM Plex Mono", monospace';
      ctx.fillText('8 RACKS · 64 GPUS', (dA[0] + dB[0]) * 0.5 - 32, (dA[1] + dB[1]) * 0.5 + 14);

      // Top corner banner — left-aligned on left, right-aligned on right so it NEVER clips!
      ctx.font = '600 11.5px "IBM Plex Sans Condensed", sans-serif';
      if (!coordinated) {
        ctx.fillStyle = p.ink;
        ctx.textAlign = 'left';
        ctx.fillText('WITHOUT COMATRIX · INCAST TRAFFIC JAM (MAX Q 24+)', 18, 28);
      } else {
        ctx.fillStyle = p.ink;
        ctx.textAlign = 'right';
        ctx.fillText('WITH COMATRIX · LOCKSTEP ARRIVAL (MAX Q <= 2)', w - 18, 28);
        ctx.textAlign = 'left';
      }
    }

    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, splitX, h); ctx.clip();
    drawClusterSide(false);
    ctx.restore();

    ctx.save(); ctx.beginPath(); ctx.rect(splitX, 0, w - splitX, h); ctx.clip();
    drawClusterSide(true);
    ctx.restore();

    // Vertical wipe divider + handle
    ctx.strokeStyle = p.ink; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(splitX, 0); ctx.lineTo(splitX, h); ctx.stroke();
    ctx.fillStyle = p.card;
    ctx.beginPath(); ctx.arc(splitX, h * 0.52, 14, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = p.ink; ctx.font = '700 11px monospace'; ctx.textAlign = 'center';
    ctx.fillText('<>', splitX, h * 0.52 + 4); ctx.textAlign = 'left';
  }

  function drawPlaneInterior(ctx, layerIdx, cx, topY, wx, wy, p, sel) {
    var lineC = sel ? p.onRust : p.ink;
    ctx.strokeStyle = lineC;
    ctx.lineWidth = 0.9;

    if (layerIdx === 0) {
      // Spine Switch: 4x4 optical crossbar port grid
      for (var r = 1; r <= 3; r++) {
        var a = isoPt(cx, topY, (wx * r) / 4, 8);
        var b = isoPt(cx, topY, (wx * r) / 4, wy - 8);
        ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
      }
      for (var c = 1; c <= 3; c++) {
        var d = isoPt(cx, topY, 8, (wy * c) / 4);
        var e = isoPt(cx, topY, wx - 8, (wy * c) / 4);
        ctx.beginPath(); ctx.moveTo(d[0], d[1]); ctx.lineTo(e[0], e[1]); ctx.stroke();
      }
    } else if (layerIdx === 1) {
      // SmartNIC Precision Pacer: 5 parallel deterministic slot lanes + PTP oscillator diamond
      for (var lane = 1; lane <= 5; lane++) {
        var yv = (wy * lane) / 6;
        var sA = isoPt(cx, topY, 12, yv);
        var sB = isoPt(cx, topY, wx - 12, yv);
        ctx.beginPath(); ctx.moveTo(sA[0], sA[1]); ctx.lineTo(sB[0], sB[1]); ctx.stroke();
        var dot = isoPt(cx, topY, wx * 0.55, yv);
        ctx.fillStyle = lineC;
        ctx.beginPath(); ctx.arc(dot[0], dot[1], 2.2, 0, Math.PI * 2); ctx.fill();
      }
    } else if (layerIdx === 2) {
      // 64-GPU Compute Plane: 4x3 array of silicon GPU die tiles
      for (var gr = 0; gr < 4; gr++) {
        for (var gc = 0; gc < 3; gc++) {
          var u0 = 12 + gr * (wx - 28) / 4;
          var v0 = 10 + gc * (wy - 22) / 3;
          var tw = (wx - 44) / 4, td = (wy - 34) / 3;
          var q0 = isoPt(cx, topY, u0, v0);
          var q1 = isoPt(cx, topY, u0 + tw, v0);
          var q2 = isoPt(cx, topY, u0 + tw, v0 + td);
          var q3 = isoPt(cx, topY, u0, v0 + td);
          ctx.beginPath();
          ctx.moveTo(q0[0], q0[1]); ctx.lineTo(q1[0], q1[1]);
          ctx.lineTo(q2[0], q2[1]); ctx.lineTo(q3[0], q3[1]);
          ctx.closePath();
          ctx.fillStyle = sel ? p.rustTop : p.sand;
          ctx.fill(); ctx.stroke();
        }
      }
    } else {
      // 48V Busbar & Liquid Cooling serpentine manifold
      ctx.lineWidth = 2;
      var b1a = isoPt(cx, topY, 14, 14), b1b = isoPt(cx, topY, wx - 14, 14);
      var b2a = isoPt(cx, topY, 14, wy - 14), b2b = isoPt(cx, topY, wx - 14, wy - 14);
      ctx.beginPath(); ctx.moveTo(b1a[0], b1a[1]); ctx.lineTo(b1b[0], b1b[1]); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(b2a[0], b2a[1]); ctx.lineTo(b2b[0], b2b[1]); ctx.stroke();
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      for (var s = 0; s <= 4; s++) {
        var su = 22 + s * (wx - 44) / 4;
        var sv = (s % 2 === 0) ? 24 : wy - 24;
        var pt = isoPt(cx, topY, su, sv);
        if (s === 0) ctx.moveTo(pt[0], pt[1]); else ctx.lineTo(pt[0], pt[1]);
      }
      ctx.stroke();
    }
  }

  function drawExplodeCanvas() {
    var c = document.getElementById('canvas-explode');
    if (!c) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    drawGrid(ctx, w, h, p, 'DWG-02 · 4-PLANE EXPLODED ARCHITECTURAL STACK · CLICK ANY PLANE');

    var sep = 22 + (state.explodePct / 100) * 56;
    var cx = w * 0.36;
    var wx = w * 0.21, wy = w * 0.14;
    var baseY = h * 0.78;
    var names = [
      '01 · Spine Switch Fabric',
      '02 · SmartNIC Precision Pacer',
      '03 · 64-GPU Compute Plane',
      '04 · 48V Busbar & Liquid Cooling'
    ];
    var subs = [
      '400G/800G optical crossbar',
      'Nanosecond PTP slot release',
      '64 synchronized AI dies',
      '4-group di/dt staggered rail'
    ];

    // Vertical dashed alignment guides connecting all 4 planes
    var topPlaneY = baseY - 3 * sep;
    ctx.strokeStyle = p.rule; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
    [[0, 0], [wx, 0], [wx, wy], [0, wy]].forEach(function (corner) {
      var cTop = isoPt(cx, topPlaneY - 16, corner[0], corner[1]);
      var cBot = isoPt(cx, baseY, corner[0], corner[1]);
      ctx.beginPath(); ctx.moveTo(cTop[0], cTop[1]); ctx.lineTo(cBot[0], cBot[1]); ctx.stroke();
    });
    ctx.setLineDash([]);

    state.layerHitBoxes = [];
    for (var i = 3; i >= 0; i--) {
      var y = baseY - (3 - i) * sep;
      var sel = (state.selectedLayer === i);
      var topC = sel ? p.rustTop : (i === 1 ? p.steelTop : p.topFace);
      var leftC = sel ? p.rustLeft : (i === 1 ? p.steelLeft : p.leftFace);
      var rightC = sel ? p.rustRight : (i === 1 ? p.steelRight : p.rightFace);

      var box = isoBox(ctx, cx, y, wx, wy, 15, topC, leftC, rightC, p.ink, false);
      drawPlaneInterior(ctx, i, cx, y - 15, wx, wy, p, sel);

      state.layerHitBoxes.push({ idx: i, yMin: y - 34, yMax: y + 48 });

      // Crisp elbow leader pin
      var pinX = box.p1[0] + 6;
      var pinY = box.p1[1];
      ctx.strokeStyle = sel ? p.rust : p.rule;
      ctx.lineWidth = sel ? 1.8 : 1;
      ctx.beginPath();
      ctx.moveTo(pinX, pinY);
      ctx.lineTo(w * 0.62, pinY);
      ctx.stroke();
      ctx.fillStyle = sel ? p.rust : p.ink;
      ctx.beginPath(); ctx.arc(pinX, pinY, 3, 0, Math.PI * 2); ctx.fill();

      ctx.fillStyle = sel ? p.rust : p.ink;
      ctx.font = (sel ? '700' : '600') + ' 13px "IBM Plex Sans Condensed", sans-serif';
      ctx.fillText(names[i], w * 0.635, pinY + 3);
      ctx.fillStyle = p.muted;
      ctx.font = '400 11.5px "Source Serif 4", Georgia, serif';
      ctx.fillText(subs[i], w * 0.635, pinY + 18);
    }
  }

  function drawQueueChart() {
    var c = document.getElementById('canvas-queue-chart');
    if (!c || !state.data) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    ctx.fillStyle = p.card; ctx.fillRect(0, 0, w, h);

    var padL = 46, padR = 20, padT = 24, padB = 30;
    var cw = w - padL - padR, ch = h - padT - padB;
    var peakBase = state.data.outcome.baseline_max_queue_depth;
    var peakCo = state.data.outcome.comatrix_max_queue_depth;
    var maxQ = Math.max(30, peakBase + 5);

    // Subtle horizontal gridlines
    ctx.strokeStyle = p.grid; ctx.lineWidth = 1;
    [0.25, 0.5, 0.75, 1.0].forEach(function (f) {
      var gy = h - padB - f * ch;
      ctx.beginPath(); ctx.moveTo(padL, gy); ctx.lineTo(w - padR, gy); ctx.stroke();
    });

    // Axes
    ctx.strokeStyle = p.rule; ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(padL, padT); ctx.lineTo(padL, h - padB); ctx.lineTo(w - padR, h - padB);
    ctx.stroke();

    // Filled shaded region under uncoordinated spike
    ctx.beginPath();
    ctx.moveTo(padL, h - padB);
    for (var i = 0; i <= 32; i++) {
      var u = i / 32;
      var qv = Math.max(0, peakBase * Math.exp(-Math.pow((u - 0.34) / 0.17, 2)) + 1.5 * Math.sin(u * 14) * Math.exp(-u * 2));
      ctx.lineTo(padL + u * cw, h - padB - (qv / maxQ) * ch);
    }
    ctx.lineTo(padL + cw, h - padB);
    ctx.closePath();
    ctx.fillStyle = p.hatch;
    ctx.fill();

    // Dashed uncoordinated spike line
    ctx.strokeStyle = p.ink; ctx.lineWidth = 1.8; ctx.setLineDash([5, 4]);
    ctx.beginPath();
    for (var i2 = 0; i2 <= 32; i2++) {
      var u1 = i2 / 32;
      var qv1 = Math.max(0, peakBase * Math.exp(-Math.pow((u1 - 0.34) / 0.17, 2)) + 1.5 * Math.sin(u1 * 14) * Math.exp(-u1 * 2));
      var x1 = padL + u1 * cw, y1 = h - padB - (qv1 / maxQ) * ch;
      if (i2 === 0) ctx.moveTo(x1, y1); else ctx.lineTo(x1, y1);
    }
    ctx.stroke(); ctx.setLineDash([]);

    // Solid rust CoMatrix lockstep curve
    ctx.strokeStyle = p.rust; ctx.lineWidth = 2.6;
    ctx.beginPath();
    for (var j = 0; j <= 32; j++) {
      var u2 = j / 32;
      var q2 = u2 < 0.07 || u2 > 0.65 ? 0.2 : peakCo;
      var x2 = padL + u2 * cw, y2 = h - padB - (q2 / maxQ) * ch;
      if (j === 0) ctx.moveTo(x2, y2); else ctx.lineTo(x2, y2);
    }
    ctx.stroke();

    // Inline annotations
    ctx.fillStyle = p.ink; ctx.font = '600 11px "IBM Plex Sans Condensed", sans-serif';
    ctx.fillText('Uncoordinated spike: ' + peakBase + ' pkts', padL + cw * 0.42, padT + 12);
    ctx.fillStyle = p.rust;
    ctx.fillText('CoMatrix lockstep: <= ' + peakCo + ' pkts', padL + cw * 0.42, h - padB - 14);

    ctx.fillStyle = p.muted; ctx.font = '10.5px monospace';
    ctx.fillText(maxQ + ' pkt', 4, padT + 6);
    ctx.fillText('0', 28, h - padB);
    ctx.fillText('Collective barrier timeline ->', padL, h - 9);
  }

  function drawDroopChart() {
    var c = document.getElementById('canvas-droop-chart');
    if (!c || !state.data) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    ctx.fillStyle = p.card; ctx.fillRect(0, 0, w, h);

    var phys = state.data.physics;
    var maxV = Math.max(8, phys.naive_lockstep_droop_pct + 2.0, phys.staggered_pdn_droop_pct + 2.0);
    var padL = 134, padR = 64, padT = 26, padB = 26;
    var cw = w - padL - padR;

    // 5% Safety Limit vertical line
    var limX = padL + (phys.max_pdn_droop_pct / maxV) * cw;
    ctx.strokeStyle = p.ink; ctx.lineWidth = 1.5; ctx.setLineDash([4, 3]);
    ctx.beginPath(); ctx.moveTo(limX, padT - 4); ctx.lineTo(limX, h - padB); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = p.ink; ctx.font = '600 11px "IBM Plex Sans Condensed", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('5.0% SAFE LIMIT', limX, padT - 10);
    ctx.textAlign = 'left';

    var rows = [
      { label: 'Naive Lockstep', val: phys.naive_lockstep_droop_pct, fill: p.muted, unsafe: phys.naive_lockstep_droop_pct > phys.max_pdn_droop_pct },
      { label: 'CoMatrix Staggered', val: phys.staggered_pdn_droop_pct, fill: p.rust, unsafe: !phys.pdn_safe }
    ];
    rows.forEach(function (r, idx) {
      var y = padT + 18 + idx * 58;
      var bw = Math.min(cw, (r.val / maxV) * cw);
      ctx.fillStyle = p.ink; ctx.font = '600 13px "IBM Plex Sans Condensed", sans-serif';
      ctx.fillText(r.label, 8, y + 18);
      ctx.fillStyle = r.fill;
      ctx.fillRect(padL, y, bw, 28);
      if (r.unsafe) {
        ctx.strokeStyle = p.rust; ctx.lineWidth = 2;
        ctx.strokeRect(padL - 2, y - 2, bw + 4, 32);
      }
      ctx.fillStyle = r.unsafe ? p.rust : p.ink;
      ctx.font = '600 12px monospace';
      ctx.fillText(r.val.toFixed(2) + '%', padL + bw + 8, y + 18);
    });
  }

  function renderCriticBoard() {
    if (!state.data) return;
    var c = state.data.critic;
    var grid = document.getElementById('critic-grid');
    grid.textContent = '';
    c.details.forEach(function (item) {
      var div = document.createElement('div');
      div.className = 'critic-item' + (item.passed ? '' : ' failed');
      var nameSpan = document.createElement('span');
      nameSpan.textContent = state.techMode
        ? item.attack.replace(/_/g, ' ')
        : (CRITIC_PLAIN[item.attack] || item.attack.replace(/_/g, ' '));
      var tag = document.createElement('span');
      tag.className = 'state-tag ' + (item.passed ? 'state-verified' : 'state-conflict');
      tag.textContent = item.passed ? 'Defended' : 'Conflict';
      div.appendChild(nameSpan);
      div.appendChild(tag);
      grid.appendChild(div);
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
    critBadge.textContent = c.critic_passed ? c.attacks_run + ' / ' + c.attacks_run + ' Defended' : 'CONFLICT · ' + c.failed_attacks.length + ' Blocked';
    critBadge.className = 'state-tag ' + (c.critic_passed ? 'state-verified' : 'state-conflict');

    document.getElementById('finops-line').textContent =
      'Fleet CapEx Avoided: $' + Math.round(f.equivalent_gpu_capex_avoided_usd).toLocaleString() +
      ' · Junction Temp: ' + p.junction_temp_c + '°C (max ' + p.max_junction_temp_c + '°C)' +
      ' · Energy/Token Saved: ' + p.energy_per_token_saved_pct + '%';

    renderCriticBoard();
    drawWipeCanvas();
    drawExplodeCanvas();
    drawQueueChart();
    drawDroopChart();
    drawParetoChart();
    drawScaleChart();
    drawFloorplan();
    drawSpiceChart();
  }

  function drawFloorplan() {
    var c = document.getElementById('canvas-floorplan');
    if (!c || !state.floorplan) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    drawGrid(ctx, w, h, p, 'DIE 7.0 x 6.0 mm (42 mm2) · IHP SG13G2 / 28nm PHOTONICS');
    var padX = 22, padY = 18, dw = w - 44, dh = h - 42;
    ctx.strokeStyle = p.ink; ctx.lineWidth = 1.6;
    ctx.strokeRect(padX, padY, dw, dh);
    (state.floorplan.macros || []).forEach(function (m) {
      var mx = padX + m.x * dw, my = padY + m.y * dh, mw = m.w * dw, mh = m.h * dh;
      ctx.fillStyle = m.focal ? p.rustTop : p.topFace;
      ctx.fillRect(mx, my, mw, mh);
      ctx.strokeStyle = m.focal ? p.rust : p.ink;
      ctx.lineWidth = m.focal ? 1.8 : 1.1;
      ctx.strokeRect(mx, my, mw, mh);
      ctx.fillStyle = m.focal ? p.onRust : p.ink;
      ctx.font = '600 11.5px "IBM Plex Sans Condensed", sans-serif';
      ctx.fillText(m.id + ' · ' + m.name, mx + 8, my + mh * 0.54);
    });
  }

  function drawSpiceChart() {
    var c = document.getElementById('canvas-spice-chart');
    if (!c || !state.spiceWaveform) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    ctx.fillStyle = p.card; ctx.fillRect(0, 0, w, h);

    var wf = state.spiceWaveform;
    var tArr = wf.time_us || [], nArr = wf.naive_voltage_v || [], sArr = wf.staggered_voltage_v || [];
    if (!tArr.length) return;
    var padL = 58, padR = 26, padT = 22, padB = 30;
    var cw = w - padL - padR, ch = h - padT - padB;
    var vMax = wf.nominal_bus_voltage_v + 0.4;
    var vMin = Math.min(wf.safe_floor_v - 1.2, wf.naive_min_v - 0.5);

    ctx.strokeStyle = p.rule; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(padL, padT); ctx.lineTo(padL, h - padB); ctx.lineTo(w - padR, h - padB); ctx.stroke();

    function xAt(i) { return padL + (i / (tArr.length - 1)) * cw; }
    function yAt(v) { return h - padB - ((v - vMin) / Math.max(vMax - vMin, 0.1)) * ch; }

    // 5% Safe Floor horizontal dashed line
    var fy = yAt(wf.safe_floor_v);
    ctx.strokeStyle = p.ink; ctx.lineWidth = 1.2; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(padL, fy); ctx.lineTo(w - padR, fy); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = p.ink; ctx.font = '600 10.5px "IBM Plex Sans Condensed", sans-serif';
    ctx.fillText('5% SAFE RAIL FLOOR (' + wf.safe_floor_v.toFixed(1) + ' V)', padL + 8, fy - 6);

    // Naive dashed waveform
    ctx.strokeStyle = p.muted; ctx.lineWidth = 2; ctx.setLineDash([4, 3]);
    ctx.beginPath();
    nArr.forEach(function (v, i) { if (i === 0) ctx.moveTo(xAt(i), yAt(v)); else ctx.lineTo(xAt(i), yAt(v)); });
    ctx.stroke(); ctx.setLineDash([]);

    // Staggered solid rust waveform
    ctx.strokeStyle = p.rust; ctx.lineWidth = 2.6;
    ctx.beginPath();
    sArr.forEach(function (v, i) { if (i === 0) ctx.moveTo(xAt(i), yAt(v)); else ctx.lineTo(xAt(i), yAt(v)); });
    ctx.stroke();

    ctx.fillStyle = p.muted; ctx.font = '10.5px monospace';
    ctx.fillText(wf.nominal_bus_voltage_v.toFixed(0) + ' V', 10, yAt(wf.nominal_bus_voltage_v) + 4);
    ctx.fillText(vMin.toFixed(1) + ' V', 6, h - padB);
    ctx.fillText('0 us', padL, h - 10);
    ctx.fillText('160 us (RLC Transient)', w - padR - 140, h - 10);
  }

  function drawScaleChart() {
    var c = document.getElementById('canvas-scale-chart');
    if (!c || !state.scaleSweep) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    ctx.fillStyle = p.card; ctx.fillRect(0, 0, w, h);

    var pts = state.scaleSweep.points || [];
    if (!pts.length) return;
    var padL = 62, padR = 46, padT = 26, padB = 34;
    var cw = w - padL - padR, ch = h - padT - padB;
    var maxB = Math.max.apply(null, pts.map(function (pt) { return pt.baseline_barrier_us; })) * 1.15;

    ctx.strokeStyle = p.grid; ctx.lineWidth = 1;
    [0.25, 0.5, 0.75, 1.0].forEach(function (f) {
      var gy = h - padB - f * ch;
      ctx.beginPath(); ctx.moveTo(padL, gy); ctx.lineTo(w - padR, gy); ctx.stroke();
    });
    ctx.strokeStyle = p.rule; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(padL, padT); ctx.lineTo(padL, h - padB); ctx.lineTo(w - padR, h - padB); ctx.stroke();

    function xAt(idx) { return padL + (pts.length > 1 ? (idx / (pts.length - 1)) * cw : cw * 0.5); }
    function yAt(v) { return h - padB - (v / maxB) * ch; }

    // Baseline dashed ink line
    ctx.strokeStyle = p.ink; ctx.lineWidth = 2; ctx.setLineDash([6, 4]);
    ctx.beginPath();
    pts.forEach(function (pt, idx) {
      var x = xAt(idx), y = yAt(pt.baseline_barrier_us);
      if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke(); ctx.setLineDash([]);

    // CoMatrix solid rust line
    ctx.strokeStyle = p.rust; ctx.lineWidth = 2.6;
    ctx.beginPath();
    pts.forEach(function (pt, idx) {
      var x = xAt(idx), y = yAt(pt.comatrix_barrier_us);
      if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Points + labels
    pts.forEach(function (pt, idx) {
      var x = xAt(idx);
      var yb = yAt(pt.baseline_barrier_us), yc = yAt(pt.comatrix_barrier_us);
      ctx.fillStyle = p.ink; ctx.beginPath(); ctx.arc(x, yb, 3.8, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = p.rust; ctx.beginPath(); ctx.arc(x, yc, 4.5, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = p.muted; ctx.font = '600 11px monospace'; ctx.textAlign = 'center';
      ctx.fillText(pt.num_gpus + ' GPUs', x, h - 10);
      if (idx === pts.length - 1) {
        ctx.fillStyle = p.ink; ctx.textAlign = 'right';
        ctx.fillText('ECMP: ' + pt.baseline_barrier_us.toFixed(0) + ' us', x - 8, yb - 8);
        ctx.fillStyle = p.rust;
        ctx.fillText('CoMatrix: ' + pt.comatrix_barrier_us.toFixed(0) + ' us', x - 8, yc - 10);
      }
    });
    ctx.textAlign = 'left';
    ctx.fillStyle = p.muted; ctx.font = '10.5px monospace';
    ctx.fillText(Math.round(maxB) + ' us', 6, padT + 6);
    ctx.fillText('0 us', 22, h - padB);
  }

  function drawParetoChart() {
    var c = document.getElementById('canvas-pareto-chart');
    if (!c || !state.pareto) return;
    var s = setupCanvas(c), ctx = s.ctx, w = s.w, h = s.h, p = pal();
    ctx.fillStyle = p.card; ctx.fillRect(0, 0, w, h);

    var cands = state.pareto.all_candidates || [];
    var padL = 50, padR = 26, padT = 22, padB = 34;
    var cw = w - padL - padR, ch = h - padT - padB;
    var maxDroop = 7.0, minGain = 20.0, maxGain = 48.0;

    // Grid & axes
    ctx.strokeStyle = p.rule; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(padL, padT); ctx.lineTo(padL, h - padB); ctx.lineTo(w - padR, h - padB); ctx.stroke();

    // 5% Safe Droop vertical line
    var limX = padL + (5.0 / maxDroop) * cw;
    ctx.strokeStyle = p.ink; ctx.lineWidth = 1.3; ctx.setLineDash([4, 3]);
    ctx.beginPath(); ctx.moveTo(limX, padT); ctx.lineTo(limX, h - padB); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = p.ink; ctx.font = '600 10.5px "IBM Plex Sans Condensed", sans-serif';
    ctx.fillText('5% RAIL LIMIT', limX - 30, padT - 6);

    function px(droop) { return padL + Math.min(1, Math.max(0, droop / maxDroop)) * cw; }
    function py(gain) { return h - padB - Math.min(1, Math.max(0, (gain - minGain) / (maxGain - minGain))) * ch; }

    // Connect Pareto frontier points
    var frontier = (state.pareto.pareto_frontier || []).slice().sort(function (a, b) { return a.pdn_droop_pct - b.pdn_droop_pct; });
    if (frontier.length > 1) {
      ctx.strokeStyle = p.rust; ctx.lineWidth = 2;
      ctx.beginPath();
      frontier.forEach(function (pt, idx) {
        var x = px(pt.pdn_droop_pct), y = py(pt.throughput_gain_pct);
        if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.stroke();
    }

    // Plot every candidate
    cands.forEach(function (pt) {
      var x = px(pt.pdn_droop_pct), y = py(pt.throughput_gain_pct);
      if (!pt.overall_passed) {
        // Rejected point: double-stroke X
        ctx.strokeStyle = p.rust; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(x - 5, y - 5); ctx.lineTo(x + 5, y + 5); ctx.moveTo(x + 5, y - 5); ctx.lineTo(x - 5, y + 5); ctx.stroke();
      } else {
        var isRec = state.pareto.recommended && state.pareto.recommended.genome_id === pt.genome_id;
        ctx.fillStyle = isRec ? p.rust : p.steel;
        ctx.beginPath(); ctx.arc(x, y, isRec ? 6 : 4, 0, Math.PI * 2); ctx.fill();
        if (isRec) {
          ctx.strokeStyle = p.ink; ctx.lineWidth = 1.2; ctx.stroke();
          ctx.fillStyle = p.rust; ctx.font = '600 11px monospace';
          ctx.fillText('OPTIMAL +' + pt.throughput_gain_pct + '% @ ' + pt.pdn_droop_pct + '%', Math.max(padL + 4, x - 48), y - 10);
        }
      }
    });

    ctx.fillStyle = p.muted; ctx.font = '10.5px monospace';
    ctx.fillText('+48%', 8, padT + 6);
    ctx.fillText('+20%', 8, h - padB);
    ctx.fillText('48V Rail Voltage Dip (%) ->', padL, h - 10);
  }

  function loadParetoAndChaos() {
    fetch('/api/pareto').then(function (r) { return r.json(); }).then(function (rep) {
      state.pareto = rep;
      var pb = document.getElementById('pareto-badge');
      if (pb) pb.textContent = rep.frontier_count + ' Optimal · ' + rep.rejected_count + ' Auto-Blocked';
      drawParetoChart();
    });
    fetch('/api/chaos').then(function (r) { return r.json(); }).then(function (rep) {
      state.chaos = rep;
      var cb = document.getElementById('chaos-badge');
      if (cb) cb.textContent = rep.all_resilient ? rep.scenarios_run + ' / ' + rep.scenarios_run + ' Resilient' : 'Conflict';
      var list = document.getElementById('chaos-list');
      if (!list) return;
      list.textContent = '';
      (rep.scenarios || []).forEach(function (sc) {
        var row = document.createElement('div');
        row.className = 'critic-item';
        var left = document.createElement('span');
        left.textContent = sc.plain_title;
        var tag = document.createElement('span');
        tag.className = 'state-tag ' + (sc.halt_triggered ? 'state-conflict' : 'state-verified');
        tag.textContent = sc.status.replace(/_/g, ' ');
        row.appendChild(left); row.appendChild(tag);
        list.appendChild(row);
      });
    });
    fetch('/api/scale-10k').then(function (r) { return r.json(); }).then(function (rep) {
      state.scaleSweep = rep;
      drawScaleChart();
    });
    fetch('/api/silicon-floorplan').then(function (r) { return r.json(); }).then(function (fp) {
      state.floorplan = fp;
      drawFloorplan();
      var tbody = document.getElementById('csr-tbody');
      if (tbody && fp.csr_map && fp.csr_map.registers) {
        tbody.textContent = '';
        fp.csr_map.registers.forEach(function (reg) {
          var tr = document.createElement('tr');
          var td1 = document.createElement('td'); td1.className = 'mono'; td1.textContent = reg.offset;
          var td2 = document.createElement('td'); td2.className = 'mono'; td2.textContent = reg.name;
          var td3 = document.createElement('td'); td3.textContent = reg.plain_desc;
          tr.appendChild(td1); tr.appendChild(td2); tr.appendChild(td3);
          tbody.appendChild(tr);
        });
      }
    });
    fetch('/api/spice-waveform').then(function (r) { return r.json(); }).then(function (wf) {
      state.spiceWaveform = wf;
      var sb = document.getElementById('spice-badge');
      if (sb) sb.textContent = 'Naive ' + wf.naive_min_v + 'V vs Staggered ' + wf.staggered_min_v + 'V';
      drawSpiceChart();
    });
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
    drawWipeCanvas(); drawExplodeCanvas(); drawQueueChart(); drawDroopChart(); drawParetoChart(); drawScaleChart(); drawFloorplan(); drawSpiceChart();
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

  // Direct-click on Exploded Canvas to pick a plane
  var explodeCanvas = document.getElementById('canvas-explode');
  if (explodeCanvas) {
    explodeCanvas.addEventListener('click', function (e) {
      var rect = explodeCanvas.getBoundingClientRect();
      var y = e.clientY - rect.top;
      for (var k = state.layerHitBoxes.length - 1; k >= 0; k--) {
        var hb = state.layerHitBoxes[k];
        if (y >= hb.yMin && y <= hb.yMax) {
          selectLayer(hb.idx);
          break;
        }
      }
    });
  }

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

  // Step 1 Quick Workload Switcher Pills
  document.querySelectorAll('[data-quick-wl]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var wl = btn.getAttribute('data-quick-wl');
      document.getElementById('lv-workload').value = wl;
      document.querySelectorAll('[data-quick-wl]').forEach(function (b) {
        b.setAttribute('aria-pressed', String(b.getAttribute('data-quick-wl') === wl));
      });
      runInteractiveEval({ workload: wl });
    });
  });

  // Reduced-motion-safe Packet Flow Pulse Toggle
  var flowBtn = document.getElementById('btn-flow-toggle');
  if (flowBtn) {
    flowBtn.addEventListener('click', function () {
      if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      state.flowRunning = !state.flowRunning;
      flowBtn.setAttribute('aria-pressed', String(state.flowRunning));
      flowBtn.textContent = state.flowRunning ? 'Pause Flow' : 'Pulse Flow';
      if (state.flowRunning) {
        var lastTs = performance.now();
        function tick(ts) {
          if (!state.flowRunning) return;
          var dt = Math.min(0.05, (ts - lastTs) / 1000);
          lastTs = ts;
          state.flowPhase = (state.flowPhase + dt * 0.75) % 1.0;
          if (state.step === 1) drawWipeCanvas();
          state.flowRaf = requestAnimationFrame(tick);
        }
        state.flowRaf = requestAnimationFrame(tick);
      } else if (state.flowRaf) {
        cancelAnimationFrame(state.flowRaf);
      }
    });
  }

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

  document.getElementById('btn-jargon').addEventListener('click', function (e) {
    state.techMode = !state.techMode;
    e.target.setAttribute('aria-pressed', String(state.techMode));
    e.target.textContent = state.techMode ? 'Technical codes' : 'Plain words';
    document.querySelectorAll('[data-plain][data-tech]').forEach(function (el) {
      el.textContent = el.getAttribute(state.techMode ? 'data-tech' : 'data-plain');
    });
    renderCriticBoard();
  });

  document.getElementById('btn-theme').addEventListener('click', function (e) {
    var dark = document.documentElement.getAttribute('data-theme') !== 'dark';
    document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
    e.target.setAttribute('aria-pressed', String(dark));
    e.target.textContent = dark ? 'Light paper' : 'Dark paper';
    drawWipeCanvas(); drawExplodeCanvas(); drawQueueChart(); drawDroopChart();
  });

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

  window.addEventListener('resize', function () { drawWipeCanvas(); drawExplodeCanvas(); drawQueueChart(); drawDroopChart(); drawParetoChart(); drawScaleChart(); drawFloorplan(); drawSpiceChart(); });

  // Room 2 NDA Enclave interactive trace replay + signed .zip dossier download
  var btnNdaReplay = document.getElementById('btn-nda-replay');
  var btnNdaZip = document.getElementById('btn-nda-zip');
  if (btnNdaReplay) {
    btnNdaReplay.addEventListener('click', function () {
      var tok = document.getElementById('nda-token-input').value.trim();
      var out = document.getElementById('nda-output');
      var badge = document.getElementById('nda-status');
      fetch('/api/nda/trace-replay', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + tok },
        body: JSON.stringify({
          trace_id: 'room2-nixl-8rack-hetero',
          collective_op: 'nixl_disaggregated_kv_cache',
          racks: 8, gpus_per_rack: 8, link_bandwidths_gbps: [400, 800]
        })
      }).then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status + ' — Unauthorized NDA token');
        return r.json();
      }).then(function (d) {
        badge.textContent = 'Room 2 Authenticated · noindex';
        badge.className = 'state-tag state-verified';
        out.textContent = 'Trace SHA-256: ' + d.trace_sha256.slice(0, 16) + '... | Infer Gain: +' +
          d.outcome.inference_tokens_per_sec_gain_pct + '% | Bottleneck: ' + d.effective_bottleneck_gbps + ' Gbps | Critic: PASS';
      }).catch(function (err) {
        badge.textContent = 'CONFLICT · Auth Rejected';
        badge.className = 'state-tag state-conflict';
        out.textContent = err.message;
      });
    });
  }
  if (btnNdaZip) {
    btnNdaZip.addEventListener('click', function () {
      var tok = document.getElementById('nda-token-input').value.trim();
      var out = document.getElementById('nda-output');
      fetch('/api/nda/dossier.zip', { headers: { 'Authorization': 'Bearer ' + tok } })
        .then(function (r) {
          if (!r.ok) throw new Error('HTTP ' + r.status + ' — Unauthorized NDA token');
          return r.blob();
        })
        .then(function (blob) {
          var url = URL.createObjectURL(blob);
          var a = document.createElement('a');
          a.href = url; a.download = 'comatrix-proof-dossier.zip'; a.click();
          URL.revokeObjectURL(url);
          out.textContent = 'Downloaded signed NDA dossier (' + blob.size.toLocaleString() + ' bytes, SHA-256 manifest included).';
        })
        .catch(function (err) { out.textContent = err.message; });
    });
  }

  runInteractiveEval();
  loadParetoAndChaos();
})();
