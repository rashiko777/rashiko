/** Rule Studio API calls. The session cookie is HttpOnly; the browser sends it automatically. */

export const ADMIN_WRITE = { "X-Rashiko-Admin": "1" } as const;

export async function adminMe(): Promise<{ email: string; owner: boolean } | null> {
  const response = await fetch("/api/admin/me", { cache: "no-store" });
  return response.ok ? ((await response.json()) as { email: string; owner: boolean }) : null;
}

export function parseSignInFragment(hash: string): { linkId: string; token: string } | null {
  const match = /^#?([0-9a-f-]{36})\.([A-Za-z0-9_-]{20,128})$/.exec(hash);
  return match ? { linkId: match[1], token: match[2] } : null;
}
