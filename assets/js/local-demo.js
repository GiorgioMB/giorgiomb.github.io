// Interactive figure for /projects/local-data/: what the local data of an edge says about its curvature.
(function () {
  "use strict";
  const root = document.getElementById("local-data");
  if (!root || typeof LocalCore === "undefined") return;
  const LC = LocalCore;
  const NS = "http://www.w3.org/2000/svg";
  // default edges (0-based endpoints): the karate club's 2-3, whose sign the local data cannot settle
  const DEFAULT = { karate: [1, 2], "rgg-d8-s0": [11, 781] };
  const NAMES = { karate: "the karate club", "rgg-d8-s0": "the random geometric graph" };

  const q = (s) => root.querySelector(s);
  const graphBox = q(".ld-graph"),
    lineBox = q(".ld-line"),
    readout = q(".ld-readout"),
    stats = q(".ld-stats"),
    status = q(".ld-status"),
    live = q(".ld-live");
  const state = { graph: "karate", G: null, e: -1, L: null, F: new Set(), mode: "none", frame: null, whole: null, ways: null, view: "local" };
  const cache = new Map();
  let token = 0,
    pointerType = "mouse";

  const minus = (s) => String(s).replace(/-/g, "−");
  const dec = (x) => (Math.abs(x) < 1e-12 ? "0" : minus(x.toFixed(3).replace(/\.?0+$/, "")));
  const label = (z) => String(z + 1);
  function el(name, attrs, parent, text) {
    const node = document.createElementNS(NS, name);
    for (const k in attrs) node.setAttribute(k, attrs[k]);
    if (text !== undefined) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  }
  function html(tag, parent, text, cls) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    if (parent) parent.appendChild(node);
    return node;
  }

  // ---- data ----
  function load(key) {
    if (!cache.has(key))
      cache.set(
        key,
        fetch(root.dataset.src + key + ".json")
          .then((r) => {
            if (!r.ok) throw new Error("HTTP " + r.status);
            return r.json();
          })
          .then(LC.decode)
          .catch((err) => {
            cache.delete(key);
            throw err;
          })
      );
    return cache.get(key);
  }

  function choose(key) {
    const mine = ++token;
    status.textContent = "Loading the graph…";
    load(key).then(
      (G) => {
        if (mine !== token) return;
        Object.assign(state, { graph: key, G, frame: null, whole: null });
        const d = DEFAULT[key],
          e = d ? G.edgeIndex.get(Math.min(...d) * G.n + Math.max(...d)) : 0;
        writeStats();
        select(e === undefined ? 0 : e, "none");
      },
      () => {
        if (mine === token) status.textContent = "This graph couldn’t be loaded. Check your connection and choose it again.";
      }
    );
  }

  function select(e, mode) {
    state.view = "local";
    state.e = e;
    state.L = LC.local(state.G, e);
    state.ways = LC.completions(state.G, state.L);
    setMode(mode || "none");
  }

  function setMode(mode) {
    state.mode = mode;
    if (mode !== "custom") state.F = new Set(state.ways[mode]);
    root.querySelectorAll(".ld-ways button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.way === mode)));
    draw();
  }

  function showWhole() {
    state.view = "whole";
    draw();
  }

  function draw() {
    const whole = state.view === "whole";
    // what belongs to one view only
    root.querySelectorAll("[data-view]").forEach((n) => (n.hidden = n.dataset.view !== state.view));
    if (whole) {
      drawWhole();
      readout.textContent = "";
      html("p", readout, `Each edge is coloured by what its local data says about the sign of its curvature. Click one to see that data.`);
      status.textContent = "";
      live.textContent = "The whole graph";
      return;
    }
    drawGraph();
    drawLine();
    writeReadout();
    status.textContent = state.L.cand.size ? "Click a dashed line to add that edge, or choose what to do with every unknown edge at once." : "";
  }

  // ---- the whole graph: every edge, coloured by what its local data settles ----
  function wholeFrame(G) {
    if (state.graph === "karate") return frame(G, []);
    if (!state.whole) {
      let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
      for (let z = 0; z < G.n; z++) {
        x0 = Math.min(x0, G.x[z]); x1 = Math.max(x1, G.x[z]);
        y0 = Math.min(y0, G.y[z]); y1 = Math.max(y1, G.y[z]);
      }
      const k = Math.min((GW - 2 * GPAD) / (x1 - x0), (GH - 2 * GPAD) / (y1 - y0));
      const ox = (GW - k * (x1 - x0)) / 2, oy = (GH - k * (y1 - y0)) / 2;
      state.whole = { X: (z) => ox + k * (G.x[z] - x0), Y: (z) => GH - (oy + k * (G.y[z] - y0)) };
    }
    return state.whole;
  }

  function drawWhole() {
    const G = state.G;
    const { X, Y } = wholeFrame(G);
    graphBox.textContent = "";
    const svg = el("svg", { viewBox: `0 0 ${GW} ${GH}`, class: "ld-svg ld-whole", role: "img" }, graphBox);
    el("title", {}, svg, `${NAMES[state.graph]}, every edge coloured by what its local data says about its sign`);
    const paths = { neg: "", pos: "", open: "" };
    for (let e = 0; e < G.m; e++) {
      const [rl, ru] = G.range[e];
      const c = ru < 0 ? "neg" : rl >= 0 ? "pos" : "open";
      paths[c] += `M${X(G.u[e]).toFixed(1)} ${Y(G.u[e]).toFixed(1)}L${X(G.v[e]).toFixed(1)} ${Y(G.v[e]).toFixed(1)}`;
    }
    if (state.e >= 0) el("line", { x1: X(G.u[state.e]), y1: Y(G.u[state.e]), x2: X(G.v[state.e]), y2: Y(G.v[state.e]), class: "ld-w-last" }, svg);
    el("path", { d: paths.pos, class: "ld-w-pos" }, svg);
    el("path", { d: paths.neg, class: "ld-w-neg" }, svg);
    el("path", { d: paths.open, class: "ld-w-open" }, svg);
    const hover = el("line", { class: "ld-w-hover", x1: 0, y1: 0, x2: 0, y2: 0, visibility: "hidden" }, svg);
    const nearest = (cx, cy, tol) => {
      const rect = svg.getBoundingClientRect(), k = GW / rect.width;
      const px = (cx - rect.left) * k, py = (cy - rect.top) * k;
      let best = -1, bd = (tol * k) ** 2;
      for (let e = 0; e < G.m; e++) {
        const ax = X(G.u[e]), ay = Y(G.u[e]), dx = X(G.v[e]) - ax, dy = Y(G.v[e]) - ay, l2 = dx * dx + dy * dy;
        const t = l2 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2)) : 0;
        const ex = ax + t * dx - px, ey = ay + t * dy - py, dd = ex * ex + ey * ey;
        if (dd < bd) { bd = dd; best = e; }
      }
      return best;
    };
    svg.addEventListener("pointerdown", (ev) => (pointerType = ev.pointerType || "mouse"));
    svg.addEventListener("pointermove", (ev) => {
      if (ev.pointerType && ev.pointerType !== "mouse") return;
      const e = nearest(ev.clientX, ev.clientY, 8);
      if (e < 0) return hover.setAttribute("visibility", "hidden");
      hover.setAttribute("x1", X(G.u[e])); hover.setAttribute("y1", Y(G.u[e]));
      hover.setAttribute("x2", X(G.v[e])); hover.setAttribute("y2", Y(G.v[e]));
      hover.setAttribute("visibility", "visible");
    });
    svg.addEventListener("pointerleave", () => hover.setAttribute("visibility", "hidden"));
    svg.addEventListener("click", (ev) => {
      const e = nearest(ev.clientX, ev.clientY, pointerType === "mouse" ? 8 : 18);
      if (e >= 0) select(e, "none");
    });
  }

  // ---- the local data ----
  const GW = 800,
    GH = 470,
    GPAD = 30,
    WIN_H = 0.26,
    WIN_W = (WIN_H * GW) / GH;
  function frame(G, verts) {
    if (state.graph === "karate") {
      if (!state.frame) {
        let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
        for (let z = 0; z < G.n; z++) {
          x0 = Math.min(x0, G.x[z]); x1 = Math.max(x1, G.x[z]);
          y0 = Math.min(y0, G.y[z]); y1 = Math.max(y1, G.y[z]);
        }
        const turn = y1 - y0 > 1.2 * (x1 - x0);
        const bw = turn ? y1 - y0 : x1 - x0,
          bh = turn ? x1 - x0 : y1 - y0;
        const k = Math.min((GW - 2 * GPAD) / bw, (GH - 2 * GPAD) / bh);
        const ox = (GW - k * bw) / 2,
          oy = (GH - k * bh) / 2;
        state.frame = {
          X: (z) => ox + k * (turn ? G.y[z] - y0 : G.x[z] - x0),
          Y: (z) => GH - (oy + k * (turn ? x1 - G.x[z] : G.y[z] - y0)),
        };
      }
      return state.frame;
    }
    // the random geometric graph keeps one scale and only moves when the neighbourhood would leave the view
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const z of verts) {
      x0 = Math.min(x0, G.x[z]); x1 = Math.max(x1, G.x[z]);
      y0 = Math.min(y0, G.y[z]); y1 = Math.max(y1, G.y[z]);
    }
    const f = state.frame, m = 0.012;
    const fits = f && x0 - m >= f.cx - WIN_W / 2 && x1 + m <= f.cx + WIN_W / 2 && y0 - m >= f.cy - WIN_H / 2 && y1 + m <= f.cy + WIN_H / 2;
    if (!fits) {
      const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, k = GH / WIN_H;
      state.frame = { cx, cy, X: (z) => GW / 2 + k * (G.x[z] - cx), Y: (z) => GH / 2 - k * (G.y[z] - cy) };
    }
    return state.frame;
  }

  function drawGraph() {
    const G = state.G, L = state.L, F = state.F;
    const Zs = new Set();
    for (const x of L.Ui) for (const z of L.Z.get(x)) Zs.add(z);
    const verts = [L.i, L.j, ...L.C, ...L.Ui, ...L.Uj, ...Zs];
    const { X, Y } = frame(G, verts);
    graphBox.textContent = "";
    const svg = el("svg", { viewBox: `0 0 ${GW} ${GH}`, class: "ld-svg", role: "img" }, graphBox);
    el("title", {}, svg, `The local data of edge ${label(L.i)}–${label(L.j)} of ${NAMES[state.graph]}, and the edges it allows`);
    // every other vertex, as a point only: its edges are not part of this edge's data
    const shown = new Set(verts);
    for (let z = 0; z < G.n; z++) {
      const x = X(z), y = Y(z);
      if (!shown.has(z) && x > -20 && x < GW + 20 && y > -20 && y < GH + 20) el("circle", { cx: x.toFixed(1), cy: y.toFixed(1), r: 2.2, class: "ld-far" }, svg);
    }
    // the edges the data contains: those in the lists of i, j, U_i and C
    let d = "";
    const seen = new Set();
    for (const w of [L.i, L.j, ...L.Ui, ...L.C])
      for (const x of G.adj[w]) {
        if (!shown.has(x)) continue;
        const k = LC.key(w, x);
        if (seen.has(k)) continue;
        seen.add(k);
        d += `M${X(w).toFixed(1)} ${Y(w).toFixed(1)}L${X(x).toFixed(1)} ${Y(x).toFixed(1)}`;
      }
    el("path", { d, class: "ld-known" }, svg);
    el("line", { x1: X(L.i), y1: Y(L.i), x2: X(L.j), y2: Y(L.j), class: "ld-edge" }, svg);
    // the edges it allows: dashed, and solid once added
    const gc = el("g", {}, svg);
    const loadNow = LC.load(L, F);
    for (const c of L.cand.values()) {
      const on = F.has(c.k);
      const g = el("g", { class: "ld-cand" + (on ? " ld-on" : ""), tabindex: "0", role: "button", "aria-pressed": String(on), "data-k": c.k }, gc);
      el("line", { x1: X(c.s), y1: Y(c.s), x2: X(c.t), y2: Y(c.t), class: "ld-hit" }, g);
      el("line", { x1: X(c.s), y1: Y(c.s), x2: X(c.t), y2: Y(c.t), class: "ld-line-cand" }, g);
      el("title", {}, g, `${on ? "Remove" : "Add"} the edge ${label(c.s)}–${label(c.t)}: it would put ${c.closes.length} open ${c.closes.length === 1 ? "pair" : "pairs"} at distance 2`);
    }
    // vertices, coloured by what the data says about them
    const put = (z, cls, r) => el("circle", { cx: X(z), cy: Y(z), r, class: cls }, svg);
    for (const z of Zs) put(z, "ld-z", 4.5);
    for (const z of L.Ui) put(z, "ld-ui", 7);
    for (const z of L.Uj) put(z, "ld-uj", 7);
    for (const z of L.C) put(z, "ld-c", 7);
    for (const z of [L.i, L.j]) put(z, "ld-end", 8);
    // labels, and the edges each vertex still has free
    for (const z of verts) {
      const big = !Zs.has(z) || state.graph === "karate";
      if (big) el("text", { x: X(z) + 10, y: Y(z) - 8, class: "ld-vlabel" + (z === L.i || z === L.j ? " ld-vlabel-end" : "") }, svg, label(z));
      if (L.free.has(z) && (L.inUj.has(z) || Zs.has(z))) {
        const left = L.free.get(z) - (loadNow.get(z) || 0);
        el("text", { x: X(z) + 10, y: Y(z) + 16, class: "ld-free" + (left <= 0 ? " ld-free-none" : "") }, svg, left > 0 ? "+" + left : "0");
      }
    }
    const toggle = (k) => {
      const F2 = new Set(state.F);
      F2.has(k) ? F2.delete(k) : F2.add(k);
      if (!LC.allowed(L, F2)) {
        const c = L.cand.get(k);
        const full = [c.s, c.t].filter((w) => (LC.load(L, F2).get(w) || 0) > (L.free.get(w) || 0));
        status.textContent = `Vertex ${full.map(label).join(" and ")} has no edge left that the data leaves unexplained, so this edge cannot be added.`;
        return;
      }
      state.F = F2;
      state.mode = "custom";
      root.querySelectorAll(".ld-ways button").forEach((b) => b.setAttribute("aria-pressed", "false"));
      draw();
    };
    gc.addEventListener("click", (ev) => {
      const g = ev.target.closest(".ld-cand");
      if (g) toggle(g.dataset.k);
    });
    gc.addEventListener("keydown", (ev) => {
      const g = ev.target.closest(".ld-cand");
      if (g && (ev.key === "Enter" || ev.key === " ")) {
        ev.preventDefault();
        toggle(g.dataset.k);
      }
    });
    // picking another edge: a click near a listed edge that is not dashed
    svg.addEventListener("pointerdown", (ev) => (pointerType = ev.pointerType || "mouse"));
    svg.addEventListener("click", (ev) => {
      if (ev.target.closest(".ld-cand")) return;
      const rect = svg.getBoundingClientRect(), k = GW / rect.width;
      const px = (ev.clientX - rect.left) * k, py = (ev.clientY - rect.top) * k;
      let best = -1, bd = ((pointerType === "mouse" ? 8 : 18) * k) ** 2;
      for (const w of [L.i, L.j, ...L.Ui, ...L.C])
        for (const x of G.adj[w]) {
          if (!shown.has(x)) continue;
          const ax = X(w), ay = Y(w), dx = X(x) - ax, dy = Y(x) - ay, l2 = dx * dx + dy * dy;
          const t = l2 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2)) : 0;
          const ex = ax + t * dx - px, ey = ay + t * dy - py, dd = ex * ex + ey * ey;
          if (dd < bd) {
            bd = dd;
            best = G.edgeIndex.get(Math.min(w, x) * G.n + Math.max(w, x));
          }
        }
      if (best !== undefined && best >= 0 && best !== state.e) select(best, "none");
    });
  }

  // ---- the number line ----
  function drawLine() {
    const G = state.G, L = state.L, e = state.e;
    const [tl, tu] = G.tq[e], [rl, ru] = G.range[e], kr = G.kappaRef[e];
    const now = LC.curvature(L, state.F).kappa;
    let lo = Math.min(tl, rl, 0), hi = Math.max(tu, ru, 0);
    const pad = Math.max(0.06, (hi - lo) * 0.12);
    lo = Math.max(-2, lo - pad);
    hi = Math.min(1, hi + pad);
    const W = 800, H = 150, l = 30, r = 30;
    const X = (v) => l + ((v - lo) / (hi - lo)) * (W - l - r);
    lineBox.textContent = "";
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, class: "ld-chart", role: "img" }, lineBox);
    el("title", {}, svg, `The TQ bound from ${dec(tl)} to ${dec(tu)}, the attainable range from ${dec(rl)} to ${dec(ru)}, this completion at ${dec(now)}, the graph itself at ${dec(kr)}`);
    // axis and ticks
    const step = hi - lo > 1.2 ? 0.5 : hi - lo > 0.5 ? 0.2 : 0.1;
    el("line", { x1: l, y1: 118, x2: W - r, y2: 118, class: "ld-axis" }, svg);
    for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) {
      el("line", { x1: X(v), y1: 114, x2: X(v), y2: 122, class: "ld-axis" }, svg);
      el("text", { x: X(v), y: 140, class: "ld-tick", "text-anchor": "middle" }, svg, dec(v));
    }
    el("line", { x1: X(0), y1: 14, x2: X(0), y2: 118, class: "ld-zero" }, svg);
    // the TQ bound and, inside it, the attainable range
    const band = (a, b, y, h, cls, name) => {
      el("rect", { x: X(a), y, width: Math.max(2, X(b) - X(a)), height: h, class: cls }, svg);
      el("text", { x: l, y: y - 6, class: "ld-band-label" }, svg, name);
    };
    band(tl, tu, 30, 12, "ld-tq", "TQ bound");
    band(rl, ru, 76, 12, "ld-range", "attainable range");
    // the graph itself, and the completion on the page
    el("line", { x1: X(kr), y1: 64, x2: X(kr), y2: 100, class: "ld-true" }, svg);
    el("circle", { cx: X(now), cy: 82, r: 6.5, class: "ld-now" }, svg);
  }

  // ---- numbers ----
  function writeReadout() {
    const G = state.G, L = state.L, e = state.e;
    const [tl, tu] = G.tq[e], [rl, ru] = G.range[e], kr = G.kappaRef[e];
    const now = LC.curvature(L, state.F).kappa;
    readout.textContent = "";
    html("p", readout, `Edge ${label(L.i)}–${label(L.j)} of ${NAMES[state.graph]}, with degrees ${G.deg[L.i]} and ${G.deg[L.j]}, under the lazy walk.`);
    const nOpen = L.open.length, nCand = L.cand.size;
    html(
      "p",
      readout,
      nOpen
        ? `The lists of ${L.Uj.length} neighbours of ${label(L.j)} are not read, which leaves ${nOpen} ${nOpen === 1 ? "pair" : "pairs"} between the two sides at distance 2 or 3, depending on ${nCand} ${nCand === 1 ? "edge" : "edges"} the data allows but does not show.`
        : `The local data decides every distance here, so it determines the curvature: ${dec(kr)}.`
    );
    html("p", readout, `Every graph with this local data has a curvature between ${dec(rl)} and ${dec(ru)}, the attainable range; the TQ bound gives ${dec(tl)} to ${dec(tu)}.`);
    const added = state.F.size;
    const way = { none: "With no unknown edge", best: "With the unknown edges that raise it most", real: "With the real edges", custom: `With the ${added} ${added === 1 ? "edge" : "edges"} you chose` }[state.mode];
    html("p", readout, state.mode === "real" ? `${way}, the curvature is ${dec(now)}.` : `${way}, the curvature is ${dec(now)}; the graph itself has ${dec(kr)}.`, "ld-now-line");
    const settled = rl >= 0 || ru < 0;
    html(
      "p",
      readout,
      settled
        ? `Is it negative? The local data settles it: ${ru < 0 ? "yes" : "no"}${tl >= 0 || tu < 0 ? ", and so does the TQ bound" : ", though the TQ bound alone does not"}.`
        : "Is it negative? The local data cannot settle it, so only a solver can.",
      "ld-check"
    );
    live.textContent = `Edge ${label(L.i)}–${label(L.j)}: range ${dec(rl)} to ${dec(ru)}`;
  }

  function writeStats() {
    const G = state.G;
    let tq = 0, rg = 0, point = 0;
    for (let e = 0; e < G.m; e++) {
      const [tl, tu] = G.tq[e], [rl, ru] = G.range[e];
      if (tl >= 0 || tu < 0) tq++;
      if (rl >= 0 || ru < 0) rg++;
      if (ru - rl < 1e-12) point++;
    }
    const pct = (k) => (Math.round((1000 * k) / G.m) / 10).toString() + "%";
    stats.textContent = "";
    html(
      "p",
      stats,
      `On all ${G.m} edges of ${NAMES[state.graph]}: the local data settles the sign of the curvature on ${pct(rg)} of them, and no bound that reads only that data can settle more; the TQ bound settles ${pct(tq)}. On ${pct(point)} the local data determines the curvature exactly.`
    );
  }

  // ---- controls ----
  root.querySelectorAll('input[name="ld-graph"]').forEach((input) => input.addEventListener("change", () => input.checked && choose(input.value)));
  root.querySelectorAll(".ld-ways button").forEach((b) => b.addEventListener("click", () => state.L && setMode(b.dataset.way)));
  q(".ld-wholebtn").addEventListener("click", () => state.G && showWhole());
  q(".ld-random").addEventListener("click", () => {
    if (!state.G) return;
    let e = state.e;
    while (state.G.m > 1 && e === state.e) e = Math.floor(Math.random() * state.G.m);
    select(e, "none");
  });
  choose(state.graph);
})();
