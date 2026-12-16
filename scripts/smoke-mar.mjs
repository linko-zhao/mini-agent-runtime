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

// Registered after the shell's scroll listener, so its rAF updates aria-current
// before our measurement in the same frame. No polling for an eventual match.
export async function scrollProbe(sample) {
  const all = selector => [...document.querySelectorAll(selector)];
  const root = document.documentElement, width = root.clientWidth, height = innerHeight;
  const toc = document.querySelector('.lds-toc');
  const sticky = getComputedStyle(toc).position === 'sticky';
  const blocks = all('main > :is(.lds-reading,.lds-wide,.lds-workbench)');
  const headings = all('main h2').filter(el => !el.closest('details'));
  const threshold = headings.length ? parseFloat(getComputedStyle(headings[0]).scrollMarginTop) : 0;
  // Chromium can report layout boxes inside closed disclosures. Match _Preview.visible.
  const media = all('main figure img').filter(el => !el.closest('details'));
  const benches = all('main [data-mar-scenario]');
  const box = el => {
    const {left,top,right,bottom} = el.getBoundingClientRect();
    return [left,top,right,bottom];
  };
  // The same browser-side measurements serve full sweeps and individual landings.
  const measure = () => {
    const bar = document.querySelector('header.lds-page-header');
    const inner = bar?.querySelector(':scope > div.lds-header-inner');
    const brand = inner?.querySelector(':scope > .lds-brand > .mar-course-name');
    const label = inner?.querySelector(':scope > .lds-brand > .mar-lesson-title');
    if (!inner || all('.lds-page-header').length !== 1 || all('.lds-header-inner').length !== 1)
      return {error:'missing or duplicate page header'};
    if (!brand || brand.innerText.trim() !== 'MAR' || all('.mar-course-name').length !== 1)
      return {error:'page header MAR'};
    if (!label || all('.mar-lesson-title').length !== 1 || brand.nextElementSibling !== label)
      return {error:'page header title'};
    const header = box(bar), position = getComputedStyle(bar).position;
    const title = label.innerText.trim();
    const [left,top,right,bottom] = header;
    const fixed = height > 640;
    const compact = matchMedia('(max-width: 22.5rem)').matches;
    const visible = (!compact || getComputedStyle(brand).clipPath === 'inset(50%)') &&
      (compact ? [label] : [brand,label]).every(el => {
      const rect = el.getBoundingClientRect();
      const style = getComputedStyle(el);
      // checkVisibility ignores transparent glyphs. Chromium serializes zero alpha
      // with a comma for rgba() and a slash for modern color spaces.
      return el.checkVisibility({visibilityProperty:true,opacityProperty:true}) &&
        !/(?:^rgba\(.*,|\/)\s*0\)$/.test(style.webkitTextFillColor) &&
        rect.width > 0 && rect.height > 0 && rect.left >= left-1 && rect.right <= right+1 &&
        rect.top >= top-1 && rect.bottom <= bottom+1 &&
        ((!fixed && top < 0) || bar.contains(document.elementFromPoint(
          rect.left + rect.width/2,rect.top + rect.height/2)));
    });
    let error = null;
    if (!visible || !title || title !== document.title) error = 'page header title';
    else if (position !== (fixed ? 'sticky' : 'static')) error = 'page header breakpoint';
    else if (Math.abs(top + (fixed ? 0 : scrollY)) > 1 || left < -1 || right > width+1 ||
             bottom >= height) error = 'page header geometry';
    return {header,position,title,visible,error};
  };
  if (sample) {
    const state = {width,height,y:scrollY,...measure(),...sample};
    if (state.error) return state;
    const node = sample.target ? document.getElementById(sample.target.slice(1)) : null;
    if (sample.phase === 'start' && document.querySelector('main h1').getBoundingClientRect().top < state.header[3]-1)
      state.error ??= 'body obscured';
    if (node) {
      state.rect = box(node);
      state.focused = document.activeElement === node;
      if (state.rect[1] < Math.max(0,state.header[3])-1 || state.rect[3] > height+1 ||
          state.rect[3] <= state.rect[1] || !node.checkVisibility({visibilityProperty:true,opacityProperty:true}))
        state.error ??= 'heading obscured';
    }
    return state;
  }
  const result = {width,height,sticky,minLeft:Infinity,maxLeft:-Infinity,maxOffset:0,frames:[],error:null};
  const end = Math.max(0,root.scrollHeight - height);
  const positions = new Set([0,end]);
  for (let y = 0; y < end; y += Math.floor(height / 3)) positions.add(y);
  for (const el of [...blocks,...headings,...media,...benches]) {
    const {top,bottom} = el.getBoundingClientRect();
    for (const edge of [top-height,top-threshold,bottom-height,bottom-threshold]) {
      for (const delta of [-2,2]) {
        const y = Math.round(edge+delta);
        if (y > 0 && y < end) positions.add(y);
      }
    }
  }
  const normal = [...positions].sort((a,b) => a-b);
  const fast = [0];
  for (let y = height; y < end; y += height) fast.push(y);
  fast.push(end);
  const check = (ok, reason) => { if (!ok) result.error ??= reason; };
  check(sticky === (width >= 1200 && height > 640), 'TOC layout breakpoint');
  check(blocks.length && end > 0 && scrollY === 0, 'missing scroll range or reading blocks');
  for (const [pass,ys] of [['down',normal],['up',[...normal].reverse()],['fast-down',fast],['fast-up',[...fast].reverse()]]) {
    for (const y of ys) {
      // Instant scrolling updates scrollY synchronously and queues the event.
      // At 200% zoom the rounded end can clamp to the same half-pixel twice.
      const before = scrollY;
      scrollTo({top:y,behavior:'instant'});
      if (scrollY !== before) {
        await new Promise(resolve => {
          const timer = setTimeout(() => {
            result.error = 'scroll event timeout at '+y;
            resolve();
          },8000);
          window.addEventListener('scroll', () => requestAnimationFrame(() => {
            clearTimeout(timer);
            resolve();
          }), {once:true});
        });
      } else await new Promise(requestAnimationFrame);
      const rail = toc.getBoundingClientRect();
      const left = rail.left;
      result.minLeft = Math.min(result.minLeft,left);
      result.maxLeft = Math.max(result.maxLeft,left);
      const centers = blocks.map(el => {
        const rect = el.getBoundingClientRect();
        check(rect.left >= rail.right-1 || rect.right <= left+1 ||
          rect.bottom <= rail.top+1 || rect.top >= rail.bottom-1, 'TOC overlaps '+el.className);
        return (rect.left+rect.right)/2;
      });
      const active = all('.lds-toc a[aria-current]');
      const target = scrollY >= end-2 ? headings.at(-1) :
        headings.findLast(el => el.getBoundingClientRect().top <= threshold+1) ?? headings[0];
      const expected = target ? '#'+target.id : null;
      const current = active[0]?.getAttribute('href') ?? null;
      const {error,...headerState} = measure();
      check(!error,error);
      result.frames.push({...headerState,pass,y:scrollY,left,centers,images:media.map(box),benches:benches.map(box),current,expected});
      result.maxOffset = Math.max(result.maxOffset,...centers.map(x => Math.abs(x-width/2)));
      check(Math.abs(scrollY-y) <= 1, 'scroll destination');
      check(!sticky || result.maxLeft-result.minLeft <= 1, 'TOC left drift');
      check(result.maxOffset <= 1, 'reading center');
      check(active.length === Number(Boolean(target)) && current === expected &&
        (!target || active[0].ariaCurrent === 'location'), 'current heading');
      for (const [i,img] of media.entries()) {
        if (img.closest('.lds-figure-scroll')) continue;
        const reading = img.closest('.lds-reading')?.getBoundingClientRect();
        const rect = img.getBoundingClientRect();
        check(reading && img.parentElement.matches('.lds-figure-media') && !img.closest('.lds-wide') &&
          rect.width > 0 && rect.left >= reading.left-1 && rect.right <= reading.right+1, 'figure exceeds Reading '+i);
        check(Math.abs(rect.height-rect.width*img.naturalHeight/img.naturalWidth) <= 1, 'figure aspect '+i);
      }
      check(root.scrollWidth <= width+1, 'page horizontal overflow');
      if (result.error) return result;
    }
  }
  return result;
}

// Check each inline image while its ancestors are open, before launching the viewer.
export async function inspectFigure(figure) {
  // Keep locators stable when opening a fold changes its [open] attribute.
  const closed = [];
  for (const fold of await figure.locator('xpath=ancestor::details').all()) {
    if (await fold.evaluate(el => el.open)) continue;
    await fold.locator(':scope > summary').press('Enter');
    closed.push(fold);
  }
  assert(await figure.isVisible());
  await figure.evaluate(el => el.scrollIntoView({block:'center',behavior:'instant'}));
  const wide = await figure.locator('img').evaluate(img => {
    const root = document.documentElement;
    const rect = img.getBoundingClientRect();
    if (!img.checkVisibility() || rect.width <= 0 || rect.height <= 0 ||
        root.scrollWidth > root.clientWidth + 1) throw Error('invisible figure or page overflow');
    if (img.closest('.lds-figure-scroll')) return true;
    const reading = img.closest('.lds-reading')?.getBoundingClientRect();
    if (!reading || !img.parentElement.matches('.lds-figure-media') || img.closest('.lds-wide') ||
        rect.left < reading.left-1 || rect.right > reading.right+1) throw Error('figure exceeds Reading');
    if (Math.abs(rect.height-rect.width*img.naturalHeight/img.naturalWidth) > 1) throw Error('figure aspect');
    return false;
  });
  if (wide) {
    const region = figure.locator('.lds-figure-scroll');
    if (await region.evaluate(el => el.scrollWidth > el.clientWidth)) {
      await region.press('ArrowRight');
      await figure.page().waitForFunction(el => el === document.activeElement && el.scrollLeft > 0,
        await region.elementHandle());
      // Home can scroll the page while the viewer records its return position.
      await region.evaluate(el => el.scrollTo({left:0,behavior:'instant'}));
    }
  }
  return closed;
}

if (process.argv[1] && pathToFileURL(fs.realpathSync(process.argv[1])).href === import.meta.url) await main();

async function main() {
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

  async function sweep(page) {
    const result = await page.evaluate(scrollProbe);
    record('scroll',result);
    assert(!result.error, JSON.stringify({reason:result.error, frame:result.frames?.at(-1)}));
  }

  async function headerChecks(page, noJS=false, zoom=false) {
    const sample = async (phase, target) => {
      const state = await page.evaluate(scrollProbe,{phase,noJS,target});
      record('header',state);
      assert(!state.error,JSON.stringify(state));
      if (target) assert(state.rect && (phase !== 'toc' || noJS || state.focused),JSON.stringify(state));
    };
    for (const [phase,fraction] of [['start',0],['middle',0.5],['end',1]]) {
      await page.evaluate(f => scrollTo({top:(document.documentElement.scrollHeight-innerHeight)*f,
        behavior:'instant'}),fraction);
      await sample(phase);
    }
    await page.evaluate(() => scrollTo({top:0,behavior:'instant'}));
    const toc = page.locator('.lds-toc');
    const links = toc.locator('a');
    const hashes = await links.evaluateAll(nodes => nodes.map(node => node.getAttribute('href')));
    if (!hashes.length) return;
    const target = hashes.find(hash => /[\u4e00-\u9fff]/.test(hash)) ?? hashes[0];
    const destination = url+'#'+encodeURIComponent(target.slice(1));
    const nav = page.locator('.lds-compact-nav');
    if (await nav.isVisible()) await nav.selectOption(target.slice(1));
    else {
      if (!await toc.evaluate(el => el.open)) await toc.locator('summary').press('Enter');
      await links.nth(hashes.indexOf(target)).press('Enter');
    }
    await page.waitForURL(destination);
    if (!noJS) await page.waitForFunction(hash => '#'+document.activeElement.id === hash,target);
    await sample('toc',target);
    // A full document navigation resets per-tab zoom. Use native fragment navigation there.
    await page.goto(zoom ? url+await page.locator('.lds-skip-link').getAttribute('href') : 'about:blank');
    await page.goto(destination);
    await page.evaluate(async disabled => {
      await document.fonts.ready;
      if (!disabled) await new Promise(requestAnimationFrame);
    },noJS);
    await sample('fragment',target);
  }

  async function cards(page) {
    const nav = page.locator('.lds-compact-nav');
    if (await nav.isVisible()) {
      const result = await nav.evaluate(el => {
        const links = [...document.querySelectorAll('.lds-toc a')];
        const options = [...el.options].slice(1);
        if (!el.disabled && el.offsetHeight >= 44 && el.offsetWidth >= 44 && links.length === options.length) {
          return {width:innerWidth,height:innerHeight,count:links.length,invalid:links.findIndex((link,i) =>
            link.getAttribute('href') !== '#'+options[i].value || link.textContent !== options[i].textContent)};
        }
      });
      assert(result && result.invalid === -1);
      record('cards',result);
      return;
    }
    const result = await page.locator('.lds-toc a').evaluateAll(nodes => ({
      width:innerWidth,height:innerHeight,count:nodes.length,
      invalid:nodes.findIndex(el => {
        const style = getComputedStyle(el);
        return !el.checkVisibility() || style.textDecorationLine !== 'none' ||
          parseFloat(style.borderInlineStartWidth) !== (el.ariaCurrent ? 2 : 1) || el.offsetHeight < 44;
      }),
    }));
    record('cards',result);
    assert.equal(result.invalid,-1);
  }

  async function viewers(page,label) {
    for (const [index,figure] of (await page.locator('main figure').all()).entries()) {
      const closed = await inspectFigure(figure);
      const trigger = figure.locator('.lds-figure-open');
      if (await figure.locator('.lds-figure-scroll').count()) await shot(page,label+'-figure-'+index);
      const name = label+'-image-'+index;
      await shot(page,name);
      await trigger.focus();
      const before = await page.evaluate(() => scrollY);
      await page.keyboard.press('Enter');
      const dialog = page.locator('dialog.lds-viewer:modal');
      await dialog.waitFor();
      const stage = dialog.locator('.lds-viewer-stage');
      const original = dialog.getByRole('button',{name:'原始尺寸'});
      const fit = dialog.getByRole('button',{name:'适屏'});
      const image = stage.locator('img');
      await image.evaluate(el => el.decode());
      assert.equal(await fit.getAttribute('aria-pressed'),'true');
      assert(await stage.evaluate(el => el.scrollWidth <= el.clientWidth+1 && el.scrollHeight <= el.clientHeight+1));
      await shot(page,name+'-fit');
      await page.keyboard.press('Tab');
      assert(await original.evaluate(el => document.activeElement === el));
      await page.keyboard.press('Enter');
      assert.equal(await original.getAttribute('aria-pressed'),'true');
      assert(await image.evaluate(el => {
        let width = el.naturalWidth;
        if (el.src.startsWith('data:image/svg+xml;base64,')) {
          const svg = new DOMParser().parseFromString(atob(el.src.split(',')[1]),'image/svg+xml').documentElement;
          if (!svg.hasAttribute('width') || svg.getAttribute('width').endsWith('%')) width = svg.viewBox.baseVal.width || width;
        }
        return Math.abs(el.getBoundingClientRect().width-width) <= 1;
      }));
      await shot(page,name+'-original');
      if (await stage.evaluate(el => el.scrollWidth > el.clientWidth+1)) {
        await stage.press('ArrowRight');
        await page.waitForFunction(() => document.activeElement.scrollLeft > 0);
      }
      await fit.press('Enter');
      assert.equal(await fit.getAttribute('aria-pressed'),'true');
      assert(await stage.evaluate(el => !el.scrollLeft && !el.scrollTop &&
        el.scrollWidth <= el.clientWidth+1 && el.scrollHeight <= el.clientHeight+1));
      for (const close of ['Escape','button']) {
        if (close === 'Escape') await page.keyboard.press(close);
        else {
          await trigger.press('Space');
          await dialog.getByRole('button',{name:'关闭'}).press('Enter');
        }
        // :modal stops matching before the queued close handler restores scroll.
        await page.locator('dialog.lds-viewer').waitFor({state:'detached'});
        const result = await trigger.evaluate((el,y) => ({width:innerWidth,height:innerHeight,
          focused:document.activeElement === el,delta:Math.abs(scrollY-y)}),before);
        record('viewer',{index,close,...result});
        assert(result.focused && result.delta <= 1, JSON.stringify(result));
      }
      for (const fold of closed.reverse()) await fold.locator(':scope > summary').press('Enter');
    }
  }

  async function shot(page, name) {
    const target = path.join(out, name+'.png');
    const session = await page.context().newCDPSession(page);
    const {data} = await session.send('Page.captureScreenshot', {captureBeyondViewport:false});
    await session.detach();
    fs.writeFileSync(target, Buffer.from(data, 'base64'), {flag:'wx'});
    report.screenshots.push(ref(target));
  }

  async function open(context, test, noJS=false) {
    const errors = [];
    const page = await context.newPage();
    page.setDefaultTimeout(8000);
    page.on('pageerror', e => errors.push(e.message));
    page.on('console', e => { if (e.type() === 'error') errors.push(e.text()); });
    page.on('requestfailed', r => errors.push(r.failure()?.errorText));
    page.on('request', r => {
      if (r.url().split('#')[0] !== url && !r.url().startsWith('data:')) errors.push(r.url());
    });
    try {
      await page.goto(url, {waitUntil:'load'});
      await page.evaluate(async disabled => {
        await Promise.all([document.fonts.ready,...[...document.images].map(img => img.decode())]);
        if (!disabled) await new Promise(requestAnimationFrame);
      },noJS);
      assert.equal(page.url(), url);
      assert(await page.locator('main h1').isVisible());
      assert(await page.locator('img').evaluateAll(imgs => imgs.every(img => img.complete && img.naturalWidth > 0 && img.alt)));
      await test(page);
      assert.deepEqual(errors, []);
      record('offline requests and page errors', errors);
    } catch (error) {
      record('failure location',await page.evaluate(() => ({width:innerWidth,height:innerHeight,y:scrollY,hash:location.hash})));
      await shot(page,'failure');
      throw error;
    }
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
    const nav = page.locator('.lds-compact-nav');
    const compact = await nav.isVisible();
    const lab = page.locator('.lds-header-lab');
    if (await lab.isVisible()) {
      assert(await lab.evaluate(el => document.activeElement === el &&
        document.getElementById(decodeURIComponent(el.hash.slice(1)))?.compareDocumentPosition(document.querySelector('[data-mar-scenario]')) & Node.DOCUMENT_POSITION_FOLLOWING));
      await page.keyboard.press('Tab');
    }
    const focus = await (compact ? nav : toc.locator('summary')).evaluate(el => ({
      focused:document.activeElement === el && el.matches(':focus-visible'), outline:getComputedStyle(el).outline,
      clear:el.closest('header') ? el.getBoundingClientRect().top >= 0 :
        el.getBoundingClientRect().top >= document.querySelector('.lds-page-header').getBoundingClientRect().bottom-1,
    }));
    record('keyboard Tab to skip and TOC', focus);
    assert(focus.focused && focus.clear && !focus.outline.includes('none'));
    if (!compact && width < 1200) await page.keyboard.press('Enter');
    assert.equal(await toc.evaluate(el => el.open), !compact);
    await cards(page);
    await shot(page, width+'-toc');
    await page.keyboard.press('Escape');
    if (!compact) {
      assert(await toc.evaluate(el => !el.open && document.activeElement === el.querySelector('summary')));
      await page.keyboard.press('Enter');
    } else assert(await nav.evaluate(el => document.activeElement === el));
    if (targets.length) {
      if (compact) await nav.press('End');
      else await links.last().press('Enter');
      await page.waitForFunction(hash => '#'+document.activeElement.id === hash &&
        document.querySelector('.lds-toc [aria-current=location]')?.getAttribute('href') === hash, targets.at(-1));
      assert.equal(await toc.evaluate(el => el.open), width >= 1200);
      if (targets.length > 1) {
        if (compact) await nav.press('ArrowDown');
        else await links.first().press('Enter');
        await page.waitForURL(url+'#'+encodeURIComponent(targets[0].slice(1)));
        for (const [action,target] of [['goBack',targets.at(-1)],['goForward',targets[0]],['reload',targets[0]]]) {
          await page[action]();
          await page.waitForFunction(hash => {
            const current = document.querySelectorAll('.lds-toc [aria-current=location]');
            const rect = document.getElementById(hash.slice(1)).getBoundingClientRect();
            return decodeURIComponent(location.hash) === hash && current.length === 1 &&
              current[0].getAttribute('href') === hash && rect.top >= -1 && rect.bottom <= innerHeight+1;
          },target);
          const landing = await page.evaluate(scrollProbe,{target});
          assert(!landing.error,JSON.stringify(landing));
          record('history',{width,action,...landing});
        }
      }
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
      const list = fixed.locator('tbody tr');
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
        assert.equal(await at('step').textContent(), '第 '+i+' / '+(steps.length-1)+' 步');
      }
      if (label.startsWith('1440-')) {
        const widths = [1440,320,1024,1440];
        const state = () => bench.evaluate(el => [el.dataset.state,el.querySelector('input:checked')?.value,
          ...['[data-mar-snapshot]','[data-mar-prediction-feedback]','[data-workbench-step]','[data-workbench-explanation]']
            .map(selector => el.querySelector(selector).textContent)]);
        const initial = await state();
        const sizes = [];
        for (const width of widths) {
          await page.setViewportSize({width,height:900});
          await page.evaluate(() => new Promise(requestAnimationFrame));
          assert.deepEqual(await state(),initial);
          const layout = await bench.evaluate(el => {
            const buttons = [...el.querySelectorAll('.lds-workbench-controls button')];
            return {width:el.clientWidth, rows:new Set(buttons.map(b => b.offsetTop)).size,
              overflow:el.scrollWidth-el.clientWidth};
          });
          assert(layout.overflow <= 1);
          sizes.push(layout);
        }
        assert(sizes[0].width > sizes[1].width && sizes.every(size => size.rows === 1));
        record('reflow',{scenarioId,file:path.basename(data.name),widths,sizes,preserved:true});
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

  async function regular(browser, width, height, full, noJS=false) {
    const context = await browser.newContext({offline:true, javaScriptEnabled:!noJS,
      viewport:{width,height}, permissions:['clipboard-read','clipboard-write']});
    try {
      await open(context, async page => {
        const metrics = await geometry(page, noJS ? 'no-js' : 'initial');
        assert.equal(metrics.toc, !noJS && width >= 1200);
        await shot(page, noJS ? 'static' : height === 900 ? String(width) : width+'x'+height);
        if (!full) {
          assert.equal(await page.locator('.lds-toc').evaluate(el => getComputedStyle(el).position === 'sticky'),
            width >= 1200 && height > 640);
          return;
        }
        if (!noJS) {
          if (width !== 1440) await sweep(page);
          await navigation(page,width);
          await viewers(page,width);
        }
        else {
          assert.equal(await page.locator('.lds-figure-open').count(),0);
          await page.locator('.lds-toc summary').press('Enter');
        }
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
      },noJS);
      await open(context,page => headerChecks(page,noJS),noJS);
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
          await sweep(page);
          assert(await page.locator('.lds-compact-nav').isVisible());
          await cards(page);
          await page.keyboard.press('Escape');
          await viewers(page,'zoom-200');
          await headerChecks(page,false,true);
          assert.equal(await page.evaluate(() => devicePixelRatio),after.dpr);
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
      for (const [width,height] of [[1280,720],[390,844],[320,900],[1024,768],[1366,768],[1536,864],[1920,1080],[1440,900]])
        await regular(browser,width,height,true);
      for (const width of [480,481,767,768,1199,1200]) await regular(browser,width,900,false);
      for (const height of [639,640,641]) await regular(browser,1200,height,false);
      await regular(browser,320,900,true,true);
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
}
