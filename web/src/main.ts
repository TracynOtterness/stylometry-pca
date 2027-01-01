import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

interface Loading { feature: string; loading: number }
interface Pc { name: string; explained_variance: number; top_loadings: Loading[] }
interface Doc { id: string; label: string | null; pc: number[] }
interface Scene { colour_map: Record<string, string>; pcs: Pc[]; docs: Doc[] }

const NEUTRAL = "#8b949e";
const stage = document.getElementById("stage") as HTMLDivElement;
const inspect = document.getElementById("inspect") as HTMLDivElement;
const breakdown = document.getElementById("breakdown") as HTMLDivElement;
const pcButtons = document.getElementById("pc-buttons") as HTMLDivElement;
const legend = document.getElementById("legend") as HTMLDivElement;
const colorField = document.getElementById("color-field") as HTMLSelectElement;
const sceneField = document.getElementById("scene-field") as HTMLSelectElement;

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(window.devicePixelRatio);
stage.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color("#0d1117");
const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 100);
const home = new THREE.Vector3(5, 4, 6);
camera.position.copy(home);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.zoomToCursor = true;
controls.target.set(0, 0, 0);

const grid = new THREE.GridHelper(6, 12, "#30363d", "#21262d");
scene.add(grid);
scene.add(new THREE.AmbientLight("#ffffff", 0.8));

// Scale. Every axis gets the same factor and the origin stays at the centre, so shapes and
// relative distances are true. Fit (default): the largest |PC| in the scene maps to FIT_HALF
// world units. Fixed: 1 world unit = 1 PC unit in every scene, for comparing scenes.
const FIT_HALF = 2.5;
const AXIS_HALF = 3;
const fixedScaleBox = document.getElementById("fixed-scale") as HTMLInputElement;
const scaleNote = document.getElementById("scale-note") as HTMLParagraphElement;
const axisLabels = document.getElementById("axis-labels") as HTMLDivElement;
const axisGroup = new THREE.Group();
scene.add(axisGroup);
const axisLabelItems: { el: HTMLDivElement; pos: THREE.Vector3 }[] = [];
let scaleFactor = 1;

function resize(): void {
  const { clientWidth: w, clientHeight: h } = stage;
  renderer.setSize(w, h, false);
  renderer.domElement.style.width = "100%";
  renderer.domElement.style.height = "100%";
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener("resize", resize);

let data: Scene;
const meshes: { mesh: THREE.Mesh; doc: Doc }[] = [];
let selectedPc = 0;

function colourFor(doc: Doc): string {
  if (colorField.value === "none" || doc.label === null) return NEUTRAL;
  return data.colour_map[doc.label] ?? NEUTRAL;
}

function recolour(): void {
  for (const { mesh, doc } of meshes) {
    (mesh.material as THREE.MeshStandardMaterial).color.set(colourFor(doc));
  }
  renderLegend();
}

function renderLegend(): void {
  legend.innerHTML = "";
  if (colorField.value === "none") return;
  const labels = [...new Set(data.docs.map((d) => d.label).filter((l): l is string => l !== null))];
  for (const label of labels) {
    const row = document.createElement("div");
    row.className = "row";
    row.dataset.testid = `legend-${label}`;
    row.innerHTML = `<span class="swatch" style="background:${data.colour_map[label] ?? NEUTRAL}"></span>${label}`;
    legend.appendChild(row);
  }
  const unlabelled = data.docs.some((d) => d.label === null);
  if (unlabelled) {
    const row = document.createElement("div");
    row.className = "row";
    row.innerHTML = `<span class="swatch" style="background:${NEUTRAL}"></span>unlabelled`;
    legend.appendChild(row);
  }
}

function renderBreakdown(): void {
  const pc = data.pcs[selectedPc];
  const sorted = [...pc.top_loadings].sort((a, b) => Math.abs(b.loading) - Math.abs(a.loading));
  const rows = sorted
    .map((l) => {
      const cls = l.loading >= 0 ? "loading-pos" : "loading-neg";
      const sign = l.loading >= 0 ? "+" : "";
      return `<div class="row" data-testid="loading"><span>${l.feature}</span><span class="${cls}">${sign}${l.loading.toFixed(2)}</span></div>`;
    })
    .join("");
  breakdown.innerHTML =
    `<div class="row"><strong>${pc.name}</strong><span>explains ${(pc.explained_variance * 100).toFixed(0)}%</span></div>` + rows;
  pcButtons.querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", String(i === selectedPc)));
}

function buildPcButtons(): void {
  data.pcs.forEach((pc, i) => {
    const b = document.createElement("button");
    b.textContent = pc.name;
    b.dataset.testid = `pc-${i + 1}`;
    b.addEventListener("click", () => {
      selectedPc = i;
      renderBreakdown();
    });
    pcButtons.appendChild(b);
  });
}

const pointGeo = new THREE.SphereGeometry(0.12, 24, 16);

function clearPoints(): void {
  for (const { mesh } of meshes) {
    scene.remove(mesh);
    (mesh.material as THREE.Material).dispose();
  }
  meshes.length = 0;
}

function buildPoints(): void {
  for (const doc of data.docs) {
    const mat = new THREE.MeshStandardMaterial({ color: colourFor(doc) });
    const mesh = new THREE.Mesh(pointGeo, mat);
    mesh.userData.doc = doc;
    mesh.name = `point-${doc.id}`;
    scene.add(mesh);
    meshes.push({ mesh, doc });
  }
  positionPoints();
}

function positionPoints(): void {
  for (const { mesh, doc } of meshes) {
    mesh.position.set(doc.pc[0] * scaleFactor, doc.pc[1] * scaleFactor, doc.pc[2] * scaleFactor);
  }
}

function computeScale(): number {
  if (fixedScaleBox.checked) return 1;
  let extent = 0;
  for (const doc of data.docs) {
    for (let k = 0; k < 3; k++) extent = Math.max(extent, Math.abs(doc.pc[k]));
  }
  return extent > 0 ? FIT_HALF / extent : 1;
}

// Nice tick step near raw: 1, 2 or 5 times a power of ten.
function niceStep(raw: number): number {
  const base = Math.pow(10, Math.floor(Math.log10(raw)));
  for (const m of [1, 2, 5, 10]) if (m * base >= raw) return m * base;
  return 10 * base;
}

function rebuildAxes(): void {
  axisGroup.traverse((o) => {
    if (o instanceof THREE.LineSegments) {
      o.geometry.dispose();
      (o.material as THREE.Material).dispose();
    }
  });
  axisGroup.clear();
  axisLabels.innerHTML = "";
  axisLabelItems.length = 0;

  const rawHalf = AXIS_HALF / scaleFactor;
  const step = niceStep(rawHalf / 4);
  const decimals = Math.max(0, -Math.floor(Math.log10(step)));
  const units = [new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1)];
  // Tick marks stick out sideways from each axis, so they are visible from any view.
  const marks = [new THREE.Vector3(0, 0.08, 0), new THREE.Vector3(0.08, 0, 0), new THREE.Vector3(0, 0.08, 0)];
  const points: THREE.Vector3[] = [];

  units.forEach((u, i) => {
    points.push(u.clone().multiplyScalar(-AXIS_HALF), u.clone().multiplyScalar(AXIS_HALF));
    const n = Math.floor(rawHalf / step);
    for (let k = -n; k <= n; k++) {
      const pos = u.clone().multiplyScalar(k * step * scaleFactor);
      points.push(pos.clone(), pos.clone().add(marks[i]));
      if (k !== 0) addAxisLabel((k * step).toFixed(decimals), pos, `tick-pc${i + 1}-${k}`, "tick");
    }
    addAxisLabel(`PC${i + 1}`, u.clone().multiplyScalar(AXIS_HALF + 0.3), `axis-pc${i + 1}`, "name");
  });

  const lines = new THREE.LineSegments(
    new THREE.BufferGeometry().setFromPoints(points),
    new THREE.LineBasicMaterial({ color: "#6e7681" }),
  );
  axisGroup.add(lines);
}

function addAxisLabel(text: string, pos: THREE.Vector3, testid: string, kind: "tick" | "name"): void {
  const el = document.createElement("div");
  el.className = `axis-label ${kind}`;
  el.dataset.testid = testid;
  el.textContent = text;
  axisLabels.appendChild(el);
  axisLabelItems.push({ el, pos: pos.clone() });
}

function updateAxisLabels(): void {
  const w = stage.clientWidth;
  const h = stage.clientHeight;
  for (const { el, pos } of axisLabelItems) {
    const v = pos.clone().project(camera);
    el.style.transform = `translate(calc(-50% + ${((v.x + 1) / 2) * w}px), calc(-50% + ${((1 - v.y) / 2) * h}px))`;
    el.style.display = v.z > 1 ? "none" : "block";
  }
}

function refreshScale(): void {
  scaleFactor = computeScale();
  positionPoints();
  rebuildAxes();
  const rawHalf = AXIS_HALF / scaleFactor;
  scaleNote.textContent = fixedScaleBox.checked
    ? "Fixed: 1 unit = 1 PC unit in every scene. Points beyond the axes are outside the fixed range; zoom out to see them."
    : `Fit: this scene's full spread fills the view. Axes run to ±${rawHalf.toFixed(2)} PC units on all three axes.`;
}

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
let downAt: { x: number; y: number } | null = null;

renderer.domElement.addEventListener("pointerdown", (e) => (downAt = { x: e.clientX, y: e.clientY }));
renderer.domElement.addEventListener("pointerup", (e) => {
  if (!downAt) return;
  const moved = Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y);
  downAt = null;
  if (moved > 4) return; // a drag rotated the view, not a click
  const rect = renderer.domElement.getBoundingClientRect();
  pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hit = raycaster.intersectObjects(meshes.map((m) => m.mesh))[0];
  if (!hit) return;
  const doc: Doc = hit.object.userData.doc;
  inspect.dataset.testid = "inspect";
  inspect.innerHTML =
    `<div data-testid="inspect-id">${doc.id}</div>` +
    `<div data-testid="inspect-label">${doc.label ?? "unlabelled"}</div>` +
    `<div data-testid="inspect-pc">PC1 ${doc.pc[0].toFixed(2)} · PC2 ${doc.pc[1].toFixed(2)} · PC3 ${doc.pc[2].toFixed(2)}</div>`;
});

renderer.domElement.addEventListener("dblclick", () => {
  camera.position.copy(home);
  controls.target.set(0, 0, 0);
  controls.update();
});

colorField.addEventListener("change", recolour);
fixedScaleBox.addEventListener("change", refreshScale);

function animate(): void {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
  updateAxisLabels();
}

// ?scene=<name>.json opens that scene; the default is the test fixture.
function sceneName(): string {
  const name = new URLSearchParams(window.location.search).get("scene") ?? "scene.json";
  if (!/^[A-Za-z0-9_-]+\.json$/.test(name)) throw new Error(`bad scene name: ${name}`);
  return name;
}

// Scenes the picker offers: the server lists the scene files in web/fixtures/ (see scenes.json in vite.config.ts).
async function sceneNames(current: string): Promise<string[]> {
  let names: string[] = [];
  try {
    names = (await (await fetch("./scenes.json")).json()) as string[];
  } catch {
    // No list available: the picker still shows the scene that was asked for.
  }
  if (!names.includes(current)) names.push(current);
  return names;
}

let loadToken = 0;

async function loadScene(name: string): Promise<void> {
  const token = ++loadToken;
  const loaded = (await (await fetch(`./${name}`)).json()) as Scene;
  if (token !== loadToken) return; // a newer pick finished first
  data = loaded;
  selectedPc = 0;
  clearPoints();
  pcButtons.innerHTML = "";
  inspect.innerHTML = "Click a point.";
  buildPoints();
  refreshScale();
  buildPcButtons();
  renderBreakdown();
  renderLegend();
  sceneField.value = name;
  history.replaceState(null, "", `?scene=${encodeURIComponent(name)}`);
}

async function main(): Promise<void> {
  resize();
  const current = sceneName();
  for (const name of await sceneNames(current)) {
    const option = document.createElement("option");
    option.value = name;
    option.textContent = name;
    sceneField.appendChild(option);
  }
  sceneField.addEventListener("change", () => void loadScene(sceneField.value));
  await loadScene(current);
  animate();
  document.body.dataset.ready = "true";
}

// Test hook: lets Playwright read camera and point colours without guessing from pixels.
declare global {
  interface Window { __viewer?: unknown }
}
window.__viewer = {
  cameraDistance: () => camera.position.distanceTo(controls.target),
  viewScale: () => scaleFactor,
  pointColours: () => Object.fromEntries(meshes.map(({ mesh, doc }) => [doc.id, `#${(mesh.material as THREE.MeshStandardMaterial).color.getHexString()}`])),
  projectPoint: (id: string) => {
    const m = meshes.find((x) => x.doc.id === id);
    if (!m) return null;
    const v = m.mesh.position.clone().project(camera);
    const r = renderer.domElement.getBoundingClientRect();
    return { x: ((v.x + 1) / 2) * r.width, y: ((1 - v.y) / 2) * r.height };
  },
};

void main();
