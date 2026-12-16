import {scrollProbe} from '/workspace/mini-agent-runtime/scripts/smoke-mar.mjs'
import {createRequire} from 'node:module'
const {chromium}=createRequire(import.meta.url)(process.env.MAR_PLAYWRIGHT_MODULE)
const b=await chromium.launch({executablePath:process.env.MAR_BROWSER_EXECUTABLE})
const p=await b.newPage({offline:true})
for(const mutation of ['missing MAR','transparent text','duplicate inner','bad title','hidden']){
await p.goto('file://'+process.env.D+'/L01.html')
await p.evaluate(m=>{
const t=document.querySelector('.mar-lesson-title')
if(m==='missing MAR')document.querySelector('.mar-course-name').remove()
if(m==='transparent text')t.style.color='transparent'
if(m==='duplicate inner')t.parentElement.after(t.parentElement.cloneNode(true))
if(m==='bad title')t.innerText='bad'
if(m==='hidden')t.style.visibility='hidden'
},mutation)
console.log(mutation,await p.evaluate(scrollProbe,{phase:'start'}))
await p.goto('about:blank')
}
await b.close()
