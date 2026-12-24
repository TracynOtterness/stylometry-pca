// Builds a scene/v1 object from texts uploaded in the browser.
import type { Scene } from "../scene";
import { computeFeatures, cleanedDocs, NOT_COMPUTED_IN_BROWSER } from "./features";
import { fitPca } from "./pca";

export interface InputText {
  id: string;
  label: string | null;
  raw: string;
}

const PALETTE = [
  "#e4572e", "#17bebb", "#ffc914", "#7b2cbf", "#6a994e",
  "#f72585", "#4cc9f0", "#fb8500", "#90be6d", "#b5838d",
];
const COMPONENTS = 10;
const TOP_LOADINGS = 10;

export function buildScene(texts: InputText[]): Scene {
  const table = computeFeatures(cleanedDocs(texts.map((t) => t.raw)));
  const fit = fitPca(table.names, table.groups, table.rows, {
    components: COMPONENTS,
    topLoadings: TOP_LOADINGS,
  });

  const labels = texts.map((t) => (t.label && t.label.trim() ? t.label.trim() : null));
  const names = [...new Set(labels.filter((l): l is string => l !== null))].sort();
  const colour_map: Record<string, string> = {};
  names.forEach((name, i) => (colour_map[name] = PALETTE[i % PALETTE.length]));

  const counts: Record<string, number> = {};
  for (const name of fit.keep) {
    const g = table.groups[name];
    counts[g] = (counts[g] ?? 0) + 1;
  }

  return {
    schema: "scene/v1",
    settings: {
      source: "browser-upload",
      n_documents: texts.length,
      n_features: fit.keep.length,
      features: Object.keys(counts).sort(),
      feature_counts: Object.fromEntries(Object.entries(counts).sort()),
      dropped: { nan: fit.nanCols, constant: fit.constCols },
      features_not_computed_in_browser: NOT_COMPUTED_IN_BROWSER,
      scaling: "standardize",
      group_balance: "group-variance",
      pca: { n_components: fit.explained.length, svd_solver: "power-iteration", fit_on: "features_only" },
      loadings: "PCA eigenvectors on the scaled features",
      top_loadings: TOP_LOADINGS,
      labels_used_for_fit: false,
    },
    colour_map,
    pcs: fit.explained.map((ratio, i) => ({
      name: `PC${i + 1}`,
      explained_variance: Math.round(ratio * 1e6) / 1e6,
      top_loadings: fit.loadings[i].map((l) => ({ feature: l.feature, loading: Math.round(l.loading * 1e6) / 1e6 })),
    })),
    docs: texts.map((t, i) => ({
      id: t.id,
      label: labels[i],
      pc: fit.scores[i].map((x) => Math.round(x * 1e6) / 1e6),
    })),
  };
}
