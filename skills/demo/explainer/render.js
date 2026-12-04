const { chromium } = require('playwright');
const [,, html, dir, a, b, fps] = process.argv;
(async()=>{ const br=await chromium.launch(); const p=await br.newPage({viewport:{width:1920,height:1080}});
  await p.goto('file://'+html); await p.waitForTimeout(300);
  for(let f=+a; f<+b; f++){ await p.evaluate(t=>window.setT(t), f/ +fps);
    await p.screenshot({path:`${dir}/f${String(f).padStart(6,'0')}.jpg`, type:'jpeg', quality:88}); }
  await br.close(); })();
