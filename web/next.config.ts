import type { NextConfig } from "next";

// Where the FastAPI server listens. Server-side only (not exposed to the browser). The /api
// forwarding below is fixed when the site is built, so the production image sets it at build time.
const API_ORIGIN = process.env.API_ORIGIN ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // The browser tests build into their own folder so they can run while `make dev` is running.
  distDir: process.env.NEXT_DIST_DIR ?? ".next",
  // The production image (deploy/web.Dockerfile) ships only the files the server needs.
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
  cacheComponents: true,
  partialPrefetching: true,
  reactCompiler: true,
  poweredByHeader: false,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // The admin pages moved under /dashboard; old bookmarks still work (sign-in stays at /admin/sign-in).
  async redirects() {
    return [
      { source: "/admin", destination: "/dashboard/rules", permanent: false },
      { source: "/admin/analytics", destination: "/dashboard", permanent: false },
      { source: "/admin/:section(rule|orders|order|releases)/:rest*", destination: "/dashboard/:section/:rest*", permanent: false },
    ];
  },
  // The browser talks to /api on this site; we forward it to the API server.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_ORIGIN}/api/:path*` }];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Frame-Options", value: "DENY" },
          // Location only for this site itself (the "Use my location" button), never for embedded content.
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(self)" },
        ],
      },
    ];
  },
};

export default nextConfig;
