// O navegador só fala com o próprio front: /api/* é repassado ao back-end pela rede do Compose.
// Para rodar fora do Docker: API_URL=http://localhost:8000 npm run dev
const API_URL = process.env.API_URL ?? "http://backend:8000";

const nextConfig = {
  output: "standalone",
  poweredByHeader: false,
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
        ],
      },
    ];
  },
};

export default nextConfig;
