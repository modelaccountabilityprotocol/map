import { getCollection } from 'astro:content';

// An index for language models, in the llms.txt convention.
export async function GET() {
  const docs = (await getCollection('docs')).sort((a, b) => a.id.localeCompare(b.id));
  const site = 'https://modelaccountabilityprotocol.io';
  const lines = [
    '# Model Accountability Protocol (MAP)',
    '',
    '> An open standard for proving what an AI agent was allowed to do, and what it did.',
    '',
    ...docs.map((d) => `- [${d.data.title}](${site}/${d.id === 'index' ? '' : d.id + '/'}): ${d.data.description ?? ''}`),
    '',
  ];
  return new Response(lines.join('\n'), { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
}
