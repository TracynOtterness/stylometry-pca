// The upload dialog: how-to pop-up, folder picker, and the hand-off to the viewer.
import type { Scene } from "./scene";
import { checkFolder, LIMITS } from "./analysis/validate";
import { buildScene } from "./analysis/project";

export interface UploadHandlers {
  onScene(scene: Scene, sourceName: string): void;
}

const MAX_ERRORS_SHOWN = 40;

function el<T extends HTMLElement>(id: string): T {
  const node = document.getElementById(id);
  if (!node) throw new Error(`missing #${id}`);
  return node as T;
}

const nextFrame = (): Promise<void> => new Promise((resolve) => requestAnimationFrame(() => resolve()));

export function initUpload(handlers: UploadHandlers): void {
  const dialog = el<HTMLDialogElement>("upload-dialog");
  const input = el<HTMLInputElement>("folder-input");
  const status = el<HTMLDivElement>("upload-status");
  const errorList = el<HTMLUListElement>("upload-errors");
  const open = el<HTMLButtonElement>("upload-open");
  const close = el<HTMLButtonElement>("upload-close");
  const choose = el<HTMLButtonElement>("choose-folder");

  const setStatus = (text: string): void => {
    status.textContent = text;
  };
  const showErrors = (errors: string[]): void => {
    errorList.replaceChildren();
    for (const message of errors.slice(0, MAX_ERRORS_SHOWN)) {
      const li = document.createElement("li");
      li.textContent = message;
      errorList.appendChild(li);
    }
    if (errors.length > MAX_ERRORS_SHOWN) {
      const li = document.createElement("li");
      li.textContent = `and ${errors.length - MAX_ERRORS_SHOWN} more`;
      errorList.appendChild(li);
    }
    setStatus(`Upload refused: ${errors.length} problem(s). Fix them and choose the folder again.`);
  };

  async function run(files: File[]): Promise<void> {
    errorList.replaceChildren();
    setStatus(`Checking ${files.length} file(s)…`);
    await nextFrame();
    const checked = await checkFolder(files);
    if (checked.errors.length) {
      showErrors(checked.errors);
      return;
    }
    setStatus(`Computing features for ${checked.texts.length} texts…`);
    await nextFrame();
    try {
      const scene = buildScene(checked.texts);
      handlers.onScene(scene, `your texts (${checked.texts.length} files)`);
      setStatus("");
      dialog.close();
    } catch (err) {
      showErrors([err instanceof Error ? err.message : String(err)]);
    }
  }

  open.addEventListener("click", () => {
    errorList.replaceChildren();
    setStatus("");
    dialog.showModal();
  });
  close.addEventListener("click", () => dialog.close());
  choose.addEventListener("click", () => input.click());
  input.addEventListener("change", () => {
    const files = Array.from(input.files ?? []);
    input.value = ""; // so choosing the same folder again still fires change
    if (files.length) void run(files);
  });

  // Limits are listed in the pop-up from the same constants the checks use.
  el<HTMLElement>("upload-limits").textContent =
    `At least ${LIMITS.minDocs} texts, each with at least ${LIMITS.minWords} words; ` +
    `up to ${LIMITS.maxFiles} files, ${LIMITS.maxFileBytes / (1024 * 1024)} MB per file.`;
}
