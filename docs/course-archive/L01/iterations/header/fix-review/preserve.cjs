const {chromium}=require(process.env.MAR_PLAYWRIGHT_MODULE);
(async()=>{
const browser=await chromium.launch({channel:'chromium',executablePath:process.env.MAR_BROWSER_EXECUTABLE})
try{
for(const width of [320,390]){
 const page=await browser.newPage({offline:true,viewport:{width,height:width===320?900:844}})
 const get=()=>page.evaluate(async()=>{for(let i=0;i<6;i++)await new Promise(requestAnimationFrame);return [scrollY,decodeURIComponent(location.hash),document.querySelector('.lds-toc [aria-current]')?.getAttribute('href'),document.activeElement.id,document.querySelector('.lds-toc').open]})
 const summary=page.locator('.lds-toc summary'), links=page.locator('.lds-toc a')
 for(const fast of [false,true])for(const offset of [140]){
 for(let t=1;t<=50;t++){
 await page.goto('about:blank');await page.goto('file://'+__dirname+'/page.html');await page.evaluate(()=>Promise.all([document.fonts.ready,...Array.from(document.images,i=>i.decode())]))
 await summary.press('Enter');await links.last().press('Enter');await get()
 await page.evaluate(d=>scrollBy(0,d),offset)
 const initial=await get()
 await summary.evaluate(e=>e.click());await links.first().evaluate(e=>e.focus({preventScroll:true}));await get()
 if(fast)await page.evaluate(()=>{window.log=[];addEventListener('popstate',()=>{addEventListener('popstate',()=>log.push('B'),{once:true});requestAnimationFrame(()=>log.push('F'));history.back()},{once:true});addEventListener('hashchange',()=>log.push('H'),{once:true})})
 await page.keyboard.press('Enter')
 if(!fast){await get();await page.goBack()}else await page.waitForFunction(()=>log.length===3)
 const back=await get(),order=await page.evaluate(()=>window.log?.join(''))
 await page.goForward();const forward=await get()
 const ok=initial[0]===back[0]&&initial[1]===back[1]&&back[2]===back[1]&&!back[4]&&forward[1]===forward[2]&&forward[1]!==back[1]&&!forward[4]
 if(!ok||!fast||order==='BFH'||t===50) console.log(JSON.stringify({width,fast,offset,t,order,initial,back,forward,ok}))
 if(!fast||order==='BFH')break
 }}await page.close()
}
}finally{await browser.close()}
})()
