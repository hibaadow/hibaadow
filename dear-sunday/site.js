{
const NAVY='#1d2d5c',BLUE='#9fb3e0',CREAM='#f6f0e4';

const OBJ={};
/* delicate ink illustrations: thin navy line, soft blue wash */
const INK='#1d2d5c';
OBJ.dpearls=()=>{let b='';const n=46;for(let i=0;i<n;i++){const t=i/n*Math.PI*2*1.0,rx=70,ry=46;let x=110+rx*Math.cos(t)+ (i>34?(i-34)*5.5:0),y=78+ry*Math.sin(t)*(1+0.15*Math.cos(t))+(i>34?(i-34)*4:0);
 b+=`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.6" fill="url(#dpe)" stroke="#bfb5a2" stroke-width=".6"/>`}
 return `<svg viewBox="0 0 230 190" role="img" aria-label="A strand of pearls"><defs><radialGradient id="dpe" cx=".35" cy=".32" r=".75"><stop offset="0" stop-color="#fff"/><stop offset=".65" stop-color="#f1ebe0"/><stop offset="1" stop-color="#d6ccba"/></radialGradient></defs>${b}
<path d="M182 140l10 8" stroke="#b8924a" stroke-width="1.4"/><circle cx="195" cy="150" r="3.6" fill="none" stroke="#b8924a" stroke-width="1.4"/></svg>`};
OBJ.dflowers=()=>{let s=77,f='';const R=()=>(s=s*16807%2147483647)/2147483647;
 const fl=(x,y,r,c)=>`<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${(R()*90).toFixed(0)})">${[0,90,180,270].map(a=>`<ellipse rx="${(r*.55).toFixed(1)}" ry="${(r*.38).toFixed(1)}" cx="${(r*.5).toFixed(1)}" transform="rotate(${a})" fill="${c}" fill-opacity=".55" stroke="${INK}" stroke-width=".7"/>`).join('')}<circle r="1.3" fill="${INK}"/></g>`;
 for(const [cx,cy,rad,k] of [[78,62,34,22],[132,82,26,14]]){for(let i=0;i<k;i++){const a=R()*6.283,d=Math.sqrt(R())*rad;f+=fl(cx+d*Math.cos(a),cy+d*Math.sin(a)*.8,9+R()*3,['#8ea6dc','#a9bde6','#7b95cf','#c7d3ee'][i%4])}}
 return `<svg viewBox="0 0 210 230" role="img" aria-label="A sprig of blue hydrangea">
<path d="M80 92C86 140 96 180 112 222M132 104c-4 40-10 80-18 116" fill="none" stroke="${INK}" stroke-width="1"/>
<path d="M98 160c-26-18-48-14-58-2 20 10 40 10 58 2z" fill="#9fb48e" fill-opacity=".45" stroke="${INK}" stroke-width=".8"/><path d="M98 160c-18-4-34-4-50 0" fill="none" stroke="${INK}" stroke-width=".5"/>
<path d="M118 176c22-20 44-18 54-6-18 10-36 12-54 6z" fill="#9fb48e" fill-opacity=".45" stroke="${INK}" stroke-width=".8"/><path d="M118 176c16-6 32-8 48-6" fill="none" stroke="${INK}" stroke-width=".5"/>
${f}</svg>`};
OBJ.dcoffee=()=>`<svg viewBox="0 0 220 200" role="img" aria-label="A flat white seen from above">
<ellipse cx="104" cy="104" rx="88" ry="84" fill="#fbf7ee" stroke="${INK}" stroke-width="1"/>
<ellipse cx="104" cy="104" rx="64" ry="61" fill="none" stroke="${INK}" stroke-width=".6" stroke-dasharray="2 3"/>
<path d="M160 86c30-6 40 30 8 34" fill="none" stroke="${INK}" stroke-width="1"/>
<circle cx="104" cy="102" r="52" fill="#fff" stroke="${INK}" stroke-width="1"/>
<circle cx="104" cy="102" r="44" fill="#b07f57" fill-opacity=".8" stroke="${INK}" stroke-width=".7"/>
<path d="M104 124c-20-14-26-26-18-34 6-6 14-4 18 4 4-8 12-10 18-4 8 8 2 20-18 34z" fill="#f7ecd9" stroke="#f7ecd9"/>
<path d="M40 40l14 10M30 70l14 4" stroke="#8ea6dc" stroke-width="1.2" stroke-linecap="round" opacity=".7"/>
<path d="M176 172c8 6 22 8 30 2" stroke="${INK}" stroke-width=".8" fill="none"/><rect x="170" y="150" width="26" height="6" rx="3" transform="rotate(-24 183 153)" fill="#c8b38a" stroke="${INK}" stroke-width=".6"/></svg>`;
OBJ.dscrunchie=()=>{const cx=110,cy=94,P=(rx,ry,k,amp,ph)=>{let d='';for(let i=0;i<=120;i++){const t=i/120*6.2832,f=1+amp*Math.cos(k*t+ph);d+=(i?'L':'M')+(cx+rx*f*Math.cos(t)).toFixed(1)+' '+(cy+ry*f*Math.sin(t)).toFixed(1)}return d+'Z'};
 let folds='';for(let i=0;i<18;i++){const t=i/18*6.2832+.1,c=Math.cos(t),s=Math.sin(t),bend=(i%2?6:-6);
  const x1=cx+36*c,y1=cy+22*s,x2=cx+70*c,y2=cy+47*s,mx=(x1+x2)/2-s*bend,my=(y1+y2)/2+c*bend*.6;
  folds+=`<path d="M${x1.toFixed(1)} ${y1.toFixed(1)}Q${mx.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}" fill="none" stroke="${INK}" stroke-width=".5" opacity=".75"/>`}
 return `<svg viewBox="0 0 220 190" role="img" aria-label="A cream silk scrunchie with a DS. tag">
<ellipse cx="110" cy="104" rx="90" ry="58" fill="#c7d3ee" fill-opacity=".28"/>
<path d="${P(80,54,9,.09,0)}${P(30,17,7,.1,1)}" fill="#fbf7ee" fill-rule="evenodd" stroke="${INK}" stroke-width=".9"/>
${folds}
<path d="M62 60c14-12 34-18 56-18M150 52c10 4 18 10 22 18M58 128c18 12 48 16 76 12" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".9"/>
<g transform="rotate(-16 176 136)"><rect x="163" y="128" width="27" height="16" rx="2" fill="#fdf9f2" stroke="${INK}" stroke-width=".8"/><text x="176.5" y="140" text-anchor="middle" font-family="Playfair Display,Georgia,serif" font-style="italic" font-size="9" fill="${INK}">DS.</text></g></svg>`};
OBJ.dcandle=()=>`<svg viewBox="0 0 170 230" role="img" aria-label="A lit candle in a glass tumbler">
<ellipse cx="85" cy="62" rx="40" ry="44" fill="#ffe6a6" fill-opacity=".35"/>
<path class="flame" d="M85 46c9 13 12 22 12 29 0 7-5 12-12 12s-12-5-12-12c0-7 3-16 12-29z" fill="#ffd27a" fill-opacity=".55" stroke="${INK}" stroke-width=".8"/>
<path d="M85 72c3 5 3 9 0 12" fill="none" stroke="${INK}" stroke-width=".6"/>
<line x1="85" y1="88" x2="85" y2="100" stroke="${INK}" stroke-width="1"/>
<path d="M34 96h102v106c0 9-7 14-16 14H50c-9 0-16-5-16-14z" fill="#e8eef9" fill-opacity=".5" stroke="${INK}" stroke-width=".9"/>
<ellipse cx="85" cy="100" rx="47" ry="6" fill="#fbf7ee" stroke="${INK}" stroke-width=".7"/>
<path d="M40 104v92" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".8"/>
<rect x="50" y="144" width="70" height="34" fill="#fdf9f2" stroke="${INK}" stroke-width=".8"/>
<text x="85" y="166" text-anchor="middle" font-family="Playfair Display,Georgia,serif" font-style="italic" font-size="14" fill="${INK}">Sunday</text>
<path d="M30 222c30 4 80 4 110 0" fill="none" stroke="${INK}" stroke-width=".6"/></svg>`;
OBJ.dswirl=()=>`<svg viewBox="0 0 320 260" role="img" aria-label="Ink drawing of a soft swirl of thick cream on a small dish">
<ellipse cx="160" cy="214" rx="138" ry="30" fill="#c7d3ee" fill-opacity=".35" stroke="${INK}" stroke-width=".9"/>
<ellipse cx="160" cy="208" rx="112" ry="20" fill="#fdf9f2" stroke="${INK}" stroke-width=".7"/>
<path d="M66 204c-4-30 22-48 52-52 4-26 30-40 54-34 20-24 52-16 58 8 4 18-10 30-26 32 22 6 46 18 50 40 2 10-6 16-20 18-50 8-110 8-150 0-10-2-17-6-18-12z" fill="#fffdf8" stroke="${INK}" stroke-width="1"/>
<path d="M90 196c30-18 90-22 140-6M104 176c26-14 70-16 104-2M132 154c18-8 42-8 58 2M150 132c10-6 24-6 34 2" fill="none" stroke="${INK}" stroke-width=".6"/>
<path d="M228 114c10-14 4-30-12-30-12 0-18 10-14 20" fill="none" stroke="${INK}" stroke-width=".9"/>
<path d="M98 186c6-4 12-6 20-6M196 170c8 0 16 2 22 6" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".9"/>
<path d="M60 80l10 8M48 108l12 2M262 60l-8 10M276 92l-12 4" stroke="#8ea6dc" stroke-width="1.2" stroke-linecap="round"/></svg>`;
/* every object is drawn in the same thin navy ink */
OBJ.scrunchie=OBJ.dscrunchie;OBJ.candle=OBJ.dcandle;OBJ.flowers=OBJ.dflowers;OBJ.coffee=OBJ.dcoffee;OBJ.pearls=OBJ.dpearls;
document.querySelectorAll('[data-obj]').forEach(el=>{const f=OBJ[el.dataset.obj];if(f)el.insertAdjacentHTML('afterbegin',f());});

/* bag: one viewer's browser only; a convenience, never an order */
const PRODUCTS={
 'reset-dry':{name:'The Complexion Reset',variant:'for dry to normal skin',price:55,url:'complexion-reset.html'},
 'reset-oily':{name:'The Complexion Reset',variant:'for oily to normal skin',price:55,url:'complexion-reset.html'},
 'souffle-dry':{name:'The Body Soufflé',variant:'for dry to normal skin',price:65,url:'body-souffle.html'},
 'souffle-oily':{name:'The Body Soufflé',variant:'for oily to normal skin',price:65,url:'body-souffle.html'},
 'shield':{name:'The Daily Shield',variant:'SPF 50+, 50 ml',price:16,url:'daily-shield.html'},
 'serum':{name:'The Sunday Serum',variant:'30 ml',price:27,url:'sunday-serum.html'},
 'dew':{name:'The Morning Dew',variant:'150 ml',price:25,url:'morning-dew.html'},
 'lip-vanilla':{name:'The Lip Soufflé',variant:'Vanilla Cream',price:11,url:'lip-souffle.html'},
 'lip-strawberry':{name:'The Lip Soufflé',variant:'Strawberry Milk',price:11,url:'lip-souffle.html'},
 'lip-rose':{name:'The Lip Soufflé',variant:'Rose Tea',price:11,url:'lip-souffle.html'},
 'lip-brown':{name:'The Lip Soufflé',variant:'Brown Sugar',price:11,url:'lip-souffle.html'},
 'nila':{name:'The Nila Mask',variant:'50 ml',price:16,url:'nila-mask.html'}};
/* Set soldOut:true on a product above to stop it being added (also set it in dear-sunday-checkout/worker.js). */
/* Checkout: the bag is sent to the Dear Sunday checkout service (dear-sunday-checkout/), which opens Stripe.
   Leave CHECKOUT_URL empty until that service is live: Checkout then says it isn't open yet. */
const CHECKOUT_URL='';   // e.g. 'https://dear-sunday-checkout.<your-name>.workers.dev/checkout'
const SHIP={IE:{label:'Ireland',amount:3,freeOver:100},EU:{label:'European Union',amount:6,freeOver:0},INT:{label:'Rest of the world',amount:10,freeOver:0}};
/* Countries we deliver to; keep in step with SHIPPING in dear-sunday-checkout/worker.js */
const COUNTRIES={IE:{IE:'Ireland'},
 EU:{AT:'Austria',BE:'Belgium',BG:'Bulgaria',HR:'Croatia',CY:'Cyprus',CZ:'Czechia',DK:'Denmark',EE:'Estonia',FI:'Finland',FR:'France',DE:'Germany',GR:'Greece',HU:'Hungary',IT:'Italy',LV:'Latvia',LT:'Lithuania',LU:'Luxembourg',MT:'Malta',NL:'Netherlands',PL:'Poland',PT:'Portugal',RO:'Romania',SK:'Slovakia',SI:'Slovenia',ES:'Spain',SE:'Sweden'},
 INT:{AU:'Australia',BH:'Bahrain',CA:'Canada',HK:'Hong Kong',IS:'Iceland',JP:'Japan',KE:'Kenya',KW:'Kuwait',NZ:'New Zealand',NO:'Norway',OM:'Oman',QA:'Qatar',SA:'Saudi Arabia',SG:'Singapore',KR:'South Korea',CH:'Switzerland',AE:'United Arab Emirates',GB:'United Kingdom',US:'United States'}};
const zoneOf=c=>Object.keys(COUNTRIES).find(z=>COUNTRIES[z][c]);
const KEY='dear-sunday-bag-v3';
const items=()=>{let o={};
 try{o=JSON.parse(localStorage.getItem(KEY)||'null');
  if(!o){const v2=JSON.parse(localStorage.getItem('dear-sunday-bag-v2')||'{}')||{};o={'reset-dry':v2.dry|0,'reset-oily':v2.oily|0};}
 }catch(e){o=window.__bag||{}}
 const out={};for(const id in PRODUCTS){const n=Math.max(0,(o&&o[id])|0);if(n)out[id]=n;}return out};
const save=(o)=>{window.__bag=o;try{localStorage.setItem(KEY,JSON.stringify(o))}catch(e){}};
const read=()=>Object.values(items()).reduce((a,b)=>a+b,0);
const total=()=>Object.entries(items()).reduce((a,[id,n])=>a+n*PRODUCTS[id].price,0);
const add=(id,n)=>{if(PRODUCTS[id].soldOut)return;const o=items();o[id]=Math.min(20,(o[id]||0)+n);save(o)};
const write=(n)=>{if(!n)save({})};
const country=()=>{let c=window.__country;try{c=localStorage.getItem('dear-sunday-country')||c}catch(e){}return zoneOf(c)?c:'IE'};
const setCountry=c=>{window.__country=c;try{localStorage.setItem('dear-sunday-country',c)}catch(e){}};
const region=()=>zoneOf(country());
const shipCost=()=>{const r=SHIP[region()];return r.freeOver&&total()>=r.freeOver?0:r.amount};
const eur=n=>'€'+n.toLocaleString('en-IE');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const mount=()=>document.querySelectorAll('.bagbox').forEach((box,n)=>{box.dataset.n=n;
 const o=items(),ids=Object.keys(o);
 const lines=ids.map(id=>`<div class="item"><div class="row"><span>${o[id]} × ${esc(PRODUCTS[id].name)} &middot; <span class="note">${esc(PRODUCTS[id].variant)}</span></span><span>${eur(o[id]*PRODUCTS[id].price)}</span></div></div>`).join('');
 box.innerHTML=`<div class="row"><b>Your bag</b>${ids.length?'':'<span>Empty</span>'}</div>${lines}`+
  (ids.length?`<div class="row" style="border-top:1px solid var(--line);margin-top:8px;padding-top:8px"><span>Subtotal</span><span>${eur(total())}</span></div>
  <div class="ship"><label for="ship-${box.dataset.n}">Delivering to</label><select id="ship-${box.dataset.n}" data-bag="country">${Object.entries(COUNTRIES).map(([z,cs])=>`<optgroup label="${SHIP[z].label} · ${eur(SHIP[z].amount)}">${Object.entries(cs).map(([c,n])=>`<option value="${c}"${c===country()?' selected':''}>${n}</option>`).join('')}</optgroup>`).join('')}</select></div>
  <div class="row"><span>Shipping${SHIP[region()].freeOver&&!shipCost()?' <span class="note">(free over €'+SHIP[region()].freeOver+')</span>':''}</span><span>${shipCost()?eur(shipCost()):'Free'}</span></div>
  ${SHIP[region()].freeOver&&shipCost()?`<p class="note" style="margin:2px 0 0">Free Irish shipping on orders of €${SHIP[region()].freeOver} or more: add ${eur(Math.round((SHIP[region()].freeOver-total())*100)/100)} more.</p>`:''}
  <div class="row" style="margin-top:6px"><span>Total</span><span class="price">${eur(Math.round((total()+shipCost())*100)/100)}</span></div>
  <p class="note" style="margin:4px 0 0">You'll add your name, street address, city and postcode on the secure checkout page, with ${esc(COUNTRIES[region()][country()])} already set. Discount codes go there too.</p>
  <div style="margin-top:12px;display:flex;gap:10px;flex-wrap:wrap"><button class="btn" type="button" data-bag="checkout">Checkout</button><button class="btn ghost" type="button" data-bag="clear">Empty bag</button></div>
  <p class="msg" hidden></p>`:'');
});
document.addEventListener('change',e=>{if(e.target.matches('[data-bag=country]')){setCountry(e.target.value);paint();}});
document.addEventListener('click',async e=>{const t=e.target.closest('button[data-bag]');if(!t)return;
 if(t.dataset.bag==='clear'){write(0);paint();return;}
 const m=t.closest('.bagbox').querySelector('.msg');const say=x=>{if(m){m.textContent=x;m.hidden=false;}};
 if(!CHECKOUT_URL){say("Checkout isn't open yet, so nothing has been ordered or charged. Your bag stays saved in this browser.");return;}
 t.disabled=true;t.textContent='Opening checkout…';
 try{const r=await fetch(CHECKOUT_URL,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({bag:items(),country:country()})});
  const d=await r.json().catch(()=>({}));
  if(r.ok&&d.url&&/^https:\/\/checkout\.stripe\.com\//.test(d.url)){location.href=d.url;return;}
  say(d.error||'Checkout could not start. Please try again in a minute.');
 }catch(err){say('Checkout could not start. Please check your connection and try again.');}
 t.disabled=false;t.textContent='Checkout';});
const paint=()=>{const n=read();document.querySelectorAll('.bagcount').forEach(el=>el.textContent=`Bag (${n})`);mount();document.dispatchEvent(new CustomEvent('bag',{detail:items()}));};
window.DSBag={read,write,paint,items,add,total,PRODUCTS,eur};
document.querySelectorAll('fieldset.skin[data-product]').forEach(fs=>{
 fs.querySelectorAll('input[name=skin]').forEach(inp=>{const p=PRODUCTS[fs.dataset.product+'-'+inp.value];
  if(p&&p.soldOut){inp.disabled=true;const b=inp.closest('label').querySelector('b');if(b)b.insertAdjacentHTML('beforeend',' <span class="note">· Sold out</span>');if(inp.checked){const ok=[...fs.querySelectorAll('input[name=skin]')].find(x=>!x.disabled);if(ok)ok.checked=true;}}});});
paint();
}
{
const FORM_TO='https://formsubmit.co/ajax/support@hellodearsunday.com';
window.DSSend=(data)=>fetch(FORM_TO,{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(Object.assign({_template:'table',_captcha:'false'},data))}).then(r=>r.json().catch(()=>({})).then(j=>{if(!r.ok||j.success===false||j.success==='false')throw new Error(j.message||'failed');return j;}));
document.querySelectorAll('form.nl').forEach(f=>{
 if(!f.querySelector('.consent'))f.insertAdjacentHTML('beforeend','<p class="consent" style="font-size:13px;opacity:.85;margin:8px 0 0;grid-column:1/-1;flex-basis:100%">We\'ll only email you about Dear Sunday. Unsubscribe any time by replying to any email.</p>');
 if(!f.querySelector('input[name=_honey]'))f.insertAdjacentHTML('beforeend','<input type="text" name="_honey" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px">');
 f.addEventListener('submit',e=>{e.preventDefault();
 const inp=f.querySelector('input[type=email]'),v=inp.value.trim(),m=f.querySelector('.msg'),b=f.querySelector('button');
 if(f.querySelector('input[name=_honey]').value)return;
 if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)){m.textContent='Please enter a valid email address.';m.hidden=false;return;}
 b.disabled=true;m.textContent='Signing you up…';m.hidden=false;
 const page=document.title.replace(/ · Dear Sunday$/,'');
 DSSend({email:v,_subject:'New Sunday letter sign-up',signed_up_on:page,consent:'Agreed to emails about Dear Sunday'})
  .then(()=>{m.textContent="Thank you, you're on the list. We'll be in touch.";inp.value='';})
  .catch(()=>{m.textContent='Sorry, that didn\'t go through. Please try again, or email support@hellodearsunday.com.';})
  .finally(()=>{b.disabled=false;});
 });});
}
