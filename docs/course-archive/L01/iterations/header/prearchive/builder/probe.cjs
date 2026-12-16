const {chromium}=require(process.env.MAR_PLAYWRIGHT_MODULE);
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.MAR_BROWSER_EXECUTABLE, args:["--no-sandbox"]});
 try {
 console.log(browser.version())
 for(const name of ["preview","long"]) for(const javaScriptEnabled of [true,false]) for(const [width,height] of [[320,900],[390,640],[1440,900]]){
 const page=await browser.newPage({viewport:{width,height},javaScriptEnabled,offline:true})
 await page.goto("file://"+__dirname+"/"+name+".html")
 if(!await page.locator(".lds-toc").evaluate(n=>n.open)) await page.click(".lds-toc summary")
 await page.locator(".lds-toc a").first().click()
 await page.waitForTimeout(100)
 const data=await page.evaluate(()=>{
 const h=document.querySelector("header"), t=document.querySelector(".mar-lesson-title"), dest=document.querySelector("h2")
 return {position:getComputedStyle(h).position,bottom:h.getBoundingClientRect().bottom,width:document.documentElement.scrollWidth,match:t.textContent===document.title && document.title===document.querySelector("h1").textContent,lines:t.clientHeight/parseFloat(getComputedStyle(t).lineHeight),clamp:t.scrollHeight>t.clientHeight,y:dest.getBoundingClientRect().top,margin:getComputedStyle(dest).scrollMarginBlockStart}
 })
 console.log(name,javaScriptEnabled,width,data)
 assert.equal(data.width,width)
 assert.equal(data.position,height>640?"sticky":"static")
 assert.ok(data.match && data.lines<=2 && data.y>=data.bottom && data.y>=0)
 if(name==="preview") assert.ok(!data.clamp)
 await page.close()
 }
 }finally{await browser.close()}
})()
