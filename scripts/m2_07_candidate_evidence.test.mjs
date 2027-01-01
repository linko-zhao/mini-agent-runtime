import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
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

test('browser replay rejects contradictory and missing observations with rehashed rows', async (t) => {
  const root = mkdtempSync(join(tmpdir(), 'mar-m2-07-browser-replay-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const document = 'file:///isolated/lesson.html';
  const layout = { url: document, height: 840, width: 320, clientWidth: 320, pageWidth: 320,
    dpr: 1, online: false, hidden: false, reducedMotion: true };
  const state = (i, total, description = '等待预测') => ({ progress: `第 ${i}/${total} 步 · ${description}` });
  const concealed = { answerHidden: true, answer: '' };
  const reset = (total) => ({ ...state(0, total), ...concealed, revealDisabled: true, model: 0, tool: 0, history: '用户消息' });
  const click = (name, at, i) => {
    const snapshot = { ...concealed, step: state(i, 3).progress, revealDisabled: i === 0, at };
    return { name, trusted: true, ...snapshot, after: { ...snapshot, at: at + 1 } };
  };
  const focus = (key) => ({ key, top: 20, bottom: 64, width: 44, height: 44, visibleOutline: true });
  const scenario = { id: 'MAR-TEST', frames: [{ state: '读到终态', model: 1, tool: 0, history: '用户消息' }], answer: '模型 1 次' };
  const frame = { ...state(1, 1, scenario.frames[0].state), model: 1, tool: 0, history: '用户消息',
    revealDisabled: false, answerHidden: true, answer: '' };
  const nativeTrace = [0, 1].map((step) => {
    const current = state(step, 2);
    const switchEvent = { trusted: true, hidden: true, at: 400, step: current.progress, revealDisabled: step === 0 };
    return { switchEvent, hidden: { ...layout, hidden: true }, after: { ...current, revealDisabled: step === 0 },
      returnEvent: { ...switchEvent, hidden: false, at: 1400 },
      returned: { ...current, revealDisabled: step === 0, status: '后台暂停' } };
  });
  const image = Buffer.from('synthetic screenshot bytes for this protocol test');
  const cases = [
    {
      id: 'matrix-plain-single-320-js0',
      plan: { kind: 'matrix', entry: 'lesson.html', width: 320, height: 840, enhanced: false, js: false },
      raw: { ...layout, entry: 'lesson.html', staticContent: true, answerVisible: true, controls: 0, originallyHidden: false, net: [], screenshot: null },
      contradictory: (raw) => Object.assign(raw, { online: true, pageWidth: 900, answerVisible: false, net: ['https://unexpected.invalid'] }),
      absent: (raw) => { delete raw.net; },
    },
    {
      id: 'matrix-enhanced-single-320-js1',
      plan: { kind: 'matrix', entry: 'lesson.html', width: 320, height: 840, enhanced: true, js: true },
      raw: { ...layout, entry: 'lesson.html', staticContent: true, answerVisible: true, controls: 1, originallyHidden: true, net: [], screenshot: null },
      contradictory: (raw) => { raw.controls = 0; },
      absent: (raw) => { delete raw.originallyHidden; },
    },
    {
      id: 'workbench-MAR-TEST-manual', plan: { kind: 'manual', scenario, controlCount: 8 },
      raw: { begin: state(0, 1), playInitiallyEnabled: false, nextInitiallyEnabled: false, playAfterEmptySubmit: false,
        answerLockedAfterPrediction: true, tabTarget: 'data-next', backtabTarget: 'data-play', sameControl: true,
        layout: { ...layout, height: 640 }, narrow: { active: focus('data-next') }, sizes: Array(8).fill(focus('control')),
        steps: [frame], revealedAnswer: '所选预测 1/0。模型 1 次',
        terminal: { active: focus('data-reset'), answerHidden: false, answer: '所选预测 1/0。模型 1 次' },
        nextAtTerminal: false, playAtTerminal: false, reset: reset(1), resetScenario: scenario.id, resetPrediction: '' },
      contradictory: (raw) => { raw.steps[0].model = 2; },
      absent: (raw) => { delete raw.sameControl; },
      additional: [
        (raw) => Object.assign(raw.reset, { revealDisabled: false, answerHidden: false, answer: '旧答案' }),
        ...['revealDisabled', 'answerHidden', 'answer', 'model', 'tool', 'history'].map((field) =>
          (raw) => { delete raw.reset[field]; }),
      ],
    },
    {
      id: 'workbench-play-race', plan: { kind: 'race', initialSteps: 3, finalSteps: 2,
        switchedScenario: 'MAR-TEST', final: scenario.frames[0] },
      raw: { layout, clicks: [click('play', 20, 0), click('pause', 30, 0)], cancelled: reset(3),
        reached: { step: state(1, 3).progress, pauseDisabled: false },
        pauseAtFirstFrame: click('pause', 900, 1), first: { ...state(1, 3), ...concealed, revealDisabled: false },
        heldAfterPause: { ...state(1, 3), ...concealed, revealDisabled: false }, switched: reset(2),
        switchedScenario: 'MAR-TEST', ended: { ...state(2, 2), ...scenario.frames[0], active: focus('data-reset') },
        heldAtTerminal: state(2, 2), resetBeforeFrame: reset(2) },
      contradictory: (raw) => { raw.heldAfterPause = state(2, 3); },
      absent: (raw) => { delete raw.heldAtTerminal; },
      additional: [
        (raw) => { raw.clicks[0].revealDisabled = false; },
        ...['step', 'revealDisabled', 'answerHidden', 'answer'].map((field) => (raw) => { delete raw.clicks[0][field]; }),
        (raw) => { raw.clicks[0].after.answerHidden = false; },
        (raw) => { raw.clicks[0].after.at = 31; },
        (raw) => { delete raw.clicks[1].after; },
        (raw) => { raw.clicks[1].after.step = state(1, 3).progress; },
        (raw) => { raw.pauseAtFirstFrame = click('pause', 900, 2); },
        (raw) => { raw.reached.pauseDisabled = true; },
      ],
    },
    {
      id: 'workbench-native-hidden', plan: { kind: 'visibility', steps: 2 }, raw: { retained: nativeTrace },
      contradictory: (raw) => { raw.retained[1].returned.progress = state(2, 2).progress; },
      absent: (raw) => { delete raw.retained[1].returnEvent; },
    },
    {
      id: 'workbench-native-zoom', plan: { kind: 'zoom', screenshot: 'native.png' },
      raw: { original: layout, originalFocus: focus('data-play'),
        zoomed: { ...layout, width: 160, clientWidth: 160, pageWidth: 160, dpr: 2 }, focused: focus('data-play'),
        screenshot: { file: 'native.png', size: image.length, sha256: digest(image) } },
      contradictory: (raw) => { raw.focused.bottom = 950; },
      absent: (raw) => { delete raw.originalFocus; },
    },
  ];
  const node = { htmlSha256: 'frozen' };
  for (const item of cases) {
    const output = join(root, item.id);
    const directory = join(output, 'records');
    mkdirSync(output);
    writeFileSync(join(output, 'native.png'), image);
    const plan = [{ id: item.id, basis: 'candidate browser case', measurement: { ...item.plan, url: document } }];
    const evidence = new DiagnosticEvidence(directory, plan, node);
    await evidence.check(item.id, () => ({ pass: true, ...item.raw }));
    const receipt = evidence.seal();
    assert.equal(verifyDiagnostic(directory, plan, node).result, 'PASS', item.id);
    for (const alter of [item.contradictory, item.absent, ...(item.additional ?? [])]) {
      const observed = structuredClone(item.raw);
      alter(observed);
      const row = evidence.results.get(item.id);
      if (row.observed.phases) observed.phases = row.observed.phases;
      const bytes = JSON.stringify({ ...row, observed: { pass: true, ...observed } });
      writeFileSync(join(directory, '000.json'), bytes);
      writeFileSync(join(directory, 'receipt.json'), JSON.stringify({ ...receipt,
        files: [{ file: '000.json', sha256: digest(bytes) }] }));
      assert.throws(() => verifyDiagnostic(directory, plan, node), /verdict contradicts measured browser observations/, item.id);
    }
  }

  const race = cases.find((item) => item.id === 'workbench-play-race');
  const plan = [{ id: race.id, basis: 'candidate browser case', measurement: { ...race.plan, url: document } }];
  for (const leaked of [false, true]) {
    const directory = join(root, leaked ? 'early-failure-and-late-pause' : 'late-pause-only');
    const raw = structuredClone(race.raw);
    if (leaked) Object.assign(raw.clicks[0], { revealDisabled: false, answerHidden: false, answer: '答案已泄露' });
    raw.pauseAtFirstFrame = null;
    raw.first = { ...state(2, 3), ...concealed, revealDisabled: false };
    for (const field of ['heldAfterPause', 'switched', 'switchedScenario', 'ended', 'heldAtTerminal', 'resetBeforeFrame']) delete raw[field];
    const evidence = new DiagnosticEvidence(directory, plan, node);
    // Measured phases, not this declaration, determine the stored verdict.
    await evidence.check(race.id, () => ({ pass: false, ...raw }));
    const expectedStatus = leaked ? 'FAIL' : 'BLOCKED';
    const receipt = evidence.seal();
    assert.equal(receipt.result, expectedStatus);
    assert.deepEqual(evidence.results.get(race.id).observed.phases, {
      early: leaked ? 'FAIL' : 'PASS', firstFramePause: 'BLOCKED', continuation: 'NOT RUN',
    });
    assert.equal(receipt.firstFailure?.file, leaked ? '000.json' : undefined);
    assert.deepEqual(verifyDiagnostic(directory, plan, node), receipt);
    const row = evidence.results.get(race.id);
    const forged = JSON.stringify({ ...row, status: leaked ? 'BLOCKED' : 'FAIL' });
    writeFileSync(join(directory, '000.json'), forged);
    writeFileSync(join(directory, 'receipt.json'), JSON.stringify({ ...receipt, result: leaked ? 'BLOCKED' : 'FAIL',
      files: [{ file: '000.json', sha256: digest(forged) }] }));
    assert.throws(() => verifyDiagnostic(directory, plan, node), /verdict contradicts measured browser observations/);
    const stripped = JSON.stringify({ ...row, status: 'BLOCKED', observed: { reason: JSON.stringify(raw) } });
    writeFileSync(join(directory, '000.json'), stripped);
    writeFileSync(join(directory, 'receipt.json'), JSON.stringify({ ...receipt, result: 'BLOCKED',
      files: [{ file: '000.json', sha256: digest(stripped) }] }));
    assert.throws(() => verifyDiagnostic(directory, plan, node), /missing structured race observations/);
  }
});
