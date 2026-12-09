/** The deletion link carries its id and secret in the fragment (#id.secret), never sent to servers. */
export function parseDeletionFragment(hash: string): { requestId: string; token: string } | null {
  const match = /^#?([0-9a-f-]{36})\.([A-Za-z0-9_-]{20,128})$/.exec(hash);
  return match ? { requestId: match[1], token: match[2] } : null;
}
