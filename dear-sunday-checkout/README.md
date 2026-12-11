# Dear Sunday checkout

The website's bag sends the order here, and this small service opens a Stripe
checkout page for it. Prices, stock and shipping are set in `worker.js`, so
nobody can change a price by editing the website.

## What customers get

- One checkout for the whole bag (any mix of products, skin types and quantities)
- Delivery address, shipping rate and delivery estimate
- Shipping: Ireland €3, rest of the EU €6, outside the EU €10 (UK, US, Canada, Australia, Kenya and more). The customer picks their country in the bag; Stripe then asks for name, address, city and postcode, locked to that country. To add a country, add it to the list in `worker.js` AND to `COUNTRIES` in `../dear-sunday/site.js`
- Free Irish shipping over €100 (change `freeOver` in `worker.js`)
- Discount codes (create them in Stripe: Product catalogue → Coupons → add a promotion code)
- A "free sticker sheet" note on every product and on the pay button
- A Stripe receipt by email, then the Dear Sunday thank-you page

## What you get

- Every order in the Stripe dashboard (Payments): items, skin types, address, phone, email
- `sticker_sheets` on each order says how many sheets to pack
- Refunds and customer list in Stripe

## Going live: one-time setup

1. **Stripe** (once your account is back)
   - Settings → Customer emails: turn on **Successful payments** (customer receipts).
   - Settings → Your notification settings (top right, your account): turn on emails for **Successful payments**, so you hear about each order.
   - Developers → API keys: you'll need the **Secret key** in step 2. Never paste it in chat or in any file.
2. **Cloudflare** (free account at dash.cloudflare.com)
   - Workers & Pages → Create → Create Worker → name it `dear-sunday-checkout` → Deploy.
   - Edit code → replace everything with the contents of `worker.js` → Deploy.
   - Settings → Variables and Secrets → Add → type **Secret**, name `STRIPE_SECRET_KEY`, paste your Stripe secret key → Deploy.
   - Copy the worker's address (ends in `.workers.dev`).
3. **Website**: put that address plus `/checkout` into `CHECKOUT_URL` at the top of
   `dear-sunday/site.js`, or send the address to Claude to do it.
4. **Test first** with your Stripe *test* secret key (`sk_test_...`) and card
   4242 4242 4242 4242, then swap in the live key.

## Day to day

- **Sold out:** set `soldOut: true` for that item in `worker.js` (Cloudflare editor)
  and in `PRODUCTS` in `dear-sunday/site.js`.
- **Shipping prices:** `SHIPPING` in `worker.js`, and `SHIP` in `site.js` so the bag shows the same numbers.
- **Price change:** `CATALOG` in `worker.js` (in cents) and `PRODUCTS` in `site.js`, plus the prices written on the pages.

## Selling on Instagram, Facebook, TikTok and Google

The site publishes a product feed at `https://hellodearsunday.com/products-feed.csv`.
Add that address as a scheduled data feed in Meta Commerce Manager (Catalogue →
Data sources), TikTok Shop / TikTok catalogue, and Google Merchant Center. The
product pages also carry Google product data (price, stock) for free listings.

## Tests

`node --test dear-sunday-checkout/`
