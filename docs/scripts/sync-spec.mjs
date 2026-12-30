// Copies the normative text and schemas from the repo root (one level up) into
// the site, so the spec has one source. Override the location with MAP_SPEC_DIR.
import { cpSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, posix, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const site = resolve(here, '..');
const spec = resolve(process.env.MAP_SPEC_DIR ?? join(site, '..'));
const REPO = 'https://github.com/modelaccountabilityprotocol/map/blob/main';

if (!existsSync(join(spec, 'SPEC.md'))) {
  console.error(`sync-spec: no SPEC.md in ${spec}. Run from docs/ inside the map repo, or set MAP_SPEC_DIR.`);
  process.exit(1);
}

// Relative links in the spec point at files in the repo; send them to GitHub.
function relink(md, fromFile) {
  return md.replace(/\]\((?!https?:|#|mailto:)([^)\s]+)\)/g, (_m, target) => {
    const [path, hash = ''] = target.split('#');
    const full = posix.normalize(posix.join(posix.dirname(fromFile), path));
    return `](${REPO}/${full}${hash ? '#' + hash : ''})`;
  });
}

function page(srcRel, outRel, title, description, { slug, order } = {}) {
  let md = readFileSync(join(spec, srcRel), 'utf8');
  md = md.replace(/^# .*\n+/, ''); // Starlight renders the title.
  md = relink(md, srcRel);
  const extra = (slug ? `slug: ${slug}\n` : '') + (order ? `sidebar:\n  order: ${order}\n` : '');
  const fm = `---\ntitle: ${JSON.stringify(title)}\ndescription: ${JSON.stringify(description)}\neditUrl: false\n${extra}---\n\n`;
  const note = `:::note[Generated]\nThis page is copied from [\`${srcRel}\`](${REPO}/${srcRel}). Edit it there.\n:::\n\n`;
  const out = join(site, outRel);
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, fm + note + md);
}

page('SPEC-0.1.md', 'src/content/docs/specification/0.1/record.md', 'Records and events',
  'MAP v0.1: the record that scores a model output against its sources, and the event stream.',
  { slug: 'specification/0.1/record', order: 1 });
page('SPEC.md', 'src/content/docs/specification/0.2/spec.md', 'MAP 0.2',
  'The record of an agent\'s steps: answer evidence, calls, outcomes, mandates and the authority chain.',
  { slug: 'specification/0.2/spec', order: 1 });
page('CHANGELOG.md', 'src/content/docs/specification/0.2/changelog.md', 'Changelog',
  'Changes to the MAP specification, newest first.',
  { slug: 'specification/0.2/changelog', order: 9 });
page('bindings/content-telemetry/README.md', 'src/content/docs/extensions/content-telemetry.md',
  'Content Telemetry binding', 'How MAP records and events map onto Content Telemetry 1.0.');
page('otel/attributes.md', 'src/content/docs/extensions/opentelemetry.md', 'OpenTelemetry attributes',
  'MAP attributes for OpenTelemetry spans.');

// Schemas are served at the URLs in their $id. 0.2 is also served at /schemas/draft/, where it was published
// before its release, so links to the draft keep working.
cpSync(join(spec, 'schemas'), join(site, 'public', 'schemas'), { recursive: true });
cpSync(join(spec, 'schemas', '0.2'), join(site, 'public', 'schemas', 'draft'), { recursive: true });
console.log(`sync-spec: copied from ${spec}`);
