import { defineConfig } from 'astro/config';
import mdx from '@astrojs/mdx';
import react from '@astrojs/react';
import sitemap from '@astrojs/sitemap';
import tailwindcss from '@tailwindcss/vite';
import AstroPWA from '@vite-pwa/astro';
import rehypeExternalLinks from 'rehype-external-links';
import { readFileSync } from 'node:fs';
const SITE = 'https://yomxxx.com';

// noindex 名单（由 scripts/score-posts.py 生成）：这些页面不进 sitemap
const NOINDEX = new Set(
  JSON.parse(readFileSync(new URL('./src/data/noindex.json', import.meta.url), 'utf-8')).noindex,
);

export default defineConfig({
  site: SITE,
  trailingSlash: 'never',
  build: {
    format: 'file',
  },
  prefetch: {
    prefetchAll: false,
    defaultStrategy: 'hover',
  },
  integrations: [
    mdx(),
    react(),
    AstroPWA({
      registerType: 'autoUpdate',
      manifest: false,
      workbox: {
        // 只 precache 静态资源，绝不碰 HTML
        globPatterns: ['**/*.{js,css,woff2}'],
        // 不缓存 HTML — 始终走网络，杜绝页面闪动
        navigateFallback: null,
        runtimeCaching: [
          {
            urlPattern: /\/_astro\/.*\.(js|css)$/,
            handler: 'CacheFirst',
            options: {
              cacheName: 'static-assets',
              expiration: { maxEntries: 200, maxAgeSeconds: 365 * 24 * 60 * 60 },
            },
          },
          {
            urlPattern: /\/fonts\/.*\.woff2$/,
            handler: 'CacheFirst',
            options: {
              cacheName: 'font-cache',
              expiration: { maxEntries: 10, maxAgeSeconds: 365 * 24 * 60 * 60 },
            },
          },
          {
            urlPattern: /\.(?:png|jpg|jpeg|svg|gif|webp|avif|ico)$/,
            handler: 'StaleWhileRevalidate',
            options: {
              cacheName: 'image-cache',
              expiration: { maxEntries: 100, maxAgeSeconds: 30 * 24 * 60 * 60 },
            },
          },
        ],
      },
      devOptions: { enabled: false },
    }),
    sitemap({
      changefreq: 'weekly',
      priority: 0.7,
      filter: (page) => {
        if (page.includes('/404') || page.includes('/tag/') || page.includes('/year/')) return false;
        const m = page.match(/\/posts\/([^/]+)\/?$/);
        if (m && NOINDEX.has(decodeURIComponent(m[1]))) return false;
        return true;
      },
      serialize(item) {
        const isPostDetail = /\/posts\/[^/]+$/.test(item.url) && !item.url.endsWith('/posts');
        const isHome = item.url === SITE || item.url === `${SITE}/`;
        if (isPostDetail) return { ...item, lastmod: new Date().toISOString(), priority: 0.9, changefreq: 'monthly' };
        if (isHome) return { ...item, lastmod: new Date().toISOString(), priority: 1.0, changefreq: 'daily' };
        return { ...item, lastmod: new Date().toISOString() };
      },
    }),
  ],
  vite: {
    plugins: [tailwindcss()],
  },
  markdown: {
    shikiConfig: {
      theme: 'github-dark-dimmed',
      wrap: true,
    },
    rehypePlugins: [
      [rehypeExternalLinks, { target: '_blank', rel: ['nofollow', 'noopener', 'noreferrer'] }],
    ],
  },
});
