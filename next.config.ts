import type { NextConfig } from 'next'

const nextConfig: NextConfig = {
  // ספריית החקיקה והמאמת של הסקיל נקראים מהדיסק בזמן ריצה — לכלול אותם בפריסה
  outputFileTracingIncludes: {
    '/api/statute': ['./skills/israeli-tax-solver/sources/laws/**'],
    '/api/agent/**': ['./skills/israeli-tax-solver/sources/laws/**'],
    '/api/verify': ['./skills/israeli-tax-solver/scripts/**', './skills/israeli-tax-solver/sources/**'],
  },
  experimental: {
    serverActions: {
      bodySizeLimit: '10mb',
    },
  },
  async headers() {
    return [
      {
        source: '/(.*)',
        headers: [
          { key: 'X-Frame-Options', value: 'DENY' },
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
          {
            key: 'Content-Security-Policy',
            value: [
              "default-src 'self'",
              "script-src 'self' 'unsafe-eval' 'unsafe-inline' https://cdn.tailwindcss.com https://cdn.jsdelivr.net https://cdnjs.cloudflare.com",
              "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
              "font-src 'self' https://fonts.gstatic.com",
              "img-src 'self' data: blob:",
              "connect-src 'self' https://*.supabase.co https://*.upstash.io",
              "worker-src 'self' blob: https://cdnjs.cloudflare.com",
              "media-src 'self' blob:",
            ].join('; '),
          },
        ],
      },
      {
        source: '/api/(.*)',
        headers: [
          { key: 'Access-Control-Allow-Origin', value: process.env.NEXT_PUBLIC_APP_URL || 'http://localhost:3000' },
          { key: 'Access-Control-Allow-Methods', value: 'GET, POST, OPTIONS' },
          { key: 'Access-Control-Allow-Headers', value: 'Content-Type, Authorization' },
        ],
      },
    ]
  },
}

export default nextConfig
