// Core numerics for the overlap-resistance demo (no DOM). Exported for testing in Node.
"use strict";

// Unit-variance Gaussians with means mu, sampled equally often, so each has the share s = 1/K of the draws.
// Returns the overlap network: weights H[k][l] = E_m(pi_k pi_l), the wires' conductances, where m is the mixture of
// all the distributions and pi_k(x) the probability that a draw at x came from k; and, for the first and the last
// distribution, the potential of the unit current between them, the effective resistance R, the variance
// N sigma^2 = R - 2K of the log ratio of their normalising constants per draw, and the share of R lost in each wire.
function overlapNetwork(mu) {
  const K = mu.length,
    s = 1 / K,
    dx = 0.02,
    lo = Math.min(...mu) - 8,
    n = Math.ceil((Math.max(...mu) + 8 - lo) / dx);
  const H = Array.from({ length: K }, () => new Float64Array(K));
  const p = new Float64Array(K);
  for (let i = 0; i <= n; i++) {
    const x = lo + i * dx;
    let m = 0;
    for (let k = 0; k < K; k++) {
      p[k] = (s * Math.exp(-0.5 * (x - mu[k]) ** 2)) / Math.sqrt(2 * Math.PI);
      m += p[k];
    }
    if (m > 0) for (let k = 0; k < K; k++) for (let l = k + 1; l < K; l++) H[k][l] += (p[k] * p[l] * dx) / m;
  }
  for (let k = 0; k < K; k++) for (let l = 0; l < k; l++) H[k][l] = H[l][k];
  const phi = solveLaplacian(H, Float64Array.from({ length: K }, (_, k) => (k === 0 ? 1 : k === K - 1 ? -1 : 0)));
  const R = phi[0] - phi[K - 1];
  const loss = [];
  for (let k = 0; k < K; k++) for (let l = k + 1; l < K; l++) loss.push({ k, l, share: (H[k][l] * (phi[k] - phi[l]) ** 2) / R });
  loss.sort((a, b) => b.share - a.share);
  return { K, H, phi, R, variance: R - 2 * K, loss };
}

// Solves L y = b, where L is the Laplacian of the weights H and b sums to zero, with y = 0 at the last vertex.
// Elimination without subtractions on the diagonal: each pivot is the sum of the weights that are left, so tiny
// weights keep their relative accuracy.
function solveLaplacian(H, b) {
  const K = b.length,
    W = H.map((r) => Float64Array.from(r)),
    r = Float64Array.from(b),
    piv = new Float64Array(K);
  for (let k = 0; k < K - 1; k++) {
    for (let j = k + 1; j < K; j++) piv[k] += W[k][j];
    for (let i = k + 1; i < K; i++) {
      const f = W[k][i] / piv[k];
      r[i] += f * r[k];
      for (let j = k + 1; j < K; j++) if (j !== i) W[i][j] += f * W[k][j];
    }
  }
  const y = new Float64Array(K);
  for (let k = K - 2; k >= 0; k--) {
    let t = r[k];
    for (let j = k + 1; j < K; j++) t += W[k][j] * y[j];
    y[k] = t / piv[k];
  }
  return y;
}

// One MBAR estimate of log Z_last - log Z_first from n fresh draws of each distribution. All the constants are equal
// here, so the estimate is its own error. Newton's method on the multinomial logistic likelihood, with capped steps.
function mbarError(mu, n, rnorm) {
  const K = mu.length,
    N = K * n,
    lq = new Float64Array(N * K);
  for (let i = 0; i < N; i++) {
    const x = mu[Math.floor(i / n)] + rnorm();
    for (let k = 0; k < K; k++) lq[i * K + k] = -0.5 * (x - mu[k]) ** 2;
  }
  const c = new Float64Array(K),
    pi = new Float64Array(K);
  for (let it = 0; it < 300; it++) {
    const J = Array.from({ length: K }, () => new Float64Array(K)),
      g = new Float64Array(K);
    for (let i = 0; i < N; i++) {
      let top = -Infinity,
        sum = 0;
      for (let k = 0; k < K; k++) top = Math.max(top, lq[i * K + k] - c[k]);
      for (let k = 0; k < K; k++) sum += pi[k] = Math.exp(lq[i * K + k] - c[k] - top);
      const from = Math.floor(i / n);
      for (let k = 0; k < K; k++) {
        pi[k] /= sum;
        if (k !== from) {
          // a draw of `from` that looks like one of k: counted as a flow, so no large numbers cancel
          g[k] += pi[k];
          g[from] -= pi[k];
        }
      }
      for (let k = 0; k < K; k++) for (let l = k + 1; l < K; l++) J[k][l] += pi[k] * pi[l];
    }
    for (let k = 0; k < K; k++) for (let l = 0; l < k; l++) J[k][l] = J[l][k];
    const step = solveLaplacian(J, g);
    let big = 0;
    for (let k = 0; k < K; k++) big = Math.max(big, Math.abs(step[k]));
    if (!Number.isFinite(big)) return NaN;
    const damp = big > 3 ? 3 / big : 1;
    for (let k = 0; k < K; k++) c[k] += damp * step[k];
    if (big < 1e-8) return c[K - 1] - c[0];
  }
  return NaN;
}

const evenly = (between, distance) => Array.from({ length: between + 2 }, (_, i) => (distance * i) / (between + 1));

if (typeof module !== "undefined") module.exports = { overlapNetwork, solveLaplacian, mbarError, evenly };
