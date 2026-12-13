const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const api=async u=>(await fetch(u)).json();
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const debounce=(f,t=350)=>{let h;return(...a)=>{clearTimeout(h);h=setTimeout(()=>f(...a),t)}};
let FAVS=new Set();
const toast=t=>{const e=$('#toast');e.textContent=t;e.classList.add('show');clearTimeout(window._t);window._t=setTimeout(()=>e.classList.remove('show'),2200)};
const syncHeart=b=>{const on=FAVS.has(+b.dataset.fav);b.classList.toggle('on',on);b.textContent=on?'♥':'♡'};
async function toggleFav(id){const r=await(await fetch('/api/fav/toggle',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:+id})})).json();r.on?FAVS.add(+id):FAVS.delete(+id);$$(`.heart[data-fav="${id}"]`).forEach(syncHeart);toast(r.on?'به لیست من اضافه شد':'از لیست من حذف شد');if(!r.on&&location.pathname=='/mylist')$$(`.card[data-id="${id}"]`).forEach(c=>{c.style.transition='.4s';c.style.opacity=0;setTimeout(()=>c.remove(),400)});return r.on}
fetch('/api/myfavs').then(r=>r.json()).then(a=>{FAVS=new Set(a);$$('.heart').forEach(syncHeart)}).catch(()=>{});
if(location.pathname=='/favorites')document.body.classList.add('nofav');
const cardHTML=(m,i,sel)=>`<div class="card${sel?' sel':''}" data-id="${m.id}" style="--i:${i}"><div class="poster sk" data-poster="${m.id}"><span class="ph">${esc(m.title)}</span>${m.match!=null?`<b class="match">${m.match}%</b>`:''}${m.rating!=null?`<b class="rate">★ ${m.rating}</b>`:''}<button class="info" data-info="${m.id}" aria-label="جزئیات">i</button><button class="heart${FAVS.has(m.id)?' on':''}" data-fav="${m.id}" aria-label="لیست من">${FAVS.has(m.id)?'♥':'♡'}</button></div><div class="meta"><div class="t" dir="ltr">${esc(m.title)}</div><div class="g">${esc(m.genres)}</div></div></div>`;
const io=new IntersectionObserver(es=>es.forEach(async e=>{if(!e.isIntersecting)return;io.unobserve(e.target);const p=e.target,{url}=await api('/api/poster/'+p.dataset.poster);p.classList.remove('sk');if(url){const im=new Image();im.onload=()=>{p.style.backgroundImage=`url(${url})`;p.classList.add('has')};im.src=url}}),{rootMargin:'250px'});
const posters=r=>$$('[data-poster]',r).forEach(p=>io.observe(p));
function render(el,items,sel){el.innerHTML=items.length?items.map((m,i)=>cardHTML(m,i,sel&&sel.has(m.id))).join(''):'<p class="empty">چیزی پیدا نشد. عبارت دیگری را امتحان کن.</p>';posters(el)}
const ro=new IntersectionObserver(es=>es.forEach(e=>e.isIntersecting&&e.target.classList.add('in')),{threshold:.12});
$$('.reveal').forEach(e=>ro.observe(e));
document.addEventListener('click',e=>{const a=e.target.closest('a[href^="/"]');if(a&&!a.target&&!e.ctrlKey){e.preventDefault();document.body.classList.add('out');setTimeout(()=>location.href=a.href,230)}});
addEventListener('pageshow',()=>document.body.classList.remove('out'));

/* ---- پنجره‌ی جزئیات فیلم ---- */
const modal=$('#modal');
async function openInfo(id){
  modal.classList.add('show');const b=$('#mbody');b.innerHTML='<p class="empty">در حال بارگذاری…</p>';
  const d=await api('/api/details/'+id);
  if(!d.Title){b.innerHTML='<p class="empty">اطلاعات این فیلم در دسترس نیست.</p>';return}
  const img=d.Poster&&d.Poster.startsWith('http')?`<img src="${esc(d.Poster)}" alt="">`:'';
  b.innerHTML=`${img}<div class="mi"><h3 dir="ltr">${esc(d.Title)} <small>${esc(d.Year)}</small></h3><div class="mm">★ ${esc(d.imdbRating)} · ${esc(d.Runtime)}</div><p>${esc(d.Plot)}</p><p><b>کارگردان:</b> <span dir="ltr">${esc(d.Director)}</span></p><p><b>بازیگران:</b> <span dir="ltr">${esc(d.Actors)}</span></p><button class="btn" id="mfav">اضافه به علاقه‌ها</button></div>`;
  const mf=$('#mfav');mf.textContent=FAVS.has(+id)?'حذف از لیست من':'اضافه به لیست من';mf.onclick=async()=>{mf.textContent=(await toggleFav(id))?'حذف از لیست من':'اضافه به لیست من'};
}
document.addEventListener('click',e=>{
  const h=e.target.closest('.heart');
  if(h){e.stopImmediatePropagation();toggleFav(h.dataset.fav);return}
  const i=e.target.closest('[data-info]');
  if(i){e.stopImmediatePropagation();openInfo(i.dataset.info);return}
  if(e.target===modal||e.target.closest('.mx'))modal.classList.remove('show');
},true);
addEventListener('keydown',e=>e.key==='Escape'&&modal.classList.remove('show'));
