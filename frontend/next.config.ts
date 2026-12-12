import type { NextConfig } from "next";

const apiUrl = process.env.NEXT_PUBLIC_API_URL?.trim();

if (process.env.NODE_ENV === "production" && !apiUrl) {
  throw new Error("NEXT_PUBLIC_API_URL must be configured for production builds.");
}

if (process.env.VERCEL === "1" && apiUrl) {
  const parsedApiUrl = new URL(apiUrl);
  if (
    parsedApiUrl.protocol !== "https:" ||
    ["localhost", "127.0.0.1", "::1"].includes(parsedApiUrl.hostname)
  ) {
    throw new Error("NEXT_PUBLIC_API_URL must be a public HTTPS URL on Vercel.");
  }
}

const nextConfig: NextConfig = {
  reactStrictMode: true,
};

export default nextConfig;
