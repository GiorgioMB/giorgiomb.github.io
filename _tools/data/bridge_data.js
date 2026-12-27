// Precomputes the points of the bridge sampling demo, with the demo's own code.
//
//     node _tools/data/bridge_data.js [sample-500 hybrid-2000 ...]
//
// Runs assets/js/bridge-core.js 100 times at each dimension, with fixed seeds, for every proposal and
// number of draws (or only those named), and writes the results into assets/js/bridge-demo.js, between
// the lines marked "precomputed". The dimension stays below half the draws, the half that fits the
// proposal. Takes about 20 minutes in all. Not part of the deploy.
"use strict";
const fs = require("fs");
const path = require("path");
const js = path.join(__dirname, "..", "..", "assets", "js");
const { bridgeRun } = require(path.join(js, "bridge-core.js"));

const REPS = 100;
const DEMO = path.join(js, "bridge-demo.js");
const BLOCK = /(\/\/ precomputed: start\n)([\s\S]*?)(\n *\/\/ precomputed: end)/;
const GRID = JSON.parse(/const GRID = (\[[^\]]*\])/.exec(fs.readFileSync(DEMO, "utf8"))[1]);
const ALL = [500, 1000, 2000].flatMap((S) => ["sample-" + S, "hybrid-" + S]);

const round = (x) => (Number.isFinite(x) ? Number(x.toPrecision(4)) : null);
for (const key of process.argv.length > 2 ? process.argv.slice(2) : ALL) {
  const [proposal, S] = [key.split("-")[0], Number(key.split("-")[1])];
  const rows = GRID.filter((d) => d < S / 2).map((d) => {
    const ok = [];
    for (let r = 0; r < REPS; r++) {
      const run = bridgeRun(d, S, proposal, 20261227 + 7919 * d + 31 * r);
      if (!run.failed) ok.push(run);
    }
    const mean = (f) => ok.reduce((s, run) => s + f(run), 0) / ok.length;
    return { d, rmse: round(Math.sqrt(mean((x) => x.error ** 2))), mcse: round(mean((x) => x.mcse)), fails: REPS - ok.length };
  });
  const line = `    "${key}": [\n` + rows.map((r) => `      { d: ${r.d}, rmse: ${r.rmse}, mcse: ${r.mcse}, fails: ${r.fails} },\n`).join("") + "    ],";
  const code = fs.readFileSync(DEMO, "utf8");
  const old = new RegExp(`    "${key}": \\[\\n[\\s\\S]*?\\n    \\],`);
  fs.writeFileSync(DEMO, code.replace(BLOCK, (m, a, body, b) => a + body.replace(old, () => line) + b));
  console.log(key, rows.map((r) => `${r.d}:${r.rmse}/${r.mcse}${r.fails ? "(" + r.fails + " failed)" : ""}`).join(" "));
}
