import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const projectsDir = path.join(root, 'public', 'projects');
const targets = [
  ['https://cdn.kmjournal.net/news/photo/202509/3974_7639_1237.jpg', 'slw_kmj_booth.jpg'],
  ['https://cdn.kmjournal.net/news/photo/202509/3974_7641_178.jpg', 'slw_kmj_hmd.jpg'],
];

const replacements = [];
for (const [url, filename] of targets) {
  const res = await fetch(url, { headers: { 'User-Agent': 'Mozilla/5.0' } });
  if (!res.ok) throw new Error(`Failed ${url}: ${res.status}`);
  const buf = Buffer.from(await res.arrayBuffer());
  fs.writeFileSync(path.join(projectsDir, filename), buf);
  replacements.push([url, `/projects/${filename}`]);
  console.log(`[OK] ${filename} (${Math.round(buf.length / 1024)} KB)`);
}

for (const file of ['projects.json', 'index.html']) {
  const filePath = path.join(root, file);
  let text = fs.readFileSync(filePath, 'utf8');
  for (const [oldUrl, localPath] of replacements) {
    text = text.replaceAll(oldUrl, localPath);
  }
  fs.writeFileSync(filePath, text, 'utf8');
  console.log(`[OK] Updated ${file}`);
}
