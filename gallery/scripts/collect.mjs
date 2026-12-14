// Copies each project's README, images and STLs into public/prints with a manifest.
// Only files git would publish are included, so ignored third-party models never ship.
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const app = join(dirname(fileURLToPath(import.meta.url)), '..');
const repo = join(app, '..');
const out = join(app, 'public', 'prints');

const files = execFileSync('git', ['ls-files', '-z', '--cached', '--others', '--exclude-standard'], { cwd: repo })
  .toString().split('\0').filter((f) => f && existsSync(join(repo, f)));

rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });

const copy = (file) => {
  mkdirSync(dirname(join(out, file)), { recursive: true });
  copyFileSync(join(repo, file), join(out, file));
};

const ids = files.filter((f) => /^[^/]+\/README\.md$/.test(f)).map((f) => f.split('/')[0]).filter((id) => id !== 'gallery');

const projects = ids.sort().map((id) => {
  const own = files.filter((f) => f.startsWith(`${id}/`));
  const readme = readFileSync(join(repo, id, 'README.md'), 'utf8');
  const title = readme.match(/^# (.+)$/m)?.[1] ?? id;
  const summary = readme.replace(/^# .+$/m, '').trim().split(/\n\s*\n/)[0].replace(/\s+/g, ' ')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replace(/[`*]/g, '');
  const images = own.filter((f) => /\.(png|jpe?g|webp)$/i.test(f));
  const models = own.filter((f) => /\.stl$/i.test(f)).map((path) => ({ path, size: statSync(join(repo, path)).size }));
  [...images, ...models.map((m) => m.path)].forEach(copy);
  const cover = images.find((f) => f === `${id}/images/cover.png`) ?? images.find((f) => f.endsWith('/lineup.png')) ?? images[0];
  return { id, title, summary, readme, cover, images, models: models.sort((a, b) => a.path.localeCompare(b.path, 'en', { numeric: true })) };
});

writeFileSync(join(out, 'manifest.json'), JSON.stringify({ repo: 'https://github.com/mozabes/3d-prints', projects }));
console.log(projects.map((p) => `${p.id}: ${p.models.length} models, ${p.images.length} images`).join('\n'));
