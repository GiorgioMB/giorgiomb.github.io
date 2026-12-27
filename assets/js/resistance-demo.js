// Interactive figures for /projects/overlap-resistance/: distributions on a line, the network of their overlaps, the
// draws needed to compare the two at the ends, and MBAR runs against the predicted error.
(function () {
  "use strict";
  const root = document.getElementById("overlap-resistance");
  if (!root) return;
  const NS = "http://www.w3.org/2000/svg";
  const TARGET = 0.1; // standard error on log(Z_blue / Z_red) for which the draws are counted
  const RUNS = 400;
  const MOST = 8; // distributions in between
  const $ = (s) => root.querySelector(s);
  const net = $(".rs-net"),
    cost = $(".rs-cost"),
    test = $(".rs-test"),
    readout = $(".rs-readout"),
    aside = $(".rs-aside"),
    verdict = $(".rs-verdict");

  const state = { distance: 8, mu: evenly(3, 8), n: 100, now: null, curve: [], errors: [], tried: 0, job: 0 };

  // ---- small helpers ----
  function el(name, attrs, text) {
    const node = document.createElementNS(NS, name);
    for (const k in attrs) node.setAttribute(k, attrs[k]);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function count(x) {
    const v = Number(x.toPrecision(3));
    if (v >= 1e9) return (v / 1e9).toLocaleString("en-US") + " billion";
    if (v >= 1e6) return (v / 1e6).toLocaleString("en-US") + " million";
    return Math.round(v).toLocaleString("en-US");
  }
  const small = (x) => (x >= 10 ? x.toFixed(0) : x >= 1 ? x.toFixed(1) : x.toFixed(2));
  const draws = (network) => network.variance / TARGET ** 2;
  const between = () => state.mu.length - 2;
  const isEven = () => evenly(between(), state.distance).every((m, i) => Math.abs(m - state.mu[i]) < 0.02);
  let spare = null;
  function normal() {
    if (spare !== null) {
      const s = spare;
      spare = null;
      return s;
    }
    let u, v, s;
    do {
      u = 2 * Math.random() - 1;
      v = 2 * Math.random() - 1;
      s = u * u + v * v;
    } while (s >= 1 || s === 0);
    const m = Math.sqrt((-2 * Math.log(s)) / s);
    spare = v * m;
    return u * m;
  }

  // ---- the distributions and their network ----
  const view = { W: 0, x: null };
  function drawNet() {
    const W = Math.max(300, Math.min(804, Math.round(net.clientWidth || 640)));
    const top = 14,
      bump = W < 520 ? 92 : 128,
      base = top + bump,
      depth = W < 520 ? 78 : 100,
      H = base + depth + 16;
    const lo = -2.7,
      hi = state.distance + 2.7;
    const x = (v) => ((v - lo) / (hi - lo)) * W;
    view.W = W;
    view.x = x;
    view.lo = lo;
    view.hi = hi;
    const K = state.mu.length,
      { H: h, loss } = state.now;
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "group", "aria-label": "Distributions on a line, with the network of their overlaps below" });

    // wires, the longest first, each as thick as its overlap; the one that loses most in yellow when it stands out
    const worst = loss.length === 1 || loss[0].share > 1.25 * loss[1].share ? loss[0] : null;
    const wires = [];
    for (let k = 0; k < K; k++) for (let l = k + 1; l < K; l++) wires.push({ k, l, w: 200 * h[k][l], span: Math.abs(x(state.mu[k]) - x(state.mu[l])) });
    wires.sort((a, b) => b.span - a.span);
    const longest = x(state.distance) - x(0);
    const wire = ({ k, l, w, span }, cls) => {
      const a = Math.min(x(state.mu[k]), x(state.mu[l])),
        b = Math.max(x(state.mu[k]), x(state.mu[l]));
      const ry = Math.max(4, depth * Math.min(1, span / longest) ** 0.8);
      const faint = w < 0.8;
      return el("path", { d: `M${a.toFixed(1)} ${base}A${(span / 2).toFixed(1)} ${ry.toFixed(1)} 0 0 0 ${b.toFixed(1)} ${base}`, class: cls + (faint ? " rs-faint" : ""), "stroke-width": Math.max(cls.includes("rs-worst") ? 2.8 : 1.1, w).toFixed(2) });
    };
    for (const q of wires) if (q.w > 0.02 || K === 2) if (!worst || q.k !== worst.k || q.l !== worst.l) svg.appendChild(wire(q, "rs-wire"));
    if (worst) svg.appendChild(wire(wires.find((q) => q.k === worst.k && q.l === worst.l), "rs-wire rs-worst"));

    // the distributions
    svg.appendChild(el("line", { x1: 0, x2: W, y1: base, y2: base, class: "rs-base" }));
    const kind = (k) => (k === 0 ? "rs-first" : k === K - 1 ? "rs-last" : "rs-mid");
    const order = [...Array(K).keys()].sort((a, b) => (kind(a) === "rs-mid" ? 0 : 1) - (kind(b) === "rs-mid" ? 0 : 1));
    for (const k of order) {
      let d = "";
      for (let i = 0; i <= 60; i++) {
        const v = -3.2 + (6.4 * i) / 60;
        d += (i ? "L" : "M") + x(state.mu[k] + v).toFixed(1) + " " + (base - bump * Math.exp(-0.5 * v * v)).toFixed(1);
      }
      svg.appendChild(el("path", { d, class: "rs-bump " + kind(k) }));
    }
    for (let k = 0; k < K; k++) {
      const cx = x(state.mu[k]);
      if (kind(k) !== "rs-mid") {
        svg.appendChild(el("circle", { cx, cy: base, r: 6.5, class: "rs-node " + kind(k) }));
        continue;
      }
      const g = el("g", {
        class: "rs-handle",
        tabindex: 0,
        role: "slider",
        "data-k": k,
        "aria-label": "Distribution " + k + " of " + between() + " in between",
        "aria-valuemin": -1.5,
        "aria-valuemax": state.distance + 1.5,
        "aria-valuenow": state.mu[k].toFixed(1),
      });
      const half = Math.max(12, Math.min(26, (x(1) - x(0)) * 0.7));
      g.append(el("rect", { x: cx - half, y: base - bump, width: 2 * half, height: bump + 16, class: "rs-grab" }), el("circle", { cx, cy: base, r: 6.5, class: "rs-node rs-mid" }));
      svg.appendChild(g);
    }
    net.replaceChildren(svg);
  }

  let held = null;
  const place = (k, v) => {
    state.mu[k] = Math.max(-1.5, Math.min(state.distance + 1.5, v));
    update();
  };
  net.addEventListener("pointerdown", (event) => {
    const handle = event.target.closest(".rs-handle");
    if (!handle) return;
    event.preventDefault();
    const k = Number(handle.dataset.k),
      box = net.firstChild.getBoundingClientRect();
    const at = (e) => view.lo + ((e.clientX - box.left) / box.width) * (view.hi - view.lo);
    held = { k, at, off: at(event) - state.mu[k] };
    net.setPointerCapture(event.pointerId);
    net.classList.add("rs-dragging");
  });
  net.addEventListener("pointermove", (event) => held && place(held.k, held.at(event) - held.off));
  const release = () => {
    held = null;
    net.classList.remove("rs-dragging");
  };
  net.addEventListener("pointerup", release);
  net.addEventListener("pointercancel", release);
  net.addEventListener("keydown", (event) => {
    const handle = event.target.closest(".rs-handle"),
      step = { ArrowLeft: -0.1, ArrowDown: -0.1, ArrowRight: 0.1, ArrowUp: 0.1 }[event.key];
    if (!handle || !step) return;
    event.preventDefault();
    const k = Number(handle.dataset.k);
    place(k, state.mu[k] + step);
    net.querySelector(`[data-k="${k}"]`).focus();
  });

  // ---- draws needed against the number in between ----
  function halfWidth(host) {
    return Math.max(280, Math.min(480, Math.round(host.clientWidth || 360)));
  }
  function drawCost() {
    const W = halfWidth(cost),
      H = 230,
      m = { l: 76, r: 14, t: 12, b: 42 };
    const mine = draws(state.now);
    const all = state.curve.concat(mine).map(Math.log10);
    const lo = Math.floor(Math.min(...all)),
      hi = Math.ceil(Math.max(...all));
    const x = (b) => m.l + 10 + (b / MOST) * (W - m.l - m.r - 20),
      y = (v) => m.t + ((hi - Math.log10(v)) / (hi - lo)) * (H - m.t - m.b);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `Draws needed: ${count(mine)} with ${between()} in between` });
    const every = hi - lo > 5 ? 2 : 1;
    for (let p = lo; p <= hi; p += every) {
      const yy = y(10 ** p);
      svg.append(el("line", { x1: m.l, x2: W - m.r, y1: yy, y2: yy, class: "bd-grid" }), el("text", { x: m.l - 8, y: yy + 4, class: "bd-tick", "text-anchor": "end" }, count(10 ** p)));
    }
    for (let b = 0; b <= MOST; b++) svg.appendChild(el("text", { x: x(b), y: H - m.b + 17, class: "bd-tick", "text-anchor": "middle" }, String(b)));
    svg.appendChild(el("text", { x: (m.l + W - m.r) / 2, y: H - 5, class: "bd-axis", "text-anchor": "middle" }, "Distributions in between"));
    svg.appendChild(el("polyline", { points: state.curve.map((v, b) => x(b).toFixed(1) + "," + y(v).toFixed(1)).join(" "), class: "rs-curve" }));
    state.curve.forEach((v, b) => svg.appendChild(el("circle", { cx: x(b), cy: y(v), r: 2.8, class: "rs-dot" })));
    const bx = x(between()),
      by = y(mine),
      right = between() < MOST - 2;
    svg.append(el("circle", { cx: bx, cy: by, r: 6, class: "rs-you" }), el("text", { x: bx + (right ? 11 : 0), y: by - (right ? 9 : 13), class: "rs-value", "text-anchor": right ? "start" : "middle" }, count(mine)));
    cost.replaceChildren(svg);
  }

  // ---- estimates against the prediction ----
  function drawTest() {
    const W = halfWidth(test),
      H = 230,
      m = { l: 12, r: 12, t: 12, b: 42 };
    const sd = Math.sqrt(state.now.variance / (state.n * state.mu.length)),
      L = 3.4 * sd,
      bins = 34;
    const x = (v) => m.l + ((v + L) / (2 * L)) * (W - m.l - m.r);
    const tally = new Float64Array(bins);
    for (const e of state.errors) {
      const b = Math.floor(((e + L) / (2 * L)) * bins);
      if (b >= 0 && b < bins) tally[b]++;
    }
    const width = (2 * L) / bins,
      share = (c) => c / Math.max(1, state.errors.length) / width;
    const peak = 1 / (sd * Math.sqrt(2 * Math.PI));
    const topv = Math.max(1.3 * peak, ...Array.from(tally, share)) * 1.04;
    const y = (v) => H - m.b - (v / topv) * (H - m.t - m.b);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Histogram of the errors of MBAR, in blue, with the predicted distribution, in red" });
    tally.forEach((c, b) => c && svg.appendChild(el("rect", { x: x(-L + b * width) + 0.5, y: y(share(c)), width: x(width) - x(0) - 1, height: H - m.b - y(share(c)), class: "rs-bar" })));
    let d = "";
    for (let i = 0; i <= 100; i++) {
      const v = -L + (2 * L * i) / 100;
      d += (i ? "L" : "M") + x(v).toFixed(1) + " " + y(peak * Math.exp(-0.5 * (v / sd) ** 2)).toFixed(1);
    }
    svg.append(el("path", { d, class: "rs-pred" }), el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, class: "rs-base" }));
    const raw = L / 2.2,
      unit = 10 ** Math.floor(Math.log10(raw)),
      step = [1, 2, 5, 10].map((q) => q * unit).filter((q) => q <= raw * 1.001).pop();
    for (let i = -4; i <= 4; i++) {
      const v = i * step;
      if (Math.abs(v) > L) continue;
      svg.append(el("line", { x1: x(v), x2: x(v), y1: H - m.b, y2: H - m.b + 4, class: "rs-base" }), el("text", { x: x(v), y: H - m.b + 17, class: "bd-tick", "text-anchor": "middle" }, String(Number(v.toPrecision(3))).replace("-", "−")));
    }
    svg.appendChild(el("text", { x: W / 2, y: H - 5, class: "bd-axis", "text-anchor": "middle" }, "Error in the log of the ratio"));
    test.replaceChildren(svg);

    const done = state.tried >= RUNS;
    if (!done) {
      verdict.textContent = "Running MBAR " + RUNS + " times…";
      return;
    }
    const rmse = Math.sqrt(state.errors.reduce((s, e) => s + e * e, 0) / state.errors.length);
    const lead = `Over ${RUNS} estimates from ${state.n} draws of each, the error was ${small(rmse)}, against ${small(sd)} predicted.`;
    // draws in effect in the overlap, N (R - 2K) / R^2: below about a third the large-sample formula has not set in
    const effective = (state.n * state.mu.length * state.now.variance) / state.now.R ** 2;
    verdict.textContent = lead + (effective < 0.3 && Math.abs(Math.log(rmse / sd)) > 0.2 ? " Too few draws fall where the distributions overlap for the prediction to hold." : "");
  }
  let wait = 0;
  function rerun(delay) {
    clearTimeout(wait);
    const job = ++state.job;
    state.errors = [];
    state.tried = 0;
    drawTest();
    wait = setTimeout(function chunk() {
      if (job !== state.job) return;
      const until = performance.now() + 24;
      while (state.tried < RUNS && performance.now() < until) {
        const e = mbarError(state.mu, state.n, normal);
        if (Number.isFinite(e)) state.errors.push(e);
        state.tried++;
      }
      drawTest();
      if (state.tried < RUNS) setTimeout(chunk, 16);
    }, delay);
  }

  // ---- words ----
  function write() {
    const mine = draws(state.now),
      K = state.mu.length,
      b = between();
    const even = state.curve[b],
      none = state.curve[0];
    let text = b === 0 ? "With nothing in between, " : `With ${b} in between, `;
    text += `comparing the red and the blue distribution to a standard error of ${TARGET} takes about ${count(mine)} draws, ${count(mine / K)} from each.`;
    if (b > 0) text += ` With none it would take ${count(none)}.`;
    if (b > 0 && mine > 1.03 * even) text += ` Evenly spaced, these would need ${count(even)}.`;
    readout.textContent = text;
    const [first, second] = state.now.loss;
    aside.textContent =
      `The resistance between red and blue is ${count(state.now.R)}. ` +
      (!second ? "All of it is in the one wire." : first.share > 1.25 * second.share ? `The yellow wire accounts for ${Math.round(100 * first.share)}% of it.` : "No single wire stands out.");
  }

  function update(delay = 250) {
    state.now = overlapNetwork(state.mu);
    drawNet();
    drawCost();
    write();
    rerun(delay);
  }
  function setDistance(d) {
    state.distance = d;
    state.curve = Array.from({ length: MOST + 1 }, (_, b) => draws(overlapNetwork(evenly(b, d))));
  }

  const syncCount = () => {
    const input = root.querySelector(`input[name="rs-count"][value="${between()}"]`);
    if (input) input.checked = true;
  };
  root.querySelectorAll('input[name="rs-distance"]').forEach((i) =>
    i.addEventListener("change", () => {
      setDistance(Number(i.value));
      state.mu = evenly(between(), state.distance);
      update(0);
    })
  );
  root.querySelectorAll('input[name="rs-count"]').forEach((i) =>
    i.addEventListener("change", () => {
      state.mu = evenly(Number(i.value), state.distance);
      update(0);
    })
  );
  root.querySelectorAll('input[name="rs-n"]').forEach((i) =>
    i.addEventListener("change", () => {
      state.n = Number(i.value);
      rerun(0);
    })
  );
  $(".rs-even").addEventListener("click", () => {
    if (isEven()) return;
    state.mu = evenly(between(), state.distance);
    update(0);
  });
  $(".rs-again").addEventListener("click", () => rerun(0));

  let frame = 0,
    seen = 0;
  if (typeof ResizeObserver !== "undefined")
    new ResizeObserver(() => {
      if (net.clientWidth === seen) return;
      seen = net.clientWidth;
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        drawNet();
        drawCost();
        drawTest();
      });
    }).observe(net);

  setDistance(8);
  syncCount();
  update(0);
})();
