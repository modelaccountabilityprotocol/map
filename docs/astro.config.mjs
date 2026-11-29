import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

const GITHUB = 'https://github.com/modelaccountabilityprotocol';

export default defineConfig({
  site: 'https://modelaccountabilityprotocol.io',
  trailingSlash: 'ignore',
  redirects: {
    '/specification/latest': '/specification/0.1/',
    '/spec': '/specification/0.1/',
  },
  integrations: [
    starlight({
      title: 'Model Accountability Protocol',
      description:
        'MAP is an open standard for proving what an AI agent was allowed to do, and what it did.',
      logo: { src: './src/assets/mark.svg', replacesTitle: false },
      social: [{ icon: 'github', label: 'GitHub', href: GITHUB }],
      editLink: { baseUrl: `${GITHUB}/site/edit/main/` },
      customCss: ['./src/styles/custom.css'],
      lastUpdated: false,
      sidebar: [
        {
          label: 'Getting started',
          items: ['docs/getting-started/intro', 'docs/getting-started/quickstart'],
        },
        { label: 'Learn', items: [{ autogenerate: { directory: 'docs/learn' } }] },
        { label: 'Develop', items: [{ autogenerate: { directory: 'docs/develop' } }] },
        { label: 'Tools', items: [{ autogenerate: { directory: 'docs/tools' } }] },
        { label: 'SDKs', items: ['docs/sdk'] },
        {
          label: 'Specification',
          items: [
            { label: '0.1 (latest release)', items: ['specification/0.1', 'specification/0.1/record', 'specification/0.1/changelog'] },
            { label: 'Draft', items: [{ autogenerate: { directory: 'specification/draft' } }] },
          ],
        },
        { label: 'Extensions', items: [{ autogenerate: { directory: 'extensions' } }] },
        { label: 'Proposals', items: [{ autogenerate: { directory: 'proposals' } }] },
        { label: 'Community', items: [{ autogenerate: { directory: 'community' } }], collapsed: true },
      ],
    }),
  ],
});
