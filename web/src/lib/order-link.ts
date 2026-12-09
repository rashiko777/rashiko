/**
 * The order status page keeps the order id and its secret in the URL fragment (after #).
 * Browsers never send the fragment to any server, so the secret stays out of server logs.
 */
export function statusUrl(orderId: string, token: string): string {
  return `/order/status#${orderId}.${token}`;
}

export function parseStatusFragment(hash: string): { orderId: string; token: string } | null {
  const match = /^#?([0-9a-f-]{36})\.([A-Za-z0-9_-]{20,128})$/.exec(hash);
  return match ? { orderId: match[1], token: match[2] } : null;
}
