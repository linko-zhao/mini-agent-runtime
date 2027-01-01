import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { Blocked, byteEvidence, DiagnosticEvidence, digest, parsedSelection, verifyDiagnostic } from './m2_07_candidate_evidence.mjs';

test('preserves the first failed check and executes independent checks', async (t) => {
  const temp = mkdtempSync(join(tmpdir(), 'mar-m2-07-evidence-'));
  t.after(() => rmSync(temp, { recursive: true, force: true }));
  const output = join(temp, 'evidence');
  const plan = [
    { id: 'download', basis: 'frozen source' },
    { id: 'copy', basis: 'source fidelity', dependencies: ['download'] },
    { id: 'range', basis: 'predeclared parsed text' },
    { id: 'blocked', basis: 'native keyboard' },
    { id: 'later', basis: 'independent candidate control' },
    { id: 'static-control', applicability: 'excluded', basis: 'script-disabled sample' },
  ];
  const identity = { htmlSha256: 'candidate' };
  const evidence = new DiagnosticEvidence(output, plan, identity);
  const fail = () => ({ pass: false, actual: 'first' });
  await evidence.check('download', fail);
  await evidence.check('copy', () => { assert.fail('blocked dependency executed'); });
  await evidence.check('range', () => ({ pass: true, actual: 'expected' }));
  await evidence.check('blocked', () => { throw new Blocked('display unavailable'); });
  await evidence.check('later', fail);
  await evidence.check('static-control', () => { assert.fail('excluded check executed'); });
  const receipt = evidence.seal();
  assert.equal(receipt.result, 'FAIL');
  assert.equal(receipt.firstFailure.file, '000.json');
  assert.deepEqual([...evidence.results.values()].map((row) => row.status),
    ['FAIL', 'NOT RUN', 'PASS', 'BLOCKED', 'FAIL', 'NOT APPLICABLE']);
  assert.deepEqual(verifyDiagnostic(output, plan, identity), receipt);
  assert.throws(() => verifyDiagnostic(output, plan.slice(1), identity), /missing planned evidence/);
  assert.throws(() => verifyDiagnostic(output, plan, {}), /wrong artifact/);
  const receiptFile = join(output, 'receipt.json');
  writeFileSync(receiptFile, JSON.stringify({ ...receipt, firstFailure: receipt.files[4] }));
  assert.throws(() => verifyDiagnostic(output, plan, identity), /first failure discarded/);
  writeFileSync(receiptFile, JSON.stringify({ ...receipt, result: 'PASS' }));
  assert.throws(() => verifyDiagnostic(output, plan, identity), /hard gate/);
  writeFileSync(receiptFile, JSON.stringify(receipt));
  const path = join(output, '000.json');
  writeFileSync(path, readFileSync(path, 'utf8').replace('first', 'rewritten'));
  assert.throws(() => verifyDiagnostic(output, plan, identity), /changed evidence/);
});

test('only the exact approved Selection context permits one terminal LF', () => {
  const environment = { product: 'Google Chrome for Testing', browser: '151.0.7922.34',
    os: 'Debian 13.7 x86_64', protocol: 'file:', offline: true, js: true, target: 'preview code',
    anchorWithin: true, focusWithin: true, rangeWithin: true, rangeCount: 1,
    mode: 'headless', action: 'selectAllChildren(code)' };
  const reference = { issue: 'MAR#83/A2/R05', environment };
  const selected = (expected, actual, context = environment, anchor = reference) =>
    parsedSelection(Buffer.from(expected), Buffer.from(actual), anchor, context).pass;
  assert(selected('ok', 'ok', { ...environment, product: 'Chromium' }));
  for (const wrong of [{ target: 'other' }, { anchorWithin: false }, { focusWithin: false },
    { rangeWithin: false }, { rangeCount: 2 }]) {
    assert(!selected('ok', 'ok', { ...environment, ...wrong }));
  }
  assert(selected('ok\n', 'ok'));
  assert(selected('ok\n\n', 'ok\n'));
  assert(selected('中文字\t \n', '中文字\t '));
  assert(!selected('ok\n\n', 'ok'));
  assert(!selected('ok', 'o'));
  assert(!selected('ok \n', 'ok'));
  assert(!selected('a\nb\n', 'ab'));
  assert(!selected('e\u0301\n', 'é'));
  assert(!selected('a\r\n', 'a'));
  for (const change of [{ js: false }, { mode: 'headed Xvfb/X11' }, { browser: '151.0.0.0' },
    { product: 'Chromium' }, { action: 'button' }, { action: 'Ctrl+C' }, { action: 'Range' }, { target: 'wrong' },
    { protocol: 'https:' }, { offline: false }]) {
    assert(!selected('ok\n', 'ok', { ...environment, ...change }));
  }
  assert(!selected('ok\n', 'ok', environment, { issue: 'different', environment }));
  const headed = { ...environment, mode: 'headed Xvfb/X11', action: 'single-line mouse drag',
    width: 1440, height: 873, dpr: 1, xvfb: { display: ':153', server: 'Xvfb', pid: 12 } };
  assert(selected('ok\n', 'ok', headed));
  assert(!selected('ok\n', 'ok', { ...headed, xvfb: null }));
  assert(!selected('ok\n', 'ok', { ...headed, height: 869 }));
  assert(!selected('ok\n', 'ok', { ...headed, dpr: 2 }));
});

test('sealed replay recomputes raw 29/26 byte fidelity and rejects a conflicting earlier failure', async (t) => {
  const root = mkdtempSync(join(tmpdir(), 'mar-m2-07-replay-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const directory = join(root, 'records');
  const expected = byteEvidence(Buffer.from('alpha-one\r\nbeta-two\r\nlastxx\r\n'));
  const actual = byteEvidence(Buffer.from('alpha-one\nbeta-two\nlastxx\n'));
  assert.deepEqual([expected.bytes, actual.bytes], [29, 26]);
  const plan = [{ id: 'lf-button-crlf.txt', basis: 'actual clipboard versus frozen source',
    measurement: { kind: 'button', name: 'crlf.txt', expected } }];
  const identity = { htmlSha256: 'frozen' };
  const evidence = new DiagnosticEvidence(directory, plan, identity);
  await evidence.check(plan[0].id, () => ({ pass: false, expected, actual }));
  const receipt = evidence.seal();
  const rowPath = join(directory, '000.json');
  const receiptPath = join(directory, 'receipt.json');
  const row = JSON.parse(readFileSync(rowPath));
  assert.equal(verifyDiagnostic(directory, plan, identity).result, 'FAIL');
  function rewrite(observed) {
    const bytes = JSON.stringify({ ...row, status: 'PASS', observed });
    writeFileSync(rowPath, bytes);
    writeFileSync(receiptPath, JSON.stringify({ ...receipt, result: 'PASS', firstFailure: null,
      files: [{ file: '000.json', sha256: digest(bytes) }] }));
  }
  rewrite({ ...row.observed, pass: true });
  assert.throws(() => verifyDiagnostic(directory, plan, identity), /verdict contradicts measured LF bytes/);
  rewrite({ ...row.observed, pass: true, expected: actual });
  assert.throws(() => verifyDiagnostic(directory, plan, identity), /differs from frozen LF truth/);
  rewrite({ ...row.observed, pass: true, actual: { ...actual, bytes: 29 } });
  assert.throws(() => verifyDiagnostic(directory, plan, identity), /raw byte digest or length mismatch/);
  rewrite({ ...row.observed, pass: true, actual: expected });
  assert.throws(() => verifyDiagnostic(directory, plan, identity), /first-failure record conflicts/);
});

test('strict Ctrl+C records its own first failure and can be blocked independently of measured Selection', async (t) => {
  const root = mkdtempSync(join(tmpdir(), 'mar-m2-07-ctrl-c-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const expected = byteEvidence(Buffer.from('ok\n'));
  const environment = { target: 'preview code', anchorWithin: true, focusWithin: true, rangeWithin: true,
    rangeCount: 1, js: true, mode: 'headed X11', action: 'single-line mouse drag' };
  const plan = [
    { id: 'lf-headed-drag', basis: 'actual selection', measurement: {
      kind: 'headed-drag', name: 'one-lf.txt', expected,
      js: environment.js, mode: environment.mode, action: environment.action } },
    { id: 'lf-ctrl-c', basis: 'actual Ctrl+C versus strict E', applicability: 'optional',
      measurement: { kind: 'ctrl-c', name: 'one-lf.txt', expected } },
  ];
  const identity = { htmlSha256: 'frozen' };
  for (const blocked of [false, true]) {
    const directory = join(root, String(blocked));
    const evidence = new DiagnosticEvidence(directory, plan, identity);
    await evidence.check(plan[0].id, () => ({ pass: true, policy: 'exact', expected, actual: expected, environment }));
    await evidence.check(plan[1].id, () => {
      if (blocked) throw new Blocked('system clipboard timed out');
      return { pass: false, expected, actual: byteEvidence(Buffer.from('ok')) };
    });
    const receipt = evidence.seal();
    assert.equal(evidence.results.get(plan[0].id).status, 'PASS');
    assert.equal(evidence.results.get(plan[1].id).status, blocked ? 'BLOCKED' : 'FAIL');
    assert.equal(receipt.firstFailure?.file, blocked ? undefined : '001.json');
    assert.equal(verifyDiagnostic(directory, plan, identity).result, 'PASS');
  }
});
