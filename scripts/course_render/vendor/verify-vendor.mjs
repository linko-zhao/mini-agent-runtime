import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { basename } from 'node:path';

const [lockPath, archivePath] = process.argv.slice(2);
assert(process.argv.length === 4, 'Usage: node verify-vendor.mjs <vendor-lock.json> <archive.zip>');

const { version, releaseUrl, sha256 } = JSON.parse(await readFile(lockPath, 'utf8'));
assert(typeof version === 'string' && /^\d+\.\d+\.\d+(?:-[\w.-]+)?$/.test(version), 'Invalid release version');
assert.equal(releaseUrl, `https://github.com/linko-zhao/learning-design-system/releases/tag/v${version}`, 'Invalid Release URL');
assert(typeof sha256 === 'string' && /^[a-f0-9]{64}$/.test(sha256), 'Invalid SHA-256');
const filename = `learning-design-system-${version}.zip`;
assert.equal(basename(archivePath), filename, `Expected archive name: ${filename}`);

const hash = createHash('sha256');
for await (const chunk of createReadStream(archivePath)) hash.update(chunk);
assert.equal(hash.digest('hex'), sha256, `SHA-256 mismatch: ${filename}`);
console.log(`Verified ${filename}`);
