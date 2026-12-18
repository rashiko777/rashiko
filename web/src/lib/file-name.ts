/** File names for downloads: the given name, then the kind of report (as on the server). */

const part = (text: string) => text.replace(/'/g, "").replace(/[^\p{L}\p{M}\p{N}]+/gu, "-").replace(/^-+|-+$/g, "");

export function reportFileName(name: string, report: string): string {
  return `${[part(name).slice(0, 60), part(report)].filter(Boolean).join("_")}.pdf`;
}

/** The name the server gave a download; its full form (any script) comes in `filename*`. */
export function downloadName(response: Response, fallback: string): string {
  const header = response.headers.get("Content-Disposition") ?? "";
  const full = /filename\*=UTF-8''([^;]+)/.exec(header)?.[1];
  return full ? decodeURIComponent(full) : /filename="([^"]+)"/.exec(header)?.[1] ?? fallback;
}
