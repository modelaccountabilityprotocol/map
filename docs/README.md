# modelaccountabilityprotocol.io

Docs and specification site for the Model Accountability Protocol (MAP). Astro + Starlight, static output.

The normative text and schemas live in [`map-spec`](https://github.com/modelaccountabilityprotocol/map-spec) and are
copied in at build time by `scripts/sync-spec.mjs`, so clone it next to this repo:

```
modelaccountabilityprotocol/
  map-spec/
  site/        <- this repo
```

```bash
npm install
npm run dev      # syncs from ../map-spec, then http://localhost:4321
npm run build    # static site in dist/
```

Set `MAP_SPEC_DIR` to use a map-spec checkout elsewhere. Generated files are git-ignored (see `.gitignore`).

Layout follows modelcontextprotocol.io: Getting started, Learn, Develop, Tools, SDKs, Specification (per version plus
`draft`), Extensions, Proposals, Community. `/llms.txt` lists every page.

## Deploy (Cloudflare)

Workers static assets, as for openaccountability.ai (`wrangler.jsonc`). One-time:

1. Add `modelaccountabilityprotocol.io` to Cloudflare as a zone; point the registrar's nameservers at Cloudflare.
2. Cloudflare dashboard → Workers & Pages → Create → import this repo. The build needs `map-spec` beside it: set the
   build command to `git clone --depth 1 https://github.com/modelaccountabilityprotocol/map-spec ../map-spec && npm run build`
   (map-spec must be public, or use a deploy key), deploy command `npx wrangler deploy`.
3. Attach the custom domain to the Worker; redirect `www` to the apex.

Manual deploy from a checkout with map-spec beside it: `npm run deploy` (needs `npx wrangler login` once).

## Analytics and security headers

- **Analytics: Cloudflare Web Analytics** (decided Dec 13, 2026): cookieless, no consent banner. With the site
  proxied through Cloudflare, turn it on in the dashboard (Web Analytics → Add a site → the hostname; automatic
  setup): Cloudflare injects the beacon and it reports to this site's `/cdn-cgi/rum`. Nothing in the repo holds a token.
- **Content-Security-Policy**: `scripts/csp.mjs` runs after `astro build` and writes the policy into `dist/_headers`.
  Inline scripts are allowed by their SHA-256, computed from the built pages, so the policy follows the pages. It
  allows the Web Analytics beacon (`static.cloudflareinsights.com`, `cloudflareinsights.com`). Checked Dec 14, 2026
  in Chrome on every page of both sites with the beacon tag added: no violations; docs search and the receipt check
  work.
- Other headers (`nosniff`, `Referrer-Policy`, `X-Frame-Options`, `Permissions-Policy`) are in `public/_headers`.

Licence: prose CC-BY-4.0, code Apache-2.0.
