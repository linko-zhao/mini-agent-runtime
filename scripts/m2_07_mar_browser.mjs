import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdirSync, readFileSync, readlinkSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { basename, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { Blocked, byteEvidence, DiagnosticEvidence, digest, parsedSelection, verifyDiagnostic } from './m2_07_candidate_evidence.mjs';
import { browserObservationPass } from './m2_07_mar_observations.mjs';
import { fixture, shapes, tree } from './m2_07_mar_build.mjs';

const [playwrightPath, executablePath, generated, destination, ...options] = process.argv.slice(2);
const verifyOnly = options.includes('--verify');
const nativeInput = options.find((option) => option !== '--verify');
if (!playwrightPath || !executablePath || !generated || !destination) {
  throw new Error('Usage: node scripts/m2_07_mar_browser.mjs /path/to/playwright/index.mjs /path/to/chrome /path/to/build /path/to/new/evidence [/path/to/native-input.py] [--verify]');
}
const { chromium } = await import(pathToFileURL(resolve(playwrightPath)));
const root = resolve(generated);
const output = resolve(destination);
const buildData = readFileSync(join(root, 'candidate-build.json'));
const build = JSON.parse(buildData);
const expectedText = JSON.parse(readFileSync(join(fixture, 'expected-preview.json')));
const scenarios = JSON.parse(readFileSync(join(fixture, 'scenarios.json'))).cases;
const jobs = [];
const browser = await chromium.launch({ executablePath });
const version = browser.version();
const reportedBrowser = execFileSync(executablePath, ['--version'], { encoding: 'utf8' });
const product = /^Google Chrome for Testing (\d+\.\d+\.\d+\.\d+)\s*$/.exec(reportedBrowser)?.[1] === version
  ? 'Google Chrome for Testing' : 'unverified product';
const os = 'Debian ' + readFileSync('/etc/debian_version', 'utf8').split('\n')[0]
  + ' ' + execFileSync('uname', ['-m'], { encoding: 'utf8' }).split('\n')[0];
const identity = { scope: build.scope, product, browser: version, os, build: digest(buildData),
  artifacts: tree(root).filter((entry) => entry.name !== 'candidate-build.json') };
assert.deepEqual(identity.artifacts, build.outputs);
assert.deepEqual(tree(fixture), build.inputs);
if (!verifyOnly) mkdirSync(output);

const add = (id, basis, action, fields = {}) => jobs.push({ id, basis, action, ...fields });
const url = (shape = 'enhanced-single') => pathToFileURL(join(root, shapes[shape])).href;
const host = (page) => page.locator('[data-workbench][data-state="ready"]');
const answers = (page) => page.locator('details.ltk-section').filter({ has: page.getByText('参考答案', { exact: true }) });
const layout = (page) => page.evaluate(() => ({
  width: innerWidth, height: innerHeight,
  clientWidth: document.documentElement.clientWidth,
  pageWidth: document.documentElement.scrollWidth,
  dpr: devicePixelRatio, url: location.href,
  online: navigator.onLine, hidden: document.hidden,
  reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches,
}));
const controlState = async (page) => host(page).evaluate((element) => {
  const root = element.shadowRoot;
  const value = (key) => root.querySelector(key).textContent;
  const active = root.activeElement;
  return {
    progress: value('[data-progress]'), model: Number(value('[data-model]')), tool: Number(value('[data-tool]')),
    history: value('[data-history]'), status: value('[role="status"]'), answer: value('#answer'),
    answerHidden: root.querySelector('#answer').hidden, revealDisabled: root.querySelector('[data-reveal]').disabled,
    active: active && {
      key: active.getAttributeNames().find((name) => name.startsWith('data-')) ?? active.id,
      top: active.getBoundingClientRect().top, bottom: active.getBoundingClientRect().bottom,
      width: active.getBoundingClientRect().width, height: active.getBoundingClientRect().height,
      visibleOutline: getComputedStyle(active).outlineStyle !== 'none',
    },
  };
});
async function operate(page) {
  await host(page).waitFor({ timeout: 3500 });
  const get = (key) => host(page).locator('[data-' + key + ']');
  return { get, scenario: host(page).locator('#case'), prediction: host(page).locator('#prediction') };
}
async function predict(controls, value = '2/1') {
  await controls.prediction.selectOption(value);
  await controls.get('submit').click();
}
const sessions = new WeakMap();
async function open(page, entry = url()) {
  // Block external page requests before navigation. The older Chrome's
  // diagnostic network state must also be set for each new document.
  if (!sessions.has(page)) {
    await page.route(/^https?:/, (route) => route.abort('internetdisconnected'));
    await page.routeWebSocket(/^wss?:/, (socket) => socket.close());
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('Network.enable');
    sessions.set(page, cdp);
  }
  await page.goto(entry);
  if (page.context() === headed) {
    // Playwright otherwise simulates an active page for each target, masking
    // the actual visibility transition when a real browser tab takes focus.
    await sessions.get(page).send('Emulation.setFocusEmulationEnabled', { enabled: false });
  }
  // CfT 151 observes CDP's legacy command rather than the newer split
  // commands Playwright uses for its pinned browser.
  await sessions.get(page).send('Network.emulateNetworkConditions', {
    offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0,
  });
  await page.waitForFunction(() => !navigator.onLine);
}
async function withPage(options, action) {
  const context = await browser.newContext({ offline: true, ...options });
  try {
    const page = await context.newPage();
    return await action(page);
  } finally {
    await context.close();
  }
}
async function openCode(page, name) {
  const panel = page.locator('details.ltk-preview').filter({ has: page.locator('summary', { hasText: name }) });
  await panel.locator('summary').click();
  return panel;
}
const source = (name) => readFileSync(join(fixture, 'sources', name));
const expected = (name) => Buffer.from(expectedText[name]);
const measure = (kind, name, fields = {}) => ({
  measurement: { kind, name, expected: byteEvidence(
    ['download', 'button'].includes(kind) ? source(name) : expected(name)), ...fields },
});
const selectionPlan = (kind, name, js, action, mode) =>
  measure(kind, name, { js, action, mode, browser: version, product, os });

const A2 = { issue: 'MAR#83/A2/R05' };
function readSelection(code, programmatic = false) {
  return code.evaluate((node, choose) => {
    const selection = getSelection();
    if (choose) selection.selectAllChildren(node);
    const { anchorNode, focusNode, rangeCount } = selection;
    const raw = {
      text: selection.toString(), target: 'preview code', rangeCount,
      anchorWithin: node.contains(anchorNode), focusWithin: node.contains(focusNode),
      rangeWithin: rangeCount === 1 && node.contains(selection.getRangeAt(0).commonAncestorContainer),
    };
    if (choose) selection.removeAllRanges();
    return raw;
  }, programmatic);
}

async function screenshot(page, name) {
  try {
    const raw = await page.screenshot({ path: join(output, name), timeout: 10000 });
    return { file: name, size: raw.length, sha256: digest(raw) };
  } catch (error) {
    throw new Blocked('browser could not capture the required screenshot: ' + error.message);
  }
}

for (const [kind, entry] of Object.entries(shapes)) {
  for (const width of [320, 390, 768, 1440]) {
    for (const js of [false, true]) {
      const enhanced = kind.startsWith('enhanced');
      const imageName = width === 320 && kind === 'enhanced-single'
        ? `mar-${kind}-${width}-js${Number(js)}.png` : null;
      const measurement = { kind: 'matrix', entry, url: url(kind), enhanced, js, width, height: 840, screenshot: imageName };
      add(`matrix-${kind}-${width}-js${Number(js)}`, 'MAR V08–14 synthetic file reading', () =>
        withPage({ viewport: { width, height: 840 }, javaScriptEnabled: js, reducedMotion: 'reduce' }, async (page) => {
          const net = [];
          page.on('request', (r) => { if (/^https?:/.test(r.url())) net.push(r.url()); });
          await open(page, url(kind));
          if (enhanced && js) await operate(page);
          const controls = await host(page).count();
          const rootLayout = await layout(page);
          const staticContent = (await page.locator('main').innerText()).includes('MAR-B-READ-FAIL');
          const reference = page.getByRole('heading', { name: '参考答案', exact: true });
          const originallyHidden = enhanced && !(await reference.isVisible());
          const container = enhanced ? answers(page) : null;
          if (container) await container.locator('summary').click();
          const answerVisible = await page.locator('main').innerText().then((text) => text.includes('结束历史只含用户消息'));
          const image = imageName ? await screenshot(page, imageName) : null;
          return { ...rootLayout, entry, staticContent, answerVisible, originallyHidden, controls, net, screenshot: image };
        }), { measurement });
    }
  }
}

for (const item of scenarios) {
  add(`workbench-${item.id}-manual`, 'MAR scenario steps, forecast, first frame, controls, terminal and reset', () =>
    withPage({ viewport: { width: 1440, height: 840 }, reducedMotion: 'reduce' }, async (page) => {
      await open(page);
      const wb = await operate(page);
      await wb.scenario.selectOption(item.id);
      const begin = await controlState(page);
      const playInitiallyEnabled = await wb.get('play').isEnabled();
      const nextInitiallyEnabled = await wb.get('next').isEnabled();
      await wb.get('submit').press('Enter');
      const playAfterEmptySubmit = await wb.get('play').isEnabled();
      await predict(wb, '1/0');
      const answerLockedAfterPrediction = (await controlState(page)).revealDisabled;
      const control = await wb.get('next').elementHandle();
      await wb.get('play').focus();
      await page.keyboard.press('Tab');
      const tabTarget = (await controlState(page)).active?.key ?? null;
      await page.keyboard.press('Shift+Tab');
      const backtabTarget = (await controlState(page)).active?.key ?? null;
      await wb.get('next').focus();
      await page.setViewportSize({ width: 320, height: 640 });
      await page.waitForFunction(() => {
        const active = document.querySelector('[data-workbench]').shadowRoot.activeElement;
        const rect = active.getBoundingClientRect();
        return rect.top >= 0 && rect.bottom <= innerHeight;
      });
      const narrow = await controlState(page);
      const sizes = await host(page).locator('button,select').evaluateAll((nodes) =>
        nodes.map((node) => {
          const { width, height } = node.getBoundingClientRect();
          return { control: node.id || node.textContent, width, height };
        }));
      const sameControl = await wb.get('next').evaluate((node, earlier) => node === earlier, control);
      const steps = [];
      let revealedAnswer;
      for (const index of item.frames.keys()) {
        await wb.get('next').press(index === 0 ? 'Enter' : 'Space');
        const measured = await controlState(page);
        steps.push(measured);
        if (index === 0) {
          await wb.get('reveal').press('Space');
          revealedAnswer = (await controlState(page)).answer;
        }
      }
      const terminal = await controlState(page);
      const nextAtTerminal = await wb.get('next').isEnabled();
      const playAtTerminal = await wb.get('play').isEnabled();
      await page.keyboard.press('Enter');
      const reset = await controlState(page);
      return { begin, playInitiallyEnabled, nextInitiallyEnabled, playAfterEmptySubmit, answerLockedAfterPrediction,
        tabTarget, backtabTarget, sameControl, narrow, sizes, steps, revealedAnswer, terminal, nextAtTerminal, playAtTerminal,
        reset, resetScenario: await wb.scenario.inputValue(), resetPrediction: await wb.prediction.inputValue(), layout: await layout(page) };
    }), { measurement: { kind: 'manual', url: url(), scenario: item, controlCount: 8 } });
}

add('workbench-play-race', 'single scheduled frame, first-frame race, cancellation, scenario switching and terminal', () =>
  withPage({ viewport: { width: 390, height: 740 }, reducedMotion: 'reduce' }, async (page) => {
    await open(page);
    const wb = await operate(page);
    await wb.scenario.selectOption(scenarios[1].id);
    await predict(wb);
    await wb.get('pause').scrollIntoViewIfNeeded();
    const points = await host(page).evaluate((element) => {
      const root = element.shadowRoot;
      element.marClicks = [];
      const clicks = new WeakMap();
      const state = () => ({
        at: performance.now(),
        step: root.querySelector('[data-progress]').textContent,
        revealDisabled: root.querySelector('[data-reveal]').disabled,
        answerHidden: root.querySelector('#answer').hidden,
        answer: root.querySelector('#answer').textContent,
      });
      root.addEventListener('click', (event) => {
        const name = ['play', 'pause'].find((action) => event.target.hasAttribute('data-' + action));
        if (!name) return;
        const click = { name, trusted: event.isTrusted, ...state() };
        clicks.set(event, click);
        element.marClicks.push(click);
      }, { capture: true });
      root.addEventListener('click', (event) => {
        const click = clicks.get(event);
        if (click) click.after = state();
      });
      return ['play', 'pause'].map((name) => {
        const { x, y, width, height } = root.querySelector('[data-' + name + ']').getBoundingClientRect();
        return [x + width / 2, y + height / 2];
      });
    });
    await page.mouse.click(...points[0]);
    await page.mouse.click(...points[1]);
    const clicks = await host(page).evaluate((element) => element.marClicks);
    assert.deepEqual(clicks.map(({ name, trusted }) => [name, trusted]), [['play', true], ['pause', true]]);
    const requested = clicks[1];
    await page.waitForTimeout(900);
    const cancelled = await controlState(page);
    if (!requested.step.startsWith('第 0/')) {
      throw new Blocked('actual pause arrived after first frame: ' + JSON.stringify(clicks));
    }
    await wb.get('play').click({ clickCount: 2 });
    const ready = await page.waitForFunction(() => {
      const root = document.querySelector('[data-workbench]').shadowRoot;
      const step = root.querySelector('[data-progress]').textContent;
      if (step.startsWith('第 0/')) return false;
      const pause = root.querySelector('[data-pause]');
      const { x, y, width, height } = pause.getBoundingClientRect();
      return { step, pauseDisabled: pause.disabled, point: [x + width / 2, y + height / 2] };
    });
    const reached = await ready.jsonValue();
    if (!reached.step.startsWith('第 1/')) {
      throw new Blocked('required first frame was missed before dispatching native pause: ' + JSON.stringify(reached));
    }
    if (reached.pauseDisabled) {
      return { clicks, cancelled, reached, reason: 'Pause was disabled in the observed first frame' };
    }
    await page.mouse.click(...reached.point);
    const pauseAtFirstFrame = await host(page).evaluate((element) => element.marClicks.slice(2)
      .find((click) => click.name === 'pause'));
    const first = await controlState(page);
    if (!pauseAtFirstFrame && first.progress.startsWith('第 1/')) {
      return { clicks, cancelled, reached, first, reason: 'Native input did not activate Pause while the first frame was displayed' };
    }
    if (!pauseAtFirstFrame?.step.startsWith('第 1/')) {
      throw new Blocked('native pause did not reach the required first frame: ' + JSON.stringify({ clicks, reached, pauseAtFirstFrame, first }));
    }
    await page.waitForTimeout(900);
    const heldAfterPause = await controlState(page);
    await wb.get('play').click();
    await wb.scenario.selectOption(scenarios[2].id);
    await wb.scenario.selectOption(scenarios[0].id);
    await wb.scenario.selectOption(scenarios[2].id);
    await page.waitForTimeout(900);
    const switched = await controlState(page);
    const switchedScenario = await wb.scenario.inputValue();
    await predict(wb, '1/1');
    await wb.get('play').click();
    await page.waitForFunction(() => !document.querySelector('[data-workbench]').shadowRoot.querySelector('[data-reset]').hidden
      && document.querySelector('[data-workbench]').shadowRoot.querySelector('[role="status"]').textContent.startsWith('推演结束'));
    const ended = await controlState(page);
    await page.waitForTimeout(900);
    const heldAtTerminal = await controlState(page);
    await wb.get('reset').click();
    await predict(wb, '1/1');
    await wb.get('play').click();
    await wb.get('reset').click();
    await page.waitForTimeout(900);
    const resetBeforeFrame = await controlState(page);
    return { clicks, cancelled, reached, pauseAtFirstFrame, first, heldAfterPause, switched, switchedScenario, ended, heldAtTerminal, resetBeforeFrame,
      layout: await layout(page) };
  }), { measurement: { kind: 'race', url: url(), initialSteps: scenarios[1].frames.length,
    switchedScenario: scenarios[2].id, finalSteps: scenarios[2].frames.length, final: scenarios[2].frames.at(-1) } });

for (const js of [true, false]) {
  for (const name of Object.keys(expectedText)) {
    const suffix = `${name}-js${Number(js)}`;
    add('lf-download-' + suffix, 'A raw original', () => withPage({ javaScriptEnabled: js }, async (page) => {
      await open(page);
      const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('link', { name, exact: true }).click()]);
      const actual = readFileSync(await download.path());
      const original = source(name);
      const filename = download.suggestedFilename();
      return { pass: actual.equals(original) && filename === name, filename,
        expected: byteEvidence(original), actual: byteEvidence(actual) };
    }), measure('download', name));
    add('lf-dom-range-' + suffix, 'B predeclared E', () => withPage({ javaScriptEnabled: js }, async (page) => {
      await open(page);
      const raw = await (await openCode(page, name)).locator('code').evaluate((code) => {
        const range = document.createRange();
        range.selectNodeContents(code);
        return { dom: code.textContent, range: range.toString() };
      });
      const truth = expected(name);
      const actual = Object.fromEntries(Object.entries(raw).map(([key, value]) => [key, byteEvidence(Buffer.from(value))]));
      return { pass: Object.values(raw).every((value) => truth.equals(Buffer.from(value))), expected: byteEvidence(truth), actual };
    }), measure('dom-range', name));
    add('lf-selection-' + suffix, 'D native Selection.toString by A2 headless operation', () =>
      withPage({ javaScriptEnabled: js }, async (page) => {
        await open(page);
        const { text, ...target } = await readSelection((await openCode(page, name)).locator('code'), true);
        const state = await layout(page);
        const environment = { product, browser: version, os, protocol: new URL(state.url).protocol,
          offline: !state.online, js, ...target, mode: 'headless', action: 'selectAllChildren(code)' };
        const actual = Buffer.from(text);
        const verdict = parsedSelection(expected(name), actual, A2, environment);
        return { ...verdict, expected: byteEvidence(expected(name)), actual: byteEvidence(actual), environment };
      }), selectionPlan('selection', name, js, 'selectAllChildren(code)', 'headless'));
  }
}

const native = (...keys) => {
  if (!nativeInput || !process.env.DISPLAY) throw new Blocked('X11 system input or clipboard capability unavailable');
  try {
    return execFileSync('python3', [resolve(nativeInput), ...keys], { timeout: 10000 });
  } catch (error) {
    throw new Blocked('X11 native operation unavailable (' + keys[0] + '): ' + error.message);
  }
};

let headed;
let headedPage;
const profile = join(output, 'chrome-profile');
async function headedRun() {
  if (!nativeInput || !process.env.DISPLAY) throw new Blocked('headed X11 Chrome environment unavailable');
  if (headedPage && !headedPage.isClosed()) return headedPage;
  try {
    headed = await chromium.launchPersistentContext(profile, {
      executablePath, headless: false, viewport: null, offline: true, reducedMotion: 'reduce',
      args: ['--window-size=1448,964', '--window-position=0,0'],
    });
    [headedPage] = headed.pages();
    return headedPage;
  } catch (error) {
    throw new Blocked('headed Chrome could not start: ' + error.message);
  }
}

for (const name of Object.keys(expectedText)) {
  add('lf-button-' + name, 'C actual source-copy click backed by system clipboard', async () => {
    const page = await headedRun();
    await page.bringToFront();
    await open(page);
    const panel = await openCode(page, name);
    await panel.getByRole('button', { name: '复制', exact: true }).click();
    await panel.getByRole('button', { name: /^(已复制|请手动复制)$/ }).waitFor();
    if (!await panel.getByRole('button', { name: '已复制', exact: true }).count()) {
      throw new Blocked('browser could not copy to system clipboard');
    }
    const actual = native('clipboard');
    const original = source(name);
    return { pass: actual.equals(original), expected: byteEvidence(original), actual: byteEvidence(actual), layout: await layout(page) };
  }, measure('button', name));
}

function observedXvfb() {
  const display = /^:(\d+)(?:\.0)?$/.exec(process.env.DISPLAY ?? '')?.[1];
  if (display === undefined) return null;
  try {
    const lock = readFileSync('/tmp/.X' + display + '-lock', 'utf8');
    const pid = Number(lock.match(/^\s*(\d+)\s*$/)?.[1]);
    const exe = readlinkSync('/proc/' + pid + '/exe');
    const args = readFileSync('/proc/' + pid + '/cmdline', 'utf8').split('\0');
    if (basename(exe) === 'Xvfb' && args.includes(':' + display)
        && statSync('/tmp/.X11-unix/X' + display).isSocket()) {
      return { server: 'Xvfb', display: ':' + display, pid };
    }
  } catch {
    // The strict E comparison still applies when the server cannot be identified.
  }
  return null;
}

let nativeSelection;
add('lf-headed-drag', 'D real X11 mouse drag', async () => {
  const page = await headedRun();
  await page.bringToFront();
  await open(page);
  const panel = await openCode(page, 'one-lf.txt');
  const code = panel.locator('code');
  await code.scrollIntoViewIfNeeded();
  const coordinates = await code.evaluate((node) => {
    const range = document.createRange();
    range.selectNodeContents(node);
    const first = [...range.getClientRects()].find((rect) => rect.width > 0);
    const x = screenX + (outerWidth - innerWidth) / 2;
    const y = screenY + outerHeight - innerHeight - (outerWidth - innerWidth) / 2;
    return [Math.round(first.left + x - 2), Math.round(first.top + first.height / 2 + y),
      Math.round(first.right + x + 2), Math.round(first.top + first.height / 2 + y)];
  });
  native('drag', ...coordinates.map(String));
  const raw = await readSelection(code);
  const { text, ...target } = raw;
  const state = await layout(page);
  const environment = { product, browser: version, os, protocol: new URL(state.url).protocol, offline: !state.online,
    js: true, ...target, mode: 'headed X11', action: 'single-line mouse drag',
    width: state.width, height: state.height, dpr: state.dpr, xvfb: observedXvfb() };
  if (environment.xvfb) environment.mode = 'headed Xvfb/X11';
  nativeSelection = { code, raw };
  const actual = Buffer.from(text);
  const verdict = parsedSelection(expected('one-lf.txt'), actual, A2, environment);
  const observation = { ...verdict, expected: byteEvidence(expected('one-lf.txt')),
    actual: byteEvidence(actual), coordinates, environment };
  try {
    observation.screenshot = await screenshot(page, 'mar-lf-native-selection.png');
  } catch (error) {
    observation.screenshotIssue = String(error.message ?? error);
  }
  return observation;
}, selectionPlan('headed-drag', 'one-lf.txt', true, 'single-line mouse drag', 'headed X11'));

add('lf-ctrl-c', 'D auxiliary real X11 Ctrl+C compared strictly against E', async () => {
  if (!nativeSelection || !nativeSelection.raw.text) throw new Blocked('no observed native mouse selection to copy');
  const { code, raw } = nativeSelection;
  const current = await readSelection(code);
  if (!current.anchorWithin || !current.focusWithin || !current.rangeWithin || current.rangeCount !== 1
      || current.text !== raw.text) {
    throw new Blocked('native selection no longer matches the captured preview code');
  }
  native('Control_L+c');
  const actual = native('clipboard');
  const truth = expected('one-lf.txt');
  return { pass: actual.equals(truth), expected: byteEvidence(truth), actual: byteEvidence(actual) };
}, { applicability: 'optional', ...measure('ctrl-c', 'one-lf.txt') });

async function observedVisibility(page, hidden) {
  const deadline = Date.now() + 6400;
  do {
    const events = await host(page).evaluate((element) => element.marVisibility);
    const event = events.findLast((item) => item.hidden === hidden);
    if (event) return event;
    await page.waitForTimeout(80);
  } while (Date.now() < deadline);
  throw new Blocked('actual tab switch did not produce visibility state ' + hidden);
}

add('workbench-native-hidden', 'actual Chrome foreground/background before and after first frame', async () => {
  const page = await headedRun();
  const retained = [];
  for (const afterFirst of [false, true]) {
    await page.bringToFront();
    await open(page);
    const wb = await operate(page);
    await wb.scenario.selectOption(scenarios[1].id);
    await predict(wb);
    await host(page).evaluate((element) => {
      const root = element.shadowRoot;
      element.marVisibility = [];
      document.addEventListener('visibilitychange', (event) => {
        element.marVisibility.push({ hidden: document.hidden, at: performance.now(), trusted: event.isTrusted,
          step: root.querySelector('[data-progress]').textContent,
          revealDisabled: root.querySelector('[data-reveal]').disabled });
      });
    });
    await wb.get('play').click();
    if (afterFirst) {
      await page.waitForFunction(() => document.querySelector('[data-workbench]').shadowRoot
        .querySelector('[data-progress]').textContent.startsWith('第 1/'));
    }
    native('Control_L+t');
    try {
      const switchEvent = await observedVisibility(page, true);
      if (!switchEvent.step.startsWith(afterFirst ? '第 1/' : '第 0/')) {
        throw new Blocked('actual tab switch did not arrive in the required frame: ' + JSON.stringify(switchEvent));
      }
      await page.waitForTimeout(950);
      const hidden = await layout(page);
      const after = await controlState(page);
      retained.push({ switchEvent, hidden, after });
    } finally {
      native('Control_L+w');
    }
    const returnEvent = await observedVisibility(page, false);
    await page.waitForTimeout(950);
    const returned = await controlState(page);
    retained.at(-1).returnEvent = returnEvent;
    retained.at(-1).returned = returned;
  }
  return { retained };
}, { measurement: { kind: 'visibility', url: url(), steps: scenarios[1].frames.length } });

add('workbench-native-zoom', 'actual Chrome 200%, keyboard focus geometry and offline', async () => {
  const page = await headedRun();
  await page.bringToFront();
  await open(page);
  const wb = await operate(page);
  await predict(wb);
  native('Tab');
  const originalFocus = (await controlState(page)).active;
  const original = await layout(page);
  native(...Array(5).fill('Control_L+equal'));
  try {
    await page.waitForFunction(({ width, dpr }) =>
      Math.abs(innerWidth * 2 - width) <= 2 && devicePixelRatio === dpr * 2, original);
    const zoomed = await layout(page);
    const focused = (await controlState(page)).active;
    return { original, originalFocus, zoomed, focused, screenshot: await screenshot(page, 'mar-native-200.png') };
  } finally {
    native('Control_L+0');
  }
}, { measurement: { kind: 'zoom', url: url(), screenshot: 'mar-native-200.png' } });

const plan = jobs.map(({ action: _, ...item }) => item);
const evidencePath = join(output, 'records');
try {
  if (verifyOnly) {
    console.log(JSON.stringify(verifyRun()));
  } else {
    await runPlan();
  }
} finally {
  await headed?.close();
  await browser.close();
  if (!verifyOnly) rmSync(profile, { recursive: true, force: true });
}

function verifyRun() {
  assert.deepEqual(JSON.parse(readFileSync(join(output, 'plan.json'))), { identity, plan }, 'sealed plan differs from fixture and commands');
  return verifyDiagnostic(evidencePath, plan, identity);
}

async function runPlan() {
  writeFileSync(join(output, 'plan.json'), JSON.stringify({ identity, plan }, null, 2) + '\n', { flag: 'wx' });
  const evidence = new DiagnosticEvidence(evidencePath, plan, identity);
  for (const { id, action, measurement } of jobs) {
    await evidence.check(id, async () => {
      const observed = await action();
      if (typeof observed.pass === 'boolean') return observed; // LF predicates are replayed independently.
      return { ...observed, pass: browserObservationPass(measurement, observed) };
    });
    const result = evidence.results.get(id);
    console.log(result.status, id, result.observed.reason ?? '');
  }
  const receipt = evidence.seal();
  verifyRun();
  console.log(JSON.stringify({ result: receipt.result, firstFailure: receipt.firstFailure, identity }));
  process.exitCode = { PASS: 0, FAIL: 1, BLOCKED: 2 }[receipt.result];
}
