import { mkdirSync, watch } from "node:fs";
import { readFile, rename, writeFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import type { AppData } from "../types/app-data";

/** Set DATA_DIR to keep the data outside the repository. */
const dir = resolve(process.env.DATA_DIR ?? "data");
const file = join(dir, "app-data.json");
mkdirSync(dir, { recursive: true });

const SEED: AppData = {
  items: [
    { id: "edit", title: "Edit data/app-data.json by hand", done: false },
    { id: "see", title: "See the page change without a reload", done: false },
  ],
};

export async function read(): Promise<AppData> {
  const text = await readFile(file, "utf8").catch((error) => {
    if (error.code === "ENOENT") return null;
    throw error;
  });
  return text === null ? SEED : (JSON.parse(text) as AppData);
}

let queue: Promise<unknown> = Promise.resolve();

/**
 * Applies one change at a time. The rename swaps the whole file at once, so
 * a reader never sees half of it.
 */
export function update(change: (data: AppData) => AppData): Promise<AppData> {
  const next = queue.then(async () => {
    const data = change(await read());
    await writeFile(`${file}.tmp`, `${JSON.stringify(data, null, 2)}\n`);
    await rename(`${file}.tmp`, file);
    return data;
  });
  queue = next.catch(() => {});
  return next;
}

/** Calls back when a file in the data folder changes, by any program. */
export function onChange(callback: () => void) {
  let timer: NodeJS.Timeout | undefined;
  const watcher = watch(dir, { recursive: true }, () => {
    clearTimeout(timer);
    timer = setTimeout(callback, 50);
  });
  return () => {
    clearTimeout(timer);
    watcher.close();
  };
}
