#!/usr/bin/env node
// Offline, per-reviewer browser evidence for the sealed MAR preview.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import fs from 'node:fs';
import {createRequire} from 'node:module';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';

const {values} = parseArgs({options: {
  html:{type:'string'}, source:{type:'string'}, out:{type:'string'}, engineering:{type:'string'},
}});
if (!values.html || !values.source || !values.out) {
  throw Error('Usage: node scripts/smoke-mar.mjs --html preview.html --source content.md --out evidence [--engineering DIR]');
}
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.MAR_PLAYWRIGHT_MODULE || 'playwright-core');
const launch = {channel:'chromium', executablePath:process.env.MAR_BROWSER_EXECUTABLE};
const file = fs.realpathSync(values.html);
const url = pathToFileURL(file).href;
const source = fs.realpathSync(values.source);
const candidate = path.dirname(source);
const out = path.resolve(values.out);
fs.mkdirSync(out, {recursive:true});
assert.equal(fs.realpathSync(out), out);
const root = path.basename(path.resolve(out, '../..')) === 'tasks' ? path.resolve(out, '../../..') : out;
const sum = name => createHash('sha256').update(fs.readFileSync(name)).digest('hex');
const ref = name => ({path:path.relative(root, name), sha256:sum(name)});
const log = path.join(out, 'browser.jsonl');
const record = (step, result) => fs.appendFileSync(log, JSON.stringify({at:new Date(), step, result})+'\n');
const report = {htmlSha256:sum(file), url, widths:[], screenshots:[]};
const config = path.join(candidate, 'render.json');
const bindings = fs.existsSync(config) ? JSON.parse(fs.readFileSync(config)).bindings : [];
const expected = kind => bindings.filter(b => b.kind === kind);
const scenarios = expected('workbench').map(b => {
  assert.equal(b.adapter, 'mar.scenario');
  const name = fs.realpathSync(path.resolve(candidate, decodeURIComponent(b.target.split('#')[0])));
  assert(name.startsWith(candidate + path.sep));
  return {name, ...JSON.parse(fs.readFileSync(name))};
});
fs.writeFileSync(log, '', {flag:'wx'});
record('inputs', {url, sha256:report.htmlSha256, sourceSha256:sum(source), node:process.version, args:process.argv.slice(2)});

async function shot(page, name) {
  const target = path.join(out, name+'.png');
  const session = await page.context().newCDPSession(page);
  const {data} = await session.send('Page.captureScreenshot', {captureBeyondViewport:false});
  await session.detach();
  fs.writeFileSync(target, Buffer.from(data, 'base64'), {flag:'wx'});
  report.screenshots.push(ref(target));
}

async function open(context, test) {
  const errors = [];
  const page = await context.newPage();
  page.setDefaultTimeout(8000);
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', e => { if (e.type() === 'error') errors.push(e.text()); });
  page.on('requestfailed', r => errors.push(r.failure()?.errorText));
  page.on('request', r => {
    if (r.url().split('#')[0] !== url && !r.url().startsWith('data:')) errors.push(r.url());
  });
  await page.goto(url, {waitUntil:'load'});
  assert.equal(page.url(), url);
  assert(await page.locator('main h1').isVisible());
  assert(await page.locator('img').evaluateAll(imgs => imgs.every(img => img.complete && img.naturalWidth > 0 && img.alt)));
  await test(page);
  assert.deepEqual(errors, []);
  record('offline requests and page errors', errors);
}

async function geometry(page, state) {
  const metrics = await page.evaluate(() => {
    const blocks = [...document.querySelectorAll('main > :is(.lds-reading,.lds-wide,.lds-workbench)')];
    return {width:innerWidth, height:innerHeight, dpr:devicePixelRatio, scroll:document.documentElement.scrollWidth,
      blocks:blocks.length, offset:Math.max(...blocks.map(el => {
        const rect = el.getBoundingClientRect();
        return Math.abs(rect.left + rect.width/2 - innerWidth/2);
      })), toc:document.querySelector('.lds-toc').open};
  });
  record(state, metrics);
  assert(metrics.scroll <= metrics.width + 1 && metrics.blocks && metrics.offset <= 1, JSON.stringify(metrics));
  return metrics;
}

async function disclosures(page, capture) {
  for (const [kind, selector] of Object.entries({
    handout:'[data-kind=handout]', answers:'[data-kind=answer]', source:'.source-evidence[data-path]',
    'wide-figure':'.lds-figure-scroll', workbench:'[data-mar-scenario]',
  })) assert.equal(await page.locator(selector).count(), expected(kind).length, kind);
  assert.equal(await page.locator('main details[open]').count(), 0);
  const folds = page.locator('details:is([data-kind],.source-evidence,.lds-figure-alternative)');
  for (const fold of await folds.all()) {
    if (!await fold.isVisible()) continue;
    const summary = fold.locator(':scope > summary');
    await summary.press('Space');
    assert(await fold.evaluate(el => el.open));
    const kind = await fold.getAttribute('data-kind');
    if (capture && kind) {
      await fold.scrollIntoViewIfNeeded();
      await shot(page, capture+'-'+kind);
    }
    await summary.press('Enter');
    assert(!await fold.evaluate(el => el.open));
  }
  record('Space / Enter disclosures', await folds.count());
}

async function navigation(page, width) {
  const toc = page.locator('.lds-toc');
  const links = toc.locator('a');
  const targets = await page.locator('main h2').evaluateAll(nodes => nodes.filter(n => !n.closest('details')).map(n => '#'+n.id));
  assert.deepEqual(await links.evaluateAll(nodes => nodes.map(n => n.getAttribute('href'))), targets);
  await page.keyboard.press('Tab');
  assert(await page.locator('.lds-skip-link').evaluate(el => document.activeElement === el && el.matches(':focus-visible')));
  await page.keyboard.press('Tab');
  const focus = await toc.locator('summary').evaluate(el => ({
    focused:document.activeElement === el && el.matches(':focus-visible'), outline:getComputedStyle(el).outline,
  }));
  record('keyboard Tab to skip and TOC', focus);
  assert(focus.focused && !focus.outline.includes('none'));
  if (width < 1200) await page.keyboard.press('Enter');
  assert(await toc.evaluate(el => el.open));
  await shot(page, width+'-toc');
  await page.keyboard.press('Escape');
  assert(await toc.evaluate(el => !el.open && document.activeElement === el.querySelector('summary')));
  await page.keyboard.press('Enter');
  if (targets.length) {
    await links.last().press('Enter');
    await page.waitForFunction(hash => '#'+document.activeElement.id === hash &&
      document.querySelector('.lds-toc [aria-current=location]')?.getAttribute('href') === hash, targets.at(-1));
    assert.equal(await toc.evaluate(el => el.open), width >= 1200);
    await page.evaluate(() => scrollTo({top:0, behavior:'instant'}));
    await page.waitForFunction(hash => document.querySelector('.lds-toc [aria-current=location]')?.getAttribute('href') === hash, targets[0]);
  }
  for (const deep of await page.locator('details[data-kind] h2').all()) {
    const id = await deep.getAttribute('id');
    await page.goto(url+'#'+encodeURIComponent(id));
    await deep.waitFor({state:'visible'});
  }
  record('H2 navigation, scroll tracking and folded fragments', targets);
  await page.goto(url);
  await page.reload();
  for (const [section, fraction] of [['middle',0.5],['end',1]]) {
    await page.evaluate(f => scrollTo({top:document.documentElement.scrollHeight*f, behavior:'instant'}), fraction);
    await shot(page, width+'-'+section);
  }
  for (const [idx, figure] of (await page.locator('.lds-figure-scroll').all()).entries()) {
    await figure.scrollIntoViewIfNeeded();
    if (await figure.evaluate(el => el.scrollWidth > el.clientWidth)) {
      await figure.press('ArrowRight');
      await page.waitForFunction(() => document.activeElement.scrollLeft > 0);
      await figure.press('Home');
    }
    await shot(page, width+'-figure-'+idx);
  }
}

async function fidelity(page) {
  for (const [i, fold] of (await page.locator('details.source-evidence[data-path]').all()).entries()) {
    const {path:name, start, end} = await fold.evaluate(el => ({...el.dataset}));
    assert(!path.isAbsolute(name) && !name.split('/').includes('..'));
    const href = await fold.locator('a[href^="https://github.com/"]').getAttribute('href');
    const sha = new URL(href).pathname.split('/')[4];
    assert.match(sha, /^[0-9a-f]{40}$/);
    assert(fs.readFileSync(source,'utf8').includes(href));
    const bytes = values.engineering ? fs.readFileSync(path.join(values.engineering,name))
      : execFileSync('git',['cat-file','blob',sha+':'+name],{env:{...process.env,GIT_NO_LAZY_FETCH:'1'}});
    const lines = bytes.toString('utf8').split(/\r?\n/).slice(start-1, Number(end));
    await fold.locator('summary').press('Space');
    const code = fold.locator('pre code');
    const text = await code.textContent();
    if (!await fold.locator('a[download]').count()) assert.equal(text, lines.join('\n'));
    await code.scrollIntoViewIfNeeded();
    await code.evaluate(el => {
      const range = document.createRange();
      range.selectNodeContents(el);
      getSelection().removeAllRanges();
      getSelection().addRange(range);
    });
    await page.keyboard.press('Control+c');
    assert(await page.evaluate(async () => await navigator.clipboard.readText() === getSelection().toString()));
    if (i === 0) await shot(page, 'source-copy');
    await fold.locator('summary').press('Enter');
    record('source and keyboard copy', {sha, name, start, end});
  }
  for (const anchor of await page.locator('a[download]').all()) {
    const name = await anchor.getAttribute('download');
    const data = await anchor.getAttribute('href');
    const embedded = Buffer.from(data.split(',')[1].split('#')[0], 'base64');
    const files = fs.readdirSync(candidate,{recursive:true}).filter(p => path.basename(p) === name);
    assert(files.some(p => fs.readFileSync(path.join(candidate,p)).equals(embedded)), 'attachment mismatch: '+name);
    const opened = await anchor.evaluate(el => {
      const fold = el.closest('details');
      return fold && !fold.open;
    });
    if (opened) await anchor.locator('xpath=ancestor::details[1]/summary').press('Enter');
    const [download] = await Promise.all([page.waitForEvent('download'), anchor.click()]);
    assert.equal(download.suggestedFilename(), name);
    assert(fs.readFileSync(await download.path()).equals(embedded));
    if (opened) await anchor.locator('xpath=ancestor::details[1]/summary').press('Enter');
    record('download', {name, bytes:embedded.length});
  }
}

async function scenario(page, bench, data, label, mode) {
  const {scenarioId, prediction, steps, input, evidence} = data;
  const at = key => bench.locator('[data-workbench-'+key+']');
  const next = at('next'), play = at('play'), reset = at('reset');
  const snapshot = bench.locator('[data-mar-snapshot]');
  const radios = bench.locator('input[type=radio]');
  const message = bench.locator('[data-mar-prediction-feedback]');
  const given = bench.locator('[aria-label="模拟输入"] code');
  assert.equal(await given.textContent(), input);
  assert.equal(await bench.getAttribute('aria-label'), '模拟回放：'+scenarioId);
  assert((await bench.textContent()).includes('模拟，不代表实测。'+evidence));
  const fixed = bench.locator('[data-mar-static]');
  if (mode === 'static') {
    assert(await next.isHidden() && await radios.first().isHidden());
    await fixed.locator('summary').press('Enter');
    const list = fixed.locator('li');
    assert.equal(await list.count(), steps.length);
    for (const [i, step] of steps.entries()) {
      const item = list.nth(i);
      assert(await item.isVisible() && (await item.textContent()).includes(step.explanation));
      assert.equal(await item.locator('code').textContent(), step.snapshot);
      assert.equal(await item.locator('strong').textContent(), step.status);
    }
    await fixed.scrollIntoViewIfNeeded();
  } else {
    assert(await play.isDisabled() && await next.isDisabled() && await snapshot.isHidden() && await fixed.isHidden());
    if (label.endsWith('-0')) {
      await radios.first().scrollIntoViewIfNeeded();
      await shot(page, label+'-initial');
    }
    assert.equal(await bench.locator('legend').textContent(), prediction.question);
    assert.deepEqual(await bench.locator('label').evaluateAll(nodes => nodes.map(n => n.textContent.trim())), prediction.choices);
    for (const choice of [prediction.choices.findIndex((_,i) => i !== prediction.answer),prediction.answer]) {
      await radios.nth(choice).press('Space');
      assert(await next.isDisabled());
      await bench.locator('button[type=submit]').press('Enter');
      assert.equal(await message.textContent(), (choice === prediction.answer ? '预测正确。' : '预测不正确。') + prediction.feedback[choice]);
    }
    for (const [i, step] of steps.entries()) {
      if (i) await next.press('Enter');
      assert.equal(await snapshot.textContent(), step.snapshot);
      assert.equal(await at('explanation').textContent(), step.explanation);
      assert.equal(await bench.getAttribute('data-state'), step.status);
      assert.equal(await at('step').textContent(), i+' / '+(steps.length-1)+' 步');
    }
    assert(await next.isDisabled());
    await at('previous').press('Enter');
    assert.equal(await snapshot.textContent(), steps.at(-2).snapshot);
    if (mode === 'reduced') {
      assert(await play.isDisabled());
      await next.press('Enter');
    } else {
      await play.press('Enter');
      assert.equal(await play.textContent(), '暂停');
      await play.press('Enter');
      assert.equal(await bench.getAttribute('data-state'), 'paused');
      await play.press('Enter');
      await page.waitForFunction(el => el.disabled, await play.elementHandle());
    }
    assert.equal(await snapshot.textContent(), steps.at(-1).snapshot);
    await snapshot.scrollIntoViewIfNeeded();
  }
  await shot(page, label);
  await geometry(page, label);
  record(mode, {scenarioId, file:path.basename(data.name), steps:steps.length, final:steps.at(-1)});
  if (mode !== 'static') {
    await reset.press('Enter');
    assert(await next.isDisabled() && await snapshot.isHidden() && await fixed.isHidden());
    assert.equal(await bench.locator('input:checked').count(), 0);
    assert.equal(await given.textContent(), input);
  }
}

async function regular(browser, width, noJS=false) {
  const context = await browser.newContext({offline:true, javaScriptEnabled:!noJS,
    viewport:{width,height:900}, permissions:['clipboard-read','clipboard-write']});
  try {
    await open(context, async page => {
      const metrics = await geometry(page, noJS ? 'no-js' : 'initial');
      assert.equal(metrics.toc, !noJS && width >= 1200);
      await shot(page, noJS ? 'static' : String(width));
      if (![320,390,1440].includes(width)) return;
      if (!noJS) await navigation(page, width);
      else await page.locator('.lds-toc summary').press('Enter');
      await disclosures(page, width === 390 ? 'mobile' : null);
      if (width === 1440) await fidelity(page);
      const mode = noJS ? 'static' : width === 390 ? 'reduced' : 'interactive';
      if (mode === 'reduced') {
        await page.emulateMedia({reducedMotion:'reduce'});
        assert(await page.evaluate(() => matchMedia('(prefers-reduced-motion: reduce)').matches));
      }
      const remaining = [...scenarios];
      for (const [i,bench] of (await page.locator('[data-mar-scenario]').all()).entries()) {
        const href = await bench.locator('a[download]').getAttribute('href');
        const bytes = Buffer.from(href.split(',')[1].split('#')[0], 'base64');
        const index = remaining.findIndex(s => fs.readFileSync(s.name).equals(bytes));
        assert(index >= 0, 'missing or changed Scenario '+i);
        await scenario(page, bench, remaining.splice(index,1)[0], width+'-'+mode+'-'+i, mode);
      }
      assert.equal(remaining.length, 0);
    });
    if (!noJS) report.widths.push(width);
  } finally { await context.close(); }
}

async function zoom() {
  const dir = fs.mkdtempSync(path.join(tmpdir(), 'mar-zoom-'));
  try {
    const extension = path.join(dir, 'extension');
    fs.mkdirSync(extension);
    fs.writeFileSync(path.join(extension,'manifest.json'), JSON.stringify({manifest_version:3, name:'MAR zoom', version:'1.0', background:{service_worker:'zoom.js'}}));
    fs.writeFileSync(path.join(extension,'zoom.js'), 'chrome.runtime.onInstalled.addListener(() => {});');
    const context = await chromium.launchPersistentContext(path.join(dir,'profile'), {
      ...launch, offline:true, viewport:null, args:['--disable-extensions-except='+extension,'--load-extension='+extension,'--window-size=640,900'],
    });
    try {
      const worker = context.serviceWorkers()[0] || await context.waitForEvent('serviceworker',{timeout:8000});
      await open(context, async page => {
        const before = await geometry(page,'native zoom before');
        const ratio = await worker.evaluate(async () => {
          const [tab] = await chrome.tabs.query({active:true,currentWindow:true});
          await chrome.tabs.setZoomSettings(tab.id, {mode:'automatic',scope:'per-tab'});
          await chrome.tabs.setZoom(tab.id, 2);
          return chrome.tabs.getZoom(tab.id);
        });
        assert.equal(ratio, 2);
        await page.waitForFunction(dpr => devicePixelRatio === dpr * 2, before.dpr);
        const after = await geometry(page,'native zoom after');
        assert(Math.abs(before.width - 2 * after.width) <= 2);
        await shot(page, 'zoom-200');
        report.nativeZoom = 200;
      });
    } finally { await context.close(); }
  } finally { fs.rmSync(dir,{recursive:true, force:true}); }
}

try {
  const browser = await chromium.launch(launch);
  try {
    report.browser = 'Chromium '+browser.version();
    record('offline', report.browser);
    for (const width of [320,390,480,481,767,768,1199,1200,1280,1440]) await regular(browser, width);
    await regular(browser,320,true);
  } finally { await browser.close(); }
  await zoom();
  assert.equal(sum(file), report.htmlSha256);
  Object.assign(report, {offline:true, keyboard:true, reducedMotion:true, noJS:true, log:ref(log)});
  fs.writeFileSync(path.join(out,'browser.json'), JSON.stringify(report,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify(ref(path.join(out,'browser.json'))));
} catch (error) {
  record('failed', String(error));
  throw error;
}
