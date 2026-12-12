// Social preview cards (1200×630 PNG) and app icons, drawn at build time with satori + resvg.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import satori from 'satori';
import { Resvg } from '@resvg/resvg-js';
import { SITE } from '../site.config';

const PAPER = '#f4efe3';
const INK = '#14361f';
const ACCENT = '#e2a72e';

const font = (pkg: string, file: string) => readFileSync(join(process.cwd(), 'node_modules', pkg, 'files', file));
let fonts: { name: string; data: Buffer; weight: 500 | 800 | 900; style: 'normal' }[] | undefined;
function loadFonts() {
  fonts ??= [
    { name: 'Archivo', data: font('@fontsource/archivo', 'archivo-latin-800-normal.woff'), weight: 800, style: 'normal' },
    { name: 'Archivo', data: font('@fontsource/archivo', 'archivo-latin-900-normal.woff'), weight: 900, style: 'normal' },
    { name: 'Plex', data: font('@fontsource/ibm-plex-mono', 'ibm-plex-mono-latin-500-normal.woff'), weight: 500, style: 'normal' },
  ];
  return fonts;
}

// Tiny element helper: satori takes React-like objects, no JSX needed.
type Node = { type: string; props: Record<string, unknown> };
const h = (type: string, style: Record<string, unknown>, ...children: (Node | string)[]): Node => ({
  type,
  props: { style: { display: 'flex', ...style }, children: children.length === 1 ? children[0] : children },
});

const wordmark = (size: number) =>
  h(
    'div',
    { fontFamily: 'Archivo', fontWeight: 900, fontSize: size, color: INK, letterSpacing: -2, lineHeight: 1 },
    SITE.wordmark[0],
    h('span', { color: ACCENT }, '/'),
    SITE.wordmark[1],
  );

async function png(node: Node, width: number, height: number): Promise<Uint8Array> {
  const svg = await satori(node as never, { width, height, fonts: loadFonts() });
  return new Uint8Array(new Resvg(svg).render().asPng());
}

export interface CardInput {
  kicker?: string; // e.g. "No. 001 · 12 Dec 2026"
  title: string;
  footer?: string; // e.g. "20 funding rounds · AI · Startups · Policy"
}

export function card({ kicker, title, footer }: CardInput): Promise<Uint8Array> {
  const size = title.length > 90 ? 54 : title.length > 60 ? 64 : 76;
  const W = 1200, H = 630, PAD = 64, INNER = W - 2 * PAD;
  return png(
    h(
      'div',
      { width: W, height: H, background: PAPER, flexDirection: 'column' },
      h(
        'div',
        {
          width: INNER, margin: `52px ${PAD}px 0`, justifyContent: 'space-between', alignItems: 'flex-end',
          borderBottom: `3px solid ${INK}`, paddingBottom: 18,
        },
        wordmark(58),
        h('div', { fontFamily: 'Plex', fontSize: 22, color: INK, letterSpacing: 1 }, (kicker ?? SITE.schedule).toUpperCase()),
      ),
      h(
        'div',
        { width: INNER, margin: `0 ${PAD}px`, flexGrow: 1, alignItems: 'center' },
        h(
          'div',
          {
            display: 'block', width: INNER, fontFamily: 'Archivo', fontWeight: 800, fontSize: size,
            lineHeight: 1.05, letterSpacing: -1.5, color: INK,
          },
          title,
        ),
      ),
      h(
        'div',
        {
          width: W, height: 76, padding: `0 ${PAD}px`, boxSizing: 'border-box', background: INK, alignItems: 'center',
          justifyContent: 'space-between', fontFamily: 'Plex', fontSize: 22, letterSpacing: 1, color: PAPER,
        },
        h('span', {}, (footer ?? SITE.tagline).toUpperCase()),
        h('span', { color: ACCENT }, 'FREE TO READ'),
      ),
    ),
    W,
    H,
  );
}

export function icon(size: number): Promise<Uint8Array> {
  return png(
    h(
      'div',
      {
        width: '100%',
        height: '100%',
        background: INK,
        alignItems: 'center',
        justifyContent: 'center',
        fontFamily: 'Archivo',
        fontWeight: 900,
        fontSize: size * 0.46,
        color: PAPER,
        letterSpacing: -size * 0.02,
      },
      'T',
      h('span', { color: ACCENT }, '/'),
      'C',
    ),
    size,
    size,
  );
}
