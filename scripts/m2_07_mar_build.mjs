import { execFileSync } from 'node:child_process';
import { mkdirSync, readFileSync, readdirSync, realpathSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { digest } from './m2_07_candidate_evidence.mjs';

export const fixture = fileURLToPath(new URL('./fixtures/m2-07-mar/', import.meta.url));
export const shapes = {
  'plain-single': 'plain.html',
  'plain-directory': 'plain/index.html',
  'enhanced-single': 'enhanced.html',
  'enhanced-directory': 'enhanced/index.html',
};

export function tree(root, prefix = '') {
  return readdirSync(join(root, prefix), { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))
    .flatMap((entry) => {
      const name = join(prefix, entry.name);
      if (entry.isDirectory()) return tree(root, name);
      const bytes = readFileSync(join(root, name));
      return [{ name, size: bytes.length, sha256: digest(bytes) }];
    });
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [binary, destination] = process.argv.slice(2);
  if (!binary || !destination) throw new Error('Usage: node scripts/m2_07_mar_build.mjs /path/to/installed/learning-toolkit /path/to/new/output');
  const toolkit = realpathSync(binary);
  const root = resolve(destination);
  mkdirSync(root);
  const run = (args) => {
    const text = execFileSync(toolkit, args, { encoding: 'utf8' });
    console.log(JSON.stringify({ args, stdout: text }));
    return text;
  };
  const cli = { binary: toolkit, sha256: digest(readFileSync(toolkit)), version: run(['--version']), help: run(['--help']) };
  const source = join(fixture, 'index.md');
  const render = ['--render', join(fixture, 'render.json')];
  const commands = [];
  for (const [shape, entry] of Object.entries(shapes)) {
    const configured = shape.startsWith('enhanced') ? render : [];
    const directory = shape.endsWith('directory');
    const output = join(root, directory ? entry.split('/')[0] : entry);
    const mode = directory ? ['--mode', 'directory'] : [];
    for (const argv of [['check', source, ...configured, ...mode], ['build', source, ...configured, ...mode, '-o', output]]) {
      commands.push(argv);
      run(argv);
    }
  }
  const manifest = { scope: 'MAR M2-07-B synthetic candidate', cli, commands, inputs: tree(fixture), outputs: tree(root) };
  writeFileSync(join(root, 'candidate-build.json'), JSON.stringify(manifest, null, 2) + '\n', { flag: 'wx' });
}
