import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { lstatSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, dirname, join } from 'node:path';
import { browserObservationPass, racePhases, raceStatus } from './m2_07_mar_observations.mjs';

export const contract = 'm2-07-b.diagnostic.v2';
export const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
const json = (value) => JSON.stringify(value, null, 2) + '\n';
const statuses = new Set(['PASS', 'FAIL', 'BLOCKED', 'NOT RUN', 'NOT APPLICABLE']);

export class Blocked extends Error {}

export function byteEvidence(bytes) {
  return { bytes: bytes.length, sha256: digest(bytes), hex: bytes.toString('hex') };
}

export function parsedSelection(expected, observed, reference, environment) {
  const { target, anchorWithin, focusWithin, rangeWithin, rangeCount } = environment;
  if (target !== 'preview code' || anchorWithin !== true || focusWithin !== true
      || rangeWithin !== true || rangeCount !== 1) {
    return { pass: false, policy: 'wrong selection target' };
  }
  if (expected.equals(observed)) return { pass: true, policy: 'exact' };
  const { product, browser, os, protocol, offline, js, mode, action, width, height, dpr, xvfb } = environment;
  const preciseA2 = reference?.issue === 'MAR#83/A2/R05'
    && product === 'Google Chrome for Testing' && browser === '151.0.7922.34'
    && os === 'Debian 13.7 x86_64' && protocol === 'file:' && offline === true && js === true
    && ((mode === 'headless' && action === 'selectAllChildren(code)')
      || (mode === 'headed Xvfb/X11' && action === 'single-line mouse drag'
        && width === 1440 && height === 873 && dpr === 1 && xvfb?.server === 'Xvfb'
        && /^:\d+$/.test(xvfb.display) && Number.isSafeInteger(xvfb.pid) && xvfb.pid > 0));
  if (preciseA2 && expected.at(-1) === 0x0a && expected.subarray(0, -1).equals(observed)) {
    return { pass: true, policy: 'A2 one terminal 0a' };
  }
  return { pass: false, policy: 'exact required' };
}

function measuredBytes(raw) {
  assert(raw && typeof raw.hex === 'string' && /^(?:[0-9a-f]{2})*$/.test(raw.hex),
    'missing or invalid measured raw bytes');
  const bytes = Buffer.from(raw.hex, 'hex');
  assert.deepEqual(raw, byteEvidence(bytes), 'raw byte digest or length mismatch');
  return bytes;
}

const lfKey = /^lf-(download|dom-range|selection|button|headed-drag|ctrl-c)(?:-|$)/;

function checkLfMeasurement(item, row) {
  const kind = lfKey.exec(item.id)?.[1];
  if (!item.id.startsWith('lf-')) return;
  assert(kind, 'unknown LF check kind');
  const { measurement } = item;
  assert.equal(measurement?.kind, kind, 'missing or wrong planned LF measurement');
  const expected = measuredBytes(measurement.expected);
  const { observed, status } = row;
  if (status === 'BLOCKED' || status === 'NOT RUN' || status === 'NOT APPLICABLE' || observed.executionError === true) {
    assert(!('actual' in observed) && !('pass' in observed), 'cannot discard a measured LF result');
    assert(typeof observed.reason === 'string' && observed.reason.length, 'missing execution reason');
    assert(observed.executionError !== true || status === 'FAIL', 'invalid execution error verdict');
    return;
  }
  assert.deepEqual(observed.expected, measurement.expected, 'measurement differs from frozen LF truth');
  let pass;
  if (kind === 'dom-range') {
    pass = [measuredBytes(observed.actual?.dom), measuredBytes(observed.actual?.range)]
      .every((actual) => expected.equals(actual));
  } else {
    const actual = measuredBytes(observed.actual);
    pass = actual.equals(expected);
    if (kind === 'download') {
      assert(typeof observed.filename === 'string', 'missing observed download name');
      pass &&= observed.filename === measurement.name;
    }
    if (kind === 'selection' || kind === 'headed-drag') {
      const { environment } = observed;
      assert(environment && environment.js === measurement.js && environment.action === measurement.action,
        'wrong planned Selection operation');
      assert(measurement.mode === environment.mode
        || (measurement.mode === 'headed X11' && environment.mode === 'headed Xvfb/X11'), 'wrong browser mode');
      assert.equal(environment.browser, measurement.browser, 'wrong browser version');
      assert.equal(environment.product, measurement.product, 'wrong browser product');
      assert.equal(environment.os, measurement.os, 'wrong Selection OS');
      const verdict = parsedSelection(expected, actual, { issue: 'MAR#83/A2/R05' }, environment);
      assert.equal(observed.policy, verdict.policy, 'wrong Selection policy');
      pass = verdict.pass;
    }
  }
  assert.equal(status, pass ? 'PASS' : 'FAIL', 'verdict contradicts measured LF bytes or target');
}

function checkBrowserMeasurement(item, row) {
  if (!item.id.startsWith('matrix-') && !item.id.startsWith('workbench-')) return;
  const kind = item.id.startsWith('matrix-') ? 'matrix'
    : item.id.endsWith('-manual') ? 'manual'
      : ({
        'workbench-play-race': 'race', 'workbench-native-hidden': 'visibility', 'workbench-native-zoom': 'zoom',
      })[item.id];
  assert(kind && item.measurement?.kind === kind, 'missing or wrong planned browser measurement');
  const { observed, status } = row;
  if (kind === 'race' && (status === 'BLOCKED' || 'clicks' in observed || 'phases' in observed)) {
    assert(Array.isArray(observed.clicks) && observed.phases, 'missing structured race observations');
    if (observed.probeError) {
      const { stage, status: verdict, reason } = observed.probeError;
      assert(['early', 'firstFramePause', 'continuation'].includes(stage) && ['BLOCKED', 'FAIL'].includes(verdict)
        && typeof reason === 'string' && reason.length, 'invalid later race probe error');
    }
    const phases = racePhases(item.measurement, observed);
    assert.equal(status, raceStatus(phases), 'verdict contradicts measured browser observations');
    assert.deepEqual(observed.phases, phases, 'race phase verdicts contradict measured observations');
    return;
  }
  if (status === 'BLOCKED' || status === 'NOT RUN' || status === 'NOT APPLICABLE' || observed.executionError === true) {
    assert.deepEqual(Object.keys(observed).sort(), observed.executionError === true
      ? ['executionError', 'reason'] : ['reason'], 'cannot discard measured browser observations');
    assert(typeof observed.reason === 'string' && observed.reason.length, 'missing browser execution reason');
    assert(observed.executionError !== true || status === 'FAIL', 'invalid browser execution error verdict');
    return;
  }
  const pass = browserObservationPass(item.measurement, observed);
  assert.equal(status, pass ? 'PASS' : 'FAIL', 'verdict contradicts measured browser observations');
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
  checkLfMeasurement(item, row);
  checkBrowserMeasurement(item, row);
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
        if (item.measurement?.kind === 'race') {
          const phases = racePhases(item.measurement, observed);
          row.status = raceStatus(phases);
          row.observed = { ...observed, phases, pass: row.status === 'PASS' };
        } else {
          row.status = observed.pass ? 'PASS' : 'FAIL';
          row.observed = observed;
        }
      }
    } catch (error) {
      row.status = error instanceof Blocked ? 'BLOCKED' : 'FAIL';
      row.observed = { reason: String(error.message ?? error) };
      if (row.status === 'FAIL') row.observed.executionError = true;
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
  const sentinel = join(directory, 'first-failure.json');
  if (firstFailure) {
    assert.deepEqual(JSON.parse(readFileSync(sentinel)), firstFailure, 'changed first-failure record');
  } else {
    assert(!lstatSync(sentinel, { throwIfNoEntry: false }), 'first-failure record conflicts with an all-success replay');
  }
  assert.equal(receipt.result, summarize([...results.values()]), 'hard gate was bypassed');
  return receipt;
}
