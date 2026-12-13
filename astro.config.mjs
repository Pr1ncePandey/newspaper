// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// Change `site` once you have a real domain (used for RSS + sitemap links).
export default defineConfig({
  site: 'https://newspaper-e6b.pages.dev',
  integrations: [sitemap()],
});
