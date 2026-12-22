"use strict";
(() => {
 const source = document.currentScript.src, project = document.currentScript.dataset.project;
 const bar = document.createElement("div");
 bar.style.cssText="background:#eef5f7;color:#173447;padding:12px 20px;font:14px system-ui;display:flex;align-items:center;gap:12px;flex-wrap:wrap;justify-content:space-between;border-bottom:1px solid #cbd5df";
 const home=document.createElement("a");home.href="../../";home.textContent="← Portfolio";home.style.color="#155271";
 const label=document.createElement("span");label.id="browser-runtime";label.setAttribute("role","status");label.textContent="Loading local Python engine… (first visit may take a minute)";
 bar.append(home,label);document.body.prepend(bar);
 const worker = new Worker(new URL("worker.js",source));
 const pending = new Map();let seq=0;let failure;
 function fail(message){failure=message;label.textContent="Python unavailable — "+message;for(const [id,p] of pending){clearTimeout(p.timer);p.reject(new Error(message));pending.delete(id);}}
 worker.onerror = e => fail(e.message||"Worker failed");
 worker.onmessage = e => {
   const m=e.data;
   if(m.ready){label.textContent="Python running in your browser · synthetic data · resets on reload";return;}
   if(m.fatal){fail(m.fatal);return;}
   const p=pending.get(m.id);if(!p)return;pending.delete(m.id);clearTimeout(p.timer);
   const csv=p.path==="/gold.csv"&&m.status===200;
   p.resolve(new Response(csv?m.body:JSON.stringify(m.body),{status:m.status,headers:{"Content-Type":csv?"text/csv":"application/json"}}));
 };
 window.demoFetch=(path,options={})=> new Promise((resolve,reject)=>{
   if(failure){reject(new Error(failure));return;}
   const id=++seq, timer=setTimeout(()=>{pending.delete(id);reject(new Error("Local Python timed out. Reload to retry."));},120000);
   pending.set(id,{resolve,reject,timer,path});
   worker.postMessage({id,project,path,method:options.method||"GET",body:options.body?JSON.parse(options.body):{}});
 });
 const csv=document.querySelector('a[href="/gold.csv"]');
 if(csv){csv.href="#";csv.addEventListener("click",async e=>{e.preventDefault();try{const r=await window.demoFetch("/gold.csv");if(!r.ok)throw Error("CSV export failed");const url=URL.createObjectURL(await r.blob());const a=document.createElement("a");a.download="gold.csv";a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);}catch(err){label.textContent=String(err);}});}
})();
