import {scrollProbe} from '/workspace/mini-agent-runtime/scripts/smoke-mar.mjs'
import {createRequire} from 'node:module'
const {chromium}=createRequire(import.meta.url)(process.env.MAR_PLAYWRIGHT_MODULE)
const b=await chromium.launch({executablePath:process.env.MAR_BROWSER_EXECUTABLE})
for (const file of ['long','L01']) for(const js of [true,false]){
const p=await b.newPage({javaScriptEnabled:js,offline:true})
const url='file://'+process.env.D+'/'+file+'.html'
await p.goto(url)
for(const [width,height] of [[320,900],[1200,641],[1200,640],[1200,639],[1200,900]]){
await p.setViewportSize({width,height})
await p.waitForTimeout(80)
await p.evaluate(()=>scrollTo({top:300,behavior:'instant'}))
const {header,position,error}=await p.evaluate(scrollProbe,{phase:'middle'})
const over=await p.evaluate(()=>{const t=document.querySelector('.mar-lesson-title');return [document.documentElement.scrollWidth-innerWidth,t.offsetHeight,t.scrollHeight]})
await p.goto('about:blank');await p.goto(url)
await p.keyboard.press('Tab'); await p.keyboard.press('Tab')
const focus=await p.evaluate(()=>[document.activeElement.tagName,document.activeElement.getBoundingClientRect().top])
const toc=p.locator('.lds-toc')
if(!await toc.evaluate(e=>e.open))await p.keyboard.press('Enter')
await p.keyboard.press('Tab')
const a=await p.evaluate(()=>[document.activeElement.tagName,document.activeElement.getBoundingClientRect().top,document.activeElement.getAttribute('href')])
await p.keyboard.press('Enter');await p.waitForTimeout(120)
const s=await p.evaluate(scrollProbe,{target:a[2]})
console.log(JSON.stringify({file,js,width,height,header,position,error,over,focus,a,heading:s.rect,e:s.error,focused:s.focused}))
await p.goto('about:blank');await p.goto(url)
}
await p.close()
}
await b.close()
