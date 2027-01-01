{
const $=id=>document.getElementById(id),site=document.documentElement.hasAttribute('data-site');
const h=(tag,props,...kids)=>{const e=document.createElement(tag);for(const[k,v]of Object.entries(props||{})){if(k==='c')e.style.setProperty('--c',v);else if(k==='class')e.className=v;else e.setAttribute(k,v)}e.append(...kids.flat().filter(x=>x!=null&&x!==false));return e};
const BEATS=['Attackers using AI','Attacks on AI systems','AI-found vulnerability'];
const color=b=>BEATS.includes(b)?`var(--b${BEATS.indexOf(b)})`:'var(--soft)';
const at=d=>{const[y,m,n]=String(d).split('-').map(Number);return new Date(y,m-1,n)};
const long=d=>at(d).toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long',year:'numeric'});
const short=d=>at(d).toLocaleDateString('en-GB',{day:'numeric',month:'short'});
const plain=d=>d.toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric'});
// A brief also covers the days since the one before it, at most a week, so a missed day leaves no hole in the dates.
const start=(d,before)=>{const e=at(d.date),day=n=>new Date(e.getFullYear(),e.getMonth(),e.getDate()-n);let n=0;while(before&&n<6&&day(n+1)>at(before.date))n++;return{from:day(n),span:n+1}};
const when=d=>{const a=d.from,b=at(d.date);return d.span===1?long(d.date):a.getMonth()===b.getMonth()?`${a.getDate()}–${plain(b)}`:`${plain(a)} – ${plain(b)}`};
const tick=d=>(d.span===1?'':d.from.getDate()+'–')+short(d.date).replace(' ','\n');
const many=(n,w)=>`${n} ${w}${n===1?'':'s'}`;
const links=list=>(list||[]).filter(s=>/^https:\/\//.test(s.u)).flatMap((s,i)=>[i?', ':'',h('a',{href:s.u,rel:'noopener noreferrer'},s.n)]);

const nice=t=>String(t).replace(/\b\d{4}-\d{2}-\d{2}\b/g,d=>at(d).toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric'}));
function body(it,fold){
  const text=it.what||it.ai||it.impact||'';
  const rows=[['Who',it.actor],['Named by',it.by],['Target',it.target],['When',it.when],['How AI was used',it.ai],['Method',it.how],['Impact',it.impact],['Response',it.response],['Note',it.note]]
    .filter(([,v])=>v&&v!==text);
  const list=h('dl',{},rows.map(([k,v])=>h('div',{},h('dt',{},k),h('dd',{},nice(v)))),
      (it.log||[]).map(l=>h('div',{},h('dt',{},'Update, '+short(l.d)),h('dd',{},nice(l.t)))));
  return h('div',{class:'body'},
    h('p',{},nice(text)),
    it.defend&&h('div',{class:'do'},h('b',{},'What defenders can do'),it.defend),
    fold?h('details',{class:'rest'},h('summary',{},'Who, how and what happened next'),list):list,
    h('p',{class:'src'},h('strong',{},'Sources: '),links(it.sources)));
}

function show(data){
  const days=[...data.days].sort((a,b)=>a.date<b.date?1:-1).map((d,i,all)=>({...d,...start(d,all[i+1])})), items=data.items, today=days[0];
  const of=d=>items.filter(i=>i.day===d);
  const fresh=of(today.date);

  $('top').replaceChildren(
    h('p',{class:'date'},`The big story, ${when(today)}`),
    h('h2',{class:'big'},today.headline),
    today.lead?h('p',{class:'lead'},today.lead):'',
    today.minute?.length?h('ul',{},today.minute.map(m=>h('li',{},m))):'');

  const last=days.slice(0,14).reverse(), shown=last.flatMap(d=>of(d.date));
  $('chart').replaceChildren(
    h('h2',{},`${many(shown.length,'incident')} logged in ${many(last.reduce((n,d)=>n+d.span,0),'day')}`),
    h('p',{class:'soft'},'Each block is one incident. Select one to read it.'),
    h('div',{class:'plot'},last.map(d=>h('div',{class:'col'},of(d.date).sort((a,b)=>BEATS.indexOf(a.beat)-BEATS.indexOf(b.beat))
      .map(i=>h('a',{href:'#'+i.id,title:i.title,'aria-label':i.title,c:color(i.beat)}))))),
    h('div',{class:'axis','aria-hidden':'true'},last.map((d,i)=>h('span',{},last.length>8&&(last.length-1-i)%2?'':tick(d)))),
    h('ul',{class:'key'},BEATS.map(b=>h('li',{},h('i',{c:color(b)}),b,h('b',{},String(shown.filter(i=>i.beat===b).length))))));

  $('today').hidden=false;
  $('new').replaceChildren(...(fresh.length?fresh.map(i=>{
    const b=body(i,true);b.prepend(h('h3',{},i.title));
    return h('article',{class:'item'},h('div',{class:'meta'},h('strong',{},i.level),h('span',{class:'beat'},h('i',{c:color(i.beat)}),i.beat),h('span',{class:'soft'},i.id)),b)})
    :[h('p',{},'No new incidents met the rules today.')]));

  const ups=today.updates||[],terms=today.terms||[];
  $('extra').hidden=!ups.length&&!terms.length;
  $('updates').replaceChildren(...(ups.length?[h('h2',{},'Updates on earlier incidents'),h('ul',{},ups.map(u=>h('li',{},h('a',{href:'#'+u.id},items.find(i=>i.id===u.id)?.title||u.id),': ',u.t,' (',links(u.sources),')')))]:[]));
  $('terms').replaceChildren(...(terms.length?[h('h2',{},'Words used today'),h('dl',{},terms.map(t=>h('div',{class:'word'},h('dt',{},t.w),h('dd',{},t.m))))]:[]));

  $('archive').hidden=$('find').hidden=false;
  if($('b').options.length===1)BEATS.forEach(b=>$('b').append(h('option',{},b)));
  const PAGE=14;let limit=PAGE;
  const text=new Map(items.map(i=>[i,JSON.stringify(i).toLowerCase()]));
  function list(){
    const words=$('q').value.toLowerCase().split(/\s+/).filter(Boolean),b=$('b').value,l=$('l').value;
    const hit=items.filter(i=>(!b||i.beat===b)&&(!l||i.level===l)&&words.every(w=>text.get(i).includes(w)));
    const groups=days.map(d=>[d,hit.filter(i=>i.day===d.date)]).filter(([,x])=>x.length);
    $('count').value=hit.length===items.length?many(hit.length,'incident'):`${hit.length} of ${many(items.length,'incident')}`;
    $('list').replaceChildren(...groups.slice(0,limit).map(([d,x])=>h('section',{class:'day'},
      h('h3',{},h('span',{},when(d)),site?h('a',{href:`brief/${d.date}/`},d.headline):d.headline),
      x.map(i=>{const e=h('details',{id:i.id},h('summary',{},h('i',{c:color(i.beat)}),h('b',{},i.title),h('span',{},i.level)));
        e.addEventListener('toggle',()=>{if(e.open&&!e.querySelector('.body'))e.append(body(i))});return e}))));
    if(!groups.length)$('list').replaceChildren(h('p',{},'Nothing matches. Try fewer words or another subject.'));
    $('more').hidden=groups.length<=limit;
  }
  $('find').addEventListener('input',()=>{limit=PAGE;list()});
  $('find').addEventListener('submit',e=>e.preventDefault());
  $('more').addEventListener('click',()=>{limit+=PAGE;list()});
  list();
  openItem=id=>{
    if(!items.some(i=>i.id===id))return false;
    if(!$(id)){$('q').value=$('b').value=$('l').value='';limit=days.length;list()}
    $(id).open=true;$(id).scrollIntoView({block:'start'});return true;
  };
}

let openItem=()=>false;
function route(){
  const key=location.hash.slice(1),run=key==='run';
  if(site){if(run&&$('top'))location.replace('run/');else openItem(key);return}
  $('view-run').hidden=!run;$('view-news').hidden=run;
  for(const[id,on]of[['tab-news',!run],['tab-run',run]])on?$(id).setAttribute('aria-current','page'):$(id).removeAttribute('aria-current');
  if(!openItem(key)&&(run||key==='news'))scrollTo(0,0);
}
addEventListener('hashchange',route);
document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]');if(a&&a.hash===location.hash){e.preventDefault();route()}});
for(const box of document.querySelectorAll('.cmd')){
  const b=h('button',{type:'button'},'Copy');
  b.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(box.querySelector('pre').textContent);b.textContent='Copied'}catch{b.textContent='Select it'}setTimeout(()=>b.textContent='Copy',1600)});
  box.append(b);
}
route();
if($('top'))fetch('news.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw 0;return r.json()}).then(d=>{show(d);route()})
  .catch(()=>site||$('top').replaceChildren(h('h2',{class:'big'},'The news could not be loaded'),h('p',{class:'lead'},'Reload the page to try again.')));
}
