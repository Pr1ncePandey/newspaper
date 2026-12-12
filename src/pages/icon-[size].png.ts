// App icons for the web manifest and iOS home screen: /icon-180.png, /icon-192.png, /icon-512.png.
import type { APIRoute } from 'astro';
import { icon } from '../lib/og';

export function getStaticPaths() {
  return [180, 192, 512].map((size) => ({ params: { size: String(size) } }));
}

export const GET: APIRoute = async ({ params }) =>
  new Response(await icon(Number(params.size)), { headers: { 'Content-Type': 'image/png' } });
