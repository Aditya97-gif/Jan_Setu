/** @type {import('next').NextConfig} */
module.exports = {
  output: "standalone",
  devIndicators: false,
  async rewrites() {
    const api = process.env.API_ORIGIN || "http://127.0.0.1:8000";
    return [{ source: "/backend/:path*", destination: api + "/:path*" }];
  },
};
