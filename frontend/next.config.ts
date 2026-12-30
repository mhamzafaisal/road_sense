import type { NextConfig } from "next";

const backend = "http://127.0.0.1:8000";

const config: NextConfig = {
  // detection plus the agent can take more than the default 30 seconds
  experimental: { proxyTimeout: 120_000 },
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${backend}/api/:path*` },
      { source: "/uploads/:path*", destination: `${backend}/uploads/:path*` },
    ];
  },
};

export default config;
