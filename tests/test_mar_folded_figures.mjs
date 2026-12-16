// Run with the Python renderer and browser environment used by smoke-mar.mjs.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import {createRequire} from 'node:module';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {inspectFigure, scrollProbe} from '../scripts/smoke-mar.mjs';

const {chromium} = createRequire(import.meta.url)(process.env.MAR_PLAYWRIGHT_MODULE || 'playwright-core');
const scripts = fileURLToPath(new URL('../scripts/', import.meta.url));
const common = path.join(scripts, 'fixtures/markdown-render/common');
const temp = fs.mkdtempSync(path.join(tmpdir(), 'mar-folds-'));
const dir = path.join(temp, 'fixture');
try {
  const source = path.join(dir, 'content.md');
  const html = path.join(temp, 'preview.html');
  fs.cpSync(common, dir, {recursive:true});
  fs.copyFileSync(path.join(dir, 'flow.svg'), path.join(dir, 'wide.svg'));
  fs.writeFileSync(source, fs.readFileSync(source, 'utf8').replace('## 讲义\n',
    '## 讲义\n\n![普通图](flow.svg)\n\n![宽图](wide.svg "讲义宽图")\n'));
  fs.writeFileSync(path.join(dir, 'render.json'), JSON.stringify({contract:'1.0', bindings:[
    {target:'#讲义', kind:'handout'},
    {target:'wide.svg', kind:'wide-figure', reason:'保留原始像素间距以供测量'},
  ]}));
  execFileSync('python3', [path.join(scripts, 'build-course-preview.py'), '--source', source, '--output', html]);
  const browser = await chromium.launch({executablePath:process.env.MAR_BROWSER_EXECUTABLE});
  try {
    const page = await browser.newPage({offline:true, viewport:{width:320,height:900}});
    await page.goto(pathToFileURL(html).href);
    await page.evaluate(() => Promise.all([document.fonts.ready, ...[...document.images].map(img => img.decode())]));
    const result = await page.evaluate(scrollProbe);
    execFileSync('python3', ['-c', `
import json, sys
from pathlib import Path
from course_domain import _Preview, _scroll
page = _Preview()
page.feed(Path(sys.argv[1]).read_text())
assert (page.figures, page.visible) == (3, 1)
_scroll(json.load(sys.stdin), page)
`, html], {cwd:scripts, input:JSON.stringify(result)});
    const figures = page.locator('details[data-kind=handout] figure');
    assert.equal(await figures.count(), 2);
    for (const figure of await figures.all()) {
      const folds = await inspectFigure(figure);
      assert.equal(folds.length, 1);
      await folds[0].locator(':scope > summary').press('Enter');
    }
    // Negative controls only affect this temporary browser context.
    const image = figures.first().locator('img');
    await image.evaluate(el => el.style.cssText = 'height:500px!important');
    await assert.rejects(inspectFigure(figures.first()), /figure aspect/);
    await image.evaluate(el => el.style.cssText = 'width:960px!important;max-width:none!important');
    await assert.rejects(inspectFigure(figures.first()), /figure exceeds Reading|page overflow/);
    console.log(browser.version(), result.frames.length, 'frames accepted, folded figures checked');
  } finally { await browser.close(); }
} finally { fs.rmSync(temp, {recursive:true, force:true}); }
