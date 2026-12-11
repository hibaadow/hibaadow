{
const NAVY='#4a2830',BLUE='#e7a3b1',CREAM='#f6f0e4';
const plaid=(id)=>`<pattern id="${id}" width="24" height="24" patternUnits="userSpaceOnUse">
<rect width="24" height="24" fill="#24376b"/>
<rect x="0" y="9" width="24" height="4" fill="#f1e9d8" opacity=".8"/><rect x="9" y="0" width="4" height="24" fill="#f1e9d8" opacity=".8"/>
<rect x="0" y="18" width="24" height="1.4" fill="${BLUE}"/><rect x="18" y="0" width="1.4" height="24" fill="${BLUE}"/>
<rect x="9" y="9" width="4" height="4" fill="#fbf7ee"/></pattern>`;

const OBJ={
jar:()=>{let q=3,sp='';const r=()=>(q=q*16807%2147483647)/2147483647;
 for(let i=0;i<190;i++)sp+=`<circle cx="${(36+r()*208).toFixed(1)}" cy="${(8+r()*92).toFixed(1)}" r="${(.4+r()*1.2).toFixed(2)}" fill="${r()<.55?'#b49d8f':'#fffaf6'}" opacity="${(.3+r()*.45).toFixed(2)}"/>`;
 const lid='M36 74C36 30 86 8 140 8S244 28 244 70C244 92 196 100 140 100S36 96 36 74Z',G='font-family="EB Garamond,Georgia,serif"',PL='font-family="Playfair Display,Georgia,serif" font-style="italic"';
 return `<svg viewBox="0 -2 280 270" role="img" aria-label="Dear Sunday The Complexion Reset: a pink glass jar with a stone pebble lid engraved DS.">
<defs><linearGradient id="jp-peb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f8eee8"/><stop offset=".55" stop-color="#ead8cf"/><stop offset="1" stop-color="#cfb6a9"/></linearGradient>
<linearGradient id="jp-og" x1="0" x2="1"><stop offset="0" stop-color="#f6dde2" stop-opacity=".8"/><stop offset=".3" stop-color="#fff" stop-opacity=".5"/><stop offset=".75" stop-color="#fbeef0" stop-opacity=".55"/><stop offset="1" stop-color="#efcdd4" stop-opacity=".85"/></linearGradient>
<linearGradient id="jp-ic" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f7cdd5"/><stop offset="1" stop-color="#eca9b7"/></linearGradient>
<clipPath id="jp-c"><path d="${lid}"/></clipPath></defs>
<ellipse cx="140" cy="258" rx="134" ry="8" fill="${NAVY}" opacity=".1"/>
<rect x="0" y="70" width="280" height="186" rx="38" fill="url(#jp-og)" stroke="#e8c2ca" stroke-width="1.5"/>
<rect x="24" y="92" width="232" height="146" rx="24" fill="url(#jp-ic)"/>
<text x="140" y="152" text-anchor="middle" ${PL} font-size="34" fill="${NAVY}">Dear Sunday.</text>
<text x="140" y="180" text-anchor="middle" ${G} font-size="12" letter-spacing="2.6" fill="${NAVY}">THE COMPLEXION RESET</text>
<line x1="122" y1="192" x2="158" y2="192" stroke="${NAVY}"/>
<text x="140" y="212" text-anchor="middle" ${G} font-size="9.5" letter-spacing="1.2" fill="${NAVY}">FOR DARK SPOTS · 100 ML</text>
<rect x="9" y="90" width="9" height="148" rx="4.5" fill="#fff" opacity=".6"/><rect x="263" y="96" width="5" height="128" rx="2.5" fill="#fff" opacity=".4"/>
<path d="${lid}" fill="url(#jp-peb)"/><g clip-path="url(#jp-c)">${sp}</g>
<path d="M58 54C74 30 104 20 140 18" stroke="#fff" stroke-opacity=".55" stroke-width="4" fill="none" stroke-linecap="round"/>
<text x="140" y="66" text-anchor="middle" ${PL} font-size="26" fill="#fffaf6" opacity=".85">DS.</text><text x="140" y="64.8" text-anchor="middle" ${PL} font-size="26" fill="#9c8274">DS.</text>
</svg>`},
scrunchie:()=>`<svg viewBox="0 0 600 500" role="img" aria-label="Cream silk scrunchie with a DS. tag"><defs><radialGradient id="sh-scr"><stop offset="0" stop-color="#1c2a52" stop-opacity=".22"/><stop offset="1" stop-color="#1c2a52" stop-opacity="0"/></radialGradient></defs><ellipse cx="300" cy="452" rx="270" ry="34" fill="url(#sh-scr)"/><image href="scrunchie.webp" x="0" y="0" width="600" height="456"/></svg>`,
candle:()=>`<svg viewBox="0 0 170 230" role="img" aria-label="Lit candle in a glass tumbler">
<defs><radialGradient id="fl" cx=".5" cy=".7" r=".6"><stop offset="0" stop-color="#fff6d8"/><stop offset=".55" stop-color="#ffd27a"/><stop offset="1" stop-color="#f0a23c"/></radialGradient>
<radialGradient id="glow" r=".5"><stop offset="0" stop-color="#ffe6a6" stop-opacity=".55"/><stop offset="1" stop-color="#ffe6a6" stop-opacity="0"/></radialGradient>
<linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="#f6e2e5"/><stop offset=".4" stop-color="#fdf8f7"/><stop offset="1" stop-color="#efd2d8"/></linearGradient></defs>
<circle cx="85" cy="60" r="62" fill="url(#glow)"/>
<ellipse cx="85" cy="218" rx="66" ry="8" fill="${NAVY}" opacity=".12"/>
<path d="M30 90h110v112c0 10-8 16-18 16H48c-10 0-18-6-18-16z" fill="url(#gl)" stroke="#e6c4cb"/>
<path d="M36 112h98v88c0 8-6 12-14 12H50c-8 0-14-4-14-12z" fill="#f7f0e1"/>
<ellipse cx="85" cy="112" rx="49" ry="6" fill="#efe5d0"/>
<rect x="46" y="146" width="78" height="40" fill="${NAVY}"/>
<text x="85" y="171" text-anchor="middle" font-family="Playfair Display,Georgia,serif" font-style="italic" font-size="15" fill="${CREAM}">Sunday</text>
<line x1="85" y1="112" x2="85" y2="96" stroke="#3a2e22" stroke-width="2"/>
<path class="flame" d="M85 52c10 14 14 24 14 32 0 8-6 14-14 14s-14-6-14-14c0-8 4-18 14-32z" fill="url(#fl)"/>
<path d="M40 98v100" stroke="#fff" stroke-width="5" stroke-opacity=".7" stroke-linecap="round"/></svg>`,
flowers:()=>{let s=1234,f='';const R=()=>(s=s*16807%2147483647)/2147483647;const heads=[[70,70,38],[128,58,40],[100,104,34]];
 for(const [cx,cy,rad] of heads){for(let i=0;i<26;i++){const a=R()*6.283,d=Math.sqrt(R())*rad,x=cx+d*Math.cos(a),y=cy+d*Math.sin(a)*.85,c=['#ea9cad','#f2b3c0','#f7cdd5','#e08c9e'][i%4],t=(R()*90).toFixed(0);
 f+=`<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${t})"><path d="M0 0c-4-8 4-8 0 0c8-4 8 4 0 0c4 8-4 8 0 0c-8 4-8-4 0 0z" fill="${c}" transform="scale(1.6)"/><circle r="1.4" fill="#f6f0e4"/></g>`}}
 return `<svg viewBox="0 0 200 250" role="img" aria-label="Pink hydrangeas in a glass vase"><ellipse cx="100" cy="240" rx="54" ry="7" fill="${NAVY}" opacity=".12"/>
<path d="M70 104l22 70M128 96l-20 78M100 130v46" stroke="#6f8a5a" stroke-width="3" fill="none"/>
<path d="M120 120c18-8 30-4 36 4-14 6-26 6-36-4z" fill="#7d9a66"/><path d="M80 126c-18-8-30-2-34 6 14 4 26 2 34-6z" fill="#8aa772"/>
${f}
<path d="M76 168h48l6 10c8 14 6 52-8 62H78c-14-10-16-48-8-62z" fill="#f8e6e9" fill-opacity=".75" stroke="#e6c4cb"/>
<path d="M78 200h44" stroke="#efd2d8" stroke-width="10" opacity=".7"/><path d="M84 182v48" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".8"/></svg>`},
coffee:()=>`<svg viewBox="0 0 220 180" role="img" aria-label="Flat white in a cup and saucer">
<path class="steam" d="M96 40c-8-10 8-16 0-28M120 44c-8-10 8-16 0-28" fill="none" stroke="${BLUE}" stroke-width="2.5" stroke-linecap="round" opacity=".7"/>
<ellipse cx="110" cy="146" rx="96" ry="22" fill="${NAVY}" opacity=".1"/>
<ellipse cx="110" cy="136" rx="94" ry="24" fill="#fbf7ee" stroke="#efd2d8" stroke-width="2"/>
<ellipse cx="110" cy="134" rx="62" ry="13" fill="none" stroke="#f6e2e5" stroke-width="2"/>
<path d="M162 82c26-4 30 28 4 34" fill="none" stroke="#fbf7ee" stroke-width="10"/><path d="M162 82c26-4 30 28 4 34" fill="none" stroke="#efd2d8" stroke-width="1.5"/>
<path d="M50 68h120c0 40-20 66-60 66S50 108 50 68z" fill="#fbf7ee" stroke="#efd2d8" stroke-width="2"/>
<path d="M50 74h120" stroke="${BLUE}" stroke-width="5" opacity=".6"/>
<ellipse cx="110" cy="68" rx="60" ry="13" fill="#9a6b45"/><ellipse cx="110" cy="68" rx="60" ry="13" fill="none" stroke="#fbf7ee" stroke-width="2"/>
<path d="M98 66c6-8 18-8 24 0-6 4-18 4-24 0z" fill="#f3e3c8"/><path d="M104 66c4-4 8-4 12 0" stroke="#9a6b45" fill="none"/></svg>`,
pearls:()=>{let b='';const n=26;for(let i=0;i<n;i++){const t=i/(n-1),x=24+t*190,y=40+Math.sin(t*Math.PI)*92+Math.sin(t*9)*4;b+=`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="7.4" fill="url(#pe)"/>`}
 return `<svg viewBox="0 0 240 160" role="img" aria-label="A strand of pearls"><defs><radialGradient id="pe" cx=".35" cy=".35" r=".7"><stop offset="0" stop-color="#fff"/><stop offset=".6" stop-color="#efe8db"/><stop offset="1" stop-color="#cfc4b0"/></radialGradient></defs>
<path d="M20 34c-10-6-6-18 6-14" fill="none" stroke="#b8924a" stroke-width="2"/>${b}<circle cx="22" cy="32" r="5" fill="#d9bd7f" stroke="#b8924a"/></svg>`}
};
/* delicate ink illustrations: thin navy line, soft blue wash */
const INK='#4a2830';
OBJ.dpearls=()=>{let b='';const n=46;for(let i=0;i<n;i++){const t=i/n*Math.PI*2*1.0,rx=70,ry=46;let x=110+rx*Math.cos(t)+ (i>34?(i-34)*5.5:0),y=78+ry*Math.sin(t)*(1+0.15*Math.cos(t))+(i>34?(i-34)*4:0);
 b+=`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.6" fill="url(#dpe)" stroke="#bfb5a2" stroke-width=".6"/>`}
 return `<svg viewBox="0 0 230 190" role="img" aria-label="A strand of pearls"><defs><radialGradient id="dpe" cx=".35" cy=".32" r=".75"><stop offset="0" stop-color="#fff"/><stop offset=".65" stop-color="#f1ebe0"/><stop offset="1" stop-color="#d6ccba"/></radialGradient></defs>${b}
<path d="M182 140l10 8" stroke="#b8924a" stroke-width="1.4"/><circle cx="195" cy="150" r="3.6" fill="none" stroke="#b8924a" stroke-width="1.4"/></svg>`};
OBJ.dflowers=()=>{let s=77,f='';const R=()=>(s=s*16807%2147483647)/2147483647;
 const fl=(x,y,r,c)=>`<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${(R()*90).toFixed(0)})">${[0,90,180,270].map(a=>`<ellipse rx="${(r*.55).toFixed(1)}" ry="${(r*.38).toFixed(1)}" cx="${(r*.5).toFixed(1)}" transform="rotate(${a})" fill="${c}" fill-opacity=".55" stroke="${INK}" stroke-width=".7"/>`).join('')}<circle r="1.3" fill="${INK}"/></g>`;
 for(const [cx,cy,rad,k] of [[78,62,34,22],[132,82,26,14]]){for(let i=0;i<k;i++){const a=R()*6.283,d=Math.sqrt(R())*rad;f+=fl(cx+d*Math.cos(a),cy+d*Math.sin(a)*.8,9+R()*3,['#ea9cad','#f2b3c0','#e08c9e','#f7cdd5'][i%4])}}
 return `<svg viewBox="0 0 210 230" role="img" aria-label="A sprig of pink hydrangea">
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
<path d="M40 40l14 10M30 70l14 4" stroke="#ea9cad" stroke-width="1.2" stroke-linecap="round" opacity=".7"/>
<path d="M176 172c8 6 22 8 30 2" stroke="${INK}" stroke-width=".8" fill="none"/><rect x="170" y="150" width="26" height="6" rx="3" transform="rotate(-24 183 153)" fill="#c8b38a" stroke="${INK}" stroke-width=".6"/></svg>`;
document.querySelectorAll('[data-obj]').forEach(el=>{const f=OBJ[el.dataset.obj];if(f)el.insertAdjacentHTML('afterbegin',f());});

/* bag: one viewer's browser only; a convenience, never an order */
const PRODUCTS={
 'reset-dry':{name:'The Complexion Reset',variant:'for dry to normal skin',price:55,url:'complexion-reset.html'},
 'reset-oily':{name:'The Complexion Reset',variant:'for oily to normal skin',price:55,url:'complexion-reset.html'},
 'souffle-dry':{name:'The Body Soufflé',variant:'for dry to normal skin',price:65,url:'body-souffle.html'},
 'souffle-oily':{name:'The Body Soufflé',variant:'for oily to normal skin',price:65,url:'body-souffle.html'}};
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
 const lines=ids.map(id=>`<div class="item"><div class="row"><span>${o[id]} × ${esc(PRODUCTS[id].name)} &middot; <span class="note">${esc(PRODUCTS[id].variant)}</span></span><span>${eur(o[id]*PRODUCTS[id].price)}</span></div>
  <div class="gift"><img src="sticker-sheet.webp" alt="" width="64" height="44"><span>+ ${o[id]} × Dear Sunday sticker sheet <span class="h">♡</span><br><span class="note">Included with your ${PRODUCTS[id].name.replace('The ','')}</span></span><b>Free</b></div></div>`).join('');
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
document.querySelectorAll('form.nl').forEach(f=>f.addEventListener('submit',e=>{e.preventDefault();
 const v=f.querySelector('input').value.trim(),m=f.querySelector('.msg');
 m.textContent=/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)?'Thank you. Sign-ups open when the shop launches, so nothing has been saved yet.':'Please enter a valid email address.';m.hidden=false;}));
}
