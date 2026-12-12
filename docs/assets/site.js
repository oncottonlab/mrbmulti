(function(){
'use strict';
const root=document.documentElement;
let theme='light';try{theme=localStorage.getItem('mrbmulti-theme')||'light'}catch(e){}
if(theme==='dark')root.setAttribute('data-theme','dark');
const themeBtn=document.querySelector('[data-theme-button]');
function updateThemeLabel(){if(themeBtn)themeBtn.textContent=root.dataset.theme==='dark'?'Light theme':'Dark theme'}
updateThemeLabel();
if(themeBtn)themeBtn.addEventListener('click',()=>{const dark=root.dataset.theme!=='dark';if(dark)root.dataset.theme='dark';else delete root.dataset.theme;try{localStorage.setItem('mrbmulti-theme',dark?'dark':'light')}catch(e){}updateThemeLabel()});
const menuBtn=document.querySelector('[data-menu-button]');
const backdrop=document.querySelector('.backdrop');
function closeMenu(){document.body.classList.remove('menu-open');if(menuBtn)menuBtn.setAttribute('aria-expanded','false')}
if(menuBtn)menuBtn.addEventListener('click',()=>{const open=document.body.classList.toggle('menu-open');menuBtn.setAttribute('aria-expanded',String(open))});
if(backdrop)backdrop.addEventListener('click',closeMenu);
document.addEventListener('keydown',(e)=>{
 if(e.key==='Escape')closeMenu();
 if(e.key==='/'&&!e.altKey&&!e.ctrlKey&&!e.metaKey&&!['INPUT','TEXTAREA'].includes(document.activeElement.tagName)){
  const input=document.querySelector('[data-search-main]')||document.querySelector('[data-search-side]');
  if(input){e.preventDefault();input.focus();}
 }
});
const tocLinks=Array.from(document.querySelectorAll('.page-toc a[href^="#"]'));
if(tocLinks.length){
 function updateToc(){let active=null;for(const link of tocLinks){const node=document.getElementById(decodeURIComponent(link.hash.substring(1)));if(node&&node.getBoundingClientRect().top<165)active=link}
 for(const link of tocLinks)link.classList.toggle('active',link===active)}
 document.addEventListener('scroll',updateToc,{passive:true});updateToc();
}
})();
