// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// Change `site` once you have a real domain (used for RSS + sitemap links).
export default defineConfig({
  site: 'https://tech-calorie.pages.dev',
  integrations: [sitemap()],
});
