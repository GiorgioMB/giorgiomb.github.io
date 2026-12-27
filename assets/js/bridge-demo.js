// Interactive figure for /projects/bridge-sampling/: reported MCSE vs actual error as dimension grows.
(function () {
  "use strict";
  const root = document.getElementById("bridge-demo");
  if (!root) return;

  // 100 runs per point, by _tools/data/bridge_data.js (see the page for the setup).
  const DEFAULTS = {
    // precomputed: start
    "sample-500": [
      { d: 5, rmse: 0.01397, mcse: 0.01254, fails: 0 },
      { d: 10, rmse: 0.02269, mcse: 0.02302, fails: 0 },
      { d: 25, rmse: 0.05533, mcse: 0.05561, fails: 0 },
      { d: 50, rmse: 0.1334, mcse: 0.1307, fails: 0 },
      { d: 75, rmse: 0.2803, mcse: 0.2873, fails: 0 },
      { d: 100, rmse: 0.7044, mcse: 0.6753, fails: 0 },
      { d: 125, rmse: 2.541, mcse: 0.8928, fails: 0 },
      { d: 150, rmse: 15.4, mcse: 0.93, fails: 0 },
      { d: 175, rmse: 49.42, mcse: 0.9569, fails: 0 },
      { d: 200, rmse: 129.1, mcse: 0.9733, fails: 0 },
      { d: 225, rmse: null, mcse: null, fails: 100 },
    ],
    "hybrid-500": [
      { d: 5, rmse: 0.005664, mcse: 0.005993, fails: 0 },
      { d: 10, rmse: 0.009908, mcse: 0.008923, fails: 0 },
      { d: 25, rmse: 0.01472, mcse: 0.01382, fails: 0 },
      { d: 50, rmse: 0.01875, mcse: 0.01969, fails: 0 },
      { d: 75, rmse: 0.02157, mcse: 0.02402, fails: 0 },
      { d: 100, rmse: 0.0275, mcse: 0.02843, fails: 0 },
      { d: 125, rmse: 0.03194, mcse: 0.03172, fails: 0 },
      { d: 150, rmse: 0.04001, mcse: 0.03456, fails: 0 },
      { d: 175, rmse: 0.03937, mcse: 0.037, fails: 0 },
      { d: 200, rmse: 0.04235, mcse: 0.03994, fails: 0 },
      { d: 225, rmse: 0.04112, mcse: 0.04293, fails: 0 },
    ],
    "sample-1000": [
      { d: 5, rmse: 0.005352, mcse: 0.006057, fails: 0 },
      { d: 10, rmse: 0.01169, mcse: 0.01128, fails: 0 },
      { d: 25, rmse: 0.02514, mcse: 0.02679, fails: 0 },
      { d: 50, rmse: 0.05902, mcse: 0.056, fails: 0 },
      { d: 75, rmse: 0.1009, mcse: 0.09758, fails: 0 },
      { d: 100, rmse: 0.1388, mcse: 0.1642, fails: 0 },
      { d: 125, rmse: 0.2741, mcse: 0.2923, fails: 0 },
      { d: 150, rmse: 0.5601, mcse: 0.5488, fails: 0 },
      { d: 175, rmse: 1.159, mcse: 0.7946, fails: 0 },
      { d: 200, rmse: 2.565, mcse: 0.8699, fails: 0 },
      { d: 225, rmse: 8.823, mcse: 0.8959, fails: 0 },
      { d: 250, rmse: 19.93, mcse: 0.9233, fails: 0 },
      { d: 300, rmse: 58.92, mcse: 0.9633, fails: 0 },
      { d: 350, rmse: 141.8, mcse: 0.9759, fails: 0 },
      { d: 400, rmse: null, mcse: null, fails: 100 },
    ],
    "hybrid-1000": [
      { d: 5, rmse: 0.003315, mcse: 0.002973, fails: 0 },
      { d: 10, rmse: 0.005045, mcse: 0.004438, fails: 0 },
      { d: 25, rmse: 0.00806, mcse: 0.006901, fails: 0 },
      { d: 50, rmse: 0.0105, mcse: 0.01001, fails: 0 },
      { d: 75, rmse: 0.0127, mcse: 0.01215, fails: 0 },
      { d: 100, rmse: 0.01531, mcse: 0.01419, fails: 0 },
      { d: 125, rmse: 0.01641, mcse: 0.01575, fails: 0 },
      { d: 150, rmse: 0.01681, mcse: 0.01722, fails: 0 },
      { d: 175, rmse: 0.0189, mcse: 0.01868, fails: 0 },
      { d: 200, rmse: 0.02059, mcse: 0.02, fails: 0 },
      { d: 225, rmse: 0.02012, mcse: 0.02114, fails: 0 },
      { d: 250, rmse: 0.02098, mcse: 0.02244, fails: 0 },
      { d: 300, rmse: 0.02055, mcse: 0.02453, fails: 0 },
      { d: 350, rmse: 0.02265, mcse: 0.02656, fails: 0 },
      { d: 400, rmse: 0.02343, mcse: 0.02843, fails: 0 },
    ],
    "sample-2000": [
      { d: 5, rmse: 0.00333, mcse: 0.003079, fails: 0 },
      { d: 10, rmse: 0.005967, mcse: 0.005695, fails: 0 },
      { d: 25, rmse: 0.01201, mcse: 0.0133, fails: 0 },
      { d: 50, rmse: 0.02836, mcse: 0.02653, fails: 0 },
      { d: 75, rmse: 0.04982, mcse: 0.04177, fails: 0 },
      { d: 100, rmse: 0.06083, mcse: 0.06088, fails: 0 },
      { d: 125, rmse: 0.0887, mcse: 0.08726, fails: 0 },
      { d: 150, rmse: 0.1352, mcse: 0.1257, fails: 0 },
      { d: 175, rmse: 0.199, mcse: 0.1859, fails: 0 },
      { d: 200, rmse: 0.298, mcse: 0.2813, fails: 0 },
      { d: 225, rmse: 0.4344, mcse: 0.4365, fails: 0 },
      { d: 250, rmse: 0.817, mcse: 0.6514, fails: 0 },
      { d: 300, rmse: 1.749, mcse: 0.8824, fails: 0 },
      { d: 350, rmse: 7.956, mcse: 0.8902, fails: 0 },
      { d: 400, rmse: 21.63, mcse: 0.9277, fails: 0 },
    ],
    "hybrid-2000": [
      { d: 5, rmse: 0.001884, mcse: 0.001493, fails: 0 },
      { d: 10, rmse: 0.002079, mcse: 0.002153, fails: 0 },
      { d: 25, rmse: 0.002882, mcse: 0.003435, fails: 0 },
      { d: 50, rmse: 0.005122, mcse: 0.004986, fails: 0 },
      { d: 75, rmse: 0.00655, mcse: 0.006059, fails: 0 },
      { d: 100, rmse: 0.006593, mcse: 0.006999, fails: 0 },
      { d: 125, rmse: 0.008006, mcse: 0.0079, fails: 0 },
      { d: 150, rmse: 0.008155, mcse: 0.008611, fails: 0 },
      { d: 175, rmse: 0.008464, mcse: 0.009329, fails: 0 },
      { d: 200, rmse: 0.009211, mcse: 0.009948, fails: 0 },
      { d: 225, rmse: 0.009721, mcse: 0.01058, fails: 0 },
      { d: 250, rmse: 0.01236, mcse: 0.01117, fails: 0 },
      { d: 300, rmse: 0.01429, mcse: 0.01221, fails: 0 },
      { d: 350, rmse: 0.01372, mcse: 0.01307, fails: 0 },
      { d: 400, rmse: 0.01343, mcse: 0.01422, fails: 0 },
    ],
    // precomputed: end
  };
  const CAP = Math.sqrt(Math.log(3)); // the MCSE can never exceed this
  const TRUST = 0.3; // trust threshold from Bridge Sampling Diagnostics
  const GRID = [5, 10, 25, 50, 75, 100, 125, 150, 175, 200, 225, 250, 300, 350, 400];
  const DMAX = GRID[GRID.length - 1];
  const LIVE_REPS = 10;
  const NS = "http://www.w3.org/2000/svg";

  const state = { S: 500, proposal: "sample", rows: DEFAULTS["sample-500"], live: false, worker: null, picked: null };
  const chart = root.querySelector(".bd-chart");
  const readout = root.querySelector(".bd-readout");
  const status = root.querySelector(".bd-status");
  const runButton = root.querySelector(".bd-run");

  const fmt = (x) => (x >= 10 ? x.toFixed(0) : x >= 1 ? x.toFixed(1) : x >= 0.1 ? x.toFixed(2) : x.toPrecision(2));
  const proposalName = () => (state.proposal === "sample" ? "standard proposal" : "hybrid proposal");
  const usable = (r) => Number.isFinite(r.mcse) && Number.isFinite(r.rmse) && r.mcse !== null && r.rmse !== null;
  const gridFor = (S) => GRID.filter((d) => d < S / 2); // the proposal is fitted on half the draws, which must outnumber the dimensions
  const drawsName = () => state.S.toLocaleString("en-US");

  function showDefaults() {
    stopWorker();
    state.rows = DEFAULTS[state.proposal + "-" + state.S];
    state.live = false;
    status.textContent = "Showing precomputed results: 100 runs at each dimension.";
    render();
  }

  root.querySelectorAll('input[name="bd-draws"]').forEach((input) =>
    input.addEventListener("change", () => {
      state.S = Number(input.value);
      showDefaults();
    })
  );
  root.querySelectorAll('input[name="bd-proposal"]').forEach((input) =>
    input.addEventListener("change", () => {
      state.proposal = input.value;
      showDefaults();
    })
  );
  runButton.addEventListener("click", runLive);

  function stopWorker() {
    if (state.worker) {
      state.worker.terminate();
      state.worker = null;
    }
    runButton.disabled = false;
  }

  function runLive() {
    if (typeof Worker === "undefined") {
      status.textContent = "This browser can't run the simulation, so the precomputed results are shown.";
      return;
    }
    stopWorker();
    const dims = gridFor(state.S);
    const worker = new Worker(root.dataset.worker);
    state.worker = worker;
    state.rows = [];
    state.live = true;
    runButton.disabled = true;
    status.textContent = "Running " + LIVE_REPS + " repetitions at each dimension…";
    render();
    worker.onmessage = (event) => {
      state.rows = event.data.rows;
      if (event.data.type === "progress") {
        const done = state.rows[state.rows.length - 1].d;
        status.textContent = "Running " + LIVE_REPS + " repetitions at each dimension: up to " + done + " of " + dims[dims.length - 1] + " done.";
      } else {
        status.textContent = "Showing your run: " + LIVE_REPS + " fresh repetitions at each dimension.";
        stopWorker();
      }
      render();
    };
    worker.onerror = () => {
      status.textContent = "The simulation stopped unexpectedly, so the precomputed results are shown.";
      showDefaults();
    };
    worker.postMessage({ S: state.S, proposal: state.proposal, grid: dims, reps: LIVE_REPS, seed: Math.floor(Math.random() * 1e9) });
  }

  function el(name, attrs, text) {
    const node = document.createElementNS(NS, name);
    for (const k in attrs) node.setAttribute(k, attrs[k]);
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function render() {
    drawChart();
    writeReadout();
  }

  function drawChart() {
    const W = Math.max(300, Math.min(760, Math.round(chart.clientWidth || 640)));
    const H = Math.round(W * (W < 520 ? 0.82 : 0.56));
    const m = { l: W < 520 ? 46 : 58, r: W < 520 ? 12 : 112, t: 14, b: 44 };
    const yMin = -3,
      yMax = Math.log10(300);
    const x = (d) => m.l + (d / DMAX) * (W - m.l - m.r);
    const y = (v) => m.t + ((yMax - Math.log10(Math.max(v, 1e-3))) / (yMax - yMin)) * (H - m.t - m.b);
    const svg = el("svg", { viewBox: "0 0 " + W + " " + H, width: W, height: H, role: "img", class: "bd-svg" });
    const title = el("title", {}, "Reported MCSE and actual error against posterior dimension");
    svg.appendChild(title);

    // region the MCSE can never reach
    svg.appendChild(el("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: y(CAP) - m.t, class: "bd-unreachable" }));
    svg.appendChild(el("text", { x: m.l + 8, y: m.t + 16, class: "bd-note" }, W < 520 ? "No MCSE reaches this" : "No MCSE can report an error this large"));

    // gridlines and y labels (decades)
    for (let p = -3; p <= 2; p++) {
      const v = Math.pow(10, p),
        yy = y(v);
      svg.appendChild(el("line", { x1: m.l, x2: W - m.r, y1: yy, y2: yy, class: "bd-grid" }));
      svg.appendChild(el("text", { x: m.l - 6, y: yy + 4, class: "bd-tick", "text-anchor": "end" }, v >= 1 ? String(v) : v.toString()));
    }
    // x ticks
    for (const d of [0, 100, 200, 300, 400]) {
      svg.appendChild(el("text", { x: x(d), y: H - m.b + 16, class: "bd-tick", "text-anchor": "middle" }, String(d)));
    }
    svg.appendChild(el("text", { x: (m.l + W - m.r) / 2, y: H - 6, class: "bd-axis", "text-anchor": "middle" }, "Dimension of the posterior"));
    const yl = el(
      "text",
      { x: 0, y: 0, class: "bd-axis", "text-anchor": "middle", transform: "translate(12," + (m.t + (H - m.t - m.b) / 2) + ") rotate(-90)" },
      "Error in log marginal likelihood"
    );
    svg.appendChild(yl);

    // reference lines
    svg.appendChild(el("line", { x1: m.l, x2: W - m.r, y1: y(CAP), y2: y(CAP), class: "bd-cap" }));
    svg.appendChild(el("text", { x: m.l + 8, y: y(CAP) - 6, class: "bd-cap-label", "text-anchor": "start" }, "MCSE ceiling ≈ 1.05"));
    svg.appendChild(el("line", { x1: m.l, x2: W - m.r, y1: y(TRUST), y2: y(TRUST), class: "bd-trust" }));
    svg.appendChild(el("text", { x: W - m.r - 4, y: y(TRUST) + 14, class: "bd-trust-label", "text-anchor": "end" }, "trust threshold 0.3"));

    // series
    const rows = state.rows.filter(usable);
    const series = [
      { key: "rmse", cls: "bd-actual", label: "actual error" },
      { key: "mcse", cls: "bd-reported", label: "reported MCSE" },
    ];
    const ends = [];
    for (const s of series) {
      if (!rows.length) continue;
      const pts = rows.map((r) => x(r.d).toFixed(1) + "," + y(r[s.key]).toFixed(1)).join(" ");
      svg.appendChild(el("polyline", { points: pts, class: "bd-line " + s.cls }));
      for (const r of rows) svg.appendChild(el("circle", { cx: x(r.d), cy: y(r[s.key]), r: 3.2, class: "bd-dot " + s.cls }));
      const last = rows[rows.length - 1];
      ends.push({ s, x: x(last.d), y: y(last[s.key]) });
    }
    // direct labels at the line ends, nudged apart if they collide, and kept off the ceiling when they sit inside the chart
    const inside = ends.length === 2 && ends[0].x < W - m.r - 1;
    const under = ends.length === 2 && (inside || W < 520) && Math.abs(ends[1].y - y(CAP)) < 12;
    if (under) ends[1].y = y(CAP) + 14;
    if (ends.length === 2 && Math.abs(ends[0].y - ends[1].y) < 16) {
      const mid = (ends[0].y + ends[1].y) / 2,
        up = ends[0].y <= ends[1].y ? 0 : 1;
      ends[up].y = mid - 9;
      ends[1 - up].y = mid + 9;
      ends[1 - up].lower = true;
    }
    for (const e of ends) {
      const attrs =
        W >= 520 || W - e.x > 110
          ? { x: e.x + 8, y: e.y + 4, class: "bd-series-label " + e.s.cls, "text-anchor": "start" }
          : { x: e.x - 8, y: Math.max(12, e.y + (under && e.s.key === "mcse" ? 4 : e.lower ? 12 : -8)), class: "bd-series-label " + e.s.cls, "text-anchor": "end" };
      svg.appendChild(el("text", attrs, e.s.label));
    }

    // where the lines stop short of the axis: the first dimension at which every run failed, or the size of the fitting half
    const failed = state.rows.find((r) => r.fails > 0 && !usable(r));
    const stop = failed ? { d: failed.d, text: ["every run fails"] } : state.S / 2 < DMAX ? { d: state.S / 2, text: ["fewer draws to fit", "than dimensions"] } : null;
    if (stop) {
      const xs = x(stop.d),
        flip = W - xs < 118;
      const from = Math.max(y(TRUST), ...ends.map((e) => e.y + 12)); // below the labels at the line ends
      svg.appendChild(el("line", { x1: xs, x2: xs, y1: from, y2: H - m.b, class: "bd-trust" }));
      const note = el("text", { class: "bd-note", "text-anchor": flip ? "end" : "start" });
      stop.text.forEach((t, i) => note.appendChild(el("tspan", { x: xs + (flip ? -7 : 7), y: H - m.b - 10 - 15 * (stop.text.length - 1 - i) }, t)));
      svg.appendChild(note);
    }

    chart.replaceChildren(svg);
    if (rows.length) addHover(svg, rows, { W, H, m, x, y });
    const last = rows[rows.length - 1];
    svg.setAttribute(
      "aria-label",
      last
        ? "At " + last.d + " dimensions the reported MCSE is " + fmt(last.mcse) + " and the actual error is " + fmt(last.rmse) + "."
        : "No results yet."
    );
  }

  // Both values at the dimension nearest the pointer, or the last one tapped; arrow keys move along the points.
  function addHover(svg, rows, { W, H, m, x, y }) {
    const layer = el("g", { class: "bd-hover", "pointer-events": "none" });
    const bw = 168,
      bh = 62;
    const labels = [...svg.querySelectorAll(".bd-note, .bd-trust-label, .bd-series-label")];
    const show = (r) => {
      state.picked = r ? r.d : null;
      layer.replaceChildren();
      for (const t of labels) t.removeAttribute("visibility");
      if (!r) return;
      const xs = x(r.d),
        ya = y(r.rmse),
        yr = y(r.mcse);
      const left = Math.min(xs + 12, W - bw - 1);
      // below both points where there is room, since the lines only climb; otherwise above every point the box would cover
      let top = Math.max(ya, yr) + 12;
      if (top + bh > H - m.b) {
        const over = rows.filter((q) => x(q.d) >= xs && x(q.d) <= left + bw + 24);
        top = Math.max(m.t, Math.min(...over.map((q) => Math.min(y(q.rmse), y(q.mcse)))) - bh - 12);
      }
      // a label the box would cut into is left out while the box is up
      for (const t of labels) {
        const b = t.getBBox();
        if (b.x < left + bw && b.x + b.width > left && b.y < top + bh && b.y + b.height > top) t.setAttribute("visibility", "hidden");
      }
      layer.append(
        el("line", { x1: xs, x2: xs, y1: m.t, y2: H - m.b, class: "bd-guide" }),
        el("circle", { cx: xs, cy: ya, r: 5.5, class: "bd-dot bd-actual" }),
        el("circle", { cx: xs, cy: yr, r: 5.5, class: "bd-dot bd-reported" }),
        el("rect", { x: left, y: top, width: bw, height: bh, class: "bd-box" }),
        el("text", { x: left + 10, y: top + 18, class: "bd-axis" }, r.d + " dimensions")
      );
      [
        ["actual error", r.rmse, "bd-actual"],
        ["reported MCSE", r.mcse, "bd-reported"],
      ].forEach(([name, v, cls], i) =>
        layer.append(
          el("text", { x: left + 10, y: top + 36 + 17 * i, class: "bd-series-label " + cls }, name),
          el("text", { x: left + bw - 10, y: top + 36 + 17 * i, class: "bd-value " + cls, "text-anchor": "end" }, fmt(v))
        )
      );
    };
    const nearest = (event) => {
      const px = ((event.clientX - svg.getBoundingClientRect().left) / svg.getBoundingClientRect().width) * W;
      return rows.reduce((best, r) => (Math.abs(x(r.d) - px) < Math.abs(x(best.d) - px) ? r : best));
    };
    const area = el("rect", { x: m.l - 8, y: m.t, width: W - m.l - m.r + 16, height: H - m.t - m.b, class: "bd-hit" });
    area.addEventListener("pointermove", (event) => show(nearest(event)));
    area.addEventListener("pointerdown", (event) => show(nearest(event)));
    area.addEventListener("pointerleave", (event) => event.pointerType === "mouse" && show(null));
    svg.append(layer, area);
    const kept = rows.find((r) => r.d === state.picked);
    if (kept) show(kept);
    chart.onkeydown = (event) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      if (event.key === "Escape") show(null);
      if (!step) return;
      event.preventDefault();
      const i = rows.findIndex((r) => r.d === state.picked);
      const r = rows[i < 0 ? (step > 0 ? 0 : rows.length - 1) : Math.max(0, Math.min(rows.length - 1, i + step))];
      show(r);
      chart.setAttribute("aria-label", r.d + " dimensions: actual error " + fmt(r.rmse) + ", reported MCSE " + fmt(r.mcse));
    };
    chart.onblur = () => show(null);
  }

  function writeReadout() {
    const rows = state.rows.filter(usable);
    if (!rows.length) {
      readout.textContent = "";
      return;
    }
    const last = rows[rows.length - 1];
    const lead = "With the " + proposalName() + " and " + drawsName() + " draws";
    const broken = rows.find((r) => r.rmse > 2 * r.mcse && r.rmse > 0.1);
    const warned = rows.find((r) => r.mcse >= TRUST);
    if (broken) {
      let text =
        lead +
        ", at " +
        last.d +
        " dimensions the MCSE reports " +
        fmt(last.mcse) +
        ", but the estimates are off by " +
        fmt(last.rmse) +
        " on average. The error bar is close to its ceiling, so it can't tell you how wrong it is.";
      if (warned && warned.d <= broken.d) text += " It did cross the 0.3 threshold at " + warned.d + " dimensions: that was the warning to act on.";
      const failed = state.rows.find((r) => r.fails > 0 && !usable(r));
      if (failed) text += " At " + failed.d + " dimensions no run returns an estimate at all.";
      readout.textContent = text;
    } else {
      const worst = Math.max(...rows.map((r) => Math.max(r.rmse / r.mcse, r.mcse / r.rmse)));
      readout.textContent =
        lead +
        ", the reported error stays within a factor of " +
        worst.toFixed(1) +
        " of the actual error up to " +
        last.d +
        " dimensions" +
        (warned ? ", though it passes the 0.3 threshold at " + warned.d + "." : ", and below the 0.3 trust threshold.");
    }
  }

  let resizeFrame = 0;
  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(() => {
      cancelAnimationFrame(resizeFrame);
      resizeFrame = requestAnimationFrame(drawChart);
    }).observe(chart);
  }
  showDefaults();
})();
