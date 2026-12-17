/** @type {import('next').NextConfig} */
const backendInternalUrl = (process.env.BACKEND_INTERNAL_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

const nextConfig = {
  output: "standalone",
  images: {
    unoptimized: true,
  },
  async rewrites() {
    return [
      { source: "/api/v1/:path*", destination: `${backendInternalUrl}/api/v1/:path*` },
      { source: "/health", destination: `${backendInternalUrl}/health` },
      { source: "/ready", destination: `${backendInternalUrl}/ready` },
    ];
  },
};

export default nextConfig;
