const out=require("fs").mkdtempSync(__dirname+"/rerun-");console.log(out)
async function scrollProbe(sample) {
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
    const brand = inner?.querySelector(':scope > .mar-course-name');
    const label = inner?.querySelector(':scope > .mar-lesson-title');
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
    const visible = [brand,label].every(el => {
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
const {chromium}=require(process.env.MAR_PLAYWRIGHT_MODULE)
;(async()=>{
 const b=await chromium.launch({channel:'chromium',executablePath:process.env.MAR_BROWSER_EXECUTABLE})
 for(const width of [390,320])for(let i=0;i<8;i++){ const mode='fast'
 const p=await b.newPage({offline:true,viewport:{width,height:width===390?844:900}})
 await p.goto('file://'+process.argv[2])
 if(!process.env.SKIP)await p.evaluate(scrollProbe)
 await p.evaluate(async()=>{
 await Promise.all([document.fonts.ready,...Array.from(document.images,i=>i.decode())])
 const toc=document.querySelector('.lds-toc'),a=toc.querySelectorAll('a')
 window.events=[]
 const scroll=Element.prototype.scrollIntoView;Element.prototype.scrollIntoView=function(...args){log("scrollIntoView "+this.id);return scroll.apply(this,args)}
 window.log=e=>events.push([Math.round(performance.now()),e.type||e,scrollY,decodeURIComponent(location.hash),document.activeElement.id||document.activeElement.tagName,toc.open,toc.querySelector('[aria-current]')?.hash,Math.round(document.getElementById(decodeURIComponent([...a].at(-1).hash.slice(1))).getBoundingClientRect().top)])
 for(const name of ['focusin','click','scroll','toggle','popstate','hashchange','keydown'])window.addEventListener(name,log,true)
 await new Promise(requestAnimationFrame)
 })
 const toc=p.locator('.lds-toc'),a=toc.locator('a')
 for(const key of ['Tab','Tab',...(width>=1200?[]:['Enter']),'Escape','Enter'])await p.keyboard.press(key)
 await a.last().press('Enter')
 await p.waitForFunction(()=>document.activeElement.tagName==='H2')
 await p.evaluate(()=>log('last'))
 if(mode!=='fast')await p.waitForTimeout(200)
 if(mode==='manual')await p.evaluate(()=>history.scrollRestoration='manual')
 async function enter(l){
 if(mode==='prevent'){await l.evaluate(el=>el.focus({preventScroll:true}));await p.keyboard.press('Enter')}
 else await l.press('Enter')
 if(mode!=='fast')await p.waitForTimeout(200)
 }
 if(width<1200)await enter(toc.locator('summary'))
 const first=await a.first().getAttribute('href')
 await p.evaluate(()=>{addEventListener("popstate",()=>history.back(),{once:true})})
 await enter(a.first())
 await p.waitForTimeout(160)
 const ev=await p.evaluate(()=>{log('back');return events})
 console.log(width,mode,ev.filter(x=>['last','first','back'].includes(x[1])).map(x=>x[2]),ev.at(-1).at(-1))
 require('fs').writeFileSync(out+'/'+width+(process.env.SKIP?"-early":"-sweep")+i+'.json',ev.map(x=>JSON.stringify(x)).join('\n').replace(/^/,'[').replaceAll('\n',',\n')+']')
 await p.close()
 }
 await b.close()
})().catch(e=>{console.error(e);process.exit(1)})
