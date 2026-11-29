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

Licence: prose CC-BY-4.0, code Apache-2.0.
