// The scene/v1 contract shared by the Python projection and the in-browser pipeline.
export interface Loading { feature: string; loading: number }
export interface Pc { name: string; explained_variance: number; top_loadings: Loading[] }
export interface Doc { id: string; label: string | null; pc: number[] }
export interface Scene {
  schema?: string;
  settings?: Record<string, unknown>;
  colour_map: Record<string, string>;
  pcs: Pc[];
  docs: Doc[];
}
