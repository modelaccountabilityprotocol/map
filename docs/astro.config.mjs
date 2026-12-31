import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import starlightSidebarTopics from 'starlight-sidebar-topics';
import { TOPICS } from './src/tabs.mjs';
import { PROD } from './scripts/site-urls.mjs';


const GITHUB = 'https://github.com/modelaccountabilityprotocol';

export default defineConfig({
  site: PROD.map,
  // strictPort: fail if the port is taken instead of moving to the next one, so the
  // cross-site links in .env.development always point at the right server.
  vite: { server: { strictPort: true } },
  server: { port: 4321 },
  trailingSlash: 'ignore',
  redirects: {
    '/specification/latest': '/specification/0.2/',
    '/spec': '/specification/0.2/',
    // MAP 0.2 was published as a draft at /specification/draft/ until its release.
    '/specification/draft': '/specification/0.2/',
    '/specification/draft/spec': '/specification/0.2/spec/',
    '/specification/0.1/changelog': '/specification/0.2/changelog/',
    // MAP 0.1 left main on Dec 30, 2026; it is kept at the validator-v0.1.0 tag.
    '/specification/0.1': 'https://github.com/modelaccountabilityprotocol/map/tree/validator-v0.1.0',
    '/specification/0.1/record': 'https://github.com/modelaccountabilityprotocol/map/blob/validator-v0.1.0/SPEC.md',
    '/docs/getting-started/intro': '/',
    '/docs/develop/add-a-gate': '/docs/develop/add-map-to-an-agent/',
  },
  integrations: [
    starlight({
      title: 'Model Accountability Protocol',
      description: 'MAP is an open standard for proving what an AI agent was allowed to do, and what it did.',
      logo: { src: './src/assets/mark.svg' },
      social: [{ icon: 'github', label: 'GitHub', href: GITHUB }],
      editLink: { baseUrl: `${GITHUB}/map/edit/main/docs/` },
      customCss: [
        // Same fonts as openaccountability.ai (Dec 9, 2026), served with the site.
        '@fontsource-variable/inter/wght.css',
        '@fontsource-variable/inter/wght-italic.css',
        '@fontsource-variable/inter-tight/wght.css',
        '@fontsource-variable/jetbrains-mono/wght.css',
        './src/styles/custom.css',
      ],
      components: { Header: './src/components/Header.astro', Footer: './src/components/Footer.astro' },
      plugins: [starlightSidebarTopics(TOPICS.map(({ id, ...t }) => ({ id, ...t })))],
    }),
  ],
});
