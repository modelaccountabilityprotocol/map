// Top tabs. Each tab is one sidebar topic (starlight-sidebar-topics); the
// header shows them as tabs, like modelcontextprotocol.io.
const auto = (directory) => [{ autogenerate: { directory } }];

export const TOPICS = [
  {
    id: 'docs',
    label: 'Documentation',
    link: '/',
    icon: 'open-book',
    items: [
      { label: 'Getting started', items: [{ label: 'Introduction', link: '/' }, 'docs/getting-started/see-it', 'docs/getting-started/quickstart', 'docs/getting-started/status'] },
      { label: 'Learn', items: auto('docs/learn') },
      { label: 'Develop', items: auto('docs/develop') },
      { label: 'Tools', items: auto('docs/tools') },
      { label: 'SDKs', link: '/docs/sdk/' },
    ],
  },
  {
    id: 'spec',
    label: 'Specification',
    link: '/specification/0.2/',
    icon: 'document',
    items: [
      { label: 'Version 0.2 (latest)', items: auto('specification/0.2') },
      { label: 'Version 0.1', items: ['specification/0.1', 'specification/0.1/record'] },
      { label: 'Extensions', items: auto('extensions') },
    ],
  },
  {
    id: 'community',
    label: 'Community',
    link: '/community/governance/',
    icon: 'comment',
    items: [
      { label: 'Community', items: auto('community') },
      { label: 'Proposals', items: auto('proposals') },
    ],
  },
];

// Path prefixes that belong to each tab, for the header's active state.
export const TAB_PREFIXES = {
  docs: ['/docs/'],
  spec: ['/specification/', '/extensions/'],
  community: ['/community/', '/proposals/'],
};
