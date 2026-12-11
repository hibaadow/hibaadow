// Run with: node --test dear-sunday-checkout/
import test from 'node:test';
import assert from 'node:assert/strict';
import worker, { readBag, sessionParams, rateFor } from './worker.js';

test('reads a good bag with server prices', () => {
  const b = readBag({ 'reset-dry': 1, 'souffle-oily': 2 });
  assert.equal(b.subtotal, 5500 + 2 * 6500);
  assert.equal(b.lines.length, 2);
});

test('rejects unknown items, bad quantities and empty bags', () => {
  assert.ok(readBag({ 'free-gold': 1 }).error);
  assert.ok(readBag({ 'reset-dry': 0 }).error);
  assert.ok(readBag({ 'reset-dry': 2.5 }).error);
  assert.ok(readBag({ 'reset-dry': 99 }).error);
  assert.ok(readBag({}).error);
  assert.ok(readBag(null).error);
  assert.ok(readBag([1]).error);
});

test('builds Stripe params: lines, stickers, Irish shipping, free over €100', () => {
  const p = sessionParams(readBag({ 'reset-dry': 1, 'souffle-oily': 2 }), 'https://hellodearsunday.com', 'IE');
  assert.equal(p.get('line_items[0][price_data][unit_amount]'), '5500');
  assert.equal(p.get('line_items[1][quantity]'), '2');
  assert.equal(p.get('metadata[sticker_sheets]'), '3');
  assert.equal(p.get('allow_promotion_codes'), 'true');
  assert.equal(p.get('shipping_address_collection[allowed_countries][0]'), 'IE');
  assert.equal(p.get('shipping_address_collection[allowed_countries][1]'), null);
  assert.equal(p.get('shipping_options[0][shipping_rate_data][fixed_amount][amount]'), '0');
  assert.match(p.get('success_url'), /^https:\/\/hellodearsunday\.com\/thank-you\.html\?order=\{CHECKOUT_SESSION_ID\}$/);
});

test('EU orders get the EU rate and EU countries only, never free', () => {
  const p = sessionParams(readBag({ 'reset-dry': 3 }), 'https://hellodearsunday.com', 'FR');
  assert.equal(p.get('shipping_options[0][shipping_rate_data][fixed_amount][amount]'), '600');
  assert.equal(p.get('shipping_address_collection[allowed_countries][0]'), 'FR');
  assert.equal(p.get('shipping_address_collection[allowed_countries][1]'), null);
});

test('small Irish order pays shipping', () => {
  const p = sessionParams(readBag({ 'reset-dry': 1 }), 'https://hellodearsunday.com', 'IE');
  assert.equal(p.get('shipping_options[0][shipping_rate_data][fixed_amount][amount]'), '300');
});

test('international orders get €10 and non-EU countries only', () => {
  const p = sessionParams(readBag({ 'reset-dry': 3 }), 'https://hellodearsunday.com', 'US');
  assert.equal(p.get('shipping_options[0][shipping_rate_data][fixed_amount][amount]'), '1000');
  assert.equal(p.get('shipping_address_collection[allowed_countries][0]'), 'US');
  assert.equal(rateFor('XX'), undefined);
});

test('worker: closed without a key, then calls Stripe and returns its url', async () => {
  const req = (body) => new Request('https://x.workers.dev/checkout', {
    method: 'POST', headers: { Origin: 'https://hellodearsunday.com', 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  let r = await worker.fetch(req({ bag: { 'reset-dry': 1 }, country: 'IE' }), {});
  assert.equal(r.status, 503);
  const realFetch = globalThis.fetch; let sent;
  globalThis.fetch = async (url, init) => { sent = { url, init }; return new Response(JSON.stringify({ url: 'https://checkout.stripe.com/c/pay/test' }), { status: 200 }); };
  try {
    r = await worker.fetch(req({ bag: { 'reset-dry': 1 }, country: 'IE' }), { STRIPE_SECRET_KEY: 'sk_test_dummy' });
    assert.equal(r.status, 200);
    assert.equal((await r.json()).url, 'https://checkout.stripe.com/c/pay/test');
    assert.equal(sent.url, 'https://api.stripe.com/v1/checkout/sessions');
    assert.equal(r.headers.get('Access-Control-Allow-Origin'), 'https://hellodearsunday.com');
    r = await worker.fetch(req({ bag: { 'reset-dry': 1, hack: 1 }, country: 'IE' }), { STRIPE_SECRET_KEY: 'sk_test_dummy' });
    assert.equal(r.status, 400);
    r = await worker.fetch(req({ bag: { 'reset-dry': 1 }, country: 'XX' }), { STRIPE_SECRET_KEY: 'sk_test_dummy' });
    assert.equal(r.status, 400);
  } finally { globalThis.fetch = realFetch; }
});
