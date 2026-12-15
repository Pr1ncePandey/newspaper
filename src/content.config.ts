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
      // "The 60-second issue": about 5 one-line bullets covering the whole issue (inline Markdown allowed).
      tldr: z.array(z.string()).optional(),
      // "The Week in Numbers" band: up to 5 figures taken from this issue's own reporting.
      // Left out: the band shows the round count and the largest round instead.
      numbers: z
        .array(z.object({ value: z.coerce.string(), label: z.string(), note: z.string().optional() }))
        .max(5)
        .optional(),
      // Override the coverage window shown in the dateline, e.g. "Mon 7 – Sat 12 Dec". By default it
      // runs from the previous issue's date to the day before this one.
      covers: z.string().optional(),
      // Optional picture for The Lead: a file in src/content/issues/images/ given as a relative path
      // (image: ./images/2026-12-15-lead.webp) or an https URL from an official source. See CLAUDE.md.
      image: z.union([z.string().url(), image()]).optional(),
      imageAlt: z.string().optional(),
      imageCredit: z.string().optional(), // e.g. "Photo: Jane Doe / Unsplash"
    }),
});

export const collections = { issues };
