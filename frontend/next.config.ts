import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  // start.py serves the app this way, so keep the badge off the page. Errors still show.
  devIndicators: false,
  headers: async () => [
    {
      source: "/:path*",
      headers: [
        // No other site may show these pages inside its own, or learn claim numbers from links.
        { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Referrer-Policy", value: "same-origin" },
      ],
    },
  ],
  experimental: {
    serverActions: {
      // Evidence uploads go through a server action. The API accepts files up to 10 MB.
      bodySizeLimit: "11mb",
    },
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
