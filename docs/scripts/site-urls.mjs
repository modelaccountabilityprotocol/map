// Production and dev URLs of the two sites. `astro dev` reads .env.development,
// which points each site at the other one's local dev server, so links between
// openaccountability.ai and modelaccountabilityprotocol.io work locally.
// The same file lives in both repos; keep them in step.
import { loadEnv } from 'vite';

export const PROD = {
  oa: 'https://openaccountability.ai',
  map: 'https://modelaccountabilityprotocol.io',
};

export function siteUrls() {
  const mode = process.argv.includes('dev') ? 'development' : 'production';
  const env = loadEnv(mode, process.cwd(), 'PUBLIC_');
  return {
    oa: (env.PUBLIC_OA_URL || PROD.oa).replace(/\/$/, ''),
    map: (env.PUBLIC_MAP_URL || PROD.map).replace(/\/$/, ''),
  };
}

// Remark plugin: rewrite production links to the other site in Markdown
// content to the current URLs (a no-op in production).
export function remarkSiteLinks(urls) {
  const pairs = Object.entries(PROD)
    .filter(([k, prod]) => urls[k] !== prod)
    .map(([k, prod]) => [prod, urls[k]]);
  return () => (tree) => {
    if (!pairs.length) return;
    const walk = (node) => {
      if ((node.type === 'link' || node.type === 'definition') && typeof node.url === 'string') {
        for (const [from, to] of pairs) {
          if (node.url === from || node.url.startsWith(from + '/') || node.url.startsWith(from + '#')) {
            node.url = to + node.url.slice(from.length);
          }
        }
      }
      (node.children || []).forEach(walk);
    };
    walk(tree);
  };
}
