// Core of the local-data demo (no DOM). For an edge (i, j), with d_i <= d_j, the local data is what a bound reads:
// the lists of i, j, of the neighbours U_i of i only and of the common neighbours C, and the degrees in them. The
// lists of U_j, the neighbours of j only, are not read, so some pairs (x, y) of U_i x U_j are open: they are at
// distance 2 if y has an edge, not in the data, to a vertex next to x, and at distance 3 otherwise. A completion
// chooses such edges, within the free degrees that the data leaves; each completion gives a curvature, and their
// minimum and maximum are the attainable range (Theorem 5.2 of the paper). Needs MinCutCore (mincut-core.js).
"use strict";

const LocalCore = (function (C) {
  function decode(raw) {
    const G = C.decode(raw);
    const m = G.m;
    G.tq = new Array(m);
    G.range = new Array(m);
    G.best = raw.best;
    G.kappaRef = raw.kappa;
    for (let e = 0; e < m; e++) {
      const L = raw.tqL[e];
      G.tq[e] = [1 - raw.tqWup[e] / L, 1 - raw.tqWlo[e] / L];
      G.range[e] = [raw.rLo[e], raw.rUp[e]];
    }
    // the edges of the data file are canonical (u < v), as in the paper's code
    G.edgeIndex = new Map();
    for (let e = 0; e < m; e++) G.edgeIndex.set(G.u[e] * G.n + G.v[e], e);
    return G;
  }

  const key = (a, b) => (a < b ? a + "," + b : b + "," + a);

  // The local data of edge e, and everything the demo needs about it.
  function local(G, e) {
    const u = G.u[e],
      v = G.v[e];
    const [i, j] = G.deg[u] <= G.deg[v] ? [u, v] : [v, u];
    const Ni = G.nbr[i],
      Nj = G.nbr[j];
    const Cs = [...Ni].filter((w) => Nj.has(w));
    const Ui = [...Ni].filter((w) => !Nj.has(w) && w !== j);
    const Uj = [...Nj].filter((w) => !Ni.has(w) && w !== i);
    const inC = new Set(Cs),
      inUi = new Set(Ui),
      inUj = new Set(Uj);
    const inside = new Set([i, j, ...Ni, ...Nj]);
    const listed = new Set([...Ui, ...Cs]);
    // cross edges, and pairs already at distance 2 through a listed vertex
    const H = new Set(),
      known2 = new Set();
    for (const x of Ui)
      for (const w of G.adj[x]) {
        if (inUj.has(w)) H.add(x + ">" + w);
        if (inC.has(w) || inUi.has(w)) for (const y of G.adj[w]) if (inUj.has(y)) known2.add(x + ">" + y);
      }
    const Z = new Map();
    for (const x of Ui) Z.set(x, G.adj[x].filter((z) => !inside.has(z)));
    // free degrees: what the data leaves unexplained of each degree
    const free = new Map();
    for (const y of Uj) free.set(y, G.deg[y] - 1 - G.adj[y].filter((w) => listed.has(w)).length);
    for (const x of Ui) for (const z of Z.get(x)) if (!free.has(z)) free.set(z, G.deg[z] - G.adj[z].filter((w) => listed.has(w)).length);
    // the masses and the transport problem, as in the min-cut demo, with the sender on the side of i
    let pr = C.problem(G, e, "lazy");
    if (pr.i !== i) {
      const nP0 = pr.P.length,
        nN0 = pr.N.length,
        t = new Int8Array(nP0 * nN0);
      for (let a = 0; a < nP0; a++) for (let b = 0; b < nN0; b++) t[b * nP0 + a] = pr.dist[a * nN0 + b];
      pr = Object.assign({}, pr, { i: pr.j, j: pr.i, di: pr.dj, dj: pr.di, P: pr.N, N: pr.P, dist: t });
    }
    const nN = pr.N.length;
    // distances as the local data knows them: a pair of U_i x U_j is at 1 if it is a cross edge, at 2 if a listed
    // vertex joins it, and at 3 until a completion says otherwise; every other pair is decided by adjacency
    const base = Int8Array.from(pr.dist);
    pr.P.forEach((p, a) =>
      pr.N.forEach((q, b) => {
        if (inUi.has(p.v) && inUj.has(q.v)) base[a * nN + b] = H.has(p.v + ">" + q.v) ? 1 : known2.has(p.v + ">" + q.v) ? 2 : 3;
      })
    );
    pr = Object.assign({}, pr, { dist: base });
    // pairs that the data leaves open, and the edges (candidate pairs) that would close them to distance 2
    const open = [],
      cand = new Map();
    pr.P.forEach((p, a) =>
      pr.N.forEach((q, b) => {
        const x = p.v,
          y = q.v;
        if (base[a * nN + b] !== 3 || !(inUi.has(x) && inUj.has(y))) return;
        if (!(free.get(y) > 0)) return;
        const hubs = [];
        for (const z of Z.get(x)) if (free.get(z) > 0) hubs.push(key(z, y));
        for (const w of G.adj[x]) if (inUj.has(w) && w !== y && free.get(w) > 0) hubs.push(key(w, y));
        if (!hubs.length) return;
        open.push({ a, b, x, y, hubs });
        for (const k of hubs) {
          if (!cand.has(k)) {
            const [s, t] = k.split(",").map(Number);
            cand.set(k, { k, s, t, real: G.nbr[s].has(t), closes: [] });
          }
          cand.get(k).closes.push(open.length - 1);
        }
      })
    );
    return { e, i, j, C: Cs, Ui, Uj, Z, free, H, known2, pr, open, cand, nN, inUi, inUj, inC, listed };
  }

  // The curvature of the completion that adds the edges in F (a Set of candidate keys).
  function curvature(L, F) {
    const pr = L.pr;
    if (pr.A === 0) return { W1num: 0, Lam: pr.Lam, kappa: 1 };
    const dist = Int8Array.from(pr.dist);
    for (const o of L.open) if (o.hubs.some((k) => F.has(k))) dist[o.a * L.nN + o.b] = 2;
    const net = C.network(Object.assign({}, pr, { dist }));
    const flow = net.flow.run(C.nodes.S, C.nodes.T);
    const W1num = 3 * pr.A - flow;
    return { W1num, Lam: pr.Lam, kappa: 1 - W1num / pr.Lam };
  }

  // How many added edges each vertex carries in F; a completion is allowed when none exceeds its free degree.
  function load(L, F) {
    const n = new Map();
    for (const k of F) {
      const c = L.cand.get(k);
      if (!c) continue;
      n.set(c.s, (n.get(c.s) || 0) + 1);
      n.set(c.t, (n.get(c.t) || 0) + 1);
    }
    return n;
  }
  function allowed(L, F) {
    for (const [w, c] of load(L, F)) if (c > (L.free.get(w) || 0)) return false;
    return true;
  }

  // Three completions: none (the lower end), the one that attains the upper end, and the graph as it is.
  function completions(G, L) {
    const none = new Set();
    const best = new Set();
    const pairs = G.best[L.e] || [];
    for (const [s, t] of pairs) if (L.cand.has(key(s, t))) best.add(key(s, t));
    const real = new Set([...L.cand.values()].filter((c) => c.real).map((c) => c.k));
    return { none, best, real };
  }

  return { decode, local, curvature, load, allowed, completions, key };
})(typeof MinCutCore !== "undefined" ? MinCutCore : require("./mincut-core.js"));

if (typeof module !== "undefined") module.exports = LocalCore;
