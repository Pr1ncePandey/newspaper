import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const issues = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/issues' }),
  schema: ({ image }) =>
    z.object({
      issue: z.number().int().positive(),
      date: z.coerce.date(),
      title: z.string(), // headline of The Lead
      summary: z.string(), // 1–2 sentences, used on archive + RSS + social previews
      draft: z.boolean().default(false),
      // Optional picture for The Lead. Put the file in src/content/issues/images/ and give a
      // relative path, e.g. image: ./images/2026-12-15.jpg. Use only your own or free-licence photos.
      image: image().optional(),
      imageAlt: z.string().optional(),
      imageCredit: z.string().optional(), // e.g. "Photo: Jane Doe / Unsplash"
    }),
});

export const collections = { issues };
