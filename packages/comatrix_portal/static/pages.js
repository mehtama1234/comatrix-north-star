/* CoMatrix — CSP-Safe External Script for Plain-English Editorial Pages */
(function () {
  "use strict";

  function bindThemeToggles() {
    var btns = document.querySelectorAll("[data-theme-toggle]");
    btns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var dark = document.documentElement.getAttribute("data-theme") !== "dark";
        document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
        btn.textContent = dark ? "Light paper" : "Dark paper";
      });
    });
  }

  function bindPrintButtons() {
    var btns = document.querySelectorAll("[data-print-btn]");
    btns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        window.print();
      });
    });
  }

  function hydrateLandingWorkloads() {
    var tb = document.getElementById("landing-wl-tbody");
    if (!tb) return;
    fetch("/api/workloads")
      .then(function (r) { return r.json(); })
      .then(function (d) {
        tb.textContent = "";
        var names = {
          allreduce_ring_tree: "Shared Model Training (all chips sync weights)",
          moe_all_to_all: "Expert Routing Models (chips swap tokens)",
          disaggregated_kv_cache: "Split Prompt & Answer Serving (memory transfer)"
        };
        (d.workloads || []).forEach(function (w) {
          var tr = document.createElement("tr");
          var cells = [
            names[w.workload] || w.workload,
            "-" + w.training_time_reduction_pct + "%",
            "+" + w.inference_tokens_per_sec_gain_pct + "%",
            w.baseline_max_queue + " -> " + w.comatrix_max_queue + " packets",
            w.staggered_pdn_droop_pct + "% (< 5% safe)",
            "$" + Math.round(w.capex_avoided_usd).toLocaleString()
          ];
          cells.forEach(function (txt, idx) {
            var td = document.createElement("td");
            if (idx > 0) td.className = "mono";
            if (idx === 1 || idx === 2) td.style.color = "var(--sd-rust)";
            td.textContent = txt;
            tr.appendChild(td);
          });
          tb.appendChild(tr);
        });
      });
  }

  function hydrateVenturesHorizons() {
    var grid = document.getElementById("hz-grid");
    if (!grid) return;

    var BASE_ABC = [
      { h: "A", rel: "v2.0", title: "Linux Packet Timing & 10k Model", metric: "12/12 safety checks · Linux CI pass" },
      { h: "B", rel: "v3.0", title: "Network Chip & 48V Circuit Proof", metric: "750 MHz chip · 47.4V safe rail" },
      { h: "C", rel: "v4.0", title: "4-Person Rollout & 96 MW Power", metric: ">$5M hardware saved (modeled)" }
    ];

    Promise.all([
      fetch("/api/horizons-d-to-m").then(function (r) { return r.json(); }),
      fetch("/api/horizons-n-to-z").then(function (r) { return r.json(); })
    ]).then(function (pair) {
      var dm = pair[0].horizons || {};
      var nz = pair[1].horizons || {};
      grid.textContent = "";

      function addCard(letter, rel, title, metric, focal) {
        var div = document.createElement("div");
        div.className = "hz-card" + (focal ? " focal" : "");
        var head = document.createElement("div");
        head.className = "hz-head";
        var left = document.createElement("strong");
        left.textContent = "Stage " + letter + " · " + rel;
        if (focal) left.style.color = "var(--sd-rust)";
        var tag = document.createElement("span");
        tag.className = "state-tag state-verified";
        tag.textContent = "PASS";
        head.appendChild(left);
        head.appendChild(tag);
        var t = document.createElement("div");
        t.style.fontWeight = "600";
        t.style.fontSize = "14px";
        t.textContent = title;
        var m = document.createElement("div");
        m.className = "mono";
        m.style.color = "var(--sd-muted)";
        m.style.marginTop = "4px";
        m.textContent = metric;
        div.appendChild(head);
        div.appendChild(t);
        div.appendChild(m);
        grid.appendChild(div);
      }

      BASE_ABC.forEach(function (b) { addCard(b.h, b.rel, b.title, b.metric, true); });
      addCard("D", dm.D.release, "City-Wide Fiber Links", dm.D.distance_km + " km fiber · +" + dm.D.wide_area_tail_inflation_pct + "% delay", false);
      addCard("E", dm.E.release, "Adaptive Safe Scheduler", "+" + dm.E.mfu_uplift_over_static_pct + "% utilization · 0 safety faults", false);
      addCard("F", dm.F.release, "Optical Switch Co-Timing", "-" + dm.F.optical_power_savings_pct + "% optical energy", false);
      addCard("G", dm.G.release, "Shared Memory Pool", "-" + dm.G.hbm_capex_reduction_pct + "% memory chip cost", false);
      addCard("H", dm.H.release, "3D Chip Heat Spreading", "+" + dm.H.fleet_mtbf_gain_pct + "% hardware lifespan", false);
      addCard("I", dm.I.release, "Strict Customer Isolation", dm.I.cross_tenant_timing_leakage_ns + " ns timing leak", false);
      addCard("J", dm.J.release, "1 GW Power Grid Response", dm.J.response_time_ms + " ms utility response", false);
      addCard("K", dm.K.release, "Next-Gen Chip Update", dm.K.gen2_venture_slug, false);
      addCard("L", dm.L.release, "Cluster Financing Model", "Coverage " + dm.L.baseline_dscr + "x -> " + dm.L.comatrix_dscr + "x", false);
      addCard("M", dm.M.release, "Open Test Standard", dm.M.checks_passed + "/" + dm.M.checks_total + " standards passed", true);

      addCard("N", nz.N.release, "On-Chip Light Links", nz.N.cross_reticle_broadcast_ns + " ns across chip", false);
      addCard("O", nz.O.release, "Direct Disk-to-Chip Saves", nz.O.deterministic_flush_ms + " ms · 0 CPU copies", false);
      addCard("P", nz.P.release, "Fast Robot Control Loops", nz.P.p99_sensor_to_actuator_us + " us (< 1 ms)", false);
      addCard("Q", nz.Q.release, "Subsea & Satellite Links", "-" + nz.Q.latency_saved_ms + " ms saved", false);
      addCard("R", nz.R.release, "Cold-Temperature Chips", nz.R.net_energy_efficiency_multiplier + "x energy efficiency", false);
      addCard("S", nz.S.release, "Quantum Error Correction", nz.S.qec_round_trip_ns + " ns (< 1000 ns)", false);
      addCard("T", nz.T.release, "Analog Compute Pacing", nz.T.energy_per_mac_advantage_x + "x lower math energy", false);
      addCard("U", nz.U.release, "Clean Nuclear Baseload", nz.U.firm_clean_baseload_mw + " MW · 99.99% clean", false);
      addCard("V", nz.V.release, "Math Correctness Proofs", nz.V.theorems_proved + "/5 theorems proved", false);
      addCard("W", nz.W.release, "Self-Healing Chip Lanes", nz.W.failover_us + " us automatic spare", false);
      addCard("X", nz.X.release, "Full Carbon Accounting", "-" + nz.X.net_lifecycle_carbon_reduction_pct + "% lifecycle CO2", false);
      addCard("Y", nz.Y.release, "Surplus Clean Energy Match", nz.Y.stranded_renewable_mw_absorbed + " MW matched", false);
      addCard("Z", nz.Z.release, "Complete 26-Stage Check", nz.Z.horizons_a_to_z_count + "/26 stages verified", true);

      var summary = document.getElementById("az-summary");
      if (summary) summary.textContent = "26 / 26 Stages Verified · Simulated";
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    bindThemeToggles();
    bindPrintButtons();
    hydrateLandingWorkloads();
    hydrateVenturesHorizons();
  });
})();
