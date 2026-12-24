// Checks a folder of uploaded files before any analysis. A file that fails a
// check is reported by name and the whole upload is refused, so nothing is
// silently dropped from the scene.
import { cleanText, words } from "./text";
import type { InputText } from "./project";

export const LIMITS = {
  minWords: 100,
  maxFileBytes: 2 * 1024 * 1024,
  maxTotalBytes: 20 * 1024 * 1024,
  maxFiles: 300,
  minDocs: 4,
  minLetterShare: 0.5,
} as const;

export interface CheckResult {
  texts: InputText[];
  errors: string[];
  ignored: number;
}

const CONTROL_CHARS = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/;
const LETTER = /\p{L}/gu;

// The first path segment is the folder the user picked. Hidden files and macOS
// archive folders are skipped rather than rejected.
function isJunk(parts: string[]): boolean {
  return parts.some((p) => p.startsWith(".") || p === "__MACOSX");
}

export function checkText(bytes: ArrayBuffer, rel: string): { text?: string; error?: string } {
  if (bytes.byteLength === 0) return { error: `${rel}: the file is empty` };
  let text: string;
  try {
    text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    return { error: `${rel}: not UTF-8 text (save it as plain UTF-8 text)` };
  }
  if (CONTROL_CHARS.test(text)) return { error: `${rel}: contains binary data, not plain text` };
  const nonSpace = text.replace(/\s/g, "").length;
  if (nonSpace === 0) return { error: `${rel}: the file has no text in it` };
  const letters = (text.match(LETTER) ?? []).length;
  if (letters / nonSpace < LIMITS.minLetterShare) {
    return { error: `${rel}: mostly not letters (looks like a table, code or data)` };
  }
  const cleaned = cleanText(text);
  const n = words(cleaned).length;
  if (n < LIMITS.minWords) {
    return { error: `${rel}: ${n} words after removing licence and notes; at least ${LIMITS.minWords} are needed` };
  }
  return { text };
}

export async function checkFolder(files: File[]): Promise<CheckResult> {
  const errors: string[] = [];
  const candidates: { file: File; rel: string; id: string; label: string | null }[] = [];
  let ignored = 0;

  if (files.length > LIMITS.maxFiles) {
    errors.push(`${files.length} files selected; at most ${LIMITS.maxFiles} are allowed`);
  }
  let totalBytes = 0;
  for (const file of files) {
    const path = (file as File & { webkitRelativePath?: string }).webkitRelativePath || file.name;
    const parts = path.split("/");
    if (isJunk(parts)) {
      ignored++;
      continue;
    }
    const rel = parts.length > 1 ? parts.slice(1).join("/") : parts[0];
    if (!/\.txt$/i.test(rel)) {
      errors.push(`${rel}: not a .txt file (keep only plain text files in the folder)`);
      continue;
    }
    if (file.size > LIMITS.maxFileBytes) {
      errors.push(`${rel}: larger than ${LIMITS.maxFileBytes / (1024 * 1024)} MB`);
      continue;
    }
    totalBytes += file.size;
    // A file directly in the picked folder has no label; one in a subfolder takes
    // its folder's name as the label, used only to colour points after the fit.
    const dirs = parts.slice(1, -1);
    candidates.push({
      file,
      rel,
      id: rel.replace(/\.txt$/i, ""),
      label: dirs.length ? dirs[dirs.length - 1] : null,
    });
  }
  if (totalBytes > LIMITS.maxTotalBytes) {
    errors.push(`the folder holds more than ${LIMITS.maxTotalBytes / (1024 * 1024)} MB of text`);
  }

  const texts: InputText[] = [];
  for (const c of candidates) {
    const result = checkText(await c.file.arrayBuffer(), c.rel);
    if (result.error) errors.push(result.error);
    else texts.push({ id: c.id, label: c.label, raw: result.text! });
  }

  if (errors.length === 0 && texts.length < LIMITS.minDocs) {
    errors.push(`${texts.length} text file(s) found; at least ${LIMITS.minDocs} are needed`);
  }
  return { texts: errors.length ? [] : texts, errors, ignored };
}
