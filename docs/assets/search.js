(function(){
'use strict';
const target=document.getElementById('search-results');
const input=document.getElementById('search-query');
const count=document.getElementById('result-count');
if(!target||!input)return;
const entries=window.MRBMULTI_SEARCH||[];
const base=target.dataset.base||'';
const params=new URLSearchParams(window.location.search);
input.value=params.get('q')||'';
const escapePlain=s=>String(s||'').replace(/\s+/g,' ').trim();
function snippet(entry,needle){
 const full=escapePlain(entry.content);
 const lower=full.toLowerCase();const p=lower.indexOf(needle);
 if(p<0)return full.slice(0,190)+(full.length>190?'…':'');
 const start=Math.max(0,p-80),end=Math.min(full.length,p+140);
 return (start?'…':'')+full.slice(start,end)+(end<full.length?'…':'');
}
function show(){
 const query=input.value.trim().toLowerCase();
 const words=query.split(/\s+/).filter(Boolean);
 target.textContent='';
 if(!words.length){count.textContent='Type a word or phrase to search the documentation';return}
 const matched=entries.map(e=>{
  const title=e.title.toLowerCase();const body=e.content.toLowerCase();const path=e.section.toLowerCase();
  if(!words.every(w=>title.includes(w)||body.includes(w)||path.includes(w)))return null;
  const score=words.reduce((sum,w)=>sum+(title===w?80:title.includes(w)?24:0)+(path.includes(w)?4:0)+(body.includes(w)?1:0),0);
  return {e,score};
 }).filter(Boolean).sort((a,b)=>b.score-a.score||a.e.title.localeCompare(b.e.title));
 count.textContent=matched.length+' matching '+(matched.length===1?'page':'pages');
 const shown=matched.slice(0,100);
 for(const {e} of shown){
  const a=document.createElement('a');a.href=base+e.path;a.className='search-hit';
  const strong=document.createElement('strong');strong.textContent=e.title;
  const p=document.createElement('span');p.textContent=snippet(e,words[0]);
  const category=document.createElement('span');category.textContent=e.section;
  a.append(strong,category,p);target.append(a);
 }
 if(!matched.length){const p=document.createElement('p');p.className='no-results';p.textContent='No matching documents. Try a different term.';target.append(p)}
}
let timer;
input.addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(()=>{try{const url=new URL(window.location.href);if(input.value)url.searchParams.set('q',input.value);else url.searchParams.delete('q');history.replaceState(null,'',url.pathname+url.search)}catch(e){}show()},90)});
show();input.focus({preventScroll:true});
})();
