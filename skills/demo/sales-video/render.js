const { chromium } = require('playwright');
const [,, html, dir, a, b, fps, w = '1920', h = '1080'] = process.argv;
(async()=>{ const br=await chromium.launch(); const p=await br.newPage({viewport:{width:+w,height:+h}});
  await p.goto('file://'+html); await p.waitForTimeout(400);
  for(let f=+a; f<+b; f++){ await p.evaluate(t=>window.setT(t), f/ +fps);
    await p.screenshot({path:`${dir}/f${String(f).padStart(6,'0')}.jpg`, type:'jpeg', quality:88}); }
  await br.close(); })();
