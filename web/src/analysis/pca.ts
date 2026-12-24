// Standardise, balance feature groups, and run PCA by power iteration with
// deflation. Mirrors src/stylometry/project.py: same steps, same balancing rule.
import type { Loading } from "../scene";

export interface PcaOptions {
  components: number;
  topLoadings: number;
}

export interface PcaFit {
  keep: string[];
  nanCols: string[];
  constCols: string[];
  explained: number[];
  loadings: Loading[][];
  scores: number[][]; // [doc][component]
}

const MAX_ITER = 500;
const TOL = 1e-10;

// Deterministic start vector, so the same texts always give the same scene.
function startVector(n: number): Float64Array {
  const v = new Float64Array(n);
  for (let j = 0; j < n; j++) v[j] = 1 + (((j + 1) * 2654435761) % 1000) / 1000;
  return v;
}

function norm(v: Float64Array): number {
  let s = 0;
  for (const x of v) s += x * x;
  return Math.sqrt(s);
}

export function fitPca(
  names: string[],
  groups: Record<string, string>,
  rows: number[][],
  opts: PcaOptions,
): PcaFit {
  const n = rows.length;
  const f = names.length;

  // Drop NaN columns, then constant columns.
  const nanCols: string[] = [];
  const constCols: string[] = [];
  let keep: number[] = [];
  for (let j = 0; j < f; j++) {
    if (rows.some((r) => !Number.isFinite(r[j]))) {
      nanCols.push(names[j]);
      continue;
    }
    const first = rows[0][j];
    if (rows.every((r) => r[j] === first)) {
      constCols.push(names[j]);
      continue;
    }
    keep.push(j);
  }
  if (keep.length < 3) throw new Error(`only ${keep.length} usable features; at least 3 are needed`);

  // Standardise with population SD (numpy and sklearn's default), then balance:
  // divide each column by sqrt(group size) so every group has equal total variance.
  const groupSize = new Map<string, number>();
  for (const j of keep) groupSize.set(groups[names[j]], (groupSize.get(groups[names[j]]) ?? 0) + 1);
  const z = new Float64Array(n * keep.length);
  keep.forEach((j, c) => {
    let mean = 0;
    for (let i = 0; i < n; i++) mean += rows[i][j];
    mean /= n;
    let variance = 0;
    for (let i = 0; i < n; i++) variance += (rows[i][j] - mean) ** 2;
    const sd = Math.sqrt(variance / n);
    const scale = (1 / sd) / Math.sqrt(groupSize.get(groups[names[j]]) ?? 1);
    for (let i = 0; i < n; i++) z[i * keep.length + c] = (rows[i][j] - mean) * scale;
  });
  const fk = keep.length;
  const total = z.reduce((a, x) => a + x * x, 0);

  const k = Math.min(opts.components, n - 1, fk);
  const explained: number[] = [];
  const loadings: Loading[][] = [];
  const scores: number[][] = Array.from({ length: n }, () => []);

  for (let comp = 0; comp < k; comp++) {
    let v = startVector(fk);
    v = Float64Array.from(v, (x) => x / norm(v));
    let u = new Float64Array(n);
    for (let iter = 0; iter < MAX_ITER; iter++) {
      // u = Z v, then w = Z^T u, normalised.
      u = new Float64Array(n);
      for (let i = 0; i < n; i++) {
        let s = 0;
        for (let c = 0; c < fk; c++) s += z[i * fk + c] * v[c];
        u[i] = s;
      }
      const w = new Float64Array(fk);
      for (let i = 0; i < n; i++) for (let c = 0; c < fk; c++) w[c] += z[i * fk + c] * u[i];
      const wn = norm(w);
      if (wn === 0) break;
      const next = Float64Array.from(w, (x) => x / wn);
      let diff = 0;
      for (let c = 0; c < fk; c++) diff = Math.max(diff, Math.abs(next[c] - v[c]));
      v = next;
      if (diff < TOL) break;
    }
    // Recompute scores for the converged direction, then fix the sign so the
    // largest-magnitude loading is positive.
    u = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      let s = 0;
      for (let c = 0; c < fk; c++) s += z[i * fk + c] * v[c];
      u[i] = s;
    }
    let big = 0;
    for (let c = 1; c < fk; c++) if (Math.abs(v[c]) > Math.abs(v[big])) big = c;
    if (v[big] < 0) {
      v = v.map((x) => -x);
      u = u.map((x) => -x);
    }

    const eig = u.reduce((a, x) => a + x * x, 0);
    explained.push(total > 0 ? eig / total : 0);
    const order = Array.from(v.keys()).sort((a, b) => Math.abs(v[b]) - Math.abs(v[a])).slice(0, opts.topLoadings);
    loadings.push(order.map((c) => ({ feature: names[keep[c]], loading: v[c] })));
    for (let i = 0; i < n; i++) scores[i].push(u[i]);

    // Deflate: Z <- Z - u v^T, so the next component is orthogonal to this one.
    for (let i = 0; i < n; i++) for (let c = 0; c < fk; c++) z[i * fk + c] -= u[i] * v[c];
  }

  return {
    keep: keep.map((j) => names[j]),
    nanCols,
    constCols,
    explained,
    loadings,
    scores,
  };
}
