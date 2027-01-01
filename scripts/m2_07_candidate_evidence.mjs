import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, dirname, join } from 'node:path';

export const contract = 'm2-07-b.diagnostic.v1';
export const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
const json = (value) => JSON.stringify(value, null, 2) + '\n';
const statuses = new Set(['PASS', 'FAIL', 'BLOCKED', 'NOT RUN', 'NOT APPLICABLE']);

export class Blocked extends Error {}

export function byteEvidence(bytes) {
  return { bytes: bytes.length, sha256: digest(bytes), hex: bytes.toString('hex') };
}

export function parsedSelection(expected, observed, reference, environment) {
  if (expected.equals(observed)) return { pass: true, policy: 'exact' };
  // The exception is for Selection.toString() only. The caller records its exact
  // observed context separately from the A2 reference. The caller never uses this
  // result for Range, button copy, Ctrl+C or a download.
  const matches = reference
    && reference.issue === 'MAR#83/A2/R05'
    && reference.environment.browser === '151.0.7922.34'
    && reference.environment.os === 'Debian 13.7 x86_64'
    && reference.environment.protocol === 'file:'
    && reference.environment.offline === true
    && reference.environment.js === true
    && reference.environment.target === 'preview code'
    && (
      (reference.environment.mode === 'headless' && reference.environment.action === 'selectAllChildren(code)')
      || (reference.environment.mode === 'headed Xvfb/X11' && reference.environment.action === 'single-line mouse drag'
        && reference.environment.width === 1440 && reference.environment.height === 873 && reference.environment.dpr === 1)
    )
    && Object.keys(reference.environment).every((key) => reference.environment[key] === environment[key]);
  if (matches && expected.at(-1) === 0x0a && expected.subarray(0, -1).equals(observed)) {
    return { pass: true, policy: 'A2 one terminal 0a' };
  }
  return { pass: false, policy: 'exact required' };
}

function summarize(results) {
  const applicable = results.filter((entry) => entry.applicability === 'required');
  assert(applicable.length, 'empty applicable hard-check plan');
  if (applicable.some((entry) => entry.status === 'FAIL')) return 'FAIL';
  return applicable.every((entry) => entry.status === 'PASS') ? 'PASS' : 'BLOCKED';
}

function checkResult(item, row, previous) {
  assert.equal(row.id, item.id, 'wrong check key');
  assert(statuses.has(row.status), 'unknown verdict');
  assert.deepEqual(row.dependencies, item.dependencies ?? [], 'wrong dependencies');
  assert.equal(row.applicability, item.applicability ?? 'required', 'wrong applicability');
  assert.equal(row.basis, item.basis, 'wrong applicability basis');
  assert(row.basis && row.observed !== undefined, 'missing evidence or planned basis');
  for (const dep of row.dependencies) assert(previous.has(dep), 'unknown or later dependency');
  assert.equal(row.status === 'NOT APPLICABLE', row.applicability === 'excluded', 'unauthorized N/A');
  if (row.applicability === 'excluded') return;
  const unmet = row.dependencies.some((dep) => previous.get(dep).status !== 'PASS');
  assert.equal(row.status === 'NOT RUN', unmet, 'dependency result does not match');
  if (row.status === 'PASS' || row.status === 'FAIL') {
    assert(typeof row.observed === 'object' && row.observed !== null, 'missing measured output');
  }
  if (row.status === 'PASS' || typeof row.observed.pass === 'boolean') {
    assert.equal(row.observed.pass, row.status === 'PASS', 'conflicting measured verdict');
  }
}

export class DiagnosticEvidence {
  constructor(directory, plan, identity) {
    mkdirSync(directory);
    this.directory = directory;
    this.identity = identity;
    this.plan = plan;
    this.results = new Map();
    this.files = [];
    assert.equal(new Set(plan.map((item) => item.id)).size, plan.length, 'duplicate planned IDs');
  }

  async check(id, action) {
    const item = this.plan[this.results.size];
    assert(item && item.id === id, 'unexpected check order');
    const { dependencies = [], applicability = 'required', basis } = item;
    const row = { id, dependencies, applicability, basis };
    try {
      if (applicability === 'excluded') {
        row.status = 'NOT APPLICABLE';
        row.observed = { reason: basis };
      } else if (dependencies.some((dep) => this.results.get(dep)?.status !== 'PASS')) {
        row.status = 'NOT RUN';
        row.observed = { reason: 'prerequisite did not pass' };
      } else {
        const observed = await action();
        assert(observed && typeof observed.pass === 'boolean', 'missing measured verdict');
        row.status = observed.pass ? 'PASS' : 'FAIL';
        row.observed = observed;
      }
    } catch (error) {
      row.status = error instanceof Blocked ? 'BLOCKED' : 'FAIL';
      row.observed = { reason: String(error.message ?? error) };
    }
    checkResult(item, row, this.results);
    const index = this.results.size;
    const file = String(index).padStart(3, '0') + '.json';
    const bytes = json(row);
    writeFileSync(join(this.directory, file), bytes, { flag: 'wx' });
    const ref = { file, sha256: digest(bytes) };
    this.files.push(ref);
    this.results.set(id, row);
    if (row.status === 'FAIL' && !this.firstFailure) {
      this.firstFailure = ref;
      writeFileSync(join(this.directory, 'first-failure.json'), json(ref), { flag: 'wx' });
    }
  }

  seal() {
    assert.equal(this.plan.length, this.results.size, 'incomplete diagnostic checks');
    const result = summarize([...this.results.values()]);
    const receipt = { contract, identity: this.identity, planSha256: digest(json(this.plan)),
      result, firstFailure: this.firstFailure ?? null, files: this.files };
    writeFileSync(join(this.directory, 'receipt.json'), json(receipt), { flag: 'wx' });
    return receipt;
  }
}

export function verifyDiagnostic(directory, plan, identity) {
  const receipt = JSON.parse(readFileSync(join(directory, 'receipt.json')));
  assert.equal(receipt.contract, contract, 'wrong contract');
  assert.deepEqual(receipt.identity, identity, 'wrong artifact or tool identity');
  assert.equal(receipt.files.length, plan.length, 'missing planned evidence');
  assert.equal(receipt.planSha256, digest(json(plan)), 'wrong diagnostic plan');
  const results = new Map();
  let firstFailure = null;
  for (const [index, ref] of receipt.files.entries()) {
    assert.equal(ref.file, String(index).padStart(3, '0') + '.json');
    const bytes = readFileSync(join(directory, ref.file));
    assert.equal(digest(bytes), ref.sha256, 'changed evidence');
    const row = JSON.parse(bytes);
    checkResult(plan[index], row, results);
    const screenshot = row.observed.screenshot;
    if (screenshot) {
      assert.equal(basename(screenshot.file), screenshot.file, 'invalid screenshot path');
      const raw = readFileSync(join(dirname(directory), screenshot.file));
      assert.equal(raw.length, screenshot.size, 'changed screenshot size');
      assert.equal(digest(raw), screenshot.sha256, 'changed screenshot bytes');
    }
    assert(!results.has(row.id), 'duplicate evidence check');
    results.set(row.id, row);
    if (row.status === 'FAIL') firstFailure ??= ref;
  }
  assert.deepEqual(receipt.firstFailure, firstFailure, 'first failure discarded');
  if (firstFailure) {
    assert.deepEqual(JSON.parse(readFileSync(join(directory, 'first-failure.json'))), firstFailure, 'changed first-failure record');
  }
  assert.equal(receipt.result, summarize([...results.values()]), 'hard gate was bypassed');
  return receipt;
}
