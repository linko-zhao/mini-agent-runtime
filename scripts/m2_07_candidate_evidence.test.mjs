import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { Blocked, DiagnosticEvidence, parsedSelection, verifyDiagnostic } from './m2_07_candidate_evidence.mjs';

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
  const environment = { browser: '151.0.7922.34', os: 'Debian 13.7 x86_64', protocol: 'file:',
    offline: true, js: true, target: 'preview code', mode: 'headless', action: 'selectAllChildren(code)' };
  const reference = { issue: 'MAR#83/A2/R05', environment };
  const selected = (expected, actual, context = environment, anchor = reference) =>
    parsedSelection(Buffer.from(expected), Buffer.from(actual), anchor, context).pass;
  assert(selected('ok', 'ok', {}));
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
    { action: 'button' }, { action: 'Ctrl+C' }, { action: 'Range' }, { target: 'wrong' },
    { protocol: 'https:' }, { offline: false }]) {
    assert(!selected('ok\n', 'ok', { ...environment, ...change }));
  }
  assert(!selected('ok\n', 'ok', environment, { issue: 'different', environment }));
});
