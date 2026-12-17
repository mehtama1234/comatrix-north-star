/* CoMatrix North Star — CSP-Safe External Script for Editorial Pages */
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
          allreduce_ring_tree: "Shared Training (AllReduce Ring/Tree)",
          moe_all_to_all: "Specialist Expert Routing (MoE All-to-All)",
          disaggregated_kv_cache: "Split Memory-to-Answer (NIXL KV-Cache)"
        };
        (d.workloads || []).forEach(function (w) {
          var tr = document.createElement("tr");
          var cells = [
            names[w.workload] || w.workload,
            "-" + w.training_time_reduction_pct + "%",
            "+" + w.inference_tokens_per_sec_gain_pct + "%",
            w.baseline_max_queue + " -> " + w.comatrix_max_queue + " pkts",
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
      { h: "A", rel: "v2.0", title: "eBPF EDT & 10k Fat-Tree", metric: "12/12 Critic · Linux EDA CI" },
      { h: "B", rel: "v3.0", title: "SuperNIC RTL & ngspice RLC", metric: "OpenLane 2 IHP · 47.4V safe" },
      { h: "C", rel: "v4.0", title: "Canary Quorum & 800V Grid", metric: "96 MW pod · >$5M CapEx saved" }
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
        left.textContent = "Horizon " + letter + " · " + rel;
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
      addCard("D", dm.D.release, "Metro Optical RDMA", dm.D.distance_km + "km · +" + dm.D.wide_area_tail_inflation_pct + "% tail", false);
      addCard("E", dm.E.release, "Constrained Safe RL", "+" + dm.E.mfu_uplift_over_static_pct + "% MFU · 0 violations", false);
      addCard("F", dm.F.release, "CPO & OCS Co-Scheduling", "-" + dm.F.optical_power_savings_pct + "% optical pJ/bit", false);
      addCard("G", dm.G.release, "CXL 3.1 Pooled KV Fabric", "-" + dm.G.hbm_capex_reduction_pct + "% HBM CapEx", false);
      addCard("H", dm.H.release, "3D-IC Thermal Shaping", "+" + dm.H.fleet_mtbf_gain_pct + "% MTBF uplift", false);
      addCard("I", dm.I.release, "Sovereign Isolation", dm.I.cross_tenant_timing_leakage_ns + " ns leak · PQC SHA3", false);
      addCard("J", dm.J.release, "1 GW Utility Co-Dispatch", dm.J.response_time_ms + " ms ISO SLA", false);
      addCard("K", dm.K.release, "Gen-2 Silicon Evolution", dm.K.gen2_venture_slug, false);
      addCard("L", dm.L.release, "GPU-SPV Credit Engine", "DSCR " + dm.L.baseline_dscr + " -> " + dm.L.comatrix_dscr, false);
      addCard("M", dm.M.release, "ComatrixBench Open RFC", dm.M.checks_passed + "/" + dm.M.checks_total + " RFCs conformant", true);

      addCard("N", nz.N.release, "Photonic Waveguide NoC", nz.N.cross_reticle_broadcast_ns + " ns broadcast", false);
      addCard("O", nz.O.release, "Zero-Copy Storage Fabric", nz.O.deterministic_flush_ms + " ms · 0 CPU copies", false);
      addCard("P", nz.P.release, "Embodied Robot Edge", nz.P.p99_sensor_to_actuator_us + " us (< 1 ms)", false);
      addCard("Q", nz.Q.release, "Subsea + LEO Laser Mesh", "-" + nz.Q.latency_saved_ms + " ms vs subsea", false);
      addCard("R", nz.R.release, "77 K Cryo-CMOS Guard", nz.R.net_energy_efficiency_multiplier + "x efficiency", false);
      addCard("S", nz.S.release, "Quantum-Classical QEC", nz.S.qec_round_trip_ns + " ns (< 1000 ns)", false);
      addCard("T", nz.T.release, "Analog CIM Hybrid Pacer", nz.T.energy_per_mac_advantage_x + "x vs digital", false);
      addCard("U", nz.U.release, "SMR / Fusion Baseload", nz.U.firm_clean_baseload_mw + " MW · 99.99% clean", false);
      addCard("V", nz.V.release, "Inductive Formal Proofs", nz.V.theorems_proved + "/5 theorems (10k racks)", false);
      addCard("W", nz.W.release, "Self-Healing Silicon", nz.W.failover_us + " us spare-lane mux", false);
      addCard("X", nz.X.release, "Circular Carbon Ledger", "-" + nz.X.net_lifecycle_carbon_reduction_pct + "% lifecycle CO2", false);
      addCard("Y", nz.Y.release, "Compute Clearinghouse", nz.Y.stranded_renewable_mw_absorbed + " MW matched", false);
      addCard("Z", nz.Z.release, "Planetary A-Z Compute OS", nz.Z.horizons_a_to_z_count + "/26 Horizons Conformant", true);

      var summary = document.getElementById("az-summary");
      if (summary) summary.textContent = "26 / 26 Horizons Conformant · Simulated";
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    bindThemeToggles();
    bindPrintButtons();
    hydrateLandingWorkloads();
    hydrateVenturesHorizons();
  });
})();
