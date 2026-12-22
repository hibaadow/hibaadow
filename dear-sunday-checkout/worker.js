// Dear Sunday checkout service (Cloudflare Worker).
//
// The website sends the bag here; this turns it into a Stripe Checkout page.
// Prices, stock and shipping are decided HERE, never by the browser, so nobody
// can change a price by editing the page.
//
// Secrets (set in Cloudflare, never in this file):
//   STRIPE_SECRET_KEY  your Stripe secret key (sk_live_... or sk_test_...)

export const CATALOG = {
  // id from the website bag -> what Stripe charges
  'reset-dry':    { name: 'The Complexion Reset', variant: 'Dry to normal skin',  price: 5500, soldOut: false },
  'reset-oily':   { name: 'The Complexion Reset', variant: 'Oily to normal skin', price: 5500, soldOut: false },
  'souffle-dry':  { name: 'The Body Soufflé',     variant: 'Dry to normal skin',  price: 6500, soldOut: false },
  'souffle-oily': { name: 'The Body Soufflé',     variant: 'Oily to normal skin', price: 6500, soldOut: false },
  'shield':       { name: 'The Daily Shield',     variant: 'SPF 50+, 50 ml',      price: 1600, soldOut: false },
  'serum':        { name: 'The Sunday Serum',     variant: '30 ml',               price: 2700, soldOut: false },
  'dew':          { name: 'The Morning Dew',      variant: '150 ml',              price: 2500, soldOut: false },
  'lip-vanilla':    { name: 'The Lip Soufflé',    variant: 'Vanilla Cream',       price: 1100, soldOut: false },
  'lip-strawberry': { name: 'The Lip Soufflé',    variant: 'Strawberry Milk',     price: 1100, soldOut: false },
  'lip-rose':       { name: 'The Lip Soufflé',    variant: 'Rose Tea',            price: 1100, soldOut: false },
  'lip-brown':      { name: 'The Lip Soufflé',    variant: 'Brown Sugar',         price: 1100, soldOut: false },
  'nila':         { name: 'The Nila Mask',        variant: '50 ml',               price: 1600, soldOut: false },
};

// Shipping. Amounts in cents. CONFIRM THESE before going live.
export const SHIPPING = {
  freeOver: 10000, // free Irish shipping on orders of €100 or more (0 = never free)
  rates: [
    { region: 'IE', name: 'Ireland, standard', amount: 300, min: 2, max: 4, countries: ['IE'] },
    { region: 'EU', name: 'Europe, standard', amount: 600, min: 5, max: 10,
      countries: ['AT','BE','BG','HR','CY','CZ','DK','EE','FI','FR','DE','GR','HU','IT','LV','LT','LU','MT','NL','PL','PT','RO','SK','SI','ES','SE'] },
    { region: 'INT', name: 'International, standard', amount: 1000, min: 7, max: 14,
      countries: ['GB','US','CA','AU','KE','NZ','CH','NO','IS','AE','SA','QA','KW','BH','OM','SG','HK','JP','KR'] },
  ],
};

export const SITE = {
  // where customers return to after paying or cancelling
  origins: ['https://hellodearsunday.com', 'https://www.hellodearsunday.com', 'https://hibaadow.github.io'],
  home: 'https://hellodearsunday.com',
};

const MAX_EACH = 20;

// Check the bag the browser sent. Returns { lines, subtotal } or { error }.
export function readBag(bag) {
  if (!bag || typeof bag !== 'object' || Array.isArray(bag)) return { error: 'Your bag is empty.' };
  const lines = [];
  let subtotal = 0;
  for (const [id, raw] of Object.entries(bag)) {
    const item = CATALOG[id];
    if (!item) return { error: 'Something in your bag is no longer sold. Please empty your bag and add it again.' };
    const qty = Number(raw);
    if (!Number.isInteger(qty) || qty < 1 || qty > MAX_EACH) return { error: 'Please check the quantities in your bag.' };
    if (item.soldOut) return { error: `${item.name} (${item.variant.toLowerCase()}) is sold out right now.` };
    lines.push({ id, item, qty });
    subtotal += item.price * qty;
  }
  if (!lines.length) return { error: 'Your bag is empty.' };
  return { lines, subtotal };
}

// Build the form fields Stripe's API expects for a Checkout Session.
export const rateFor = (country) => SHIPPING.rates.find(r => r.countries.includes(country));

export function sessionParams({ lines, subtotal }, origin, country) {
  const rate = rateFor(country);
  const p = new URLSearchParams();
  p.set('mode', 'payment');
  p.set('locale', 'en');
  p.set('success_url', `${origin}/thank-you.html?order={CHECKOUT_SESSION_ID}`);
  p.set('cancel_url', `${origin}/shop.html`);
  p.set('allow_promotion_codes', 'true');
  p.set('billing_address_collection', 'auto');
  p.set('phone_number_collection[enabled]', 'true');
  p.set('customer_creation', 'always');
  lines.forEach(({ id, item, qty }, i) => {
    const k = `line_items[${i}]`;
    p.set(`${k}[quantity]`, String(qty));
    p.set(`${k}[price_data][currency]`, 'eur');
    p.set(`${k}[price_data][unit_amount]`, String(item.price));
    p.set(`${k}[price_data][product_data][name]`, `${item.name}, ${item.variant.toLowerCase()}`);
    p.set(`${k}[price_data][product_data][metadata][sku]`, id);
  });
  p.set('metadata[bag]', lines.map(l => `${l.id}:${l.qty}`).join(','));
  // The address form is locked to the country chosen in the bag, so the rate always matches the address.
  p.set('shipping_address_collection[allowed_countries][0]', country);
  const free = SHIPPING.freeOver && subtotal >= SHIPPING.freeOver && rate.region === 'IE';
  const k = 'shipping_options[0][shipping_rate_data]';
  p.set(`${k}[type]`, 'fixed_amount');
  p.set(`${k}[display_name]`, free ? `${rate.name} (free)` : rate.name);
  p.set(`${k}[fixed_amount][amount]`, String(free ? 0 : rate.amount));
  p.set(`${k}[fixed_amount][currency]`, 'eur');
  p.set(`${k}[delivery_estimate][minimum][unit]`, 'business_day');
  p.set(`${k}[delivery_estimate][minimum][value]`, String(rate.min));
  p.set(`${k}[delivery_estimate][maximum][unit]`, 'business_day');
  p.set(`${k}[delivery_estimate][maximum][value]`, String(rate.max));
  return p;
}

function cors(origin) {
  const ok = SITE.origins.includes(origin) || /^http:\/\/localhost(:\d+)?$/.test(origin || '');
  return {
    'Access-Control-Allow-Origin': ok ? origin : SITE.origins[0],
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Vary': 'Origin',
  };
}

const json = (body, status, origin) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', ...cors(origin) } });

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin') || '';
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors(origin) });
    const url = new URL(request.url);
    if (request.method !== 'POST' || url.pathname !== '/checkout') return json({ error: 'Not found' }, 404, origin);
    if (!env.STRIPE_SECRET_KEY) return json({ error: 'Checkout is not open yet.' }, 503, origin);

    let body;
    try { body = await request.json(); } catch { return json({ error: 'Your bag could not be read.' }, 400, origin); }
    const bag = readBag(body && body.bag);
    if (bag.error) return json({ error: bag.error }, 400, origin);

    const country = String((body && body.country) || '');
    if (!rateFor(country)) return json({ error: 'Please choose the country we are delivering to.' }, 400, origin);
    const returnTo = SITE.origins.includes(origin) ? origin : SITE.home;
    const res = await fetch('https://api.stripe.com/v1/checkout/sessions', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${env.STRIPE_SECRET_KEY}`,
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: sessionParams(bag, returnTo, country),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.url) {
      console.log('stripe error', res.status, data && data.error && data.error.message);
      return json({ error: 'Checkout could not start. Please try again in a minute.' }, 502, origin);
    }
    return json({ url: data.url }, 200, origin);
  },
};
