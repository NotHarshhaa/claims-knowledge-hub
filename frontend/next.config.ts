import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  // start.py serves the app this way, so keep the badge off the page. Errors still show.
  devIndicators: false,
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
