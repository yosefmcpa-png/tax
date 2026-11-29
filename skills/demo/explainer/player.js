const META=__META__;
const scenes=[...document.querySelectorAll('.scene')];
let cur=-1;
window.TOTAL=META.total;
window.setT=function(t){
  let i=META.scenes.findIndex(s=>t>=s.start&&t<s.start+s.dur); if(i<0) i=META.scenes.length-1;
  if(i!==cur){ scenes.forEach((s,k)=>s.classList.toggle('on',k===i)); cur=i; void document.body.offsetHeight; }
  const local=(t-META.scenes[i].start)*1000;
  for(const a of document.getAnimations()){ a.pause(); a.currentTime=Math.max(0,local); }
  const c=META.captions.find(c=>t>=c.start-0.05&&t<=c.end+0.3);
  const cap=document.getElementById('cap'); const txt=c?c.text:''; if(cap.textContent!==txt) cap.textContent=txt; cap.classList.toggle('show',!!c);
  document.getElementById('pg').style.width=(t/META.total*100)+'%';
};
