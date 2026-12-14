// Adds the Content-Security-Policy to dist/_headers after `astro build` (Dec 14, 2026).
//
// Inline scripts are allowed by their SHA-256, computed from the built pages, so the policy needs no
// 'unsafe-inline' for scripts and stays correct when the pages change. Styles keep 'unsafe-inline' (the
// pages use style attributes, which hashes don't cover). Cloudflare Web Analytics is allowed: its beacon
// loads from static.cloudflareinsights.com and reports to this site's /cdn-cgi/rum (automatic setup) or to
// cloudflareinsights.com (snippet).
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';

const dist = new URL('../dist/', import.meta.url).pathname;
const EXTRA = (process.env.CSP_EXTRA_SCRIPT_SRC || '').split(/\s+/).filter(Boolean);
// Pagefind (the docs search) runs WebAssembly in a same-origin worker; set CSP_WASM=1 for sites that use it.
const WASM = process.env.CSP_WASM === '1';

function* html(dir) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) yield* html(p);
    else if (name.endsWith('.html')) yield p;
  }
}

const hashes = new Set();
const re = /<script\b([^>]*)>([\s\S]*?)<\/script>/g;
for (const file of html(dist)) {
  const text = readFileSync(file, 'utf8');
  for (const [, attrs, body] of text.matchAll(re)) {
    if (/\bsrc=/.test(attrs) || !body.trim()) continue;
    const type = (attrs.match(/\btype="([^"]+)"/) || [])[1];
    if (type && /json/.test(type)) continue; // data, not script
    hashes.add(`'sha256-${createHash('sha256').update(body, 'utf8').digest('base64')}'`);
  }
}

const csp = [
  "default-src 'self'",
  ['script-src', "'self'", ...(WASM ? ["'wasm-unsafe-eval'"] : []), ...[...hashes].sort(),
    'https://static.cloudflareinsights.com', ...EXTRA].join(' '),
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data:",
  "font-src 'self' data:",
  "connect-src 'self' https://cloudflareinsights.com",
  ...(WASM ? ["worker-src 'self'"] : []),
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
  'upgrade-insecure-requests',
].join('; ');

const path = join(dist, '_headers');
let headers = existsSync(path) ? readFileSync(path, 'utf8') : '/*\n';
headers = headers.replace(/^[ \t]*Content-Security-Policy:.*\n/gm, ''); // idempotent
if (!/^\/\*\s*$/m.test(headers)) headers = '/*\n' + headers;
headers = headers.replace(/^(\/\*\s*\n)/m, `$1  Content-Security-Policy: ${csp}\n`);
writeFileSync(path, headers);
console.log(`csp: ${hashes.size} inline script hash(es) -> dist/_headers`);
