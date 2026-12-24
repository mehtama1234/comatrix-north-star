"""Draw the portal's figures and write them into the pages, between their markers.

    python scripts/build_portal_figures.py           # rewrite the figures in place
    python scripts/build_portal_figures.py --check   # change nothing; exit 1 if a page is out of date

A page asks for a figure with a pair of markers; everything between them is generated and replaced on each run:

    <!--hk:defs--><!--/hk:defs-->              the shared hatch patterns (once per page, before any drawing)
    <!--hk:fig system 1--><!--/hk:fig-->       a named figure from FIGURES below, with its FIG number on that page

Drawings use the house kit's drawkit (packages/comatrix_portal/static/house-kit/drawkit). Charts are drawn here, in the
kit's ink, from the same model functions the portal's API serves, so a chart can never drift from the simulation.
Every figure carries exactly one evidence label from LABELS. Standard library only.
"""

from __future__ import annotations

import re
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "packages" / "comatrix_portal" / "static"
sys.path.insert(0, str(STATIC / "house-kit"))
sys.path.insert(0, str(ROOT / "packages"))

from drawkit.scene import Scene, defs  # noqa: E402

from comatrix_contracts import WorkloadPattern  # noqa: E402
from comatrix_engine import run_hierarchical_10k_sweep  # noqa: E402

# The evidence labels a figure of numbers may carry: exactly these five. "Simulated" matches the code's own airlock
# label; nothing here is Measured, and a claim is never upgraded. A drawing that explains a mechanism carries
# "Illustrative", which is for drawings only.
LABELS = ("Measured", "Simulated", "Planning estimate", "Assumed", "Not known")
DRAWING_LABELS = ("Illustrative",)

PAGES = ("index.html", "landing.html", "whitepaper.html")


# ---------------------------------------------------------------- drawings

def system_drawing(n: int) -> str:
    """Four rack groups at the back, the 48-volt power bar along them, one network switch in front; the switch port where
    packets would wait is the focus. A rack test that has not been run stands beside the switch as a dashed gap."""
    S = Scene(15, gp=False)
    S.slab(0, 0, 28, 17, 0.6, grid=2)
    z = 0.6
    # four rack groups: each is one continuous block, so nothing can be counted
    S.sub("racks")
    for gx in (1.5, 8, 14.5, 21):
        S.shadow(gx, 1.5, 4.5, 3, 0.8, 0.8)
        S.box(gx, 1.5, z, 4.5, 3, 6.5)
        for k in range(1, 6):
            S.line((gx + 4.501, 1.8, z + k * 1.05), (gx + 4.501, 4.2, z + k * 1.05), "ln-fill", key=gx + 1.5 + 3 + z + 3.4)
    # the 48-volt power bar along the front of the racks
    S.sub("power bar")
    S.box(1.5, 5.2, z, 24, 0.6, 0.6)
    # the network switch, in front; one cable from each rack group comes down to it
    S.sub("switch")
    for gx in (1.5, 8, 14.5, 21):
        S.path([(gx + 2.25, 4.5, z + 5.5), (gx + 2.25, 8, z + 3.2), (13.5, 10, z + 2)], "ln", key=6)
    S.shadow(8, 10, 11, 3.5, 0.8, 0.8)
    S.box(8, 10, z, 11, 3.5, 2)
    for i in range(8):
        S.line((9 + i * 1.2, 13.501, z + 0.5), (9 + i * 1.2, 13.501, z + 1.4), "ln-fill", key=40)
    # the one port in focus: where packets meet
    S.sub("port")
    S.box(12.9, 13.5, z + 0.45, 1.6, 0.4, 1.0, cls="focus", key=41)
    S.halo((13.7, 13.7, z), 1.7, key=41.5)
    # a test on real racks that has not been run: drawn as a gap, never left out
    S.sub("rack test")
    S.ghost(21.5, 9.5, z, 4.5, 4, 4)
    S.callout((13.7, 13.9, z + 1), -60, 52, key="2", name="Switch port", value="send times never overlap", state="focus", side="below")
    S.callout((3.75, 1.5, z + 6.5), 0, -46, key="1", name="Rack groups", value="4, restart 20 µs apart", side="above")
    S.callout((2.5, 5.8, z + 0.6), -50, 20, key="3", name="48-volt power bar", value="feeds every rack", side="left")
    S.callout((23.75, 13.5, z), -30, 52, key="4", name="Test on real racks", value="Not run", state="notrun", side="below")
    return S.figure(
        "An isometric drawing: four rack groups send data through one network switch; the switch port where packets "
        "would wait is the one part in focus; a test on real racks is drawn dashed because it has not been run",
        "Illustrative", n=n, caption="Where the waiting happens: one switch port, four rack groups", labels_ok=DRAWING_LABELS)


RUNGS = (
    ("1", "Benchmark", "", "", "Benchmark reference", "Published 400G/800G cluster specs"),
    ("2", "Formula", "", "", "Worked out by formula", "Roofline and 48V busbar physics"),
    ("3", "Simulated", "here", "focus", "Simulated on a computer", "Discrete-event 64-GPU and PDN runs"),
    ("4", "Board", "Not run", "notrun", "Timed on a SmartNIC board", "FPGA/DPU hardware-in-loop capture"),
    ("5", "Physical rack", "Not run", "notrun", "Measured on a physical rack", "Requires 6-mark signed airlock receipt"),
)


def _rung_row(k: str, state: str, name: str, desc: str) -> str:
    open_ = state == "notrun"
    pill = '<span class="hk-pill hk-pill--notrun">Not run</span>' if open_ else ('<span class="hk-pill">Here</span>' if state == "focus" else "")
    return (f'<li{" data-state=" + chr(34) + "notrun" + chr(34) if open_ else ""}>'
            f'<span class="hk-disc{" hk-disc--open" if open_ else ""}" aria-hidden="true">{k}</span>'
            f'<div><b>{escape(name)}</b><span class="hk-mono">{escape(desc)}</span></div>{pill}</li>')


def ladder_drawing(n: int) -> str:
    """Five steps of evidence, rising; this work stands on step 3; steps 4 and 5 are dashed gaps. Short callouts on the
    drawing; each step's full words sit in a fold under it."""
    S = Scene(15, gp=False)
    S.slab(0, 0, 24, 9, 0.5, grid=2)
    z = 0.5
    for i, (key, short, value, state, _name, _desc) in enumerate(RUNGS):
        x, h = 1 + i * 4.4, 1.1 + i * 1.1
        S.sub(f"rung {key}")
        if state == "notrun":
            S.ghost(x, 2.5, z, 4, 4, h)
        else:
            S.shadow(x, 2.5, 4, 4, 0.6, 0.6)
            S.box(x, 2.5, z, 4, 4, h, cls="focus" if state == "focus" else "", key=10 + i)
        if key == "5":
            S.callout((x + 4, 4.5, z + h), 30, -10, key=key, name=short, value=value, state=state, side="right")
            continue
        above = i % 2 == 0
        at = (x + 2, 4.5, z + h) if above else (x + 2, 6.5, z)
        S.callout(at, -40 if i == 0 else 0, (-30 if i == 0 else -64) if above else 44, key=key, name=short, value=value, state=state,
                  side=("left" if i == 0 else "above") if above else "below")
    fig = S.figure(
        "An isometric drawing of five rising steps of evidence: benchmark, formula, computer simulation, a timed "
        "network-card board and a physical rack. Step 3, computer simulation, is in focus; steps 4 and 5 are dashed "
        "because they have not been run",
        "Illustrative", n=n, caption="How sure are these numbers? This work stands on step 3", labels_ok=DRAWING_LABELS)
    rows = "".join(_rung_row(k, st, name, desc) for k, _s, _v, st, name, desc in RUNGS)
    return (fig + '<details class="hk-fold cm-data"><summary><span>What each step means</span></summary>'
            f'<div class="hk-fold__body"><ol class="hk-rows" aria-label="Evidence steps">{rows}</ol></div></details>')


LAYERS = (
    ("5", "Web and agent API", "Web Interface, 10-Slide Deck, Technical Paper & Agent API", "comatrix_portal, comatrix_mcp", ""),
    ("4", "Card and chip files", "Network Card C Code, Chip Circuit Files, Hardware Collector & Data Room", "comatrix_silicon", ""),
    ("3", "Physics checks", "Electrical Circuit Checks, Fault Testing, Cost & Power Models", "comatrix_physics", ""),
    ("2", "Timetable planner", "Packet Timetable Planner & 64-to-10,240 Chip Simulator", "comatrix_engine", "focus"),
    ("1", "Audit and sign-off", "Tamper-Evident Audit Log, Emergency Stop & 4-Person Sign-Off", "comatrix_kernel", ""),
    ("0", "Shared formats", "Shared Data Formats & Evidence Labeling Rules", "comatrix_contracts, zero dependencies", ""),
)


def layers_drawing(n: int) -> str:
    """Six stacked plates, one per software layer; the timetable planner (layer 2) is the focus. Short callouts on the
    drawing, alternating sides; each layer's full words sit in a fold under it."""
    S = Scene(14, gp=False)
    S.slab(0, 0, 18, 12, 0.5, grid=2)
    z0 = 0.5
    for j, (key, short, _full, _pkg, state) in enumerate(reversed(LAYERS)):
        z = z0 + 0.4 + j * 2.6
        S.sub(f"layer {key}")
        S.box(2, 2, z, 14, 8, 0.7, cls="focus" if state == "focus" else "", key=10 + j)
        if j:
            for (px, py) in ((2.4, 9.6), (15.6, 9.6), (15.6, 2.4)):
                S.line((px, py, z - 1.9), (px, py, z), "ln", key=9.5 + j)
        left = j % 2 == 0
        at = (2, 10, z + 0.35) if left else (16, 2, z + 0.35)
        S.callout(at, -30 if left else 30, 0, key=key, name=f"Layer {key}", value=short, state=state,
                  side="left" if left else "right")
    fig = S.figure(
        "An isometric stack of six software layers, layer 0 at the bottom and layer 5 at the top. Higher layers may "
        "read from lower layers, never the reverse. Layer 2, the packet timetable planner, is in focus",
        "Illustrative", n=n, caption="Six layers; each may read only from the layers below it", labels_ok=DRAWING_LABELS)
    rows = "".join(f'<li><span class="hk-disc" aria-hidden="true">{k}</span><div><b>Layer {k}: {escape(full)}</b>'
                   f'<span class="hk-mono">{escape(pkg)}</span></div></li>' for k, _s, full, pkg, _st in LAYERS)
    return (fig + '<details class="hk-fold cm-data"><summary><span>What each layer holds</span></summary>'
            f'<div class="hk-fold__body"><ol class="hk-rows" aria-label="Software layers">{rows}</ol></div></details>')


# ---------------------------------------------------------------- charts (hand-drawn SVG in the kit's ink)

def _fmt(n: float) -> str:
    return f"{n:,.0f}"


def _chart_wait(w: int, h: int, pts: list[dict], narrow: bool) -> str:
    left, right, top, bottom = (54, 18, 26, 44) if narrow else (70, 150, 26, 46)
    pw, ph = w - left - right, h - top - bottom
    ymax = 1300.0
    xs = [p["num_gpus"] for p in pts]
    import math
    lo, hi = math.log10(xs[0]), math.log10(xs[-1])
    X = lambda n: left + (math.log10(n) - lo) / (hi - lo) * pw  # noqa: E731
    Y = lambda v: top + ph - v / ymax * ph  # noqa: E731
    out = [f'<svg class="cm-chart{" cm-chart--narrow" if narrow else " cm-chart--wide"}" viewBox="0 0 {w} {h}" '
           f'role="img" aria-label="Line chart: waiting time at each sync point, from {_fmt(xs[0])} to {_fmt(xs[-1])} chips. '
           f'Uncoordinated rises to {_fmt(pts[-1]["baseline_barrier_us"])} microseconds; scheduled stays near '
           f'{_fmt(pts[-1]["comatrix_barrier_us"])} microseconds.">']
    for v in (0, 400, 800, 1200):
        out.append(f'<line class="cm-grid" x1="{left}" x2="{left + pw}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                   f'<text class="cm-tick" x="{left - 8}" y="{Y(v) + 5:.1f}" text-anchor="end">{_fmt(v)}</text>')
    shown = xs if not narrow else [xs[0], xs[2], xs[-1]]
    for n in shown:
        anchor = "start" if n == xs[0] else ("end" if n == xs[-1] else "middle")
        out.append(f'<text class="cm-tick" x="{X(n):.1f}" y="{top + ph + 22}" text-anchor="{anchor}">{_fmt(n)}</text>')
    out.append(f'<text class="cm-axis" x="{left + pw / 2:.1f}" y="{h - 4}" text-anchor="middle">graphics chips (each step is 4 times more)</text>')
    out.append(f'<text class="cm-axis" x="{left - 8}" y="{top - 10}" text-anchor="end">µs</text>')
    for key, cls in (("baseline_barrier_us", "cm-line cm-line--base"), ("comatrix_barrier_us", "cm-line cm-line--sched")):
        d = "M" + "L".join(f"{X(p['num_gpus']):.1f} {Y(p[key]):.1f}" for p in pts)
        out.append(f'<path class="{cls}" d="{d}"/>')
        for p in pts:
            dot = "cm-dot cm-dot--open" if key.startswith("baseline") else "cm-dot"
            out.append(f'<circle class="{dot}" cx="{X(p["num_gpus"]):.1f}" cy="{Y(p[key]):.1f}" r="4"/>')
    last = pts[-1]
    if narrow:
        out.append(f'<text class="cm-note" x="{X(xs[-1]) - 8:.1f}" y="{Y(last["baseline_barrier_us"]) + 22:.1f}" text-anchor="end">Uncoordinated {_fmt(last["baseline_barrier_us"])}</text>')
        out.append(f'<text class="cm-note cm-note--strong" x="{X(xs[-1]) - 8:.1f}" y="{Y(last["comatrix_barrier_us"]) - 12:.1f}" text-anchor="end">Scheduled {_fmt(last["comatrix_barrier_us"])}</text>')
    else:
        out.append(f'<text class="cm-note" x="{X(xs[-1]) + 12:.1f}" y="{Y(last["baseline_barrier_us"]) + 5:.1f}">Uncoordinated</text>'
                   f'<text class="cm-note" x="{X(xs[-1]) + 12:.1f}" y="{Y(last["baseline_barrier_us"]) + 24:.1f}">{_fmt(last["baseline_barrier_us"])} µs</text>')
        out.append(f'<text class="cm-note cm-note--strong" x="{X(xs[-1]) + 12:.1f}" y="{Y(last["comatrix_barrier_us"]) - 14:.1f}">Scheduled</text>'
                   f'<text class="cm-note cm-note--strong" x="{X(xs[-1]) + 12:.1f}" y="{Y(last["comatrix_barrier_us"]) + 5:.1f}">{_fmt(last["comatrix_barrier_us"])} µs</text>')
    out.append("</svg>")
    return "".join(out)


def wait_chart(n: int) -> str:
    """Waiting time at each sync point as the cluster grows, from the hierarchical fat-tree sweep (the /api/scale-10k model)."""
    rep = run_hierarchical_10k_sweep(workload=WorkloadPattern.ALLREDUCE_RING_TREE)
    assert rep["evidence_label"] == "Simulated" and rep["eligible_for_measured"] is False
    pts = rep["points"]
    rows = "".join(f"<tr><td>{_fmt(p['num_gpus'])}</td><td>{_fmt(p['baseline_barrier_us'])} µs</td>"
                   f"<td>{_fmt(p['comatrix_barrier_us'])} µs</td></tr>" for p in pts)
    return ('<figure class="hk-figure cm-figure">'
            + _chart_wait(680, 300, pts, False) + _chart_wait(360, 300, pts, True)
            + '<details class="hk-fold cm-data"><summary><span>The numbers behind the chart</span></summary><div class="hk-fold__body">'
            '<table class="hk-table"><caption>Waiting time at each sync point, shared training, simulated</caption>'
            '<thead><tr><th scope="col">Chips</th><th scope="col">Uncoordinated</th><th scope="col">Scheduled</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div></details>'
            f'<figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. {n}</b>'
            '<span class="hk-figplate__t">Waiting time at each sync point as the cluster grows. Lower is better.</span>'
            '<span class="hk-pill hk-label" data-hk-label>Simulated</span></figcaption></figure>')


def _chart_rail(w: int, narrow: bool, naive: float, stag: float, floor: float, nominal: float) -> str:
    h = 172
    left, right = (16, 16) if narrow else (24, 24)
    lo, hi = 41.0, 48.5
    pw = w - left - right
    X = lambda v: left + (v - lo) / (hi - lo) * pw  # noqa: E731
    y_limit, y_naive, y_stag, y_dot, y_scale, y_tick = 20, 46, 82, 106, 124, 150
    out = [f'<svg class="cm-chart{" cm-chart--narrow" if narrow else " cm-chart--wide"}" viewBox="0 0 {w} {h}" role="img" '
           f'aria-label="Dot chart of the lowest rack voltage. All racks restarting together: {naive:.2f} volts, below the '
           f'{floor:.2f} volt safe limit. Four rack groups 20 microseconds apart: {stag:.2f} volts, above it.">']
    # the band below the safe limit is hatched; the scale is a ruled line
    out.append(f'<rect class="cm-zone" x="{X(lo):.1f}" y="{y_limit + 8}" width="{X(floor) - X(lo):.1f}" height="{y_scale - y_limit - 8}"/>')
    out.append(f'<line class="cm-scale" x1="{X(lo):.1f}" x2="{X(hi):.1f}" y1="{y_scale}" y2="{y_scale}"/>')
    for v in (42, 44, 46, 48):
        out.append(f'<line class="cm-grid" x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{y_scale}" y2="{y_scale + 6}"/>'
                   f'<text class="cm-tick" x="{X(v):.1f}" y="{y_tick}" text-anchor="middle">{v} V</text>')
    out.append(f'<line class="cm-limit" x1="{X(floor):.1f}" x2="{X(floor):.1f}" y1="{y_limit + 6}" y2="{y_scale}"/>'
               f'<text class="cm-note" x="{X(floor) + 6:.1f}" y="{y_limit}">safe limit {floor:.2f} V</text>')
    out.append(f'<line class="cm-grid" x1="{X(naive):.1f}" x2="{X(naive):.1f}" y1="{y_naive + 6}" y2="{y_dot - 8}"/>'
               f'<circle class="cm-dot cm-dot--open" cx="{X(naive):.1f}" cy="{y_dot}" r="7"/>'
               f'<text class="cm-note" x="{X(naive) - 6:.1f}" y="{y_naive}">{"Together" if narrow else "All racks restart together"} {naive:.2f} V</text>')
    out.append(f'<line class="cm-grid" x1="{X(stag):.1f}" x2="{X(stag):.1f}" y1="{y_stag + 6}" y2="{y_dot - 8}"/>'
               f'<circle class="cm-dot" cx="{X(stag):.1f}" cy="{y_dot}" r="7"/>'
               f'<text class="cm-note cm-note--strong" x="{X(stag) + 6:.1f}" y="{y_stag - 20}" text-anchor="end">'
               f'{"4 groups" if narrow else "4 groups, 20 µs apart"}</text>'
               f'<text class="cm-note cm-note--strong" x="{X(stag) + 6:.1f}" y="{y_stag}" text-anchor="end">{stag:.2f} V</text>')
    if not narrow:
        out.append(f'<text class="cm-axis" x="{X(hi):.1f}" y="{h - 2}" text-anchor="end">nominal rail {nominal:.0f} V</text>')
    out.append("</svg>")
    return "".join(out)


def rail_chart(n: int) -> str:
    """The lowest 48-volt rail voltage, all racks together against four staggered groups (the /api/spice-waveform model)."""
    from comatrix_portal.server import TwoRoomPortalApp  # noqa: E402  (the portal's own default genome)
    from comatrix_physics import simulate_pdn_transient_waveform  # noqa: E402
    app = TwoRoomPortalApp(env="development")
    try:
        wf = simulate_pdn_transient_waveform(app.default_genome())
    finally:
        app.close()
    assert wf["evidence_label"] == "Simulated" and wf["eligible_for_measured"] is False
    naive, stag, floor, nominal = wf["naive_min_v"], wf["staggered_min_v"], wf["safe_floor_v"], wf["nominal_bus_voltage_v"]
    return ('<figure class="hk-figure cm-figure">'
            + _chart_rail(680, False, naive, stag, floor, nominal) + _chart_rail(360, True, naive, stag, floor, nominal)
            + f'<figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. {n}</b>'
            f'<span class="hk-figplate__t">Lowest voltage on the {nominal:.0f}-volt rack power bar. The hatched band is below the safe limit.</span>'
            '<span class="hk-pill hk-label" data-hk-label>Simulated</span></figcaption></figure>')


def slots_figure(n: int) -> str:
    """Four chips sending to one receiver: all at once, or each in its own time slot. A teaching example, drawn in HTML
    so every word stays at reading size on a phone."""
    def lane(title: str, cols: list[int], note: str, cls: str) -> str:
        rows = "".join(f'<li><span>Chip {i + 1}</span><i class="cm-pkt" data-t="{c}"></i></li>' for i, c in enumerate(cols))
        return (f'<div class="cm-lane {cls}"><p class="cm-lane__k">{title}</p>'
                f'<ol class="cm-lane__rows" aria-label="{escape(title)}">{rows}</ol><p class="cm-lane__note">{note}</p></div>')
    return ('<figure class="hk-figure cm-figure cm-slots">'
            '<div class="cm-slots__pair">'
            + lane("Standard network · all 4 chips send at time 0", [1, 1, 1, 1],
                   "<b>Switch memory fills up.</b> 3 packets sit waiting in line. All chips pause for the last one.", "cm-lane--jam")
            + lane("CoMatrix · each chip gets its own microsecond", [1, 2, 3, 4],
                   "<b>No collision.</b> Each packet arrives right after the last.", "cm-lane--slots")
            + '</div><p class="cm-slots__axis" aria-hidden="true"><span>time 0</span><span>later</span></p>'
            f'<figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. {n}</b>'
            '<span class="hk-figplate__t">Four chips sending to one receiver: all at once, or one after another</span>'
            '<span class="hk-pill hk-label" data-hk-label>Illustrative</span></figcaption></figure>')


FIGURES = {
    "slots": slots_figure,
    "system": system_drawing,
    "ladder": ladder_drawing,
    "layers": layers_drawing,
    "wait": wait_chart,
    "rail": rail_chart,
}

MARK = re.compile(r"(<!--hk:(defs|fig (\w+) (\d+))-->)(.*?)(<!--/hk:(?:defs|fig)-->)", re.S)


def build(src: str) -> str:
    def sub(m: re.Match) -> str:
        body = defs() if m.group(2) == "defs" else FIGURES[m.group(3)](int(m.group(4)))
        return m.group(1) + body + m.group(6)
    return MARK.sub(sub, src)


def main(argv: list[str]) -> int:
    check = "--check" in argv
    stale = []
    for name in PAGES:
        path = STATIC / name
        src = path.read_text(encoding="utf-8")
        out = build(src)
        if out != src:
            stale.append(name)
            if not check:
                path.write_text(out, encoding="utf-8")
    if check:
        if stale:
            print("figures out of date: " + ", ".join(stale) + " (run python scripts/build_portal_figures.py)")
            return 1
        print(f"figures current in {len(PAGES)} pages")
        return 0
    print(f"wrote figures into {len(stale)} of {len(PAGES)} pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
