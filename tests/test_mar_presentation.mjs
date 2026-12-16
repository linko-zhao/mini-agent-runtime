#!/usr/bin/env node
// Targeted regressions on a built preview with scenarios and two folded sections.
// Use the same MAR_PLAYWRIGHT_MODULE and MAR_BROWSER_EXECUTABLE as smoke-mar.mjs.
import {scrollProbe} from '../scripts/smoke-mar.mjs';
import assert from 'node:assert/strict';
import {realpathSync} from 'node:fs';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';

const {values:{html}} = parseArgs({options:{html:{type:'string'}}});
if (!html) throw Error('Usage: node tests/test_mar_presentation.mjs --html preview.html');
const url = pathToFileURL(realpathSync(html)).href;
const {chromium} = createRequire(import.meta.url)(process.env.MAR_PLAYWRIGHT_MODULE || 'playwright-core');

// Keep checking after a presentation error so one run can expose independent failures.
const failures = new Map();
function check(ok, issue, details) {
  if (!ok && !failures.has(issue)) failures.set(issue, details);
}

async function controls(bench, width, id) {
  const rows = await bench.locator('input[type=radio]').evaluateAll(radios => radios.map(radio => {
    const label = radio.labels[0];
    const box = label.getBoundingClientRect();
    const dot = radio.getBoundingClientRect();
    const walker = document.createTreeWalker(label, NodeFilter.SHOW_TEXT);
    const lines = [];
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (!node.data.trim()) continue;
      const range = document.createRange();
      range.setStart(node, node.data.search(/\S/));
      range.setEnd(node, node.length);
      lines.push(...range.getClientRects());
    }
    const first = lines[0];
    return {top:box.top, bottom:box.bottom, height:box.height,
      paired:first && dot.right <= first.left + 1 && dot.bottom > first.top && dot.top < first.bottom,
      aligned:lines.every(line => line.left >= first.left - 1)};
  }));
  const min = width <= 480 ? 44 : 40;
  for (const [i, row] of rows.entries()) {
    const where = {id, choice:i, ...row};
    check(row.paired && row.aligned, 'radio beside first line and clear of continuations', where);
    check(i === 0 || row.top >= rows[i-1].bottom - 1, 'separate choice rows', where);
    check(row.height >= min, 'choice hit area', where);
  }
  const box = await bench.locator('button[type=submit]').boundingBox();
  check(box?.height >= min && box.width >= min, 'submit hit area', {id, box});
}

async function readable(scope, text, id, kind) {
  const target = scope.getByText(text, {exact:true}).filter({visible:true}).first();
  assert(await target.isVisible(), id);
  const overflow = await target.evaluate(node => {
    for (let el = node; el; el = el.parentElement) {
      if (!el.clientWidth || el.scrollWidth <= el.clientWidth + 1) continue;
      const visible = h => h?.checkVisibility() && h.innerText.trim();
      const cue = el.ariaDescribedByElements?.some(visible) ||
        [el.previousElementSibling, el.nextElementSibling].some(h =>
          visible(h) && h.matches('.lds-scroll-cue, [role=note], figcaption'));
      if (cue && el.tabIndex >= 0 && ['auto','scroll'].includes(getComputedStyle(el).overflowX)) continue;
      return {width:el.clientWidth, content:el.scrollWidth};
    }
  });
  check(!overflow, kind+' wraps or has a focusable scroll region with visible cue', {id, ...overflow});
}

async function codeScroll(page, width, javaScriptEnabled) {
  // Workbench input and snapshots are checked separately in each playback state.
  const rows = await page.locator('main pre:not([data-mar-scenario] pre)').evaluateAll(blocks => {
    const folds = [...document.querySelectorAll('main details:not([open]):has(pre:not([data-mar-scenario] pre))')];
    for (const fold of folds) fold.open = true;
    const rows = blocks.map(pre => ({
      kind:pre.dataset.codeKind, width:pre.clientWidth, content:pre.scrollWidth,
      local:pre.tabIndex === 0 && ['auto','scroll'].includes(getComputedStyle(pre).overflowX),
      cue:pre.ariaDescribedByElements?.some(el => el.matches('.lds-scroll-cue') &&
        el.checkVisibility({visibilityProperty:true, opacityProperty:true}) && el.innerText.trim())
    }));
    for (const fold of folds) fold.open = false;
    return rows;
  });
  for (const [index, row] of rows.entries()) {
    if (row.content <= row.width + 1) continue;
    check(row.local && row.cue, row.kind+' overflow needs local scrolling and a visible described cue',
      {viewport:width, javaScriptEnabled, index, ...row});
  }
}

async function interactive(bench, data, id, width, reduced) {
  const {prediction, steps} = data;
  const at = key => bench.locator('[data-workbench-'+key+']');
  const radios = bench.locator('input[type=radio]');
  const verdict = bench.locator('[data-mar-prediction-feedback]');
  const snapshot = bench.locator('[data-mar-snapshot]');
  await controls(bench, width, id);
  assert.equal(await radios.count(), prediction.choices.length);
  const status = async (phase, step = -1, playing = false) => {
    const last = step === steps.length - 1;
    const disabled = await Promise.all(['previous','next','play'].map(key => at(key).isDisabled()));
    assert.deepEqual(disabled, [playing || step <= 0, playing || step < 0 || last, reduced || step < 0 || last], id+' '+phase);
    assert.equal(await snapshot.isVisible(), step >= 0, id+' '+phase);
    const message = await at('feedback').innerText();
    check(message.trim() && await at('feedback').isVisible(), 'visible workbench guidance', {id, phase});
    return message;
  };
  const initial = await status('initial');
  const awaiting = [], submitted = [];
  for (const [i, choice] of prediction.choices.entries()) {
    await bench.locator('label').nth(i).click();
    assert.equal((await bench.locator('label').nth(i).textContent()).trim(), choice.trim());
    assert(await radios.nth(i).isChecked());
    awaiting.push(await status('selected'));
    await bench.locator('button[type=submit]').press('Enter');
    submitted.push(await status('submitted', 0));
    assert(await radios.nth(i).isChecked());
    assert((await verdict.innerText()).includes(prediction.feedback[i]), id);
    assert.equal(await snapshot.textContent(), steps[0].snapshot);
  }
  if (reduced) {
    // Compare guidance at the same viewport, with only the user's preference changed.
    await bench.page().emulateMedia({reducedMotion:'no-preference'});
    await bench.page().waitForFunction(button => !button.disabled, await at('play').elementHandle());
    const normal = await at('feedback').innerText();
    await bench.page().emulateMedia({reducedMotion:'reduce'});
    await bench.page().waitForFunction(button => button.disabled, await at('play').elementHandle());
    const restored = await status('reduced motion', 0);
    check(normal !== submitted.at(-1) && normal !== restored, 'guidance reflects reduced motion', {id, normal});
  } else {
    await at('play').press('Enter');
    const playing = await status('playing', 0, true);
    await at('play').press('Enter');
    const paused = await status('paused', 0);
    check(playing !== paused, 'guidance reflects play and pause', {id, playing});
  }
  let previous;
  const top = () => bench.locator('.lds-workbench-controls').evaluate(el => el.getBoundingClientRect().top + scrollY);
  const initialTop = await top();
  for (const [i, step] of steps.entries()) {
    if (i) await at('next').press('Enter');
    const message = await status('step '+i, i);
    assert(Math.abs(await top() - initialTop) <= 1, id+' playback control movement');
    if (!reduced && i > 0 && i < steps.length - 1) {
      for (const playing of [true, false]) {
        await at('play').press('Enter');
        await status(playing ? 'playing' : 'paused', i, playing);
        assert(Math.abs(await top() - initialTop) <= 1, id+' step '+i+' play/pause control movement');
      }
    }
    assert.equal(await bench.locator('[data-node-state=fresh]').textContent(),'● '+i);
    assert.equal(await snapshot.textContent(), step.snapshot);
    await readable(bench, step.snapshot, id+' step '+i, 'interactive snapshot');
    if (i === steps.length - 1) {
      check(message !== previous && message !== initial && !submitted.includes(message),
        'guidance reflects end of playback', {id, message});
    }
    previous = message;
  }
  await at('previous').press('Enter');
  await status('previous', steps.length-2);
  await radios.last().press('ArrowDown');
  assert(await radios.first().isChecked());
  awaiting.push(await status('reselected'));
  await at('reset').press('Enter');
  const reset = await status('reset');
  assert.equal(await bench.locator('input:checked').count(), 0);
  const cleared = await verdict.textContent();
  assert(!prediction.feedback.some(feedback => cleared.includes(feedback)), id);
  // Compare mutually exclusive states without coupling the test to a translation.
  check(reset === initial || !awaiting.includes(reset), 'selection must not announce reset', {id, reset});
  check(!submitted.includes(reset), 'submission must not announce reset', {id, reset});
  check(submitted.every(m => m !== initial && !awaiting.includes(m)), 'guidance changes when unlocked', {id, submitted});
}

// Exercise a real compact TOC with native fragment traversal. A normal goBack()
// round trip through Playwright can miss the frame queued by the Enter key.
async function navigationFocus(browser) {
  const page = await browser.newPage({offline:true, viewport:{width:1280,height:900}});
  try {
    await page.goto(url);
    await page.locator('.lds-toc summary').focus();
    await page.keyboard.press('Tab');
    assert(await page.locator('.lds-toc a').first().evaluate(el => document.activeElement === el));
    for (const [width, target, hidden] of [[320,'.lds-compact-nav','.lds-toc'],
                                           [1280,'.lds-toc summary','.lds-compact-nav']]) {
      await page.setViewportSize({width,height:900});
      await page.waitForFunction(selector => document.activeElement.matches(selector), target, {timeout:3000});
      assert(await page.locator(target).isVisible());
      assert(await page.locator(hidden).isHidden());
      assert.equal(await page.locator('.lds-toc').evaluate(el => el.open), width === 1280);
    }
    console.log('TOC focus 1280 → 320 → 1280');
  } finally { await page.close(); }
}

async function compactHistory(browser, width) {
  const page = await browser.newPage({offline:true, viewport:{width,height:width === 390 ? 844 : 900}});
  page.setDefaultTimeout(5000);
  const toc = page.locator('.lds-toc');
  const links = toc.locator('a');
  async function landed(phase, target) {
    const state = await toc.evaluate(async el => {
      // Drain fragment scrolling, reflow and the resulting scroll highlight.
      for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
      return {hash:decodeURIComponent(location.hash), open:el.open,
        current:[...el.querySelectorAll('[aria-current]')].map(a => [a.ariaCurrent,a.getAttribute('href')])};
    });
    const landing = await page.evaluate(scrollProbe,{phase,target});
    // Native forward may restore a saved position without transferring focus.
    check(!landing.error && (phase === 'forward' || landing.focused) && !state.open && state.hash === target &&
      state.current.length === 1 && state.current[0][0] === 'location' && state.current[0][1] === target,
      width+' compact TOC '+phase, {...state,...landing});
    return {...state,...landing};
  }
  try {
    // Start with fresh history entries each time. Only count coverage when the
    // browser actually traversed before the pending frame and hashchange.
    for (let attempt = 1; attempt <= 40; attempt++) {
      await page.goto('about:blank');
      await page.goto(url);
      await page.evaluate(() => Promise.all([document.fonts.ready,...[...document.images].map(i => i.decode())]));
      const targets = await links.evaluateAll(nodes => nodes.map(a => a.getAttribute('href')));
      assert(targets.length >= 2);
      const nav = page.locator('.lds-compact-nav');
      await nav.press('End');
      await landed('last',targets.at(-1));
      await nav.focus();
      await page.evaluate(() => {
        const order = window.navigationOrder = [];
        addEventListener('popstate', () => {
          addEventListener('popstate', () => order.push('back'), {once:true});
          requestAnimationFrame(() => order.push('frame'));
          history.back();
        }, {once:true});
        addEventListener('hashchange', () => order.push('hashchange'), {once:true});
      });
      await page.keyboard.press('ArrowDown');
      await page.waitForFunction(() => window.navigationOrder.length === 3);
      const back = await landed('back',targets.at(-1));
      const order = await page.evaluate(() => window.navigationOrder);
      await page.goForward();
      const forward = await landed('forward',targets[0]);
      if (order.join() === 'back,frame,hashchange') {
        console.log({width,attempt,order,back,forward});
        return;
      }
    }
    check(false,width+' compact TOC missed same-frame back',{width});
  } finally { await page.close(); }
}

async function history(page, width) {
  const ids = await page.locator('main details[data-kind]').evaluateAll(folds => folds.map(fold =>
    (fold.querySelector('h3[id], h4[id]') || fold.querySelector('h2[id]'))?.id).filter(Boolean));
  assert(ids.length >= 2, 'need two folded sections with headings');
  const [first, second] = ids.map(id => url+'#'+encodeURIComponent(id));
  async function landed(phase, expected) {
    await page.waitForURL(expected);
    const state = await page.evaluate(async () => {
      await document.fonts.ready;
      // Allow native history restoration and layout changes from opening disclosures.
      for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
      const target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
      const {top, bottom} = target.getBoundingClientRect();
      return {top, bottom, height:innerHeight, open:target.closest('details').open, length:history.length};
    });
    check(state.open && state.top >= -1 && state.bottom <= state.height + 1 && state.bottom > state.top,
      width+' folded heading in viewport after '+phase, {width, ...state});
    return state.length;
  }
  await page.goto(first);
  const start = await landed('first link', first);
  await page.goto(second);
  assert.equal(await landed('second link', second), start+1);
  await page.reload();
  assert.equal(await landed('reload', second), start+1);
  await page.goBack();
  assert.equal(await landed('back', first), start+1);
  await page.goForward();
  assert.equal(await landed('forward', second), start+1);
}

async function run(browser, width, javaScriptEnabled = true) {
  const reduced = width === 390;
  const page = await browser.newPage({offline:true, javaScriptEnabled, viewport:{width,height:900},
    reducedMotion:reduced ? 'reduce' : 'no-preference'});
  page.setDefaultTimeout(5000);
  page.on('pageerror', e => check(false, 'page error', e.message));
  page.on('console', m => check(m.type() !== 'error', 'console error', m.text()));
  page.on('request', r => check(r.url().split('#')[0] === url || r.url().startsWith('data:'), 'external request', r.url()));
  try {
    await page.goto(url);
    const benches = await page.locator('[data-mar-scenario]').all();
    if (javaScriptEnabled && benches.length > 1) {
      const [first, second] = benches;
      await first.locator('input[type=radio]').first().check();
      await first.locator('button[type=submit]').click();
      await first.locator('[data-workbench-next]').click();
      const before = await first.locator('[data-mar-snapshot]').textContent();
      await first.locator('[data-mar-jump]').selectOption({index:1});
      assert(await second.evaluate(el => el === document.activeElement));
      await second.locator('[data-mar-jump]').selectOption({index:0});
      assert(await first.evaluate(el => el === document.activeElement));
      assert.equal(await first.locator('[data-mar-snapshot]').textContent(),before);
      await first.locator('[data-workbench-reset]').click();
    }
    assert(benches.length, 'need a preview containing MAR scenarios');
    for (const [index, bench] of benches.entries()) {
      const href = await bench.locator('a[download]').getAttribute('href');
      const data = JSON.parse(Buffer.from(href.split(',')[1].split('#')[0], 'base64'));
      const id = [width, javaScriptEnabled ? 'interactive' : 'static', index, data.scenarioId].join('/');
      await readable(bench, data.input, id, 'input');
      if (javaScriptEnabled) {
        await interactive(bench, data, id, width, reduced);
      } else {
        const fixed = bench.locator('[data-mar-static]');
        await fixed.locator('summary').press('Enter');
        for (const [i, step] of data.steps.entries()) {
          await readable(fixed.locator('tbody tr').nth(i), step.snapshot, id+' step '+i, 'static snapshot');
        }
      }
    }
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await codeScroll(page, width, javaScriptEnabled);
    if (javaScriptEnabled) await history(page, width);
    console.log({width, javaScriptEnabled, reduced, scenarios:benches.length});
  } finally { await page.close(); }
}

// Mutate only disposable page instances. Keep these negative controls out of
// reviewer evidence and require the specific diagnostic from the real S7 probe.
async function negativeControls(browser) {
  const diagnostics = {
    'missing MAR':'page header MAR',
    'transparent lesson':'page header title',
    'duplicate inner on scroll':'missing or duplicate page header',
  };
  for (const reason of [...Object.keys(diagnostics),'TOC left drift','figure exceeds Reading 0','missing or duplicate page header',
                        'page header breakpoint','page header title','page header geometry','heading obscured']) {
    const page = await browser.newPage({offline:true, viewport:{width:1536,height:864}});
    try {
      await page.goto(url);
      const sample = await page.evaluate(async issue => {
        await document.fonts.ready;
        await Promise.all([...document.images].map(img => img.decode()));
        if (issue === 'TOC left drift') {
          window.addEventListener('scroll', () => {
            document.querySelector('.lds-toc').style.transform = 'translateX(-4px)';
          }, {once:true});
        } else if (issue === 'figure exceeds Reading 0') {
          const image = document.querySelector('main .lds-reading .lds-figure-media img');
          image.style.maxInlineSize = 'none';
          image.style.inlineSize = '150%';
        } else {
          const bar = document.querySelector('.lds-page-header');
          if (issue === 'missing MAR') bar.querySelector('.mar-course-name').remove();
          if (issue === 'transparent lesson') bar.querySelector('.mar-lesson-title').style.color = 'transparent';
          if (issue === 'duplicate inner on scroll') window.addEventListener('scroll', () => {
            bar.append(bar.querySelector('.lds-header-inner').cloneNode(true));
          }, {once:true});
          if (issue === 'missing or duplicate page header') bar.remove();
          if (issue === 'page header breakpoint') bar.style.position = 'static';
          if (issue === 'page header title') bar.style.opacity = '0';
          if (issue === 'page header geometry') window.addEventListener('scroll', () => {
            bar.style.transform = 'translateY(-5px)';
          }, {once:true});
          if (issue === 'heading obscured') {
            const heading = document.querySelector('main h2');
            heading.style.scrollMarginTop = '0';
            heading.scrollIntoView({block:'start',behavior:'instant'});
            return {target:'#'+heading.id};
          }
        }
      },reason);
      const result = await page.evaluate(scrollProbe,sample);
      assert.equal(result.error,diagnostics[reason] ?? reason);
      console.log('rejected',reason,result.frames?.at(-1) ?? result);
    } finally { await page.close(); }
  }
}

const browser = await chromium.launch({channel:'chromium', executablePath:process.env.MAR_BROWSER_EXECUTABLE});
try {
  console.log('Chromium', browser.version());
  await navigationFocus(browser);
  for (const width of [390, 320]) await compactHistory(browser, width);
  await negativeControls(browser);
  for (const width of [320, 390, 768, 1440]) await run(browser, width);
  await run(browser, 320, false);
} finally { await browser.close(); }
for (const [issue, details] of failures) console.error(issue, details);
assert.equal(failures.size, 0, 'presentation regressions');
