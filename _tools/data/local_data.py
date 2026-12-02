# Run once to write assets/json/local-data/: needs faster-or-curvature (orcut) and the tqbound package of
# https://github.com/GiorgioMB/Curvature-Transfer-Code. Not part of the deploy.
"""Data for the local-data demo: per edge, the TQ bound (orcut, exact), the attainable range of Theorem 5.2
(lower end by orcut on the graph of listed edges, upper end by the integer program of tqbound), a set of pairs
that attains the upper end, and the exact curvature. Lazy measure."""
import json, sys, time
import numpy as np, scipy.sparse as sp
from scipy.optimize import milp, LinearConstraint, Bounds
import orcut
from tqbound import attainable_range as ar
from tqbound.tq_general import tq_general

def best_pairs(adj, deg, u, v, time_limit=60.0):
    """upper_end of tqbound, also returning a set of opened pairs that attains it."""
    B = ar.local_data(adj, deg, u, v)
    i, j, Ui, Uj = B['i'], B['j'], B['Ui'], B['Uj']
    mi, mj = ar.masses(adj, deg, 'lazy', i, j)
    keys = set(mi) | set(mj)
    r = {w: mi.get(w, 0.0) - mj.get(w, 0.0) for w in keys}
    P = [w for w in keys if r[w] > 1e-15]; Q = [w for w in keys if r[w] < -1e-15]
    if not P:
        return 1.0, True, []
    sup = np.array([r[w] for w in P]); dem = np.array([-r[w] for w in Q])
    arcs_p, arcs_q, arcs_c, gated = [], [], [], []
    for a_, p in enumerate(P):
        for b_, q in enumerate(Q):
            if p in Ui and q in Uj:
                if (p, q) in B['H']: c = 1
                elif (p, q) in B['known2']: c = 2
                else:
                    c = 3; gated.append((len(arcs_p), a_, b_, p, q))
            else:
                c = 1 if q in adj[p] else 2
            arcs_p.append(a_); arcs_q.append(b_); arcs_c.append(c)
    open_y = {y for y in Uj if B['sy'][y] > 0}
    hub_of, cand = {}, {}
    for (_, a_, b_, x, y) in gated:
        if y not in open_y: continue
        ks = [('z', z, y) for z in B['Z'][x] if B['sz'][z] > 0]
        ks += [('f', min(yp, y), max(yp, y)) for (xx, yp) in B['H'] if xx == x and yp != y and yp in open_y]
        if ks:
            hub_of[(x, y)] = ks
            for k in ks: cand.setdefault(k, len(cand))
    nA = len(arcs_p)
    twins = [(g, a_, b_, x, y) for (g, a_, b_, x, y) in gated if (x, y) in hub_of]
    if not twins:
        return None, True, []          # nothing can be opened: the upper end is the lower end
    def ends_of(k): return (('y', k[2]), ('z', k[1])) if k[0] == 'z' else (('y', k[1]), ('y', k[2]))
    def free(e_): return B['sy'][e_[1]] if e_[0] == 'y' else B['sz'][e_[1]]
    load = {}
    for k in cand:
        for e_ in ends_of(k): load[e_] = load.get(e_, 0) + 1
    binding = {e_ for e_, c_ in load.items() if free(e_) < c_}
    var_keys = [k for k in cand if any(e_ in binding for e_ in ends_of(k))]
    vk = {k: t for t, k in enumerate(var_keys)}
    nT, nG = len(twins), len(var_keys); nV = nA + nT + nG
    c = np.concatenate([np.array(arcs_c, float), np.full(nT, 2.0), np.zeros(nG)])
    nP, nQ = len(P), len(Q)
    tw_p = np.array([t[1] for t in twins], np.int64); tw_q = np.array([t[2] for t in twins], np.int64)
    ap = np.array(arcs_p, np.int64); aq = np.array(arcs_q, np.int64)
    rows = list(np.concatenate([ap, nP + aq, tw_p, nP + tw_q]))
    cols = list(np.concatenate([np.arange(nA), np.arange(nA), nA + np.arange(nT), nA + np.arange(nT)]))
    vals = [1.0] * len(rows); lo = list(sup) + list(dem); hi = list(sup) + list(dem); R = nP + nQ
    for t_, (g, aa, bb, x, y) in enumerate(twins):
        ks = hub_of[(x, y)]
        if any(k not in vk for k in ks): continue
        cap = float(min(sup[aa], dem[bb]))
        rows.append(R); cols.append(nA + t_); vals.append(1.0)
        for k in ks: rows.append(R); cols.append(nA + nT + vk[k]); vals.append(-cap)
        lo.append(-np.inf); hi.append(0.0); R += 1
    for e_ in binding:
        for q in [vk[k] for k in var_keys if e_ in ends_of(k)]:
            rows.append(R); cols.append(nA + nT + q); vals.append(1.0)
        lo.append(-np.inf); hi.append(float(free(e_))); R += 1
    A = sp.csr_matrix((vals, (rows, cols)), shape=(R, nV))
    integ = np.concatenate([np.zeros(nA + nT), np.ones(nG)]); ub = np.concatenate([np.full(nA + nT, np.inf), np.ones(nG)])
    res = milp(c, constraints=LinearConstraint(A, lo, hi), integrality=integ, bounds=Bounds(np.zeros(nV), ub),
               options={'time_limit': time_limit, 'mip_rel_gap': 1e-9})
    if res.status != 0:
        return np.nan, False, []
    opened = [k for k in cand if k not in vk] + [k for k in var_keys if res.x[nA + nT + vk[k]] > 0.5]
    return 1.0 - res.fun, True, [[k[1], k[2]] for k in opened]

def run(name):
    raw = json.load(open(f'assets/json/graphs/{name}.json'))
    n = raw['n']; E = np.array(raw['edges'], np.int64).reshape(-1, 2)
    g = orcut.Graph.from_edges(E, num_nodes=n)
    ge = np.asarray(g.edges, np.int64); ip = np.asarray(g.indptr, np.int64); ix = np.asarray(g.indices, np.int64)
    adj = [set(ix[ip[v]:ip[v + 1]].tolist()) for v in range(n)]; deg = np.diff(ip)
    edges = [tuple(map(int, e)) for e in ge]
    t0 = time.time()
    kap = orcut.curvature(g, exact_fraction=True)
    tq = orcut.tq_bound(g)
    o = np.empty((len(ge), 4)); tq_general(ip, ix, np.ascontiguousarray(ge[:, 0]), np.ascontiguousarray(ge[:, 1]), 0, 0.0, 0, o, 8)
    agree = np.max(np.abs(o[:, 0] - np.asarray(tq['lower'])) + np.abs(o[:, 1] - np.asarray(tq['upper'])))
    rlo, rrel = ar.lower_and_relaxed(adj, deg, edges, 'lazy')
    ups, Fs, unsolved = [], [], 0
    for e, (u, v) in enumerate(edges):
        val, ok, F = best_pairs(adj, deg, u, v)
        if val is None: val = rlo[e]
        if not ok: unsolved += 1
        ups.append(val); Fs.append(F)
    ups = np.array(ups); k = np.asarray(kap['curvature'])
    tl, tu = np.asarray(tq['lower']), np.asarray(tq['upper'])
    chain = np.sum((tl > rlo + 1e-9) | (rlo > k + 1e-9) | (k > ups + 1e-9) | (ups > rrel + 1e-9) | (rrel > tu + 1e-9))
    print(f'{name}: {len(edges)} edges, {time.time()-t0:.1f}s; TQ orcut vs tqbound max diff {agree:.1e}; unsolved MILPs {unsolved}; chain violations {chain}')
    out = {'graph': raw['graph'], 'n': n, 'm': len(edges), 'pos': raw['pos'], 'edges': ge.ravel().tolist(),
           'tqL': np.asarray(tq['L']).tolist(), 'tqWup': np.asarray(tq['W_up']).tolist(), 'tqWlo': np.asarray(tq['W_lo']).tolist(),
           'rLo': [round(float(x), 12) for x in rlo], 'rUp': [round(float(x), 12) for x in ups],
           'kappa': [round(float(x), 12) for x in k], 'best': Fs,
           'source': f'orcut {orcut.__version__} (faster-or-curvature): kappa and TQ, exact; tqbound 2.0.0: the attainable range'}
    json.dump(out, open(f'assets/json/local-data/{name}.json', 'w'), separators=(',', ':'))
    return out

for nm in sys.argv[1:]:
    run(nm)
