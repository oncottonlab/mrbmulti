#!/usr/bin/env python3
"""Build the offline-friendly mrbmulti static HTML documentation system.

Markdown and original HTML remain in sources/docs, unmodified.
Requires: pip install mistune>=3,<4
Run from the site folder: python build_mrbmulti.py
"""
from __future__ import annotations

import html
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import unicodedata
from urllib.parse import quote, unquote, urlsplit

import mistune

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'sources' / 'docs'
DOCS = ROOT / 'docs'
ASSETS = ROOT / 'assets'
CHAPTERS = [f'{i:02d}' for i in range(1,32)]
BUILDER_VERSION = '1.0'


def esc(text):
    return html.escape(str(text), quote=True)


def nice(name):
    # Present names without changing source files or source content.
    name = re.sub(r'^\d+-', '', name)
    return name.replace('-', ' ').replace('_', ' ').title()


def page_for_source(src):
    """Relative output HTML path for a source Markdown file."""
    src = Path(src)
    if src.suffix != '.md':
        raise ValueError(src)
    stem = src.stem
    if stem.endswith(' (2)'):
        stem = stem[:-4] + '-copy-2'
    return (Path('docs') / src.parent / (stem + '.html')).as_posix()


def rel_url(current, target):
    target = str(target)
    curr = str(current)
    relative = posixpath.relpath(target, posixpath.dirname(curr) or '.')
    return '/'.join(quote(chunk, safe='-._~') for chunk in relative.split('/'))


def file_url(current, target):
    return rel_url(current, target)


def trim_md(value):
    value = re.sub(r'`([^`]+)`', r'\1', value)
    value = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', value)
    value = re.sub(r'\*\*|__|(?<!\w)[*_](?!\w)', '', value)
    value = re.sub(r'<[^>]*>', '', value)
    return re.sub(r'\s+', ' ', value).strip()


def slugify(text):
    text = unicodedata.normalize('NFKD', text).casefold()
    text = ''.join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r'[^\w\s-]', '', text, flags=re.UNICODE)
    return re.sub(r'[\s_]+', '-', text).strip('-') or 'section'


class DocRenderer(mistune.HTMLRenderer):
    def __init__(self, current_source, current_page, src_to_page, errors):
        super().__init__(escape=True)
        self.current_source = current_source
        self.current_page = current_page
        self.src_to_page = src_to_page
        self.errors = errors
        self.headings = []
        self.ids = {}

    def heading(self, text, level, **attrs):
        # Keep the source verbatim while giving each HTML document one main heading.
        if level == 1 and any(existing_level == 1 for existing_level, _, _ in self.headings):
            level = 2
        clean = trim_md(html.unescape(text))
        slug = slugify(clean)
        self.ids[slug] = self.ids.get(slug, 0) + 1
        if self.ids[slug] > 1:
            slug += '-' + str(self.ids[slug])
        self.headings.append((level, clean, slug))
        return f'<h{level} id="{esc(slug)}">{text}<a class="heading-anchor" href="#{esc(slug)}" aria-label="Link to {esc(clean)}">#</a></h{level}>\n'

    def link(self, text, url, title=None):
        url = html.unescape(url)
        parsed = urlsplit(url)
        if parsed.scheme or url.startswith('//'):
            return super().link(text, url, title)
        if url.startswith('#'):
            return super().link(text, url, title)
        raw_path = unquote(parsed.path)
        if not raw_path:
            return super().link(text, url, title)
        if raw_path.startswith('/'):
            candidate = posixpath.normpath(raw_path.lstrip('/'))
        else:
            candidate = posixpath.normpath(posixpath.join(posixpath.dirname(self.current_source), raw_path))
        # Original links often used URL routes rather than .md extensions.
        possibilities = [candidate, candidate + '.md', candidate + '.html',
                         posixpath.join(candidate, 'index.md'),
                         posixpath.join(candidate, 'index.html')]
        dest = None
        for test in possibilities:
            if test in self.src_to_page:
                dest = self.src_to_page[test]
                break
        if dest is None and candidate in ('modules', 'modules/'):
            dest = 'docs/modules/index.html'
        if dest is None:
            self.errors.append((self.current_source, url))
            return super().link(text, url, title)
        link = rel_url(self.current_page, dest)
        if parsed.query:
            link += '?' + parsed.query
        if parsed.fragment:
            link += '#' + quote(unquote(parsed.fragment), safe='-._~')
        return super().link(text, link, title)


CSS = r'''/* mrbmulti · static documentation system */
:root { color-scheme:light; --bg:#f4f7fb; --paper:#fff; --text:#1b2b3d; --muted:#64758a;
 --brand:#176a75; --brand2:#1f867f; --brand-soft:#e7f4f2; --border:#dfe6ee;
 --shadow:0 16px 44px rgba(19,51,70,.055); --sidebar:#0d2937; --sidebar-text:#e5f0f4;
 --sidebar-muted:#a8bdc7; --code:#eef4f7; --focus:#f0aa57; }
:root[data-theme="dark"] { color-scheme:dark; --bg:#0c1924; --paper:#142634; --text:#e4edf5;
 --muted:#acc0cf; --brand:#7bd6c9; --brand2:#72ddd3; --brand-soft:#1c4249; --border:#314754;
 --shadow:0 18px 44px rgba(0,0,0,.14); --sidebar:#08121c; --sidebar-text:#f2f7fb;
 --sidebar-muted:#a0bac9; --code:#0a1c29; --focus:#ffd08b; }
*, *::before, *::after {box-sizing:border-box}
html {scroll-behavior:smooth;scroll-padding-top:92px}
body {margin:0;background:var(--bg);color:var(--text);font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;font-size:16px;line-height:1.68}
a {color:var(--brand);text-decoration-thickness:1px;text-underline-offset:3px}
a:hover {text-decoration-thickness:2px}
button,input {font:inherit}
button {cursor:pointer}
:focus-visible {outline:3px solid var(--focus);outline-offset:3px}
.skip-link {position:fixed;top:-80px;left:14px;background:var(--paper);color:var(--text);padding:.5rem 1rem;z-index:99;border-radius:8px}
.skip-link:focus {top:14px}
.site {display:grid;grid-template-columns:278px minmax(0,1fr);min-height:100vh}
.sidebar {position:sticky;top:0;height:100vh;background:var(--sidebar);color:var(--sidebar-text);overflow-y:auto;padding:27px 15px 34px;scrollbar-width:thin;z-index:30}
.brand {display:flex;align-items:center;gap:12px;margin:0 11px 27px;color:#fff;text-decoration:none}
.brand-mark {display:grid;place-items:center;border:1px solid #4dbbb5;background:linear-gradient(135deg,#268e92,#174a5b);width:42px;height:42px;border-radius:13px;font-size:26px;font-weight:800;line-height:1}
.brand-name {display:block;font-weight:780;font-size:1.3rem;letter-spacing:-.04em;line-height:1.1}
.brand-caption {font-size:.7rem;color:var(--sidebar-muted);letter-spacing:.07em;text-transform:uppercase}
.sidebar-search {margin:0 9px 27px}
.sidebar-search label {position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.sidebar-search input {display:block;background:rgba(255,255,255,.08);color:white;border:1px solid #476474;border-radius:10px;width:100%;padding:10px 12px;font-size:.87rem}
.sidebar-search input::placeholder {color:#bbd0d9}
.nav-group {margin:22px 0 0}
.nav-heading {padding:0 11px 7px;margin:0;font-size:.69rem;color:var(--sidebar-muted);text-transform:uppercase;letter-spacing:.105em;font-weight:730}
.nav-links {display:grid;gap:2px}
.nav-links a {display:flex;align-items:baseline;gap:8px;text-decoration:none;color:#dae8ee;padding:7px 11px;border-radius:8px;font-size:.84rem;line-height:1.28;transition:background .18s}
.nav-links a:hover {background:rgba(255,255,255,.10);color:white}
.nav-links a[aria-current="page"] {background:#20546a;color:#fff;font-weight:700}
.nav-num {color:#9bb5c3;font-variant-numeric:tabular-nums;font-size:.74rem;min-width:20px}
.main-col {min-width:0}
.topbar {height:72px;position:sticky;top:0;z-index:12;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:0 clamp(20px,4vw,64px);border-bottom:1px solid var(--border);background:var(--paper)}
.breadcrumbs {display:flex;align-items:center;gap:8px;min-width:0;color:var(--muted);font-size:.86rem;overflow:hidden;white-space:nowrap}
.breadcrumbs a {color:var(--muted);text-decoration:none}
.breadcrumbs a:hover {color:var(--brand)}
.breadcrumbs span:last-child {overflow:hidden;text-overflow:ellipsis}
.top-actions {display:flex;align-items:center;gap:8px;flex-shrink:0}
.icon-btn {border:1px solid var(--border);background:var(--paper);color:var(--text);border-radius:9px;padding:8px 12px;min-height:39px;line-height:1;font-size:.88rem}
.icon-btn:hover {background:var(--brand-soft)}
.menu-btn {display:none}
.page {width:100%;max-width:1460px;margin:auto;padding:clamp(24px,3vw,45px) clamp(20px,4vw,64px) 50px}
.page-kicker {display:inline-block;text-transform:uppercase;letter-spacing:.13em;font-weight:800;color:var(--brand);font-size:.72rem;margin-bottom:9px}
.page-subtitle {font-size:1.04rem;color:var(--muted);margin:0 0 24px;max-width:66ch}
.article-layout {display:grid;grid-template-columns:minmax(0,820px) minmax(175px,220px);align-items:start;gap:clamp(26px,3vw,52px)}
.article-layout.no-toc {grid-template-columns:minmax(0,960px)}
.document {min-width:0;background:var(--paper);border:1px solid var(--border);border-radius:16px;padding:clamp(22px,4vw,50px);box-shadow:var(--shadow)}
.doc-content {overflow-wrap:anywhere;min-width:0}
.doc-content h1,.doc-content h2,.doc-content h3,.doc-content h4,.doc-content h5 {line-height:1.26;letter-spacing:-.023em;scroll-margin-top:98px;color:var(--text);overflow-wrap:break-word}
.doc-content h1 {font-size:clamp(1.75rem,3.2vw,2.45rem);margin:0 0 1.1rem;font-weight:770}
.doc-content h2 {font-size:1.47rem;border-bottom:1px solid var(--border);padding-bottom:.52rem;margin:2.15rem 0 .95rem}
.doc-content h3 {font-size:1.14rem;margin:1.8rem 0 .64rem}
.doc-content h4 {font-size:1rem;margin:1.3rem 0 .6rem}
.doc-content p {margin:.9rem 0;max-width:84ch}
.doc-content li {margin:.35rem 0;padding-left:.12rem}
.doc-content ul,.doc-content ol {padding-left:1.55rem}
.doc-content blockquote {margin:1.2rem 0;padding:2px 21px;border-left:4px solid var(--brand2);background:var(--brand-soft);border-radius:0 9px 9px 0}
.doc-content blockquote p {margin:.8rem 0}
.doc-content pre {overflow:auto;background:var(--code);border:1px solid var(--border);border-radius:11px;padding:18px;white-space:pre;font-size:.86rem;line-height:1.6;tab-size:4}
.doc-content :not(pre)>code {background:var(--code);padding:.14em .36em;border-radius:5px;font-size:.9em;overflow-wrap:anywhere}
.doc-content code,.doc-content pre {font-family:ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",monospace}
.doc-content table {display:block;overflow-x:auto;border-collapse:collapse;width:max-content;max-width:100%;font-size:.9rem}
.doc-content th,.doc-content td {border:1px solid var(--border);padding:9px 13px;text-align:left;vertical-align:top}
.doc-content th {background:var(--brand-soft)}
.doc-content img {max-width:100%;height:auto;border-radius:8px}
.doc-content hr {border:0;border-top:1px solid var(--border);margin:28px 0}
.heading-anchor {visibility:hidden;text-decoration:none;font-size:.77em;font-weight:500;padding-left:10px;color:var(--brand)}
h1:hover .heading-anchor,h2:hover .heading-anchor,h3:hover .heading-anchor,.heading-anchor:focus {visibility:visible}
.pill {display:inline-flex;align-items:center;background:var(--brand-soft);color:var(--brand);padding:.25rem .6rem;border-radius:999px;font-size:.73rem;font-weight:740}
.article-actions {display:flex;gap:10px;flex-wrap:wrap;border-top:1px solid var(--border);margin-top:31px;padding-top:19px;font-size:.82rem}
.article-actions a {text-decoration:none;padding:7px 10px;border:1px solid var(--border);border-radius:8px}
.article-actions a:hover {background:var(--brand-soft)}
.page-toc {position:sticky;top:105px;max-height:calc(100vh - 130px);overflow:auto;border-left:1px solid var(--border);padding:7px 0 0 18px}
.toc-title {text-transform:uppercase;letter-spacing:.09em;font-size:.68rem;font-weight:800;color:var(--muted);margin:0 0 12px}
.page-toc a {display:block;text-decoration:none;color:var(--muted);font-size:.81rem;line-height:1.45;padding:5px 0 5px 10px;border-left:2px solid transparent;margin-left:-19px}
.page-toc a:hover {color:var(--brand)}
.page-toc a[data-level="3"] {padding-left:23px;font-size:.77rem}
.page-toc a[data-level="4"] {padding-left:34px;font-size:.75rem}
.page-toc a.active {color:var(--brand);border-left-color:var(--brand);font-weight:700}
.prevnext {display:grid;grid-template-columns:1fr 1fr;gap:12px;max-width:820px;margin-top:24px}
.prevnext a {display:block;background:var(--paper);border:1px solid var(--border);border-radius:10px;padding:14px 17px;text-decoration:none;font-size:.9rem;overflow-wrap:anywhere}
.prevnext a:last-child {text-align:right;grid-column:2}
.prevnext small {display:block;color:var(--muted);text-transform:uppercase;font-size:.68rem;letter-spacing:.06em}
.site-footer {padding:22px 0 0;font-size:.79rem;color:var(--muted);margin-top:28px}
.hero {padding:clamp(26px,5vw,55px);border-radius:18px;color:white;background:radial-gradient(circle at 90% 5%,#2b8693 0,transparent 42%),linear-gradient(135deg,#123344,#164e5e 58%,#196d6e);margin:0 0 25px;position:relative;overflow:hidden}
.hero::after {content:"";position:absolute;width:270px;height:270px;border:1px solid rgba(255,255,255,.13);border-radius:50%;right:-90px;bottom:-178px;box-shadow:0 0 0 60px rgba(255,255,255,.025),0 0 0 120px rgba(255,255,255,.018)}
.hero-kicker {text-transform:uppercase;font-size:.73rem;letter-spacing:.18em;color:#aae8df;font-weight:800}
.hero h1 {font-size:clamp(2.4rem,6vw,4.6rem);line-height:1.08;letter-spacing:-.06em;margin:.3rem 0 1rem;max-width:780px;position:relative;z-index:1}
.hero p {max-width:63ch;color:#deeff2;font-size:1.06rem;position:relative;z-index:1}
.hero-actions {display:flex;gap:12px;flex-wrap:wrap;margin-top:25px;position:relative;z-index:1}
.hero-actions a {background:white;color:#164656;text-decoration:none;border-radius:9px;padding:10px 16px;font-weight:800;font-size:.85rem}
.hero-actions a.secondary {background:transparent;color:white;border:1px solid #aacacf}
.section-title {font-size:1.37rem;letter-spacing:-.02em;margin:32px 0 13px}
.card-grid {display:grid;grid-template-columns:repeat(auto-fit,minmax(218px,1fr));gap:13px}
.card {display:block;min-width:0;background:var(--paper);border:1px solid var(--border);border-radius:12px;padding:18px;text-decoration:none;box-shadow:var(--shadow);transition:transform .16s,border-color .16s}
.card:hover {transform:translateY(-2px);border-color:var(--brand2)}
.card strong {display:block;font-size:.98rem;color:var(--text);line-height:1.35}
.card small {display:block;font-size:.76rem;color:var(--muted);margin-top:7px;line-height:1.55}
.card-index {font-size:.74rem;color:var(--brand);font-weight:800;display:block;margin-bottom:7px}
.home-summary {display:flex;flex-wrap:wrap;gap:10px;margin:0 0 28px}
.home-summary span {font-size:.78rem;padding:7px 12px;border-radius:99px;border:1px solid var(--border);background:var(--paper);color:var(--muted)}
.module-list {display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
.module-docs {list-style:none!important;padding:0!important;margin:22px 0!important}
.module-docs li {display:flex;align-items:center;flex-wrap:wrap;gap:9px;padding:10px 0!important;border-bottom:1px solid var(--border)}
.module-docs li strong {width:112px;font-size:.84rem}
.module-docs li a {font-size:.88rem}
.source-note {font-size:.85rem;color:var(--muted);margin-top:10px}
.search-controls {display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:20px 0}
.search-input {border:1px solid var(--border);padding:13px 15px;border-radius:10px;width:min(680px,100%);background:var(--paper);color:var(--text);font-size:1rem}
#search-results {display:grid;gap:10px;margin-top:20px}
.search-hit {display:block;border:1px solid var(--border);border-radius:12px;background:var(--paper);padding:16px 21px;text-decoration:none}
.search-hit:hover {border-color:var(--brand)}
.search-hit strong {display:block;color:var(--text);font-size:1.02rem}
.search-hit span {display:block;color:var(--muted);font-size:.83rem;line-height:1.5;margin-top:5px;overflow-wrap:anywhere}
.no-results {color:var(--muted);padding:24px;border:1px solid var(--border);border-radius:10px}
.backdrop {display:none}
@media (max-width:1180px) {.article-layout {grid-template-columns:minmax(0,1fr)}.page-toc {position:static;border-left:0;border-top:1px solid var(--border);padding:14px 0 0;max-height:none;display:flex;flex-wrap:wrap;gap:2px 13px}.page-toc .toc-title {width:100%}.page-toc a {margin:0;padding:4px 0!important;border-left:0;font-size:.8rem!important}.page-toc a.active {text-decoration:underline}}
@media (max-width:860px) {.site {display:block}.sidebar {position:fixed;top:0;left:0;width:min(320px,88vw);height:100dvh;transform:translateX(-105%);transition:transform .2s;box-shadow:0 8px 30px #0002}.menu-open .sidebar {transform:translateX(0)}.menu-open .backdrop {display:block;position:fixed;inset:0;background:#08131c9e;z-index:25}.menu-btn {display:inline-block}.topbar {padding:0 20px;height:64px}.page {padding:25px 18px 45px}.breadcrumbs {font-size:.77rem}}
@media (max-width:520px) {.document {padding:21px 17px;border-radius:11px}.hero {padding:30px 24px}.hero h1 {font-size:2.45rem}.card-grid {grid-template-columns:1fr}.prevnext {grid-template-columns:1fr}.prevnext a:last-child {grid-column:auto}.breadcrumbs span:nth-child(n+4) {display:none}}
@media print {.sidebar,.topbar,.page-toc,.prevnext,.article-actions,.site-footer,.backdrop {display:none!important}.site {display:block}.page {max-width:none;padding:0}.document {border:0;box-shadow:none;padding:0}.doc-content pre {white-space:pre-wrap}.doc-content a {color:inherit;text-decoration:underline}body {background:white;color:black}}
'''

JS = r'''(function(){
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
'''

SEARCH_JS = r'''(function(){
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
'''


def source_inventory():
    return sorted(p.relative_to(SOURCE).as_posix() for p in SOURCE.rglob('*.md'))


def extract_title(raw, fallback):
    mo = re.search(r'^#\s+(.+?)\s*$', raw, re.M)
    return trim_md(mo.group(1)) if mo else nice(fallback)


def extract_summary(raw):
    s = re.sub(r'```.*?```', '', raw, flags=re.S)
    paras = re.split(r'\n\s*\n', s)
    for p in paras:
        p=p.strip()
        if not p or p.startswith(('#','-','*','>','1.','|')):continue
        p=trim_md(p)
        if len(p)>25:
            return p[:175].rstrip() + ('…' if len(p)>175 else '')
    return 'Original project documentation'


def write(path, content):
    dest=ROOT/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(content,encoding='utf-8')


def chapter_meta(sources):
    chapters=[]
    for source in sources:
        if source.count('/') != 0 or source in ('index.md','index (2).md') or source.endswith(' (2).md'):
            continue
        if re.match(r'^\d\d-',source):
            chapters.append(source)
    return sorted(chapters,key=lambda s:int(s[:2]))


def side_navigation(current, chapters):
    groups=[('Start', [('Overview', 'index.html', None),('Search documents','search.html',None),('Original documentation index','docs/index.html',None)]),
            ('System architecture', [(nice(p[3:-3]),'docs/'+p[:-3]+'.html',p[:2]) for p in chapters if int(p[:2])<=18]),
            ('Head and runtime design', [(nice(p[3:-3]),'docs/'+p[:-3]+'.html',p[:2]) for p in chapters if int(p[:2])>18]),
            ('Reference', [('Module directories','docs/modules/index.html',None),('Original sources','sources/docs/index.md',None)])]
    html_parts=[]
    for label, items in groups:
        links=[]
        for title,dest,num in items:
            active=' aria-current="page"' if current==dest else ''
            number=f'<span class="nav-num">{num}</span>' if num else ''
            links.append(f'<a href="{esc(rel_url(current,dest))}"{active}>{number}<span>{esc(title)}</span></a>')
        html_parts.append(f'<nav class="nav-group" aria-label="{esc(label)}"><h2 class="nav-heading">{esc(label)}</h2><div class="nav-links">{"".join(links)}</div></nav>')
    return ''.join(html_parts)


def chrome(current, title, article, chapters, *, tag='Documentation', crumbs=None, toc=None, footer=''):
    level=rel_url(current,'assets')
    crumbs=crumbs or [('Home','index.html'),(title,None)]
    crumb_html=[]
    for i,(label,dest) in enumerate(crumbs):
        if dest:
            crumb_html.append(f'<a href="{esc(rel_url(current,dest))}">{esc(label)}</a>')
        else:
            crumb_html.append(f'<span aria-current="page">{esc(label)}</span>')
        if i<len(crumbs)-1:crumb_html.append('<span aria-hidden="true">/</span>')
    toc_html=''
    if toc:
        links=''.join(f'<a href="#{esc(slug)}" data-level="{depth}">{esc(label)}</a>' for depth,label,slug in toc if depth>1)
        if links:toc_html=f'<aside class="page-toc" aria-label="On this page"><h2 class="toc-title">On this page</h2>{links}</aside>'
    layout_class='article-layout' if toc_html else 'article-layout no-toc'
    output=f'''<!doctype html>
<html lang="en">
<head>
 <meta charset="utf-8">
 <meta name="viewport" content="width=device-width,initial-scale=1">
 <meta name="description" content="{esc(title)} — mrbmulti documentation">
 <meta name="color-scheme" content="light dark">
 <title>{esc(title)} · mrbmulti</title>
 <link rel="stylesheet" href="{esc(rel_url(current,'assets/site.css'))}">
 <script defer src="{esc(rel_url(current,'assets/site.js'))}"></script>
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<div class="backdrop" aria-hidden="true"></div>
<div class="site">
<aside class="sidebar" id="site-navigation" aria-label="Main navigation">
 <a class="brand" href="{esc(rel_url(current,'index.html'))}"><span class="brand-mark" aria-hidden="true">m</span><span><span class="brand-name">mrbmulti</span><span class="brand-caption">Documentation system</span></span></a>
 <form class="sidebar-search" action="{esc(rel_url(current,'search.html'))}" method="get" role="search"><label for="sidebar-query">Search documentation</label><input id="sidebar-query" data-search-side name="q" type="search" placeholder="Search documentation /" autocomplete="off"></form>
 {side_navigation(current,chapters)}
</aside>
<div class="main-col">
 <header class="topbar"><button class="icon-btn menu-btn" type="button" data-menu-button aria-expanded="false" aria-controls="site-navigation">Menu</button><nav class="breadcrumbs" aria-label="Breadcrumb">{''.join(crumb_html)}</nav><div class="top-actions"><button class="icon-btn" data-theme-button type="button">Dark theme</button></div></header>
 <main id="main" class="page"><span class="page-kicker">{esc(tag)}</span><div class="{layout_class}"><div>{article}{footer}<div class="site-footer">mrbmulti documentation · Local, portable HTML · Original source files retained</div></div>{toc_html}</div></main>
</div>
</div>
</body>
</html>'''
    return output


def build():
    if not SOURCE.exists():
        raise SystemExit('Missing sources/docs — keep original files under sources/docs')
    ASSETS.mkdir(exist_ok=True)
    (ASSETS/'site.css').write_text(CSS,encoding='utf-8')
    (ASSETS/'site.js').write_text(JS,encoding='utf-8')
    (ASSETS/'search.js').write_text(SEARCH_JS,encoding='utf-8')

    sources=source_inventory()
    chapters=chapter_meta(sources)
    src_to_page={s:page_for_source(s) for s in sources}
    modules=sorted(set(s.split('/')[1] for s in sources if s.startswith('modules/') and s.count('/')>=2),key=lambda x:(not bool(re.match(r'^\d\d-',x)),x))
    for mod in modules:
        src_to_page['modules/'+mod]=f'docs/modules/{mod}/index.html'
        src_to_page['modules/'+mod+'/index.html']=f'docs/modules/{mod}/index.html'
    src_to_page['modules']= 'docs/modules/index.html'
    src_to_page['modules/']='docs/modules/index.html'
    errors=[]
    docs=[]
    doc_data={}
    for s in sources:
        raw=(SOURCE/s).read_text(encoding='utf-8-sig')
        dest=src_to_page[s]
        renderer=DocRenderer(s,dest,src_to_page,errors)
        markdown=mistune.create_markdown(renderer=renderer,plugins=['strikethrough','table','task_lists','footnotes','url'])
        body=markdown(raw)
        title=extract_title(raw,Path(s).stem)
        description=extract_summary(raw)
        if s.startswith('modules/'):
            mod=s.split('/')[1]
            breadcrumbs=[('Home','index.html'),('Modules','docs/modules/index.html'),(nice(mod),f'docs/modules/{mod}/index.html'),(Path(s).stem,None)]
            tag='Module documentation'
        else:
            breadcrumbs=[('Home','index.html'),('Documentation','docs/index.html'),(title,None)]
            tag='System documentation'
        source_target='sources/docs/'+s
        actions=[f'<a href="{esc(rel_url(dest,source_target))}">View original Markdown</a>']
        counterpart=s[:-3] + ' (2).md' if not s.endswith(' (2).md') else s[:-7] + '.md'
        if counterpart in src_to_page:
            actions.append(f'<a href="{esc(rel_url(dest,src_to_page[counterpart]))}">{"Primary copy" if s.endswith(" (2).md") else "Alternate copy (2)"}</a>')
        actions.append('<a href="#main" onclick="window.print();return false">Print page</a>')
        copy_tag='<span class="pill">Alternate source copy (2)</span><p class="source-note">This is a separately retained source copy. The system does not assume it supersedes the primary copy.</p>' if s.endswith(' (2).md') else ''
        content=f'<article class="document doc-content">{copy_tag}{body}<div class="article-actions">{"".join(actions)}</div></article>'
        docs.append((s,dest,title,description,renderer.headings,content,tag,breadcrumbs,raw))
        doc_data[s]={'page':dest,'title':title,'description':description,'raw':raw}
    # All Markdown pages are included in search and readable on disk.
    def navigation_seq(s):
        if s.startswith('modules/'):
            return (1,s)
        return (0,s)
    docs.sort(key=lambda x:navigation_seq(x[0]))
    for idx,(s,dest,title,desc,headings,content,tag,crumbs,raw) in enumerate(docs):
        prev=(docs[idx-1][1],docs[idx-1][2]) if idx>0 else None
        nxt=(docs[idx+1][1],docs[idx+1][2]) if idx+1<len(docs) else None
        nav='<nav class="prevnext" aria-label="Previous and next pages">'
        if prev:nav+=f'<a href="{esc(rel_url(dest,prev[0]))}"><small>Previous document</small>{esc(prev[1])}</a>'
        if nxt:nav+=f'<a href="{esc(rel_url(dest,nxt[0]))}"><small>Next document</small>{esc(nxt[1])}</a>'
        nav+='</nav>'
        write(dest,chrome(dest,title,content,chapters,tag=tag,crumbs=crumbs,toc=headings,footer=nav))

    # Replace placeholder module landing HTML with actual, linked module overview pages.
    for mod in modules:
        dest=f'docs/modules/{mod}/index.html'
        entries=[]
        for stem in ('overview','details','changelog'):
            primary=f'modules/{mod}/{stem}.md'
            secondary=f'modules/{mod}/{stem} (2).md'
            if primary in doc_data or secondary in doc_data:
                label={'overview':'Overview','details':'Details','changelog':'Change log'}[stem]
                l=[]
                if primary in doc_data:l.append(f'<a href="{esc(rel_url(dest,doc_data[primary]["page"]))}">Read {esc(label)}</a>')
                if secondary in doc_data:l.append(f'<a href="{esc(rel_url(dest,doc_data[secondary]["page"]))}">Alternate copy (2)</a>')
                entries.append(f'<li><strong>{esc(label)}</strong>{"".join(l)}</li>')
        head=f'<h1>{esc(nice(mod))}</h1><p class="page-subtitle">Module documentation and the original retained source copies</p>'
        if not entries:entries.append('<li>No Markdown module documents found</li>')
        markup=f'<article class="document doc-content">{head}<h2>Module documents</h2><ul class="module-docs">{"".join(entries)}</ul><p><a href="{esc(rel_url(dest,"docs/modules/index.html"))}">Browse all modules</a></p></article>'
        crumbs=[('Home','index.html'),('Modules','docs/modules/index.html'),(nice(mod),None)]
        write(dest,chrome(dest,nice(mod),markup,chapters,tag='Module directory',crumbs=crumbs))

    # Module index page.
    cards=[]
    for mod in modules:
        primary=f'modules/{mod}/overview.md'
        desc=doc_data[primary]['description'] if primary in doc_data else 'Read original module documents'
        cards.append(f'<a class="card" href="{esc(rel_url("docs/modules/index.html",f"docs/modules/{mod}/index.html"))}"><strong>{esc(nice(mod))}</strong><small>{esc(desc)}</small></a>')
    mod_html=f'<article class="document doc-content"><h1>Module reference</h1><p>Each module has its own overview, details and change log where present. Alternate source copies remain separate.</p><div class="module-list">{"".join(cards)}</div></article>'
    write('docs/modules/index.html',chrome('docs/modules/index.html','Module reference',mod_html,chapters,tag='Reference',crumbs=[('Home','index.html'),('Modules',None)]))

    # Landing page, designed as the entry point rather than a placeholder.
    def home_card(s):
        d=doc_data[s]
        return f'<a class="card" href="{esc(rel_url("index.html",d["page"]))}"><span class="card-index">{esc(s[:2])}</span><strong>{esc(d["title"])}</strong><small>{esc(d["description"])}</small></a>'
    core=''.join(home_card(s) for s in chapters if int(s[:2])<=18)
    extended=''.join(home_card(s) for s in chapters if int(s[:2])>18)
    home=f'''<section class="hero"><span class="hero-kicker">Technical documentation · Project source</span><h1>mrbmulti<br>Documentation System</h1><p>Browse the archived Song Application design, runtime, platform modules, implementation notes and original project documents from one responsive reference website.</p><div class="hero-actions"><a href="{esc(rel_url('index.html','docs/index.html'))}">Read original index</a><a class="secondary" href="{esc(rel_url('index.html','docs/modules/index.html'))}">Browse modules</a></div></section>
<div class="home-summary"><span>{len(chapters)} system chapters</span><span>{len(modules)} module directories</span><span>{len(sources)} Markdown source documents</span><span>Works from local files</span></div>
<h2 class="section-title" id="architecture">System architecture</h2><div class="card-grid">{core}</div>
<h2 class="section-title" id="runtime">Head, interface and runtime design</h2><div class="card-grid">{extended}</div>
<h2 class="section-title" id="modules">Module reference</h2><p class="page-subtitle">Module overviews, implementation details, change logs and retained alternate copies.</p><div class="card-grid"><a class="card" href="{esc(rel_url('index.html','docs/modules/index.html'))}"><strong>Browse {len(modules)} module directories</strong><small>Open the full directory of module documents</small></a><a class="card" href="{esc(rel_url('index.html','docs/index-copy-2.html'))}"><strong>Additional original index copy</strong><small>Alternate documentation index retained from the archive</small></a><a class="card" href="{esc(rel_url('index.html','search.html'))}"><strong>Search across documentation</strong><small>Full-text search that works without a server or Internet connection</small></a></div>'''
    write('index.html',chrome('index.html','mrbmulti Documentation System',home,chapters,tag='Welcome',crumbs=[('mrbmulti',None)]))

    # Lightweight client-side full-text search; no server required and no fetch() on file://.
    search_data=[]
    for s,d in doc_data.items():
        plain=re.sub(r'```[\s\S]*?```',' ',d['raw'])
        plain=re.sub(r'[#*`\[\]()>|]+',' ',plain)
        plain=re.sub(r'\s+',' ',plain).strip()
        search_data.append({'title':d['title']+(' (alternate source copy)' if s.endswith(' (2).md') else ''),'path':d['page'],
                            'section': 'Module / '+nice(s.split('/')[1]) if s.startswith('modules/') else 'System documentation',
                            'content':plain})
    (ASSETS/'search-index.js').write_text('window.MRBMULTI_SEARCH='+json.dumps(search_data,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
    search_html=f'''<div class="document doc-content"><h1>Search documents</h1><p>Search titles and the full content of {len(sources)} original Markdown documents. All searches run locally in this browser.</p><div class="search-controls"><input id="search-query" data-search-main class="search-input" type="search" placeholder="Search the documentation" aria-label="Search the documentation" autocomplete="off"><span id="result-count" role="status" aria-live="polite"></span></div><div id="search-results" data-base=""></div></div>
<script defer src="{esc(rel_url('search.html','assets/search-index.js'))}"></script><script defer src="{esc(rel_url('search.html','assets/search.js'))}"></script>'''
    write('search.html',chrome('search.html','Search documents',search_html,chapters,tag='Find content',crumbs=[('Home','index.html'),('Search',None)]))

    manifest={'site':'mrbmulti','version':BUILDER_VERSION,'markdown_source_count':len(sources),
              'system_chapter_count':len(chapters),'module_directory_count':len(modules),
              'preserved_original_html_count':len(list(SOURCE.rglob('*.html'))),
              'output_page_count':len(docs)+len(modules)+3,
              'unresolved_source_links':errors}
    write('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(manifest,ensure_ascii=False,indent=2))
    if errors:
        print('WARNING: Original Markdown contains unresolved document links:')
        for e in errors:print(e)


if __name__=='__main__':
    build()
